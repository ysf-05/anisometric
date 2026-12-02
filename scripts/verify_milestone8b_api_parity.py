"""Bounded real HTTP versus independently loaded frozen Engine parity; no fitting."""

import argparse
import copy
import hashlib
import json
import math
import subprocess
import threading
from http.client import HTTPConnection
from pathlib import Path

from bandgap_engine import Engine
from bandgap_engine.io import export_csv, export_rankings_csv
from bandgap_engine.schemas import BANDGAP, TC
from bandgap_engine.service import ScientificService
from local_scientific_api.server import Application, LocalServer

ROOT = Path(__file__).resolve().parents[1]


def numbers(value):
    if isinstance(value, dict):
        return [n for key in sorted(value) for n in numbers(value[key])]
    if isinstance(value, list):
        return [n for item in value for n in numbers(item)]
    return [float(value)] if isinstance(value, (int, float)) and not isinstance(value, bool) else []


def verify(output, private_output, application_port=None):
    assert private_output.resolve().is_relative_to(ROOT / 'results/milestone8b/local'), 'Genuine outputs must remain local/ignored.'
    digest = json.loads((ROOT / 'results/milestone7/bundle_receipt.json').read_text())['manifest_sha256']
    directory = ROOT / 'artifacts/local/m7-reference-v1'
    reference = Engine(directory, expected_manifest_sha256=digest)
    server = worker = None
    if application_port is None:
        serving = Engine(directory, expected_manifest_sha256=digest)
        assert reference is not serving
        server = LocalServer(0, Application(ScientificService(serving)))
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        port = server.server_port
    else:
        assert 1 <= application_port <= 65535
        port = application_port
    bg = {'property_id': BANDGAP, 'candidates': [
        {'formula': 'ZnO', 'user_id': '=input'}, {'formula': 'Zn2O2', 'user_id': 'duplicate'},
        {'formula': 'GaAs', 'user_id': 'shared'}, {'formula': 'Fe2O3', 'user_id': 'shared'},
        {'formula': 'ZnO0', 'user_id': 'invalid'}],
        'requested_outputs': ['base', 'ensemble', 'members', 'error_scale', 'analogue', 'intervals',
                              'adaptive_intervals', 'classifiers', 'support', 'projection', 'network']}
    tc = {'property_id': TC, 'candidates': [{'formula': 'MgB2', 'user_id': 'conditional'}, {'formula': 'Mg2B4', 'user_id': 'equivalent'}, {'formula': 'ZnO0', 'user_id': 'invalid'}],
          'requested_outputs': bg['requested_outputs']}
    ranking = {'property_id': BANDGAP, 'candidates': bg['candidates'], 'target_range': [.8, 2.5], 'budget': 2}
    cases = [
        ('bandgap_all_outputs', '/v1/predictions', bg, 'predict', None),
        ('conditional_tc_all_outputs', '/v1/predictions', tc, 'predict', None),
        ('bandgap_rank', '/v1/rankings', ranking, 'rank', None),
        ('evaluated_comparison', '/v1/comparisons', ranking, 'compare', None),
        ('exploratory_comparison', '/v1/comparisons', {**ranking, 'target_range': [1.1, 2.2], 'strategies': ['point', 'ensemble_penalty', 'random']}, 'compare', None),
        ('prediction_csv', '/v1/exports/predictions', bg, 'predict', export_csv),
        ('ranking_csv', '/v1/exports/rankings', ranking, 'rank', export_rankings_csv),
    ]
    checks, genuine = [], {}
    try:
        for name, path, payload, operation, exporter in cases:
            request = copy.deepcopy(payload)
            if operation == 'compare':
                # Engine.compare has no model_version parameter; this request
                # intentionally uses its independently trusted installed version.
                expected = reference.compare(**request)
            else:
                expected = getattr(reference, operation)(**request)
            conn = HTTPConnection('127.0.0.1', port, timeout=30)
            try:
                conn.request('POST', path, json.dumps(request), {'Content-Type': 'application/json', 'Origin': 'http://127.0.0.1:5173'})
                response = conn.getresponse()
                raw = response.read().decode()
                assert response.status == 200, f'{name}: HTTP status {response.status}'
            finally:
                conn.close()
            if exporter:
                assert raw == exporter(expected), f'{name}: CSV differs from frozen engine exporter.'
                checks.append({'case': name, 'csv_byte_equal': True})
                genuine[name] = raw
                continue
            actual = json.loads(raw)
            assert actual['mode'] == expected['mode'] == 'live'
            a, b = numbers(actual), numbers(expected)
            assert len(a) == len(b) and all(math.isfinite(n) for n in a + b)
            delta = max((abs(x - y) for x, y in zip(a, b, strict=True)), default=0.)
            assert actual == expected and delta == 0., f'{name}: API differs from independently loaded frozen engine.'
            checks.append({'case': name, 'full_response_equal': True, 'numeric_values_compared': len(a), 'max_absolute_difference': delta})
            genuine[name] = actual
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
            worker.join()
    private_output.parent.mkdir(parents=True, exist_ok=True)
    private_output.write_text(json.dumps(genuine, indent=2, sort_keys=True, allow_nan=False) + '\n')
    result = {'passed': True, 'reference': 'separately instantiated frozen Engine', 'transport': 'real loopback HTTP -> ScientificService -> separate serving Engine',
              'target': 'running application API' if application_port is not None else 'isolated instance of the same HTTP transport',
              'code_revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip(),
              'trusted_manifest_sha256': digest, 'checks': checks,
              'genuine_outputs_sha256': hashlib.sha256(private_output.read_bytes()).hexdigest(),
              'genuine_outputs_saved_only_in_ignored_local_directory': True,
              'scope': 'Bounded API agreement cases; no refit, experiment regeneration or new scientific validation claim.'}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(f'Exact API/Engine parity: {len(checks)} cases; {sum(item.get("numeric_values_compared", 0) for item in checks)} numeric values; maximum absolute difference 0.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True, help='Aggregate verification receipt; no material values')
    parser.add_argument('--private-output', type=Path, required=True, help='Must be under ignored results/milestone8b/local/')
    parser.add_argument("--application-port", type=int, help="Verify the running loopback application API instead of starting an isolated transport")
    args = parser.parse_args()
    verify(args.output, args.private_output, args.application_port)
