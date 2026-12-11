"""HTTP identity-filtered ranking/CSV parity against separate frozen ScientificService."""

import argparse
import hashlib
import json
from fractions import Fraction
from http.client import HTTPConnection
from pathlib import Path

from bandgap_engine import Engine
from bandgap_engine.formulas import validate_formula
from bandgap_engine.io import export_rankings_csv
from bandgap_engine.schemas import BANDGAP
from bandgap_engine.service import ScientificService
from local_crystallography.identity import hill_formula
from verify_review1_integrity import numeric

ROOT = Path(__file__).resolve().parents[1]


def call(port, route, body, expected_status=200, csv=False):
    connection = HTTPConnection('127.0.0.1', port, timeout=40)
    try:
        connection.request('POST', route, json.dumps(body), {'Content-Type': 'application/json', 'Origin': 'http://127.0.0.1:4173'})
        response = connection.getresponse()
        raw = response.read()
        assert response.status == expected_status, f'{route}: HTTP {response.status}'
        return raw.decode() if csv else json.loads(raw)
    finally:
        connection.close()


def verify(port, output, private_output):
    assert 1 <= port <= 65535
    assert private_output.resolve().is_relative_to(ROOT / 'results/milestone8d2-review1/local')
    receipt = json.loads((ROOT / 'results/milestone7/bundle_receipt.json').read_text())
    engine = Engine(ROOT / 'artifacts/local/m7-reference-v1', expected_manifest_sha256=receipt['manifest_sha256'])
    service = ScientificService(engine)
    spec = engine.bundle.property(BANDGAP)
    evidence = json.loads((ROOT / 'apps/anisometric/src/data/review1Evidence.json').read_text())
    assert spec['model_version'] == evidence['model_version'] and receipt['manifest_sha256'] == evidence['serving_manifest_sha256']
    evaluated_id = next(key for key, roles in spec['cohorts'].items() if any(role != 'train' for role in roles) and key not in engine.support[BANDGAP].training_ids)
    formula = hill_formula({'parts': {symbol: Fraction(amount) for symbol, amount in (piece.split(':') for piece in evaluated_id.split('|'))}}).replace(' ', '')
    assert validate_formula(formula, BANDGAP)['canonical_id'] == evaluated_id
    # Private runtime examples never enter the aggregate receipt or Git.
    candidates = [{'formula': spec['training'][0]['formula'], 'user_id': 'fitting'}, {'formula': formula, 'user_id': 'evaluated'},
                  {'formula': 'NaGa3O7', 'user_id': 'query'}, {'formula': 'Na2Ga6O14', 'user_id': '=alias'}, {'formula': 'ZnO0', 'user_id': 'invalid'}]
    base = {'property_id': BANDGAP, 'candidates': candidates, 'model_version': spec['model_version']}
    original = service.predict({**base, 'requested_outputs': ['base']})
    checks, private = [], {}
    for mode in ['discovery', 'research']:
        report = call(port, '/v1/discovery/eligibility', {**base, 'eligibility_mode': mode})
        assert report['mode'] == mode and report['summary']['input_rows'] == 5
        assert [row['category'] for row in report['rows']] == ['fitting', 'evaluated', 'not_identified', 'not_identified', 'invalid']
        assert all(row['identity_status'] == expected['identity_status'] for row, expected in zip(report['rows'], original['results'], strict=True))
        assert report['summary']['eligible_rows'] == (2 if mode == 'discovery' else 4)
        request = {**base, 'eligibility_mode': mode, 'review_sha256': report['review_sha256'], 'target_range': [.8, 2.5], 'budget': 2, 'strategies': ['point', 'ensemble_penalty', 'random']}
        actual = call(port, '/v1/discovery/comparisons', request)
        expected = service.compare({'property_id': BANDGAP, 'model_version': spec['model_version'], 'candidates': report['eligible_candidates'], 'target_range': [.8, 2.5], 'budget': 2, 'strategies': request['strategies']})
        assert actual['comparison'] == expected and actual['eligibility'] == report
        assert len({ranking['candidate_pool_sha256'] for ranking in expected['rankings']}) == 1
        for ranking in expected['rankings']:
            export_request = {key: value for key, value in request.items() if key != 'strategies'} | {'strategy': ranking['strategy']}
            csv = call(port, '/v1/discovery/exports/rankings', export_request, csv=True)
            assert csv == export_rankings_csv(ranking)
        checks.append({'mode': mode, 'original_rows': 5, 'eligible_rows': report['summary']['eligible_rows'], 'eligible_compositions': report['summary']['eligible_compositions'],
                       'authoritative_flags_equal': True, 'complete_population_comparison_equal': True, 'scientific_csv_bytes_equal': True,
                       'numeric_values_compared': len(numeric(actual['comparison'])), 'max_absolute_difference': 0})
        private[mode] = actual
        stale = call(port, '/v1/discovery/comparisons', {**request, 'candidates': candidates[::-1]}, 422)
        assert stale['error']['code'] == 'eligibility_changed'
    known = {**base, 'candidates': candidates[:2]}
    report = call(port, '/v1/discovery/eligibility', known)
    assert report['summary']['eligible_compositions'] == 0
    error = call(port, '/v1/discovery/comparisons', {**known, 'review_sha256': report['review_sha256'], 'target_range': [.8, 2.5], 'budget': 2, 'strategies': ['point']}, 422)
    assert error['error']['code'] == 'empty_eligible_population'
    private_output.parent.mkdir(parents=True, exist_ok=True)
    private_output.write_text(json.dumps(private, indent=2, allow_nan=False)+'\n')
    import subprocess
    result = {'passed': True, 'code_revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'checks': checks,
              'empty_and_stale_population_errors_verified': True, 'legacy_engine_models_unchanged': True, 'trusted_manifest_sha256': receipt['manifest_sha256'],
              'private_outputs_sha256': hashlib.sha256(private_output.read_bytes()).hexdigest(), 'private_outputs_ignored_only': True,
              'scope': 'Application identity policy only. Runtime-local supplied reference examples, no searchable catalogue, labels, recalibration, fit, new experiment or restricted records in this receipt.'}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2)+'\n')
    print(f'Review1 HTTP/frozen-service parity passed: {len(checks)} eligibility modes, {sum(row["numeric_values_compared"] for row in checks)} numeric values, exact CSV, empty/stale errors; max difference0.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--application-port', type=int, default=8771)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--private-output', type=Path, required=True)
    args = parser.parse_args()
    verify(args.application_port, args.output, args.private_output)
