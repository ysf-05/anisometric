"""Frozen prediction-only band-gap prioritisation, unique budgets and paired list comparison."""

import math

import numpy as np
from scipy.spatial.distance import pdist

from .artifacts import stable_hash
from .schemas import BANDGAP, SCHEMA_VERSION, RequestError

STRATEGIES = ('point', 'strict_corrected', 'pure_strict', 'classifier', 'ensemble_penalty', 'random')


def valid_unique(response):
    rows = {}
    for row in response['results']:
        if row['error'] is None:
            rows.setdefault(row['canonical_id'], row)
    return [rows[key] for key in sorted(rows)]


def diversity(rows):
    systems = {row['chemical_system'] for row in rows}
    elements = sorted({e for row in rows for e in row['atomic_fractions']})
    vectors = np.asarray([[row['atomic_fractions'].get(e, 0.) for e in elements] for row in rows])
    return {'compositions': len(rows), 'chemical_systems': len(systems), 'elements': elements,
            'mean_pairwise_fraction_L1': float(pdist(vectors, metric='cityblock').mean()) if len(rows) > 1 else None}


def rank_response(response, spec, target_range, budget, strategy='ensemble_penalty'):
    if response['property_id'] != BANDGAP:
        raise RequestError('unsupported_screening', 'No Tc discovery ranking has been scientifically validated.')
    if not isinstance(target_range, (list, tuple)) or len(target_range) != 2 or not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in target_range) or not 0 <= target_range[0] <= target_range[1]:
        raise RequestError('invalid_target_range', 'Use two finite nonnegative bounds in increasing order.')
    if not isinstance(budget, int) or isinstance(budget, bool) or budget < 1 or budget > 1000:
        raise RequestError('invalid_budget', 'Experimental budget must be an integer from 1 to 1000.')
    if strategy not in STRATEGIES:
        raise RequestError('unsupported_strategy', 'Unknown candidate ranking strategy.')
    window = next((name for name, limits in spec['windows'].items() if list(limits) == list(target_range)), None)
    if window is None and strategy not in ['point', 'ensemble_penalty', 'random']:
        raise RequestError('incompatible_target_window', 'This strategy requires one of the three evaluated target windows; arbitrary ranges support exploratory midpoint/dispersion and random comparisons.')
    midpoint = sum(target_range) / 2
    units = valid_unique(response)
    random_scores = np.random.default_rng(20261204).permutation(len(units))
    ranked = []
    for i, row in enumerate(units):
        point = row['point']['base']
        if strategy == 'strict_corrected':
            point = row['point']['analogue_corrected']
        elif strategy == 'pure_strict':
            point = row['point']['pure_strict']
        midpoint_distance = abs(point - midpoint)
        penalty = 2 * row['uncertainty']['ensemble_sd'] if strategy == 'ensemble_penalty' else 0.
        classifier = row['classifiers'][window]['score'] if strategy == 'classifier' else None
        score = -classifier if strategy == 'classifier' else float(random_scores[i]) if strategy == 'random' else midpoint_distance + penalty
        ranked.append({'canonical_id': row['canonical_id'], 'user_id': row['user_id'], 'formula': row['original_formula'], 'chemical_system': row['chemical_system'],
                       'prediction': point, 'base_prediction': row['point']['base'], 'ensemble_sd': row['uncertainty']['ensemble_sd'],
                       'score': score, 'score_components': {'midpoint_distance': midpoint_distance if strategy not in ['random', 'classifier'] else None,
                                                          'dispersion_penalty': penalty if strategy == 'ensemble_penalty' else None,
                                                          'classifier_score': classifier, 'random_order': int(random_scores[i]) if strategy == 'random' else None},
                       'analogue': row['analogue'], 'identity_status': row['identity_status'], 'atomic_fractions': row['atomic_fractions'],
                       'warnings': row['warnings']})
    ranked.sort(key=lambda row: (row['score'], row['canonical_id']))
    for i, row in enumerate(ranked):
        row['rank'], row['selected'] = i + 1, i < budget
    selected = [row for row in ranked if row['selected']]
    return {'schema_version': SCHEMA_VERSION, 'mode': response['mode'], 'property_id': BANDGAP, 'model_version': response['model_version'],
            'strategy': strategy, 'units': 'eV', 'score_units': 'dimensionless' if strategy in ['classifier', 'random'] else 'eV',
            'target_range': list(target_range), 'inclusive_window': True, 'window_id': window, 'requested_budget': budget,
            'achieved_unique_budget': len(selected), 'candidate_compositions': len(units), 'candidate_pool_sha256': stable_hash([row['canonical_id'] for row in units]),
            'scientific_status': 'evaluated_rule_new_pool_without_performance_guarantee' if window else 'exploratory_range_not_retrospectively_validated',
            'historically_evaluated_budgets': [10, 20, 50], 'seed': 20261204 if strategy == 'random' else None,
            'lambda': spec['screening_lambda'] if strategy == 'ensemble_penalty' else None, 'rankings': ranked,
            'selected_diversity': diversity(selected), 'pool_diversity': diversity(units), 'input_summary': response['summary'],
            'invalid_rows': [row for row in response['results'] if row['error'] is not None],
            'input_mapping': [{'row_index': row['row_index'], 'user_id': row['user_id'], 'canonical_id': row['canonical_id'], 'error': row['error']} for row in response['results']],
            'provenance': response['provenance'], 'warning': 'No success probability, synthesizability or inherited precision@K is established for this user-supplied pool.'}


def compare_rankings(rankings):
    if not rankings:
        return {'schema_version': SCHEMA_VERSION, 'comparisons': [], 'strategies': [], 'candidate_pool_sha256': None}
    if len({ranked['candidate_pool_sha256'] for ranked in rankings}) != 1 or len({ranked['requested_budget'] for ranked in rankings}) != 1:
        raise RequestError('incompatible_pools', 'Compare strategies only on identical candidate pools and requested budgets.')
    pairs = []
    for i, a in enumerate(rankings):
        aa = {r['canonical_id'] for r in a['rankings'] if r['selected']}
        for b in rankings[i + 1:]:
            bb = {r['canonical_id'] for r in b['rankings'] if r['selected']}
            pairs.append({'first': a['strategy'], 'second': b['strategy'], 'intersection': len(aa & bb), 'union': len(aa | bb),
                          'jaccard': len(aa & bb) / len(aa | bb) if aa | bb else None, 'shared_canonical_ids': sorted(aa & bb)})
    return {'schema_version': SCHEMA_VERSION, 'candidate_pool_sha256': rankings[0]['candidate_pool_sha256'], 'requested_budget': rankings[0]['requested_budget'],
            'strategies': [{'strategy': r['strategy'], 'achieved_unique_budget': r['achieved_unique_budget'], 'diversity': r['selected_diversity']} for r in rankings], 'comparisons': pairs}
