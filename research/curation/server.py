"""Small local curation HTTP tool. No repository/static artifacts or predictive API."""

import argparse
import hashlib
import json
import os
import re
import secrets
import sqlite3
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from research.curation.assistance import record_assistance
from research.curation.store import LOCAL, ReviewError, Store

ASSETS = Path(__file__).parent / "assets"
MAX_BODY = 65_536


def initialize(prepared, database):
    if not prepared.resolve().is_relative_to(LOCAL):
        raise ReviewError("prepared_path", "Prepared input must remain in ignored local storage.")
    receipt = json.loads((prepared.parent / "preparation_receipt.json").read_text())
    if (
        hashlib.sha256(prepared.read_bytes()).hexdigest() != receipt["prepared_sha256"]
        or receipt["human_reviews"] != 0
        or receipt["independent_confirmations"] != 0
    ):
        raise ReviewError(
            "preparation_integrity",
            "Prepared source/receipt mismatch; never reconstruct or replace it silently.",
        )
    return Store.initialize(database, prepared)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, store, port=8781):
        self.store = store
        self.token = secrets.token_hex(32)
        self.session = secrets.token_hex(32)
        self.slots = threading.BoundedSemaphore(8)
        super().__init__(("127.0.0.1", port), Handler)
        self.origin = f"http://127.0.0.1:{self.server_port}"
        self.allowed_host = f"127.0.0.1:{self.server_port}"

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            try:
                request.sendall(
                    b"HTTP/1.0 503 Service Unavailable\r\nContent-Length: 0\r\nCache-Control: no-store\r\n\r\n"
                )
            finally:
                self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()


