"""Exact current exploration HTTP parity with only the established privacy redaction."""

import argparse
import copy
import hashlib
import json
from http.client import HTTPConnection
from pathlib import Path

from bandgap_engine import Engine
from bandgap_engine.schemas import BANDGAP, TC
from bandgap_engine.service import ScientificService
from verify_review1_integrity import POLICY, numeric

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--application-port', type=int, default=8771)
    parser.add_argument('--output', type=Path, default=ROOT/'results/milestone8d4/exploration_parity.json')
    parser.add_argument('--private-output', type=Path, default=ROOT/'results/milestone8d4/local/exploration-private.json')
    args = parser.parse_args()
    assert 1 <= args.application_port <= 65535
    assert any(args.private_output.resolve().is_relative_to(ROOT/folder) for folder in ['results/milestone8d4/local', 'results/milestone9b/local'])
    receipt = json.loads((ROOT/'results/milestone7/bundle_receipt.json').read_text())
    service = ScientificService(Engine(ROOT/'artifacts/local/m7-reference-v1', expected_manifest_sha256=receipt['manifest_sha256']))
    checks, private = [], {}
    for prop in [BANDGAP, TC]:
        candidates = [{'formula': 'GaAs' if prop == BANDGAP else 'MgB2', 'user_id': 'first'},
                      {'formula': 'Ga2As2' if prop == BANDGAP else 'Mg2B4', 'user_id': 'alias'},
                      {'formula': 'ZnO', 'user_id': '=input'}, {'formula': 'ZnO0', 'user_id': 'invalid'}]
        body = {'property_id': prop, 'model_version': service.engine.bundle.property(prop)['model_version'], 'candidates': candidates}
        for route, operation in [('projections', 'project'), ('periodic-summary', 'periodic'), ('analogue-networks', 'network')]:
            expected = (service.engine.periodic_table(prop, service.predict({**body, 'requested_outputs': ['base']})) if operation == 'periodic' else getattr(service, operation)(body))
            expected = copy.deepcopy(expected)
            if operation == 'network':
                for row in expected['results']:
                    if row['point'] is not None:
                        row['point']['pure_strict'] = None
                    if row['analogue'] is not None:
                        row['analogue']['experimental_anchor_values_exposed'] = False
                        row['analogue']['anchor_value_policy'] = POLICY
            c = HTTPConnection('127.0.0.1', args.application_port, timeout=30)
            c.request('POST', '/v1/'+route, json.dumps(body), {'Origin': 'http://127.0.0.1:4173', 'Content-Type': 'application/json'})
            r = c.getresponse()
            actual = json.loads(r.read())
            assert r.status == 200 and actual == expected, f'{prop}/{route} differs'
            c.close()
            checks.append({'case': prop+'/'+route, 'full_response_equal_after_existing_redaction': True, 'numeric_values_compared': len(numeric(actual)), 'max_absolute_difference': 0})
            private[prop+'/'+route] = actual
    dest = args.private_output
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(private, indent=2)+'\n')
    result = {'passed': True, 'checks': checks, 'trusted_manifest_sha256': receipt['manifest_sha256'], 'private_output_sha256': hashlib.sha256(dest.read_bytes()).hexdigest(),
              'scope': 'Independent frozen ScientificService vs actual current loopback API; existing private-anchor redaction only. No fit/evaluation/labels.'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2)+'\n')
    print(f'Exploration parity: {len(checks)} cases, {sum(c["numeric_values_compared"] for c in checks)} numerical values, exact responses and maximum difference 0.')


if __name__ == '__main__':
    main()
