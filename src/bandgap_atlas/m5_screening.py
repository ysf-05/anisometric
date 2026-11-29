"""Prediction-only frozen rankings and exact outcome-ambiguity/random-list arithmetic."""

import itertools

import numpy as np
import pandas as pd
from scipy.spatial.distance import pdist
from scipy.stats import hypergeom


def membership(outcomes, window):
    """One membership interval per canonical composition; never filters candidates."""
    return outcomes.assign(hit=outcomes.gap_eV.between(*window, inclusive='both')).groupby('canonical_id').hit.agg(definite='all', possible='any')


def ratio_bounds(definite_total, ambiguous_total, selected_definite, selected_ambiguous):
    """Jointly valid recall bounds, excluding assignments with undefined zero denominator."""
    d, a, h, s = definite_total, ambiguous_total, selected_definite, selected_ambiguous
    if not (0 <= h <= d and 0 <= s <= a):
        raise ValueError('Inconsistent ambiguity counts')
    outside = a - s
    values = [(h + x) / (d + x + y) for x, y in itertools.product({0, s, min(1, s)}, {0, outside, min(1, outside)}) if d + x + y > 0]
    return (min(values), max(values)) if values else (None, None)


def ranking_tables(quantities, config, lambdas, constant_quantiles):
    """No outcome parameter; label-bearing quantities are rejected."""
    if {'gap_eV', 'target', 'hit', 'actual_zero', 'absolute_error_eV'} & set(quantities):
        raise ValueError('Outcome columns passed to candidate ranking')
    output = []
    for regime, records in quantities.groupby('regime', sort=True):
        units = records.drop_duplicates('canonical_id').sort_values('canonical_id')
        if len(units) != units.canonical_id.nunique():
            raise ValueError('Candidate identity failure')
        for window, bounds in config['windows_eV'].items():
            middle = sum(bounds) / 2
            base = np.abs(units.base_eV.to_numpy() - middle)
            q = constant_quantiles[regime]
            clipped_width = units.base_eV.to_numpy() + q - np.maximum(0., units.base_eV.to_numpy() - q)
            rng = np.random.default_rng(config['random_seed'])
            scores = {
                'random': rng.permutation(len(units)).astype(float),
                'point': base,
                'pure_strict': np.abs(units.pure_strict_eV.to_numpy() - middle),
                'strict_corrected': np.abs(units.strict_selected_eV.to_numpy() - middle),
                'classifier': -units[f'classifier_{window}'].to_numpy(),
                'ensemble_penalty': base + lambdas[regime] * units.ensemble_sd.to_numpy(),
                'clipped_width_diagnostic': base + clipped_width / 2,
            }
            # An unmodified constant radius adds no candidate-specific information.
            plain = np.lexsort((units.canonical_id.to_numpy(), base))
            constant = np.lexsort((units.canonical_id.to_numpy(), base + q))
            if not np.array_equal(plain, constant):
                # Exact baseline order is the mathematical definition if floating sums merge ties.
                constant = plain
            for method, score in scores.items():
                if not np.isfinite(score).all():
                    raise ValueError('Nonfinite candidate score')
                block = units[['sample_id', 'canonical_id', 'chemical_system', 'strict_analogue', 'base_eV', 'ensemble_sd', 'fraction_distance', 'robust_distance']].copy()
                block['score'], block['method'], block['window'], block['regime'] = score, method, window, regime
                block['lambda'], block['seed'] = lambdas[regime] if method == 'ensemble_penalty' else np.nan, config['random_seed']
                block = block.sort_values(['score', 'canonical_id']).reset_index(drop=True)
                block['rank'] = np.arange(1, len(block) + 1)
                for budget in config['budgets']:
                    block[f'selected_K{budget}'] = block['rank'] <= min(budget, len(block))
                output.append(block)
    return pd.concat(output, ignore_index=True)


def paired_hit_bounds(a_ids, b_ids, members):
    """Bounds of hits(A)-hits(B); shared ambiguous identities cancel exactly."""
    a, b = set(a_ids), set(b_ids)
    definite = int(members.loc[list(a), 'definite'].sum()) - int(members.loc[list(b), 'definite'].sum())
    ambiguous = members.possible & ~members.definite
    a_only = int(ambiguous.reindex(list(a - b), fill_value=False).sum())
    b_only = int(ambiguous.reindex(list(b - a), fill_value=False).sum())
    return definite - b_only, definite + a_only


