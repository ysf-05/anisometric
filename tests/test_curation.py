"""Synthetic curation only; no real human decisions and no model execution."""

import hashlib
import json
import sqlite3
import threading
from http.client import HTTPConnection

import pytest

from research.curation import evidence
from research.curation.server import MAX_BODY, Server
from research.curation.store import (
    CRITERIA,
    ReviewError,
    Store,
    canonical_identity,
)
from research.curation.testing.fixtures import eligible_data, human_data, prepared


@pytest.fixture
def setup(tmp_path):
    clock = [1_780_000_000.0]
    path = tmp_path / "private" / "reviews.sqlite"
    Store.initialize(path, prepared(), allow_test_path=True)
    store = Store(
        path,
        allow_test_path=True,
        clock=lambda: clock[0],
        identity_validator=lambda s: {"canonical_id": "synthetic-" + s, "chemical_system": "Cl-Na"},
    )
    return store, clock, path


def submit(store, index, data, **extra):
    record = store.record(store.ids[index])
    return store.save(
        store.ids[index],
        {"expected_version": record["review"]["version"], "data": data, "attestation": True}
        | extra,
        submit=True,
    )


def configure(store):
    return store.configure(
        {"cutoff": "2019-01-01", "reviewer": "SYNTHETIC TEST ROLE", "attestation": True}
    )


def test_seeded_order_first20_and_no_confirmations(setup):
    store, _, path = setup
    assert [r["pilot_order"] for r in store.queue()] == list(range(20))
    assert store.summary()["counts"]["pending"] == 20
    assert store.summary()["human_adjudicated"] == 0
    assert store.summary()["initial20_report"] is None
    assert not store.settings()["confirmed"]
    assert path.stat().st_mode & 0o777 == 0o600
    with pytest.raises(ReviewError, match="first20"):
        store.record(store.source["records"][20]["record_id"])
    with pytest.raises(ReviewError, match="overwrite"):
        Store.initialize(path, prepared(), allow_test_path=True)


def test_draft_persistence_is_separate_from_adjudication(setup):
    store, _, path = setup
    value = human_data("eligible")
    store.save(store.ids[0], {"expected_version": 0, "data": value})
    new = Store(path, allow_test_path=True)
    assert new.record(store.ids[0])["review"]["draft"] == value
    assert new.summary()["counts"]["pending"] == 20
    assert new.summary()["human_adjudicated"] == 0
    submit(new, 0, human_data("excluded"))
    new.save(new.ids[0], {"expected_version": 2, "data": human_data("eligible")})
    row = Store(path, allow_test_path=True).record(new.ids[0])["review"]
    assert (
        row["status"] == "excluded"
        and row["draft"]["decision"] == "eligible"
        and not row["confirmed"]
    )


def test_explicit_human_action_and_cutoff_gates(setup):
    store, _, _ = setup
    with pytest.raises(ReviewError, match="attestation"):
        submit(store, 0, human_data(), attestation=False)
    with pytest.raises(ReviewError, match="cutoff"):
        submit(store, 0, eligible_data())
    configure(store)
    assert store.summary()["human_adjudicated"] == 0
    result = submit(store, 0, eligible_data())
    assert result["review"]["confirmed"] == 1
    assert store.summary()["verified_unique_compositions"] == 1
    assert "reviewer" not in store.summary()["cutoff"]
    with pytest.raises(ReviewError, match="frozen"):
        store.configure({"cutoff": "2020-01-01", "reviewer": "Test", "attestation": True})


@pytest.mark.parametrize(
    "change",
    [
        {"criteria": {key: "unknown" for key in CRITERIA}},
        {"duplicate_status": "unknown"},
        {"verified_formula": ""},
        {"verified_value": "nan"},
        {"verified_value": "-1"},
        {"verified_value": "0"},
        {"verified_value": "1,2"},
        {"verified_units": ""},
        {"original_measurement_doi": "javascript:alert(1)"},
        {"first_reported_date": "2018"},
        {"first_reported_date": "2020-02-31"},
        {"first_reported_date": "2100-01-01"},
    ],
)
def test_eligible_rejects_unsupported_or_incomplete_evidence(setup, change):
    store, _, _ = setup
    configure(store)
    with pytest.raises(ReviewError):
        submit(store, 0, eligible_data() | change)
    assert store.summary()["human_adjudicated"] == 0


