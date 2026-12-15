"""Version 2 band-gap prioritisation: E1a point midpoint distance and the seeded random reference.

Strategies removed for Version 2 (serving capability table): ensemble penalty (no ensemble),
strict-corrected and pure-strict (no numerical analogue correction) and window classifiers
(Version 1 artifacts). U4 bounds are carried for display only and never enter a score; they are
not window-membership probabilities. Rankings are descriptive prioritisation, not discovery claims.
"""

import math

import numpy as np

from .artifacts import stable_hash
from .ranking import diversity, valid_unique
from .schemas import BANDGAP, RequestError

SCHEMA_VERSION = '2.0.0'
STRATEGIES = ('point', 'random')
SEED = 20261204


def rank_response(response, spec, target_range, budget, strategy='point'):
    if response['property_id'] != BANDGAP or response['schema_version'] != SCHEMA_VERSION:
        raise RequestError('unsupported_screening', 'Version 2 ranking accepts Version 2 band-gap predictions only.')
    if not isinstance(target_range, (list, tuple)) or len(target_range) != 2 or not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in target_range) or not 0 <= target_range[0] <= target_range[1]:
        raise RequestError('invalid_target_range', 'Use two finite nonnegative bounds in increasing order.')
    if not isinstance(budget, int) or isinstance(budget, bool) or budget < 1 or budget > 1000:
        raise RequestError('invalid_budget', 'Experimental budget must be an integer from 1 to 1000.')
    if strategy not in STRATEGIES:
        raise RequestError('unsupported_strategy', 'Version 2 supports point (closest to the target midpoint) and the seeded random reference only.')
    midpoint = sum(target_range) / 2
    units = valid_unique(response)
    random_scores = np.random.default_rng(SEED).permutation(len(units))
    ranked = []
    for i, row in enumerate(units):
        point = row['point']['base']
        distance = abs(point - midpoint)
        interval = next((v for v in row['uncertainty']['intervals'] if v['compatible_point'] == 'e1a'), None)
        ranked.append({'canonical_id': row['canonical_id'], 'user_id': row['user_id'], 'formula': row['original_formula'], 'chemical_system': row['chemical_system'],
                       'prediction': point, 'base_prediction': point, 'interval': interval,
                       'score': float(random_scores[i]) if strategy == 'random' else distance,
                       'score_components': {'midpoint_distance': distance if strategy == 'point' else None, 'dispersion_penalty': None, 'classifier_score': None,
                                            'random_order': int(random_scores[i]) if strategy == 'random' else None},
                       'analogue': row['analogue'], 'identity_status': row['identity_status'], 'atomic_fractions': row['atomic_fractions'],
                       'cautions': (row['chemical_support'] or {}).get('cautions', []), 'warnings': row['warnings']})
    ranked.sort(key=lambda row: (row['score'], row['canonical_id']))
    for i, row in enumerate(ranked):
        row['rank'], row['selected'] = i + 1, i < budget
    selected = [row for row in ranked if row['selected']]
    return {'schema_version': SCHEMA_VERSION, 'mode': response['mode'], 'property_id': BANDGAP, 'model_version': response['model_version'],
            'strategy': strategy, 'units': 'eV', 'score_units': 'dimensionless' if strategy == 'random' else 'eV',
            'target_range': list(target_range), 'inclusive_window': True, 'window_id': None, 'interval_level': response.get('interval_level'),
            'requested_budget': budget, 'achieved_unique_budget': len(selected), 'candidate_compositions': len(units),
            'candidate_pool_sha256': stable_hash([row['canonical_id'] for row in units]),
            'scientific_status': 'descriptive_point_prioritisation_no_performance_guarantee' if strategy == 'point' else 'seeded_random_reference',
            'historically_evaluated_budgets': [], 'seed': SEED if strategy == 'random' else None, 'lambda': None, 'rankings': ranked,
            'selected_diversity': diversity(selected), 'pool_diversity': diversity(units), 'input_summary': response['summary'],
            'invalid_rows': [row for row in response['results'] if row['error'] is not None],
            'input_mapping': [{'row_index': row['row_index'], 'user_id': row['user_id'], 'canonical_id': row['canonical_id'], 'error': row['error']} for row in response['results']],
            'provenance': response['provenance'],
            'warning': 'Descriptive prioritisation by the Version 2 point prediction. No success probability, synthesizability, prospective discovery or ranking superiority is established; intervals are not window-membership probabilities.'}


def compare_rankings(rankings):
    from .ranking import compare_rankings as compare_v1

    value = compare_v1(rankings)
    value['schema_version'] = SCHEMA_VERSION
    return value
