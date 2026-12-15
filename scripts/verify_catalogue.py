"""Verify the small independent display catalogue using frozen Python identities."""

import argparse
import hashlib
import json
from pathlib import Path

from bandgap_engine.formulas import validate_formula
from bandgap_engine.schemas import BANDGAP, TC

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'apps/anisometric'
DEST = APP / 'src/integration/curatedStructures.json'
EXPECTED = {'2300450': 'ZnO', '9008845': 'GaAs', '1526507': 'MgB2',
            '9009083': 'TiO2', '5000223': 'TiO2'}
SOURCES = ['inference/bandgap_engine/formulas.py', 'src/bandgap_atlas/chemistry.py',
           'secondary/bandgap_superconductivity/data.py']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def association():
    records = json.loads((APP / 'src/viewer/structures.json').read_text())
    assert len(records) == len(EXPECTED) and {r['id'] for r in records} == set(EXPECTED)
    groups = {}
    for record in records:
        state = record['state']
        assert state['formulaLabel'] == EXPECTED[record['id']]
        assert sha(APP / 'public/structures/cod' / (record['id'] + '.cif')) == record['sourceSha256']
        assert state['displayOnly'] and state['relationshipToPrediction'] == 'not_model_input_or_predicted_structure'
        assert 'CC0' in state['source']['localUsePermission'] and record['reference'] == state['source']['attribution']
        counts = {}
        for site in state['sites']:
            counts[site['elementLabel']] = counts.get(site['elementLabel'], 0) + site['occupancy']
        cell_formula = ''.join(f'{element}{count:g}' for element, count in sorted(counts.items()))
        for prop in [BANDGAP, TC]:
            identity = validate_formula(state['formulaLabel'], prop)['canonical_id']
            assert validate_formula(cell_formula, prop)['canonical_id'] == identity
            groups.setdefault((prop, identity), []).append(record['id'])
    return {'contract': 'curated-composition-display-v1',
            'scope': 'Explicit five-record display catalogue only; composition association is not a unique-structure resolver or a measurement match.',
            'serving_manifest_sha256': json.loads((ROOT / 'results/inference_v1/bundle_receipt.json').read_text())['manifest_sha256'],
            'catalogue_sha256': sha(APP / 'src/viewer/structures.json'),
            'canonicalisation_sources_sha256': {name: sha(ROOT / name) for name in SOURCES},
            'associations': [{'property_id': prop, 'canonical_id': identity, 'record_ids': ids}
                             for (prop, identity), ids in sorted(groups.items())]}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true', help='Write only the explicit display-association metadata; no models or predictions.')
    args = parser.parse_args()
    value = association()
    if args.write:
        DEST.write_text(json.dumps(value, indent=2) + '\n')
    else:
        assert json.loads(DEST.read_text()) == value, 'Catalogue association differs from frozen Python identities/source hashes.'
    print('Verified five retained CIFs and eight property/composition associations using frozen Python validation; no inference/refit.')