def test_partial_date_does_not_invent_precision(setup):
    store, _, _ = setup
    store.configure({"cutoff": "2020-06-01", "reviewer": "Synthetic", "attestation": True})
    with pytest.raises(ReviewError, match="precision"):
        submit(store, 0, eligible_data() | {"first_reported_date": "2020"})
    submit(store, 0, eligible_data() | {"first_reported_date": "2021"})


@pytest.mark.parametrize("state", ["excluded", "uncertain", "access_blocked", "pending"])
def test_review_states_retain_denominator_and_do_not_confirm(setup, state):
    store, _, _ = setup
    submit(store, 0, human_data(state))
    result = store.summary()
    assert sum(result["counts"].values()) == 20
    assert result["independently_human_confirmed_eligible"] == 0
    assert result["human_adjudicated"] == int(state != "pending")
    assert result["initial20_report"] is None


def test_duplicate_associations_retain_rows_and_block_cycles(setup):
    store, _, _ = setup
    assert store.record(store.ids[0])["record"]["duplicate_associations"]
    dup = human_data("excluded") | {"duplicate_status": "duplicate", "duplicate_of": store.ids[1]}
    submit(store, 0, dup)
    with pytest.raises(ReviewError, match="cycle"):
        submit(store, 1, dup | {"duplicate_of": store.ids[0]})
    with pytest.raises(ReviewError, match="different"):
        submit(store, 1, dup)
    with pytest.raises(ReviewError):
        submit(store, 1, dup | {"duplicate_of": "missing"})
    submit(store, 1, dup | {"duplicate_of": store.source["records"][99]["record_id"]})
    assert len(store.queue()) == 20 and len(store.source["records"]) == 100


def test_stale_version_never_overwrites(setup):
    store, _, _ = setup
    store.save(store.ids[0], {"expected_version": 0, "data": human_data()})
    with pytest.raises(ReviewError) as exc:
        store.save(store.ids[0], {"expected_version": 0, "data": human_data("excluded")})
    assert (
        exc.value.status == 409
        and store.record(store.ids[0])["review"]["draft"]["decision"] == "uncertain"
    )


@pytest.mark.parametrize(
    "change",
    [
        {"error_tags": [{}]},
        {"error_tags": ["other", "other"]},
        {"criteria": []},
        {"path": "/private/path"},
        {"effort_complete": 1},
        {"reviewer": False},
    ],
)
def test_malformed_fields_are_validation_errors(setup, change):
    store, _, _ = setup
    with pytest.raises(ReviewError):
        store.save(store.ids[0], {"expected_version": 0, "data": human_data() | change})


def test_time_lease_pause_resume_and_explicit_offtool(setup):
    store, clock, path = setup
    key = store.ids[0]
    store.time_action(key, {"action": "start"})
    clock[0] += 12
    assert store.time_action(key, {"action": "heartbeat"})["total"] == 12
    clock[0] += 90
    assert store.time_action(key, {"action": "heartbeat"})["total"] == 12
    store.time_action(key, {"action": "start"})
    clock[0] += 10
    Store(path, allow_test_path=True, recover_timers=False)
    assert store.record(key)["timer"]["active"] == 1
    new = Store(path, allow_test_path=True)
    assert new.record(key)["timer"]["active"] == 0 and new.record(key)["timer"]["total"] == 12
    new.time_action(
        key,
        {
            "action": "report",
            "seconds": 90,
            "reason": "Synthetic source reading",
            "reviewer": "Synthetic",
        },
    )
    assert new.summary()["human_reported_off_tool_seconds"] == 90
    with pytest.raises(ReviewError):
        new.time_action(
            key, {"action": "report", "seconds": 90, "reason": "", "reviewer": "Synthetic"}
        )


