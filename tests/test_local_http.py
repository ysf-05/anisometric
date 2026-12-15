"""api service/HTTP agreement and local transport protections; no refit."""

import json
import threading
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

import pytest
from bandgap_engine import Engine
from bandgap_engine.io import export_csv, export_rankings_csv
from bandgap_engine.schemas import BANDGAP, TC
from bandgap_engine.service import ScientificService
from local_scientific_api.server import MAX_BYTES, Application, LocalServer

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'http://127.0.0.1:5173'


@pytest.fixture(scope='module')
def service():
    if not (ROOT / 'artifacts/local/m7-reference-v1/manifest.json').is_file():
        pytest.skip('Requires the restricted reference bundle')
    digest = json.loads((ROOT / 'results/inference_v1/bundle_receipt.json').read_text())['manifest_sha256']
    return ScientificService(Engine(ROOT / 'artifacts/local/m7-reference-v1', expected_manifest_sha256=digest))


@contextmanager
def running(app):
    server = LocalServer(0, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.server_port
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def call(port, path, body=None, headers=None, method=None):
    conn = HTTPConnection('127.0.0.1', port, timeout=20)
    content = json.dumps(body).encode() if body is not None else None
    conn.request(method or ('GET' if body is None else 'POST'), path, content,
                 {'Origin': ORIGIN, 'Content-Type': 'application/json', **(headers or {})})
    response = conn.getresponse()
    text = response.read().decode()
    result = json.loads(text) if response.getheader('Content-Type').startswith('application/json') else text
    status, response_headers = response.status, dict(response.getheaders())
    conn.close()
    return status, result, response_headers


@pytest.fixture(scope='module')
def http(service):
    with running(Application(service)) as port:
        yield port


CANDIDATES = [{'formula': 'ZnO', 'user_id': '=unsafe'}, {'formula': 'Zn2O2', 'user_id': 'alias'},
              {'formula': 'GaAs', 'user_id': 'same'}, {'formula': 'ZnO0', 'user_id': 'same'}]
PREDICT = {'property_id': BANDGAP, 'candidates': CANDIDATES}
RANK = {**PREDICT, 'target_range': [.8, 2.5], 'budget': 2}


@pytest.mark.parametrize('route,operation,payload', [('predictions', 'predict', PREDICT), ('rankings', 'rank', RANK), ('comparisons', 'compare', RANK)])
def test_http_is_exact_service_response(http, service, route, operation, payload):
    status, body, headers = call(http, '/v1/' + route, payload)
    assert status == 200
    assert body == getattr(service, operation)(payload)
    assert body['mode'] == 'live'
    assert headers['Cache-Control'] == 'no-store'
    assert headers['Access-Control-Allow-Origin'] == ORIGIN
    if route == 'comparisons':
        ranks = body['rankings']
        assert len({r['candidate_pool_sha256'] for r in ranks}) == 1
        assert all(r['input_summary']['input_rows'] == 4 and r['candidate_compositions'] == 2 for r in ranks)


def test_registry_and_capability_boundaries(http, service):
    assert call(http, '/v1/properties')[1] == service.registry()
    status, tc, _ = call(http, '/v1/predictions', {'property_id': TC, 'candidates': [{'formula': 'MgB2'}]})
    assert status == 200 and not tc['results'][0]['uncertainty']['intervals']
    assert 'intervals' in tc['results'][0]['unavailable']
    # Versioned ranking request contract is band-gap only.
    status, unavailable, _ = call(http, '/v1/rankings', {**RANK, 'property_id': TC})
    assert status == 422 and unavailable['error']['code'] == 'unsupported_screening'
    status, body, _ = call(http, '/v1/rankings', {**RANK, 'strategy': 'classifier', 'target_range': [1.1, 2.2]})
    assert status == 422 and body['error']['code'] == 'incompatible_target_window'
    assert call(http, '/v1/comparisons', {**RANK, 'target_range': [1.1, 2.2], 'strategies': ['point', 'ensemble_penalty', 'random']})[0] == 200


def test_csv_preserves_ids_errors_and_canonical_duplicates(http):
    csv = 'formula,user_id\nZnO,"a,b"\nZn2O2,alias\nZnO0,bad\n'
    status, body, _ = call(http, '/v1/candidates', {'csv': csv})
    assert status == 200 and body['candidates'][0]['user_id'] == 'a,b'
    status, response, _ = call(http, '/v1/predictions', {'property_id': BANDGAP, 'candidates': body['candidates']})
    assert status == 200 and response['summary']['duplicate_valid_rows'] == 1
    assert [r['user_id'] for r in response['results']] == ['a,b', 'alias', 'bad']
    assert response['results'][2]['error'] and response['results'][2]['point'] is None
    for malformed in ['formula,user_id\n"ZnO,broken', 'formula,formula\nZnO,ZnO', 'formula,user_id\nZnO,a,extra']:
        status, error, _ = call(http, '/v1/candidates', {'csv': malformed})
        assert status == 422 and error['error']['code'] in {'csv_parse', 'csv_schema'}


def test_safe_exports_from_service_requests(http, service):
    status, csv, _ = call(http, '/v1/exports/predictions', PREDICT)
    assert status == 200 and csv == export_csv(service.predict(PREDICT))
    assert "'=unsafe" in csv and 'serving_manifest_sha256' in csv and 'invalid_formula' not in csv.splitlines()[0]
    status, csv, _ = call(http, '/v1/exports/rankings', RANK)
    assert status == 200 and csv == export_rankings_csv(service.rank(RANK))


@pytest.mark.parametrize('change', [{'model_path': '/private/model'}, {'candidates': [{'formula': 'ZnO', 'target': 1}]}, {'interval_level': True}, {'requested_outputs': ['base', 'base']}])
def test_contract_errors_are_structured(http, change):
    status, body, _ = call(http, '/v1/predictions', {**PREDICT, **change})
    assert status == 422 and body['error']['code'] == 'request_schema'
    assert '/private' not in json.dumps(body)


def test_workload_origin_host_and_static_isolation(http):
    assert call(http, '/v1/predictions', {**PREDICT, 'candidates': [{'formula': 'ZnO'}] * 129})[0] == 413
    for headers in [{'Origin': 'https://evil.example'}, {'Origin': 'null'}, {'Host': 'evil.example'}, {'Sec-Fetch-Site': 'cross-site'}]:
        assert call(http, '/v1/properties', headers=headers)[0] == 403
    for path in ['/artifacts/local/m7-reference-v1/manifest.json', '/.git/config', '/v1/properties?path=/private', '/']:
        status, body, _ = call(http, path)
        assert status == 404 and '/private' not in json.dumps(body)
    assert call(http, '/v1/predictions', PREDICT, headers={'Content-Type': 'text/plain'})[0] == 415
    status, _, headers = call(http, '/v1/predictions', method='OPTIONS')
    assert status == 200 and headers['Access-Control-Allow-Origin'] == ORIGIN
    conn = HTTPConnection('127.0.0.1', http)
    conn.request('POST', '/v1/predictions', headers={'Origin': ORIGIN, 'Content-Type': 'application/json', 'Content-Length': str(MAX_BYTES + 1)})
    assert conn.getresponse().status == 413
    conn.close()
    for raw in [b'{', b'{"x": NaN}', b'[' * 1500]:
        conn = HTTPConnection('127.0.0.1', http)
        conn.request('POST', '/v1/predictions', raw, {'Origin': ORIGIN, 'Content-Type': 'application/json'})
        response = conn.getresponse()
        assert response.status == 400 and json.loads(response.read())['error']['code'] == 'invalid_json'
        conn.close()


def test_missing_artifacts_service_failure_and_busy(service):
    with running(Application()) as port:
        status, body, _ = call(port, '/v1/properties')
        assert status == 503 and body['error']['code'] == 'service_unavailable'
    app = Application(service)
    with running(app) as port:
        with patch.object(service, 'predict', side_effect=RuntimeError('/private/record, secret')):
            status, body, _ = call(port, '/v1/predictions', PREDICT)
            assert status == 503 and body['error']['code'] == 'service_failure'
            assert 'private' not in json.dumps(body) and 'secret' not in json.dumps(body)
        app.worker.acquire()
        try:
            assert call(port, '/v1/predictions', PREDICT)[0] == 429
            assert call(port, '/v1/properties')[0] == 200
        finally:
            app.worker.release()
        assert call(port, '/v1/predictions', PREDICT)[0] == 200


@pytest.mark.parametrize('bundle,digest,expected,generation', [
    ('missing-private-bundle', '0' * 64, 'artifact_or_runtime_unavailable', ['--generation', 'v1']),
    ('artifacts/local/m7-reference-v1', '0' * 64, 'untrusted_manifest', ['--generation', 'v1']),
    ('missing-private-bundle', '0' * 64, 'artifact_or_runtime_unavailable', ['--application-reference', 'missing-reference', '--trusted-reference-sha256', '0' * 64]),
    ('results/serving/local/v2_bundle', '0' * 64, 'untrusted_manifest', ['--application-reference', 'missing-reference', '--trusted-reference-sha256', '0' * 64]),
    ('results/serving/local/v2_bundle', '0' * 64, 'artifact_missing', []),
])
def test_operator_startup_fails_closed_without_reconstruction(bundle, digest, expected, generation):
    if expected == 'untrusted_manifest' and not (ROOT / bundle / 'manifest.json').is_file():
        pytest.skip('Requires a local manifest to exercise digest mismatch')
    import re
    import selectors
    import subprocess
    import sys

    command = [sys.executable, '-m', 'local_scientific_api', *generation, '--bundle', bundle,
               '--trusted-manifest-sha256', digest, '--port', '0']
    process = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            assert selector.select(timeout=15), 'Local operator process did not report startup.'
        line = process.stdout.readline()
        assert 'unavailable' in line
        port = int(re.search(r':(\d+);', line).group(1))
        status, body, _ = call(port, '/v1/properties')
        assert status == 503 and body['error']['code'] == 'service_unavailable'
    finally:
        process.terminate()
        _, stderr = process.communicate(timeout=10)
    assert expected in stderr and bundle not in stderr and 'Traceback' not in stderr
