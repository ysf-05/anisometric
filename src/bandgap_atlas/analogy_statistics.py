"""Persisted analogy prediction metrics, paired conditional effects and graph dependence."""

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr

from .evaluation import regression_metrics
from .generalisation_design import assert_pair_population
from .generalisation_statistics import paired_bootstrap


def masks(block):
    return {'all': np.ones(len(block), dtype=bool), 'strict_eligible': block.strict_analogue,
            'fallback': ~block.strict_analogue, 'positive': block.gap_eV > 0,
            'zero': block.gap_eV == 0, 'primary_window': block.gap_eV.between(.8, 2.5),
            'seen_system': block.seen_system, 'unseen_system': ~block.seen_system,
            'eligible_positive': block.strict_analogue & (block.gap_eV > 0),
            'eligible_zero': block.strict_analogue & (block.gap_eV == 0)}


def metrics(predictions):
    output = []
    for (regime, sensitivity, method), block in predictions.groupby(['regime', 'sensitivity', 'method'], sort=True):
        for subgroup, mask in masks(block).items():
            for balanced in (False, True):
                output.append({'regime': regime, 'sensitivity': sensitivity, 'method': method,
                               'subgroup': subgroup, 'weighting': 'composition' if balanced else 'record',
                               **regression_metrics(block.loc[mask], balanced)})
    return pd.DataFrame(output)


class Components:
    def __init__(self, ids):
        self.parent = {i: i for i in ids}

    def find(self, a):
        if self.parent[a] != a:
            self.parent[a] = self.find(self.parent[a])
        return self.parent[a]

    def join(self, a, b):
        a, b = self.find(a), self.find(b)
        if a != b:
            self.parent[max(a, b)] = min(a, b)


def dependence_blocks(train, query, pairs, links, combine_systems):
    identities = pd.concat([train[['canonical_id', 'chemical_system']], query[['canonical_id', 'chemical_system']]]).drop_duplicates('canonical_id')
    nodes = set(identities.canonical_id)
    graph = Components(nodes)
    for row in pairs[pairs.id_a.isin(nodes) & pairs.id_b.isin(nodes)].itertuples():
        graph.join(row.id_a, row.id_b)
    for row in links.itertuples():
        graph.join(row.query_id, row.anchor_id)
    if combine_systems:
        for _, block in identities.groupby('chemical_system'):
            ids = block.canonical_id.tolist()
            for item in ids[1:]:
                graph.join(ids[0], item)
    return {identity: graph.find(identity) for identity in query.canonical_id.unique()}


def paired_effect(a, b, config, blocks=None):
    assert_pair_population(a, b)
    original_systems = a.chemical_system.nunique()
    if blocks is not None:
        a, b = a.copy(), b.copy()
        a['chemical_system'] = a.canonical_id.map(blocks)
        b['chemical_system'] = b.canonical_id.map(blocks)
        if a.chemical_system.isna().any():
            raise ValueError('Missing graph block assignment')
    sizes = a.drop_duplicates('canonical_id').groupby('chemical_system').size()
    largest = int(sizes.max()) if len(sizes) else 0
    output = []
    for balanced in (False, True):
        result = paired_bootstrap(a, b, config['bootstrap_seed'], config['bootstrap_replicates'], balanced)
        result['blocks'], result['systems'] = result.pop('systems'), original_systems
        if len(a):
            ma, mb = regression_metrics(a, balanced)['mae_eV'], regression_metrics(b, balanced)['mae_eV']
            result['delta_mae_eV'] = mb - ma
            result['relative_delta_pct'] = 100 * (mb / ma - 1) if ma > 0 else None
        result['largest_block_compositions'] = largest
        result['interval_suppressed'] = bool(blocks is not None and (len(sizes) < config['minimum_dependence_blocks'] or largest > config['maximum_block_composition_fraction'] * a.canonical_id.nunique()))
        if result['interval_suppressed']:
            for key in ['ci_low_eV', 'ci_high_eV', 'relative_ci_low_pct', 'relative_ci_high_pct']:
                result[key] = None
        aa = a.assign(error=np.abs(a.predicted_gap_eV - a.gap_eV)).groupby('canonical_id').error.mean()
        bb = b.assign(error=np.abs(b.predicted_gap_eV - b.gap_eV)).groupby('canonical_id').error.mean()
        delta = bb - aa
        result.update(improved_fraction=float((delta < -1e-12).mean()) if len(delta) else None,
                      harmed_fraction=float((delta > 1e-12).mean()) if len(delta) else None,
                      tied_fraction=float((np.abs(delta) <= 1e-12).mean()) if len(delta) else None,
                      mean_improvement_eV=float(-delta[delta < -1e-12].mean()) if (delta < -1e-12).any() else None,
                      mean_degradation_eV=float(delta[delta > 1e-12].mean()) if (delta > 1e-12).any() else None)
        output.append(result)
    return output