def test_report_waits_for20_keeps_unresolved_and_requires_actual_effort(setup):
    store, _, _ = setup
    configure(store)
    for index in range(19):
        submit(
            store,
            index,
            eligible_data()
            if index < 5
            else human_data(["excluded", "uncertain", "access_blocked"][index % 3]),
        )
    assert store.summary()["initial20_report"] is None
    submit(store, 19, human_data("access_blocked"))
    summary = store.summary()
    report = summary["initial20_report"]
    assert report["denominator"] == 20 and report["eligible_count"] == 5
    assert report["confirmed_record_retention_fraction"] == 0.25
    assert report["descriptive_wilson95"][0] < 0.25 < report["descriptive_wilson95"][1]
    assert report["remaining80_workload_seconds"] is None
    assert summary["verified_unique_compositions"] == 1
    for index in range(20):
        store.time_action(
            store.ids[index],
            {
                "action": "report",
                "seconds": 60,
                "reason": "Synthetic timing",
                "reviewer": "Synthetic",
            },
        )
        data = store.record(store.ids[index])["review"]["data"]
        submit(store, index, data | {"effort_complete": True})
    assert store.summary()["initial20_report"]["remaining80_workload_seconds"] == 4800


@pytest.mark.parametrize(
    "mutation",
    [
        "update reviews set status='eligible'",
        "delete from timers",
        "update settings set payload='{}'",
        "delete from source",
    ],
)
def test_audit_rejects_unrecorded_state_or_population_change(setup, mutation):
    _, _, path = setup
    try:
        with sqlite3.connect(path) as db:
            db.execute(mutation)
    except sqlite3.IntegrityError:
        return  # Immutable-source trigger blocks mutation itself.
    with pytest.raises(ReviewError):
        Store(path, allow_test_path=True)


def test_append_only_audit_and_private_export(setup):
    store, _, path = setup
    submit(store, 0, human_data("uncertain"))
    with sqlite3.connect(path) as db:
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("delete from audit")
    export = store.export_local()
    target = path.parent / "exports" / export["file"]
    assert target.stat().st_mode & 0o777 == 0o600
    assert hashlib.sha256(target.read_bytes()).hexdigest() == export["sha256"]
    assert len(json.loads(target.read_text())["reviews"]) == 20
    assert "/" not in export["file"] and "payload" not in export


def test_frozen_identity_policy_only_synthetic_compositions():
    assert canonical_identity("NaCl") == canonical_identity("Na2Cl2")


