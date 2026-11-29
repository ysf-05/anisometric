"""Future prediction-time ranking interfaces; outcome inspection remains a separate operation."""

import numpy as np
import pandas as pd


def rank_candidates(canonical_ids, *, mode, window, point=None, lower=None, upper=None,
                    classifier_score=None, seed=20261204):
    ids = np.asarray(canonical_ids)
    if len(set(ids)) != len(ids) or window[0] >= window[1]:
        raise ValueError('Unique candidate identities and ordered window required')
    midpoint = sum(window) / 2
    if mode in ('regression', 'pure_analogue', 'hybrid_analogue'):
        score = np.abs(np.asarray(point, dtype=float) - midpoint)
    elif mode == 'uncertainty':
        if np.any(np.asarray(upper) < np.asarray(lower)) or np.any(np.asarray(lower) < 0):
            raise ValueError('Invalid nonnegative uncertainty interval')
        score = np.abs(np.asarray(point, dtype=float) - midpoint) + (np.asarray(upper) - np.asarray(lower)) / 2
    elif mode == 'classifier':
        score = -np.asarray(classifier_score, dtype=float)
    elif mode == 'random':
        # Stable identity ordering before randomisation; independent of source row order.
        rng = np.random.default_rng(seed)
        order = np.argsort(ids)
        score = np.empty(len(ids))
        score[order] = rng.permutation(len(ids))
    else:
        raise ValueError('Unsupported frozen ranking mode')
    if score.shape != (len(ids),) or not np.isfinite(score).all():
        raise ValueError('Finite prediction-time scores aligned to candidates required')
    ranked = pd.DataFrame({'canonical_id': ids, 'ranking_score': score}).sort_values(['ranking_score', 'canonical_id']).reset_index(drop=True)
    ranked['rank'] = np.arange(1, len(ranked) + 1)
    return ranked


def hit_bounds(frozen_ranking, outcomes, window, budget):
    """Never remove/re-rank/replace candidates after observing conflicting outcomes."""
    selected = frozen_ranking.head(budget).canonical_id.tolist()
    if set(selected) - set(outcomes.canonical_id):
        raise ValueError('Missing outcomes for frozen selected candidate')
    member = outcomes.assign(hit=outcomes.gap_eV.between(*window, inclusive='both')).groupby('canonical_id').hit
    definite, possible = member.all(), member.any()
    return {'selected': len(selected), 'pessimistic_hits': int(definite.loc[selected].sum()),
            'optimistic_hits': int(possible.loc[selected].sum()),
            'ambiguous_candidates': int((definite.loc[selected] != possible.loc[selected]).sum())}