class Handler(BaseHTTPRequestHandler):
    server_version = "LocalCuration/1"
    protocol_version = "HTTP/1.0"

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def log_message(self, *args):
        pass  # Never log records, URLs, bodies, tokens or private paths.

    def end_headers(self):
        for name, value in {
            "Cache-Control": "no-store, private",
            "Pragma": "no-cache",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "X-Frame-Options": "DENY",
            "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        }.items():
            self.send_header(name, value)
        super().end_headers()

    def send(self, value, status=200, content_type="application/json; charset=utf-8", cookie=False):
        raw = (
            json.dumps(value, allow_nan=False).encode()
            if content_type.startswith("application/json")
            else value.encode()
            if isinstance(value, str)
            else value
        )
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        if cookie:
            self.send_header(
                "Set-Cookie",
                f"curation_session={self.server.session}; HttpOnly; SameSite=Strict; Path=/",
            )
        self.end_headers()
        self.wfile.write(raw)

    def boundary(self, path):
        if self.headers.get("Host") != self.server.allowed_host:
            raise ReviewError("host", "Use the fixed127.0.0.1 loopback URL.", 403)
        if self.headers.get("Sec-Fetch-Site") not in [None, "none", "same-origin"]:
            raise ReviewError("origin", "Cross-site requests are unavailable.", 403)
        origin = self.headers.get("Origin")
        if origin and origin != self.server.origin:
            raise ReviewError("origin", "Only this local curation origin is accepted.", 403)
        if self.command == "POST" and origin != self.server.origin:
            raise ReviewError("origin", "Mutation requests require the local origin.", 403)
        if path.startswith("/api/"):
            cookies = {
                part.strip().split("=", 1)[0]: part.strip().split("=", 1)[1]
                for part in self.headers.get("Cookie", "").split(";")
                if "=" in part
            }
            if not secrets.compare_digest(
                cookies.get("curation_session", ""), self.server.session
            ) or not secrets.compare_digest(
                self.headers.get("X-Curation-Token", ""), self.server.token
            ):
                raise ReviewError(
                    "session",
                    "Open the local review page to establish this session; no cross-origin API access.",
                    403,
                )

    def run(self):
        try:
            parts = urllib.parse.urlsplit(self.path)
            if parts.query or parts.fragment:
                raise ReviewError("route", "Query/path-based file access is unavailable.", 404)
            path = parts.path
            self.boundary(path)
            if self.command == "GET":
                if path == "/":
                    html = (
                        (ASSETS / "index.html")
                        .read_text()
                        .replace("__CURATION_TOKEN__", self.server.token)
                    )
                    self.send(html, content_type="text/html; charset=utf-8", cookie=True)
                elif path in ["/curation.js", "/curation.css"]:
                    self.send(
                        (ASSETS / path[1:]).read_bytes(),
                        content_type="text/javascript; charset=utf-8"
                        if path.endswith(".js")
                        else "text/css; charset=utf-8",
                    )
                elif path == "/api/queue":
                    self.send(
                        {
                            "queue": self.server.store.queue(),
                            "summary": self.server.store.summary(),
                            "settings": self.server.store.settings(),
                            "retained_targets": [
                                {"record_id": row["record_id"], "pilot_order": row["pilot_order"]}
                                for row in self.server.store.source["records"]
                            ],
                        }
                    )
                elif path == "/api/summary":
                    self.send(self.server.store.summary())
                elif re.fullmatch(r"/api/record/[a-f0-9]{64}", path):
                    record_id = path.rsplit("/", 1)[1]
                    value = self.server.store.record(record_id)
                    value["assistance"] = record_assistance(self.server.store, record_id)
                    self.send(value)
                elif re.fullmatch(r"/api/article/[a-f0-9]{64}", path):
                    article = self.server.store.source.get("articles", {}).get(
                        path.rsplit("/", 1)[1]
                    )
                    if not article:
                        raise ReviewError(
                            "article",
                            "No permission-checked cached original text is available.",
                            404,
                        )
                    text = (
                        "Licensed cached source text. XML SHA256: "
                        + article["xml_sha256"]
                        + "\n\n"
                        + "\n".join(article["licence"])
                        + "\n\n"
                        + article["text"]
                    )
                    self.send(text, content_type="text/plain; charset=utf-8")
                else:
                    raise ReviewError(
                        "route",
                        "No such local review route; repository/artifact files are never served.",
                        404,
                    )
            elif self.command == "POST":
                if self.headers.get("Content-Type") != "application/json" or self.headers.get(
                    "Transfer-Encoding"
                ):
                    raise ReviewError(
                        "content_type",
                        "Use bounded application/json bodies without transfer encoding.",
                        415,
                    )
                try:
                    length = int(self.headers.get("Content-Length", "-1"))
                except ValueError as exc:
                    raise ReviewError("body", "Invalid body size.", 400) from exc
                if not 0 < length <= MAX_BODY:
                    raise ReviewError("body_limit", "Review request exceeds the local bound.", 413)
                raw = self.rfile.read(length)
                if len(raw) != length:
                    raise ReviewError("body", "Incomplete request body.", 400)
                try:
                    body = json.loads(
                        raw, parse_constant=lambda x: (_ for _ in ()).throw(ValueError("nonfinite"))
                    )
                except (ValueError, UnicodeDecodeError) as exc:
                    raise ReviewError("json", "Malformed or nonfinite JSON.", 400) from exc
                if not isinstance(body, dict):
                    raise ReviewError(
                        "body", "Use one structured action, never a bulk confirmation.", 400
                    )
                if path == "/api/settings":
                    self.send(self.server.store.configure(body))
                elif path == "/api/export-local":
                    if body:
                        raise ReviewError(
                            "fields", "Export paths are operator-configured, never request fields."
                        )
                    self.send(self.server.store.export_local())
                else:
                    match = re.fullmatch(r"/api/record/([a-f0-9]{64})/(draft|submit|time)", path)
                    if not match:
                        raise ReviewError("route", "Unsupported review action.", 404)
                    record_id, action = match.groups()
                    self.send(
                        self.server.store.time_action(record_id, body)
                        if action == "time"
                        else self.server.store.save(record_id, body, submit=action == "submit")
                    )
            else:
                raise ReviewError("method", "Method unavailable.", 405)
        except ReviewError as exc:
            self.send({"error": {"code": exc.code, "message": str(exc)}}, exc.status)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            pass
        except sqlite3.OperationalError:
            self.send(
                {
                    "error": {
                        "code": "database_busy",
                        "message": "Local database could not complete the action; no substitute review was created.",
                    }
                },
                503,
            )
        except Exception:
            self.send(
                {
                    "error": {
                        "code": "local_failure",
                        "message": "Local action failed. Preserve the database and inspect the operator setup; no review is fabricated.",
                    }
                },
                500,
            )

    do_GET = run
    do_POST = run
    do_OPTIONS = run
    do_HEAD = run
    do_PUT = run
    do_DELETE = run
    do_PATCH = run


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init")
    init.add_argument("--prepared", type=Path, required=True)
    init.add_argument("--db", type=Path, required=True)
    serve = sub.add_parser("serve")
    serve.add_argument("--db", type=Path, required=True)
    serve.add_argument("--port", type=int, default=8781)
    summary = sub.add_parser("summary")
    summary.add_argument("--db", type=Path, required=True)
    summary.add_argument("--output", type=Path, required=True)
    export = sub.add_parser("export-local")
    export.add_argument("--db", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "init":
            initialize(args.prepared, args.db)
            print(
                "Initialised original100 / first20 local workflow. Human reviews0; confirmations0. Source pilot untouched."
            )
        elif args.command == "summary":
            if args.output.exists() or not args.output.resolve().is_relative_to(ROOT_RESULTS):
                raise ReviewError(
                    "output",
                    "Use a new curation-results JSON summary path; never overwrite historical receipts.",
                )
            value = Store(args.db, recover_timers=False).summary()
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
            print("Aggregate curation progress saved; no record values/identities exported.")
        elif args.command == "export-local":
            print(json.dumps(Store(args.db, recover_timers=False).export_local()))
        else:
            if not 1024 <= args.port <= 65535:
                raise ReviewError("port", "Choose a nonprivileged local port.")
            server = Server(Store(args.db), args.port)
            print(
                f"Local researcher curation: {server.origin}/ ; original first20; Ctrl-C stops only this tool. No model inference.",
                flush=True,
            )
            try:
                server.serve_forever(poll_interval=0.2)
            except KeyboardInterrupt:
                pass
            finally:
                server.server_close()
    except (ReviewError, OSError, ValueError) as exc:
        print(
            "Curation setup/action failed: " + str(exc)
            if isinstance(exc, ReviewError)
            else "Curation setup unavailable; inspect original pilot, prepared receipt, private database and port without overwriting them.",
            file=__import__("sys").stderr,
        )
        raise SystemExit(2) from exc


ROOT_RESULTS = Path(__file__).resolve().parents[2] / "results/milestone8e1b0"
if __name__ == "__main__":
    main()