@pytest.fixture
def http(setup):
    store, _, _ = setup
    server = Server(store, 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    def request(path="/", method="GET", body=None, headers=None):
        conn = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        base = {
            "Host": server.allowed_host,
            "Origin": server.origin,
            "Cookie": "curation_session=" + server.session,
            "X-Curation-Token": server.token,
        }
        if body is not None:
            base["Content-Type"] = "application/json"
        base.update(headers or {})
        conn.request(method, path, body=body, headers=base)
        response = conn.getresponse()
        raw = response.read()
        result = (response.status, dict(response.getheaders()), raw)
        conn.close()
        return result

    yield store, server, request
    server.shutdown()
    server.server_close()
    thread.join()


def test_http_source_links_headers_and_private_routes(http):
    store, _, request = http
    status, headers, html = request()
    assert status == 200 and b"__CURATION_TOKEN__" not in html
    assert (
        "no-store" in headers["Cache-Control"]
        and "default-src 'none'" in headers["Content-Security-Policy"]
    )
    assert b"http" not in html  # No external script/iframe/media endpoints.
    for route in [
        "/AGENTS.md",
        "/results/private.json",
        "/../AGENTS.md",
        "/api/record/" + store.source["records"][20]["record_id"],
        "/api/article/" + "a" * 64,
    ]:
        status, _, body = request(route)
        assert status == 404 and b"/Users/" not in body
    assert request("/api/queue")[0] == 200
    status, headers, css = request("/curation.css")
    assert status == 200 and headers["Content-Type"].startswith("text/css")
    assert b"grid-template-columns" in css


def install_synthetic_briefs(store, *, reverse=False):
    folder = store.path.parent / "assistance"
    folder.mkdir()
    records = [
        {"record_id": rid, "pilot_order": i, "assessment": "SYNTHETIC unverified brief"}
        for i, rid in enumerate(store.ids)
    ]
    packet = {
        "contract": "anisometric-curation-assistance-v1",
        "pilot_sha256": evidence.POLICY["pilot_sha256"],
        "source_snapshot_digest": evidence.digest(store.source),
        "records": list(reversed(records)) if reverse else records,
    }
    raw = json.dumps(packet).encode()
    (folder / "packet.json").write_bytes(raw)
    (folder / "receipt.json").write_text(
        json.dumps({"packet_sha256": hashlib.sha256(raw).hexdigest()})
    )
    return folder


def test_http_briefs_are_read_only_and_preserve_human_gate(http):
    store, _, request = http
    before = store.summary()
    install_synthetic_briefs(store)
    for key in store.ids:
        status, _, raw = request("/api/record/" + key)
        assert status == 200
        assert json.loads(raw)["assistance"]["record_id"] == key
    assert store.summary() == before
    assert store.record(store.ids[0])["review"]["draft"] is None
    with pytest.raises(ReviewError, match="attestation"):
        submit(store, 0, human_data(), attestation=False)


@pytest.mark.parametrize("failure", ["selection", "checksum", "snapshot"])
def test_brief_mismatch_fails_without_overwriting_reviews(http, failure):
    store, _, request = http
    before = store.summary()
    folder = install_synthetic_briefs(store, reverse=failure == "selection")
    if failure == "checksum":
        (folder / "packet.json").write_bytes(b"{}")
    if failure == "snapshot":
        store.source = store.source | {"changed": True}
    status, _, raw = request("/api/record/" + store.ids[0])
    assert status == 503 and b"assistance_integrity" in raw and b"/Users/" not in raw
    assert store.summary() == before


@pytest.mark.parametrize(
    "headers",
    [
        {"Host": "attacker.example"},
        {"Origin": "https://example.com"},
        {"Sec-Fetch-Site": "cross-site"},
        {"Cookie": ""},
        {"X-Curation-Token": ""},
    ],
)
def test_http_rejects_cross_site_or_unestablished_session(http, headers):
    _, _, request = http
    assert request("/api/queue", headers=headers)[0] == 403


@pytest.mark.parametrize(
    "body,status", [(b"[]", 400), (b"{", 400), (b'{"x":NaN}', 400), (b"0" * (MAX_BODY + 1), 413)]
)
def test_http_bounded_malformed_bodies(http, body, status):
    _, _, request = http
    assert request("/api/settings", "POST", body)[0] == status


def test_http_validates_without_internal_paths_or_bulk_confirmation(http):
    store, _, request = http
    key = store.ids[0]
    body = json.dumps({"expected_version": 0, "data": human_data() | {"error_tags": [{}]}})
    status, _, raw = request("/api/record/" + key + "/draft", "POST", body)
    assert status == 422 and b"/Users/" not in raw and b"Traceback" not in raw
    assert request("/api/export-local", "POST", '{"path":"/tmp/leak"}')[0] == 422
    assert request("/api/queue", "OPTIONS")[0] == 405


def test_evidence_licence_doi_and_record_identity_guards(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="licence"):
        evidence.attach_xml({}, b"<article/>")
    xml = b'<article><front><article-meta><article-id pub-id-type="doi">10.1234/test</article-id><permissions><license>https://creativecommons.org/licenses/by/4.0/</license></permissions></article-meta></front></article>'
    with pytest.raises(ValueError):
        evidence.attach_xml({}, xml, "10.1234/other")
    result = {}
    evidence.attach_xml(result, xml, "10.1234/test")
    assert result["10.1234/test"]["xml_sha256"]
    value = prepared()
    value["records"][0]["record_id"] = "a" * 64
    path = tmp_path / "bad.sqlite"
    with pytest.raises(ReviewError, match="identities"):
        Store.initialize(path, value, allow_test_path=True)


def test_evidence_collection_is_bounded_first20_public_dois_only(tmp_path, monkeypatch):
    rows = [
        {
            "source_record": {
                "DOI": f"10.1234/test-{index}",
                "Composition": "PRIVATE FORMULA NEVER SENT",
                "Value": [3.14],
            }
        }
        for index in range(100)
    ]
    monkeypatch.setattr(evidence, "LOCAL", tmp_path)
    monkeypatch.setattr(evidence, "original_pilot", lambda: rows)
    monkeypatch.setattr(evidence, "cached_sources", dict)
    monkeypatch.setattr(evidence.time, "sleep", lambda _: None)
    requests = []

    def fetch(url, **bounds):
        requests.append((url, bounds))
        if "api.crossref.org" in url:
            import urllib.parse

            doi = urllib.parse.unquote(url.rsplit("/", 1)[1])
            if doi.endswith("-0"):
                raise TimeoutError("Synthetic inaccessible source")
            return json.dumps({"message": {"DOI": doi}}).encode()
        return b'{"resultList":{"result":[]}}'

    monkeypatch.setattr(evidence, "fetch", fetch)
    output = tmp_path / "evidence"
    evidence.collect(output)
    attempts = json.loads((output / "attempts.json").read_text())
    assert len(attempts) == 20 and len(requests) == 40
    assert attempts[0]["errors"] == [{"stage": "crossref", "type": "TimeoutError"}]
    assert all("PRIVATE" not in url and "test-20" not in url for url, _ in requests)
    assert all(
        bounds == {"limit": 3_000_000, "timeout": 20, "deadline": 60} for _, bounds in requests
    )
    assert all(
        url.startswith(
            (
                "https://api.crossref.org/works/",
                "https://www.ebi.ac.uk/europepmc/webservices/rest/search?",
            )
        )
        for url, _ in requests
    )


def test_source_preparation_preserves100_order_rows_and_duplicate_associations(
    tmp_path, monkeypatch
):
    from types import SimpleNamespace

    rows = []
    for index in range(100):
        rows.append(
            {
                "pilot_order": index,
                "source_row_index": index + 500,
                "source_record": {"DOI": "10.1234/test", "Value": [2.0]},
                "identity": {"canonical_id": "SYNTHETIC", "chemical_system": "Cl-Na"},
            }
        )
    original = json.dumps(rows, sort_keys=True)
    monkeypatch.setattr(evidence, "LOCAL", tmp_path)
    monkeypatch.setattr(evidence, "original_pilot", lambda: rows)
    monkeypatch.setattr(evidence, "cached_sources", dict)
    monkeypatch.setattr(
        evidence,
        "load_references",
        lambda _: SimpleNamespace(
            benchmark={"SYNTHETIC"},
            roles={"train": {"SYNTHETIC"}},
            fitting_systems={"Cl-Na"},
            systems={"SYNTHETIC": "Cl-Na"},
            source_hashes={},
        ),
    )
    output = tmp_path / "prepared"
    evidence.prepare(output, tmp_path)
    value = json.loads((output / "prepared.json").read_text())
    assert [r["pilot_row"] for r in value["records"]] == rows
    assert json.dumps(rows, sort_keys=True) == original
    assert len(value["records"][0]["duplicate_associations"]) == 99
    assert value["records"][0]["membership"]["roles"] == ["train"]
    assert value["records"][0]["source"]["access_status"] == "metadata_only_or_unresolved"
    assert json.loads((output / "preparation_receipt.json").read_text())["human_reviews"] == 0
