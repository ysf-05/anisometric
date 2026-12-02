"""Prepared whole-population HTTP parity against independent frozen ScientificService."""

import argparse
import hashlib
import json
from http.client import HTTPConnection
from pathlib import Path

from bandgap_engine import Engine
from bandgap_engine.io import export_csv, export_rankings_csv
from bandgap_engine.schemas import BANDGAP
from bandgap_engine.service import ScientificService
from verify_milestone8d2_integrity import numeric

ROOT = Path(__file__).resolve().parents[1]


def call(port, route, body, csv=False):
    connection = HTTPConnection('127.0.0.1', port, timeout=40)
    try:
        connection.request('POST', route, json.dumps(body), {'Content-Type': 'application/json', 'Origin': 'http://127.0.0.1:4173'})
        response = connection.getresponse()
        raw = response.read()
        assert response.status == 200, f'{route} HTTP {response.status}'
        return raw.decode() if csv else json.loads(raw)
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scientific-port', type=int, default=8771)
    parser.add_argument('--source-port', type=int, default=8772)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--private-output', type=Path, required=True)
    args = parser.parse_args()
    assert args.private_output.resolve().is_relative_to(ROOT / 'results/milestone8d2/local')
    digest = json.loads((ROOT / 'results/milestone7/bundle_receipt.json').read_text())['manifest_sha256']
    reference = ScientificService(Engine(ROOT / 'artifacts/local/m7-reference-v1', expected_manifest_sha256=digest))
    generated = call(args.source_port, '/discovery/v1/generate', {'property_id': BANDGAP, 'seed': 'GaAs', 'replace_element': 'Ga', 'replacements': ['In', 'Al']})
    reviewed = call(args.source_port, '/discovery/v1/review', {'property_id': BANDGAP, 'population_id': generated['population_id'], 'keep_ids': [generated['candidates'][-1]['user_id']]})
    manual = call(args.source_port, '/discovery/v1/manual', {'property_id': BANDGAP, 'candidates': [{'formula': 'ZnO', 'user_id': '=one'}, {'formula': 'Zn2O2', 'user_id': 'alias'}, {'formula': 'GaAs', 'user_id': 'other'}, {'formula': 'ZnO0', 'user_id': 'invalid'}]})
    assert manual['summary']['merged_equivalent_records'] == 1 and manual['summary']['invalid_records'] == 1
    private, checks = {}, []
    for label, pool in [('generated', generated), ('reviewed_subset', reviewed), ('manual_deduplicated', manual)]:
        candidates = [{k: row[k] for k in ['formula', 'user_id']} for row in pool['candidates']]
        request = {'property_id': BANDGAP, 'candidates': candidates, 'requested_outputs': ['base', 'ensemble']}
        expected = reference.predict(request)
        actual = call(args.scientific_port, '/v1/predictions', request)
        assert actual == expected and actual['mode'] == 'live'
        assert [row['canonical_id'] for row in actual['results']] == [row['canonical_id'] for row in pool['candidates']]
        assert call(args.scientific_port, '/v1/exports/predictions', request, csv=True) == export_csv(expected)
        ranking_request = {'property_id': BANDGAP, 'candidates': candidates, 'target_range': [.8, 2.5], 'budget': min(2, len(candidates)), 'strategies': ['point', 'ensemble_penalty', 'random']}
        expected_ranking = reference.compare(ranking_request)
        ranking = call(args.scientific_port, '/v1/comparisons', ranking_request)
        assert ranking == expected_ranking
        hashes = {row['candidate_pool_sha256'] for row in ranking['rankings']}
        assert len(hashes) == 1 and ranking['comparison']['candidate_pool_sha256'] in hashes
        for result in ranking['rankings']:
            assert result['input_summary']['input_rows'] == len(candidates) and result['candidate_compositions'] == len(candidates)
            export_request = {k: v for k, v in ranking_request.items() if k != 'strategies'}
            export_request['strategy'] = result['strategy']
            assert call(args.scientific_port, '/v1/exports/rankings', export_request, csv=True) == export_rankings_csv(result)
        exported = call(args.source_port, '/discovery/v1/export', {'property_id': BANDGAP, 'population_id': pool['population_id']})
        assert exported == pool
        values = numeric(actual)+numeric(ranking)
        checks.append({'case': label, 'complete_population_rows': len(candidates), 'strategies': 3, 'full_prediction_and_comparison_equal': True, 'scientific_csv_bytes_equal': True, 'provenance_manifest_equal': True, 'original_ids_and_canonical_population_equal': True, 'numeric_values_compared': len(values), 'max_absolute_difference': 0})
        private[label] = {'population': pool, 'prediction': actual, 'comparison': ranking}
    args.private_output.parent.mkdir(parents=True, exist_ok=True)
    args.private_output.write_text(json.dumps(private, indent=2, allow_nan=False)+'\n')
    import subprocess
    receipt = {'passed': True, 'code_revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'trusted_manifest_sha256': digest,
               'checks': checks, 'private_output_sha256': hashlib.sha256(args.private_output.read_bytes()).hexdigest(), 'private_outputs_ignored_only': True,
               'scope': 'Deterministic application inputs, actual loopback candidate preparation/scientific APIs, independent frozen ScientificService. No external provider, fit, protected labels, experiment regeneration or prospective performance claim.'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2)+'\n')
    print(f'Prepared population parity passed: {len(checks)} populations, {sum(c["numeric_values_compared"] for c in checks)} numerical values, exact CSV/source manifests and maximum difference 0.')


if __name__ == '__main__':
    main()
