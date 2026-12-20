"""Layout-free elemental metadata and query-only scientific visualisation data."""

from collections import Counter

from pymatgen.core import Element

from .schemas import SCHEMA_VERSION


def periodic_table(training_ids, response=None, property_id=None, model_version=None, training_identity_sha256=None):
    rows = []
    unique = {}
    if response:
        unique = {r['canonical_id']: r for r in response['results'] if r['error'] is None}
    # One membership per composition, even if an element is repeated in the identity.
    training_counts = Counter()
    for identity in training_ids:
        training_counts.update({part.partition(':')[0] for part in identity.split('|')})
    for z in range(1, 119):
        element = Element.from_Z(z)
        symbol = element.symbol
        present = [r for r in unique.values() if symbol in r['atomic_fractions']]
        training_count = training_counts[symbol]
        rows.append({'symbol': symbol, 'name': element.long_name, 'atomic_number': z, 'group': element.group, 'period': element.row,
                     'block': element.block, 'training_available': training_count > 0, 'training_compositions': training_count,
                     'candidate_compositions': len(present), 'candidate_frequency': len(present) / len(unique) if unique else None,
                     'memberships': [{'canonical_id': r['canonical_id'], 'atomic_fraction': r['atomic_fractions'][symbol]} for r in present]})
    return {'schema_version': SCHEMA_VERSION, 'mode': response['mode'] if response else 'live', 'property_id': property_id, 'model_version': model_version, 'training_identity_sha256': training_identity_sha256, 'elements': rows, 'candidate_compositions': len(unique),
            'metadata_source': 'Pinned Pymatgen Element metadata; counts from authorised training identities/user candidate formulas', 'importance_scores': None}


def projection_data(response):
    return {'schema_version': SCHEMA_VERSION, 'mode': response['mode'], 'property_id': response['property_id'], 'model_version': response['model_version'], 'provenance': response['provenance'], 'units': response['units'], 'display_only': True,
            'points': [{'canonical_id': row['canonical_id'], 'user_id': row['user_id'], 'chemical_system': row['chemical_system'], 'coordinates': row['projection']['coordinates'],
                        'base_prediction': row['point']['base'], 'ensemble_sd': row['uncertainty']['ensemble_sd'], 'analogue': row['analogue'], 'selection_status': None}
                       for row in {r['canonical_id']: r for r in response['results'] if r['error'] is None and r['projection'] is not None}.values()],
            'warning': 'Training-fitted display projection; two-dimensional proximity is not a confidence score.'}
