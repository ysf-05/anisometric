"""Explicit bounded real COD composition sourcing smoke, separate from regression."""

import argparse
import hashlib
import json
from http.client import HTTPConnection
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def call(port, route, body):
    connection = HTTPConnection('127.0.0.1', port, timeout=60)
    try:
        connection.request('POST', route, json.dumps(body), {'Content-Type': 'application/json', 'Origin': 'http://127.0.0.1:4173'})
        response = connection.getresponse()
        raw = response.read()
        assert response.status == 200, f'Controlled smoke route {route} returned HTTP {response.status}; no substitute population.'
        return json.loads(raw)
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--online', action='store_true')
    parser.add_argument('--port', type=int, default=8772)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--private-output', type=Path, required=True)
    args = parser.parse_args()
    if not args.online:
        parser.error('Real COD smoke requires explicit --online; ordinary regression uses deterministic local providers.')
    assert 1 <= args.port <= 65535
    assert args.private_output.resolve().is_relative_to(ROOT / 'results/milestone8d2/local')
    query = {'property_id': 'experimental_bandgap_eV', 'constraints': {'include': ['Zn', 'O'], 'exclude': ['C'], 'exact_system': ['O', 'Zn']}, 'limit': 128}
    pool = call(args.port, '/discovery/v1/documented', {**query, 'refresh': True})
    assert pool['context']['access'] == 'provider_metadata'
    assert pool['candidates'] and len(pool['candidates']) <= 128
    assert len({row['canonical_id'] for row in pool['candidates']}) == len(pool['candidates'])
    assert all(all(source['kind'] == 'cod_metadata' and source['provider_id'] for source in row['sources']) for row in pool['candidates'])
    offline = call(args.port, '/discovery/v1/documented', {**query, 'offline': True})
    assert offline['candidates'] == pool['candidates'] and offline['context']['retrieved_at'] == pool['context']['retrieved_at']
    exported = call(args.port, '/discovery/v1/export', {'property_id': query['property_id'], 'population_id': pool['population_id']})
    assert exported == pool
    args.private_output.parent.mkdir(parents=True, exist_ok=True)
    args.private_output.write_text(json.dumps({'provider': pool, 'offline': offline, 'export': exported}, indent=2)+'\n')
    receipt = {'passed': True, 'scope': 'Explicit real-provider composition metadata smoke; no CIF downloaded, inference, stability or experimental-material validation claim.',
               'provider': pool['context']['provider'], 'provider_reported_count': pool['context']['reported_count'], 'metadata_rows_received': pool['context']['metadata_rows_received'],
               'usable_metadata_records': pool['summary']['input_records'], 'invalid_or_rejected_metadata': len(pool['context']['rejected_metadata']),
               'unique_compositions': len(pool['candidates']), 'merged_equivalent_records': pool['summary']['merged_equivalent_records'],
               'truncated_compositions': pool['summary']['truncated_compositions'], 'offline_candidates_exact': True, 'export_manifest_exact': True,
               'raw_metadata_sha256': pool['context']['response_sha256'], 'private_output_sha256': hashlib.sha256(args.private_output.read_bytes()).hexdigest()}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2)+'\n')
    print(f'Real COD composition smoke passed: {receipt["metadata_rows_received"]} records, {receipt["unique_compositions"]} unique compositions; explicit provenance and exact offline reuse.')


if __name__ == '__main__':
    main()
