"""Restricted, opt-in estimate service. No listener. One instance per isolated, single-worker deployment.

The host must enforce TLS, body/deadline limits, client identity and an external
worker kill deadline. No proxy headers, project access, cookies or access logs.
"""

import hashlib
import hmac
import json
import math
import re
import secrets
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from http import HTTPStatus
from ipaddress import ip_address
from threading import BoundedSemaphore, Lock
from time import monotonic

GAP = "experimental_bandgap_eV"
TC = "critical_temperature_K"
UNITS = {GAP: "eV", TC: "K"}


VERSIONS = {GAP: "bandgap-m10c-e1a-v2", TC: "tc-m10c-lgbm-d3-v2"}


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError
    return obj


def finite(x):
    return type(x) in (int, float) and math.isfinite(x)


class Gateway:
    def __init__(self, service, origin, *, enabled=(), deadline=6.0):
        if not re.fullmatch(r"https://[a-z0-9.-]+", origin) or not set(enabled) <= UNITS.keys():
            raise ValueError("Invalid policy")
        self.service, self.origin, self.enabled = service, origin, frozenset(enabled)
        self.deadline = deadline
        self.lock, self.slots = Lock(), BoundedSemaphore(4)
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.recent, self.secret, self.statuses = deque(), secrets.token_bytes(32), Counter()
        self.closed = False

    def close(self):
        with self.lock:
            self.closed = True
        self.worker.shutdown(wait=True, cancel_futures=True)

    def admit(self, peer):
        key = hmac.digest(self.secret, ip_address(peer).packed, hashlib.sha256)
        with self.lock:
            now = monotonic()
            while self.recent and self.recent[0][0] <= now - 60:
                self.recent.popleft()
            if len(self.recent) >= 60 or sum(k == key for _, k in self.recent) >= 8:
                return False
            self.recent.append((now, key))
            return True

    def compute(self, prop, formula, expires):
        if monotonic() >= expires:
            return 504, {}
        answer = self.service.predict(
            {
                "property_id": prop,
                "model_version": VERSIONS[prop],
                "requested_outputs": ["base", "intervals"] if prop == GAP else ["base"],
                "candidates": [{"user_id": "0", "formula": formula}],
            }
        )
        if (
            answer["property_id"] != prop
            or answer["model_version"] != VERSIONS[prop]
            or answer["mode"] != "live"
            or answer["schema_version"] != "2.0.0"
            or answer["units"] != UNITS[prop]
        ):
            return 503, {}
        (row,) = answer["results"]
        if row["error"]:
            return 422, {}
        point = row["point"]["base"]
        if not finite(point):
            return 503, {}
        result = {
            "property_id": prop,
            "estimate": point,
            "model_version": VERSIONS[prop],
            "units": UNITS[prop],
            "conditional_on_superconductivity": prop == TC,
        }
        if prop == GAP:
            (interval,) = row["uncertainty"]["intervals"]
            lo, hi = interval["lower"], interval["upper"]
            if (
                interval["level"] != 0.9
                or interval["model_version"] != answer["model_version"]
                or interval["compatible_point"] != "e1a"
                or not finite(lo)
                or not finite(hi)
                or not lo <= point <= hi
            ):
                return 503, {}
            result["nominal_90_interval"] = [lo, hi]
        return 200, result

    def handle(self, env):
        if self.closed or not self.enabled:
            return 503, {}
        if (
            env.get("wsgi.url_scheme") != "https"
            or env.get("HTTP_ORIGIN") != self.origin
            or env.get("QUERY_STRING")
            or env.get("HTTP_COOKIE")
            or env.get("HTTP_AUTHORIZATION")
            or env.get("HTTP_TRANSFER_ENCODING")
            or env.get("HTTP_CONTENT_ENCODING")
        ):
            return 403, {}
        if env.get("PATH_INFO") != "/estimate" or env.get("REQUEST_METHOD") != "POST":
            return 404, {}
        if env.get("CONTENT_TYPE") != "application/json":
            return 415, {}
        if not re.fullmatch(r"[1-9][0-9]{0,2}", env.get("CONTENT_LENGTH") or ""):
            return 413, {}
        size = int(env["CONTENT_LENGTH"])
        if size > 256:
            return 413, {}
        try:
            if not self.admit(env.get("REMOTE_ADDR", "")):
                return 429, {}
            raw = env["wsgi.input"].read(size)
            if len(raw) != size:
                return 400, {}
            data = json.loads(raw.decode("ascii"), object_pairs_hook=unique)
            if not isinstance(data, dict) or set(data) != {"formula", "property_id"}:
                return 400, {}
            prop, formula = data["property_id"], data["formula"]
            if not isinstance(prop, str) or prop not in self.enabled:
                return 403, {}
            # Flat, unsigned, decimal stoichiometry only. Engine validates chemistry.
            if (
                not isinstance(formula, str)
                or len(formula) > 64
                or not re.fullmatch(
                    r"(?:[A-Z][a-z]?(?:[0-9]{1,3}(?:\.[0-9]{1,6})?)?){1,16}", formula
                )
            ):
                return 400, {}
        except (ValueError, TypeError):
            return 400, {}
        if not self.slots.acquire(blocking=False):
            return 429, {}
        try:
            future = self.worker.submit(self.compute, prop, formula, monotonic() + self.deadline)
        except RuntimeError:
            self.slots.release()
            return 503, {}
        # Timeouts never release a running worker slot. Even expired queue entries
        # retain their slot until the worker drains them, bounding retained work.
        future.add_done_callback(lambda _: self.slots.release())
        try:
            return future.result(timeout=self.deadline)
        except TimeoutError:
            return 504, {}

    def __call__(self, env, start_response):
        try:
            code, data = self.handle(env)
        except Exception:
            code, data = 503, {}
        with self.lock:
            self.statuses[code] += 1
        body = json.dumps(data or {"error": HTTPStatus(code).phrase}, allow_nan=False).encode()
        headers = [
            ("Cache-Control", "no-store"),
            ("Content-Type", "application/json"),
            ("Content-Length", str(len(body))),
            ("X-Content-Type-Options", "nosniff"),
        ]
        if code in (429, 503, 504):
            headers.append(("Retry-After", "60"))
        start_response(f"{code} {HTTPStatus(code).phrase}", headers)
        return [body]
