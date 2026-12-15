"""explore exploration parity against a separately loaded frozen engine; no refit."""

import copy
import json
import threading
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

import pytest
from bandgap_engine import Engine
from bandgap_engine.schemas import BANDGAP, TC
from bandgap_engine.service import ScientificService
from local_scientific_api.server import Application, LocalServer

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope='module')
def engines():
    if not (ROOT / 'artifacts/local/m7-reference-v1/manifest.json').is_file():
        pytest.skip('Requires the restricted reference bundle')
    digest = json.loads((ROOT / 'results/inference_v1/bundle_receipt.json').read_text())['manifest_sha256']
    directory = ROOT / 'artifacts/local/m7-reference-v1'
    return ScientificService(Engine(directory, expected_manifest_sha256=digest)), ScientificService(Engine(directory, expected_manifest_sha256=digest))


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


def call(port, path, body, headers=None):
    conn = HTTPConnection('127.0.0.1', port, timeout=30)
    try:
        conn.request('POST', path, json.dumps(body), {'Content-Type': 'application/json', 'Origin': 'http://127.0.0.1:4173', **(headers or {})})
        response = conn.getresponse()
        return response.status, json.loads(response.read())
    finally:
        conn.close()


@pytest.fixture(scope='module')
def http(engines):
    with running(Application(engines[0])) as port:
        yield port


def request(prop=BANDGAP):
    return {'property_id': prop, 'candidates': [
        {'formula': 'GaAs' if prop == BANDGAP else 'MgB2', 'user_id': 'a,b'},
        {'formula': 'Ga2As2' if prop == BANDGAP else 'Mg2B4', 'user_id': '=alias'},
        {'formula': 'ZnO', 'user_id': 'other'}, {'formula': 'ZnO0', 'user_id': 'invalid'}]}


@pytest.mark.parametrize('prop', [BANDGAP, TC])
@pytest.mark.parametrize('route,operation', [('projections', 'project'), ('analogue-networks', 'network'), ('periodic-summary', 'periodic')])
def test_exact_existing_scientific_outputs_and_only_declared_privacy_redaction(http, engines, prop, route, operation):
    body = request(prop)
    reference = engines[1]
    if operation == 'periodic':
        validated = reference.predict({**body, 'requested_outputs': ['base']})
        expected = reference.engine.periodic_table(prop, validated)
    else:
        expected = getattr(reference, operation)(body)
    status, actual = call(http, '/v1/' + route, body)
    assert status == 200 and actual['mode'] == 'live'
    if operation == 'network':
        authoritative = copy.deepcopy(expected)
        for row, original in zip(expected['results'], authoritative['results'], strict=True):
            if row['point']:
                row['point']['pure_strict'] = None
            if row['analogue']:
                row['analogue']['experimental_anchor_values_exposed'] = False
                row['analogue']['anchor_value_policy'] = actual['results'][row['row_index']]['analogue']['anchor_value_policy']
                assert 'withheld' in row['analogue']['anchor_value_policy']
                assert original['analogue']['applied_point_change'] == actual['results'][row['row_index']]['analogue']['applied_point_change']
        assert actual == expected
        if prop == BANDGAP:
            assert authoritative['results'][0]['point']['pure_strict'] is not None
            assert actual['results'][0]['point']['pure_strict'] is None
            assert 'anchor_gap_eV' not in json.dumps(actual) and 'training_position' not in json.dumps(actual)
        else:
            assert all(row['network'] is None and row['analogue'] is None for row in actual['results'])
            assert 'network' in actual['results'][0]['unavailable']
    else:
        assert actual == expected
    if operation == 'project':
        assert actual['display_only'] and len(actual['points']) == 2
        duplicate = next(p for p in actual['points'] if p['user_id'] == '=alias')
        assert len(duplicate['coordinates']) == 2
        assert duplicate['canonical_id'] == reference.predict(body)['results'][0]['canonical_id']
    if operation == 'periodic':
        assert len(actual['elements']) == 118 and actual['importance_scores'] is None
        assert actual['candidate_compositions'] == 2
        oxygen = next(row for row in actual['elements'] if row['symbol'] == 'O')
        assert oxygen['candidate_frequency'] == .5 and oxygen['candidate_compositions'] == 1


@pytest.mark.parametrize('route', ['projections', 'analogue-networks', 'periodic-summary'])
def test_exploration_invalid_empty_mixed_and_bounded_contracts(http, route):
    path = '/v1/' + route
    for extra in [{'model_path': '/private/bundle'}, {'requested_outputs': ['base']}, {'interval_level': .9}, {'candidates': [{'formula': 'ZnO', 'target': 5}]}]:
        status, body = call(http, path, {**request(), **extra})
        assert status == 422 and body['error']['code'] == 'request_schema'
    assert call(http, path, {**request(), 'candidates': [{'formula': 'ZnO'}] * 129})[0] == 413
    assert call(http, path, request(), {'Origin': 'https://outside.example'})[0] == 403
    assert call(http, path, request(), {'Host': 'outside.example'})[0] == 403
    status, empty = call(http, path, {**request(), 'candidates': []})
    assert status == 200
    status, invalid = call(http, path, {**request(), 'candidates': [{'formula': 'ZnO0', 'user_id': 'invalid'}]})
    assert status == 200
    if route == 'projections':
        assert empty['points'] == invalid['points'] == []
    elif route == 'periodic-summary':
        assert empty['candidate_compositions'] == invalid['candidate_compositions'] == 0
    else:
        assert invalid['results'][0]['error'] and invalid['results'][0]['network'] is None


def test_exploration_busy_unavailable_and_failures_never_substitute_fixtures(engines):
    service = engines[0]
    app = Application(service)
    with running(app) as port:
        app.worker.acquire()
        try:
            for route in ['projections', 'analogue-networks', 'periodic-summary']:
                status, error = call(port, '/v1/' + route, request())
                assert status == 429 and error['error']['code'] == 'busy'
        finally:
            app.worker.release()
        with patch.object(service, 'project', side_effect=RuntimeError('/private/measurement, secret')):
            status, error = call(port, '/v1/projections', request())
            assert status == 503 and error['error']['code'] == 'service_failure'
            assert 'measurement' not in json.dumps(error) and 'secret' not in json.dumps(error)
        with patch.object(service, 'project', return_value={'schema_version': '1.0.0', 'mode': 'synthetic_fixture'}):
            assert call(port, '/v1/projections', request())[0] == 503
    with running(Application()) as port:
        for route in ['projections', 'analogue-networks', 'periodic-summary']:
            status, error = call(port, '/v1/' + route, request())
            assert status == 503 and error['error']['code'] == 'service_unavailable'
