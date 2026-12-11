"""Explicit real-provider smoke, separate from deterministic structural regression."""

import argparse
import hashlib
import json
from http.client import HTTPConnection
from pathlib import Path

from local_crystallography.identity import composition
from local_crystallography.service import parse_cif

ROOT = Path(__file__).resolve().parents[1]


def call(port, route, body, binary=False):
    connection = HTTPConnection('127.0.0.1', port, timeout=50)
    try:
        connection.request('POST', '/structures/v1/' + route, json.dumps(body), {'Content-Type': 'application/json', 'Origin': 'http://127.0.0.1:4173'})
        response = connection.getresponse()
        raw = response.read()
        assert response.status == 200, f'{route}: HTTP {response.status}; inspect the local structural error without substituting records.'
        return raw if binary else json.loads(raw)
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--online', action='store_true', help='Explicitly authorise this bounded real-provider smoke (metadata plus one CIF).')
    parser.add_argument('--record-id', choices=['2300450', '9004181'], default='9004181', help='Actual observed matching COD record; default is outside the five-record catalogue.')
    parser.add_argument('--port', type=int, default=8770)
    parser.add_argument('--private-output', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='Aggregate outcomes only')
    args = parser.parse_args()
    if not args.online:
        parser.error('Use --online for the real provider; ordinary regression uses deterministic local responses only.')
    assert 1 <= args.port <= 65535
    assert args.private_output.resolve().is_relative_to(ROOT / 'results/milestone8d1/local')
    body = {'formula': 'Zn2O2', 'property_id': 'experimental_bandgap_eV'}
    search = call(args.port, 'search', {**body, 'limit': 24, 'refresh': True})
    assert any(row['cod_id'] == args.record_id for row in search['matches'])
    record = call(args.port, 'records', {**body, 'cod_id': args.record_id, 'refresh': True})
    assert record['status'] == 'provider_verified' and record['record']['kind'] == 'cod'
    assert record['canonical_id'] == search['canonical_id']
    offline = call(args.port, 'records', {**body, 'record_key': record['record_key'], 'offline': True})
    assert offline['record'] == record['record'] and offline['status'] == 'verified_cache'
    exported = call(args.port, 'export', {**body, 'record_key': record['record_key']}, binary=True)
    assert hashlib.sha256(exported).hexdigest() == record['record']['cif_sha256']
    converted = parse_cif(exported)
    assert converted['sites'] == record['record']['display']['sites']
    assert composition(converted['cell_formula'], body['property_id'])['canonical_id'] == record['canonical_id']
    local_reference = ROOT / 'apps/anisometric/public/structures/cod' / (args.record_id + '.cif')
    if local_reference.exists():
        assert exported == local_reference.read_bytes()
    args.private_output.parent.mkdir(parents=True, exist_ok=True)
    args.private_output.write_text(json.dumps({'search': search, 'record': record, 'offline': offline}, indent=2) + '\n')
    receipt = {'passed': True, 'scope': 'Explicit bounded real-provider smoke, not deterministic regression or scientific model validation.', 'provider': search['provider'], 'metadata_matches': search['total_matches'], 'source_record': args.record_id, 'outside_retained_catalogue': not local_reference.exists(), 'actual_cif_validated': True, 'equivalent_input_matched': True, 'offline_record_equal': True, 'export_checksum_equal': True, 'independent_export_reconversion_equal': True, 'export_bytes_equal_retained_reference': True if local_reference.exists() else None, 'source_sha256': record['record']['cif_sha256'], 'conversion_version': record['record']['conversion_version'], 'private_output_sha256': hashlib.sha256(args.private_output.read_bytes()).hexdigest()}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2) + '\n')
    print(f"Real-provider smoke passed: {search['total_matches']} metadata matches; one independently converted CIF; exact offline reuse/export.")


if __name__ == '__main__':
    main()
