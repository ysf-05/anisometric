"""In-memory transport tests. No socket, model or real IP addresses."""

import io
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from types import SimpleNamespace

import pytest
from reviewer_gateway import GAP, TC, VERSIONS, Gateway

from scripts.measure_gateway import ORIGIN, call


def answer(request):
    return {
        "schema_version": "2.0.0",
        "mode": "live",
        "units": "K",
        "property_id": TC,
        "model_version": VERSIONS[TC],
        "results": [{"point": {"base": 8.5}, "error": None, "training": "private"}],
    }


@pytest.fixture
def api():
    gateway = Gateway(SimpleNamespace(predict=answer), ORIGIN, enabled=(TC,))
    yield gateway
    gateway.close()


def send(api, **overrides):
    return call(api, TC, "MgB2", "192.0.2.1", **overrides)


def test_no_implicit_access():
    app = Gateway(None, ORIGIN)
    assert send(app)[0] == 503
    app.close()


@pytest.mark.parametrize(
    "key,value,status",
    [
        ("PATH_INFO", "/projects", 404),
        ("REQUEST_METHOD", "GET", 404),
        ("HTTP_ORIGIN", "https://other.invalid", 403),
        ("wsgi.url_scheme", "http", 403),
        ("QUERY_STRING", "key=abc", 403),
        ("HTTP_COOKIE", "key=abc", 403),
        ("CONTENT_LENGTH", "257", 413),
        ("HTTP_TRANSFER_ENCODING", "chunked", 403),
        ("CONTENT_TYPE", "text/plain", 415),
        ("REMOTE_ADDR", "bad", 400),
    ],
)
def test_closed_contract(api, key, value, status):
    assert send(api, **{key: value})[0] == status


def test_bounds_and_minimisation(api):
    assert call(api, GAP, "ZnO", "192.0.2.1")[0] == 403
    for value in ["H" * 17, "H0.0000001", "Na1000", "H2 "]:
        assert call(api, TC, value, "192.0.2.1")[0] == 400
    for body in (
        b'{"formula":"A","formula":"B","property_id":"critical_temperature_K"}',
        b'{"formula":"H","property_id":"critical_temperature_K","id":1}',
    ):
        assert (
            send(api, **{"wsgi.input": io.BytesIO(body), "CONTENT_LENGTH": str(len(body))})[0]
            == 400
        )
    assert send(api)[:2] == (
        200,
        {
            "property_id": TC,
            "model_version": VERSIONS[TC],
            "estimate": 8.5,
            "units": "K",
            "conditional_on_superconductivity": True,
        },
    )
    assert send(api)[0] == 429
    assert call(api, TC, "H999" * 16, "192.0.2.2")[0] == 200


def test_global_limit(api):
    for i in range(60):
        assert call(api, TC, "MgB2", f"192.0.2.{i}")[0] == 200
    assert send(api)[0] == 429


def test_timeout_does_not_free_capacity_or_replay_expired_jobs(api):
    release = Event()
    calls = []

    def wait(request):
        calls.append(True)
        release.wait(5)
        return answer(request)

    api.service.predict = wait
    api.deadline = 0.15
    with ThreadPoolExecutor(4) as pool:
        assert list(pool.map(lambda _: send(api)[0], range(4))) == [504] * 4
        assert send(api)[0] == 429
        release.set()
    api.worker.submit(lambda: None).result(timeout=2)
    assert len(calls) == 1
    assert send(api)[0] == 200


def test_redaction_and_recovery(api, capsys):
    def fail(request):
        raise RuntimeError("private MgB2")

    api.service.predict = fail
    assert send(api)[:2] == (503, {"error": "Service Unavailable"})
    assert capsys.readouterr() == ("", "")
    api.service.predict = lambda req: {**answer(req), "units": "eV"}
    assert send(api)[0] == 503
    api.service.predict = answer
    assert send(api)[0] == 200