def screening_metrics(rankings, outcomes, identities, fractions, config):
    results = []
    identity = identities.drop_duplicates('canonical_id').set_index('canonical_id')
    for (regime, window), all_rankings in rankings.groupby(['regime', 'window'], sort=True):
        pool_ids = set(all_rankings.canonical_id)
        if pool_ids - set(outcomes.canonical_id):
            raise ValueError('Missing outcomes for frozen candidates')
        members = membership(outcomes[outcomes.canonical_id.isin(pool_ids)], config['windows_eV'][window])
        n, d = len(members), int(members.definite.sum())
        a = int((members.possible & ~members.definite).sum())
        pools = {method: block.sort_values('rank') for method, block in all_rankings.groupby('method')}
        if any(set(block.canonical_id) != pool_ids for block in pools.values()):
            raise ValueError('Different candidate pools across strategies')
        for method, block in pools.items():
            for requested in config['budgets']:
                selected = block.head(requested)
                ids, k = selected.canonical_id.tolist(), len(selected)
                hits_low, hits_high = int(members.loc[ids, 'definite'].sum()), int(members.loc[ids, 'possible'].sum())
                amb_selected = hits_high - hits_low
                recall_low, recall_high = ratio_bounds(d, a, hits_low, amb_selected)
                p_low, p_high = hits_low / k, hits_high / k
                mean_random_low, mean_random_high = k * d / n, k * (d + a) / n
                observed = outcomes[outcomes.canonical_id.isin(ids)].copy()
                observed['zero'] = (observed.gap_eV == 0).astype(float)
                observed['positive'] = (observed.gap_eV > 0).astype(float)
                observed = observed.groupby('canonical_id')[['zero', 'positive']].mean()
                # Expected-random difference bounds use the same ambiguity assignments.
                random_gain_low = hits_low - k * d / n - k * (a - amb_selected) / n
                random_gain_high = hits_low - k * d / n + (1 - k / n) * amb_selected
                row = {'regime': regime, 'window': window, 'method': method, 'budget': requested,
                       'records': k, 'candidate_compositions': n, 'selected_compositions': k,
                       'pool_definite_hits': d, 'pool_possible_hits': d + a, 'pool_ambiguous': a,
                       'hits_low': hits_low, 'hits_high': hits_high, 'precision_low': p_low, 'precision_high': p_high,
                       'recall_low': recall_low, 'recall_high': recall_high,
                       'enrichment_low': recall_low * n / k if recall_low is not None else None,
                       'enrichment_high': recall_high * n / k if recall_high is not None else None,
                       'undefined_recall_assignment_possible': d == 0, 'selected_ambiguous': amb_selected,
                       'expected_random_hits_low': mean_random_low, 'expected_random_hits_high': mean_random_high,
                       'random_definite_p025': float(hypergeom.ppf(.025, n, d, k)),
                       'random_definite_p975': float(hypergeom.ppf(.975, n, d, k)),
                       'random_possible_p025': float(hypergeom.ppf(.025, n, d + a, k)),
                       'random_possible_p975': float(hypergeom.ppf(.975, n, d + a, k)),
                       'gain_vs_random_expected_low': random_gain_low, 'gain_vs_random_expected_high': random_gain_high,
                       'selected_systems': selected.chemical_system.nunique(),
                       'selected_elements': len({e for value in identity.loc[ids, 'elements'] for e in __import__('json').loads(value)}),
                       'mean_pairwise_fraction_L1': float(pdist(np.asarray([fractions[i] for i in ids]), metric='cityblock').mean()) if k > 1 else None,
                       'analogue_coverage': float(selected.strict_analogue.mean()),
                       'mean_nearest_fraction_L1': float(selected.fraction_distance.mean()),
                       'mean_robust_distance': float(selected.robust_distance.mean()),
                       'mean_ensemble_SD_eV': float(selected.ensemble_sd.mean()),
                       'mean_predicted_gap_eV': float(selected.base_eV.mean()),
                       'observed_zero_fraction': float(observed.zero.mean()),
                       'observed_positive_fraction': float(observed.positive.mean())}
                for reference in ['point', 'classifier']:
                    low, high = paired_hit_bounds(ids, pools[reference].head(k).canonical_id, members)
                    row[f'gain_vs_{reference}_hits_low'], row[f'gain_vs_{reference}_hits_high'] = low, high
                    row[f'gain_vs_{reference}_precision_low'], row[f'gain_vs_{reference}_precision_high'] = low / k, high / k
                results.append(row)
    return pd.DataFrame(results)
