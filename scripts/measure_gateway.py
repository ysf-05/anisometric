"""Offline rehearsal only. Run with the trusted Python environment and inference on PYTHONPATH."""

import io
import json
import resource
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from time import perf_counter

from reviewer_gateway import GAP, TC, Gateway

ORIGIN = "https://review.invalid"


def call(app, prop, formula, peer, **override):
    body = json.dumps({"formula": formula, "property_id": prop}).encode()
    env = {
        "wsgi.url_scheme": "https",
        "HTTP_ORIGIN": ORIGIN,
        "REMOTE_ADDR": peer,
        "REQUEST_METHOD": "POST",
        "PATH_INFO": "/estimate",
        "CONTENT_TYPE": "application/json",
        "CONTENT_LENGTH": str(len(body)),
        "wsgi.input": io.BytesIO(body),
    }
    status = []
    start = perf_counter()
    reply = app({**env, **override}, lambda s, h: status.append(int(s[:3])))
    return status[0], json.loads(reply[0]), round((perf_counter() - start) * 1000, 2)


def main():
    start = perf_counter()
    from bandgap_engine.engine_v2 import EngineV2
    from bandgap_engine.service import ScientificServiceV2
    from run_anisometric import V2_BUNDLE, V2_REFERENCE, trusted_v2

    m, r = trusted_v2()
    service = ScientificServiceV2(
        EngineV2(
            V2_BUNDLE,
            expected_manifest_sha256=m,
            application_reference=V2_REFERENCE,
            expected_reference_sha256=r,
        )
    )
    app = Gateway(service, ORIGIN, enabled=(GAP, TC))
    print("verified startup s", round(perf_counter() - start, 3))
    for i, (prop, formula) in enumerate(((GAP, "ZnO"), (TC, "MgB2"))):
        times = []
        for n in range(12):
            code, result, ms = call(app, prop, formula, f"192.0.2.{i * 12 + n}")
            assert code == 200, code
            times.append(ms)
        exact = service.predict(
            {"property_id": prop, "candidates": [{"formula": formula, "user_id": "0"}]}
        )["results"][0]
        assert exact["point"]["base"] == result["estimate"]
        if prop == GAP:
            (interval,) = exact["uncertainty"]["intervals"]
            assert result["nominal_90_interval"] == [interval["lower"], interval["upper"]]
        else:
            assert "nominal_90_interval" not in result
        print(
            prop,
            "exact, first/warm median/warm max ms",
            times[0],
            statistics.median(times[1:]),
            max(times[1:]),
        )
    for count in (4, 8):
        barrier = Barrier(count)

        def query(i, barrier=barrier, count=count):
            barrier.wait()
            return call(app, GAP, f"Ga{i + count}As", f"198.51.100.{i}")

        with ThreadPoolExecutor(count) as pool:
            replies = list(pool.map(query, range(count)))
        print(
            count,
            "visitors",
            sorted(c for c, _, _ in replies),
            "ms",
            sorted(t for _, _, t in replies),
        )
        assert all(c == 200 or (count > 4 and c == 429) for c, _, _ in replies)
    assert call(app, GAP, "ZnO", "192.0.2.22")[0] == 200
    app.close()
    print(
        "peak MiB",
        round(
            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            / (1048576 if sys.platform == "darwin" else 1024),
            1,
        ),
    )


if __name__ == "__main__":
    main()