def shared(frame):
    """Counts/labels remain; all outcome/threshold summaries suppressed below ten records."""
    frame = frame.copy()
    if 'records' not in frame:
        return frame
    count_keys = {'records', 'compositions', 'systems', 'blocks', 'replicates', 'seed', 'level',
                  'calibration_compositions', 'quantile_rank', 'largest_block_compositions',
                  'random_replicates', 'random_seed', 'training_compositions'}
    for column in frame.select_dtypes(include='number').columns:
        if column not in count_keys:
            frame.loc[frame.records < 10, column] = np.nan
    return frame


def rank_diagnostics(frame, measures):
    output = []
    for regime, block in frame.groupby('regime'):
        for measure in measures:
            for subgroup, mask in masks(block).items():
                sub = block.loc[mask].groupby('canonical_id').agg(value=(measure, 'first'), error=('absolute_error_eV', 'mean'), records=('sample_id', 'size'))
                rho = float(spearmanr(sub.value, sub.error).statistic) if len(sub) >= 10 and sub.value.nunique() > 1 and sub.error.nunique() > 1 else None
                output.append({'regime': regime, 'measure': measure, 'subgroup': subgroup,
                               'records': int(sub.records.sum()), 'compositions': len(sub), 'spearman': rho})
    return pd.DataFrame(output).astype({'spearman': float})


def residual_summary(edges, oof):
    """Descriptive pair dependence; no independent-edge significance claims."""
    nodes = oof.groupby('canonical_id').agg(residual=('residual_eV', 'median'), gap=('gap_eV', 'median'), fold=('fold', 'first'))
    frame = edges.copy()
    frame['a'], frame['b'] = frame.id_a.map(nodes.residual), frame.id_b.map(nodes.residual)
    frame['same_oof_fold'] = frame.id_a.map(nodes.fold) == frame.id_b.map(nodes.fold)
    frame['pair_type'] = np.where((frame.id_a.map(nodes.gap) > 0) & (frame.id_b.map(nodes.gap) > 0), 'positive_positive',
                                  np.where((frame.id_a.map(nodes.gap) == 0) & (frame.id_b.map(nodes.gap) == 0), 'zero_zero', 'mixed'))
    summaries = []
    groups = [('all', frame)] + [(f'substitution:{key}', part) for key, part in frame.groupby('substitution')] + list(frame.groupby('pair_type'))
    for label, sub in groups:
        enough = len(sub) >= 10 and sub.a.nunique() > 1 and sub.b.nunique() > 1
        summaries.append({'subgroup': label, 'records': len(sub), 'endpoints': len(set(sub.id_a) | set(sub.id_b)),
                          'spearman': float(spearmanr(sub.a, sub.b).statistic) if enough else None,
                          'pearson': float(pearsonr(sub.a, sub.b).statistic) if enough else None,
                          'mean_absolute_residual_difference_eV': float(np.abs(sub.a - sub.b).mean()) if len(sub) else None,
                          'same_oof_fold_fraction': float(sub.same_oof_fold.mean()) if len(sub) else None})
    return frame, shared(pd.DataFrame(summaries))
