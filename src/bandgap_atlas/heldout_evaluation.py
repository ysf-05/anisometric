"""Frozen protected statistics; only consumes committed predictions and separately revealed labels."""

import time

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from .data import write_json
from .evaluation import regression_metrics
from .analogy_statistics import paired_effect
from .heldout_screening import screening_metrics
from .uncertainty import interval_metrics

MEASURES = ['fraction_distance', 'robust_distance', 'ensemble_sd', 'predicted_gap_scale', 'predicted_gap_proxy']


def subgroup_masks(frame):
    masks = {'all': np.ones(len(frame), dtype=bool), 'strict_eligible': frame.strict_analogue,
             'fallback': ~frame.strict_analogue, 'zero': frame.gap_eV == 0, 'positive': frame.gap_eV > 0,
             'primary_window': frame.gap_eV.between(.8, 2.5),
             'predicted_window': frame.base_eV.between(.8, 2.5), 'predicted_positive': frame.base_eV >= .25}
    for i in range(5):
        masks[f'predicted_bin_{i}'] = frame.predicted_bin == i
    return masks


def shareable(frame):
    frame = frame.copy()
    if 'records' not in frame:
        return frame
    count_columns = {'records', 'compositions', 'systems', 'blocks', 'seed', 'replicates', 'level', 'budget',
                     'population_compositions', 'retained_compositions', 'candidate_compositions', 'selected_compositions',
                     'largest_block_compositions', 'selected_systems', 'selected_elements', 'quantile_rank',
                     'calibration_compositions', 'population_records', 'predicted_bin'}
    for name in frame.select_dtypes(include='number').columns:
        if name not in count_columns:
            frame.loc[frame.records < 10, name] = np.nan
    return frame


def regression_table(predictions):
    output = []
    for (regime, method), block in predictions.groupby(['regime', 'method'], sort=True):
        for subgroup, mask in subgroup_masks(block).items():
            part = block.loc[mask]
            for balanced in [False, True]:
                row = regression_metrics(part, balanced)
                if len(part):
                    errors = part.assign(error=np.abs(part.predicted_gap_eV - part.gap_eV))
                    values = errors.groupby('canonical_id').error.mean().to_numpy() if balanced else errors.error.to_numpy()
                    row.update(p90_ae_eV=float(np.quantile(values, .9)), p95_ae_eV=float(np.quantile(values, .95)),
                               p99_ae_eV=float(np.quantile(values, .99)), max_ae_eV=float(values.max()))
                output.append({'regime': regime, 'method': method, 'subgroup': subgroup,
                               'weighting': 'composition' if balanced else 'record', **row})
    return pd.DataFrame(output)


def selected_mask(units, measure, fraction, policy='ties', weights=None, stratified=False):
    """Uses scores/identities only. Bootstrap multiplicities preserve whole compositions."""
    weights = np.ones(len(units), dtype=int) if weights is None else np.asarray(weights)
    if not 0 < fraction <= 1 or len(weights) != len(units):
        raise ValueError('Invalid coverage or aligned multiplicities')
    result = np.zeros(len(units), dtype=bool)
    strata = units.predicted_bin.to_numpy() if stratified else np.zeros(len(units), dtype=int)
    for group in np.unique(strata):
        positions = np.flatnonzero((strata == group) & (weights > 0))
        if not len(positions):
            continue
        score = units[measure].to_numpy()[positions]
        ids = units.canonical_id.to_numpy()[positions]
        order = positions[np.lexsort((ids, score))]
        target = max(1, int(np.ceil(fraction * weights[positions].sum())))
        cutoff_index = int(np.searchsorted(np.cumsum(weights[order]), target, side='left'))
        if policy == 'ties':
            cutoff = units[measure].to_numpy()[order[cutoff_index]]
            chosen = positions[units[measure].to_numpy()[positions] <= cutoff]
        elif policy == 'exact':
            chosen = order[:cutoff_index + 1]
        else:
            raise ValueError('Unknown frozen retention policy')
        result[chosen] = True
    return result


def unit_errors(frame):
    frame = frame.copy()
    frame['error'] = np.abs(frame.base_eV - frame.gap_eV)
    frame['zero_fraction'] = (frame.gap_eV == 0).astype(float)
    frame['positive_fraction'] = (frame.gap_eV > 0).astype(float)
    frame['window_fraction'] = frame.gap_eV.between(.8, 2.5).astype(float)
    aggregation = {name: (name, 'first') for name in ['chemical_system', 'base_eV', 'predicted_bin', 'strict_analogue', *MEASURES]}
    aggregation.update(error=('error', 'mean'), records=('sample_id', 'size'), zero_fraction=('zero_fraction', 'mean'),
                       positive_fraction=('positive_fraction', 'mean'), window_fraction=('window_fraction', 'mean'))
    return frame.groupby('canonical_id', sort=True).agg(**aggregation).reset_index()


def selective_comparison(units, config, reference, subgroup='all', stratified=False):
    """Paired system-population resampling with retained-score selection recomputed each draw."""
    n = len(units)
    codes, systems = pd.factorize(units.chemical_system, sort=True)
    policy = 'exact' if stratified else 'ties'
    a = selected_mask(units, 'ensemble_sd', .5, policy, stratified=stratified)
    b = selected_mask(units, reference, .5, policy, stratified=stratified)
    point_a, point_b = units.loc[a, 'error'].mean(), units.loc[b, 'error'].mean()
    row = {'subgroup': subgroup, 'reference': reference, 'comparison': 'ensemble_sd',
           'records': int(units.records.sum()), 'compositions': n, 'systems': len(systems),
           'retained_ensemble': int(a.sum()), 'retained_reference': int(b.sum()), 'stratified_by_predicted_bin': stratified,
           'delta_risk_eV': point_a - point_b, 'relative_delta_pct': 100 * (point_a / point_b - 1) if point_b else None,
           'seed': config['bootstrap_seed'], 'replicates': config['bootstrap_replicates']}
    if n < config['minimum_selective_subgroup_compositions'] or len(systems) < 2:
        return {**row, 'ci_low_eV': None, 'ci_high_eV': None}
    rng = np.random.default_rng(config['bootstrap_seed'])
    differences = []
    error = units.error.to_numpy()
    for _ in range(config['bootstrap_replicates']):
        counts = np.bincount(rng.integers(len(systems), size=len(systems)), minlength=len(systems))
        weights = counts[codes]
        aa = selected_mask(units, 'ensemble_sd', .5, policy, weights, stratified)
        bb = selected_mask(units, reference, .5, policy, weights, stratified)
        differences.append(np.average(error[aa], weights=weights[aa]) - np.average(error[bb], weights=weights[bb]))
    low, high = np.quantile(differences, [.025, .975])
    return {**row, 'ci_low_eV': float(low), 'ci_high_eV': float(high)}


def reliability(frame, config):
    correlations, risks, comparisons, areas = [], [], [], []
    for regime, source in frame.groupby('regime', sort=True):
        populations = subgroup_masks(source)
        # Operational and outcome-defined populations remain separately labelled.
        for subgroup, mask in populations.items():
            part = source.loc[mask]
            units = unit_errors(part)
            if not len(units):
                continue
            for measure in MEASURES:
                enough = len(units) >= 10 and units[measure].nunique() > 1 and units.error.nunique() > 1
                rho = float(spearmanr(units[measure], units.error).statistic) if enough else None
                correlations.append({'regime': regime, 'subgroup': subgroup, 'measure': measure, 'records': len(part),
                                     'compositions': len(units), 'systems': units.chemical_system.nunique(), 'spearman': rho})
                for policy in ['ties', 'exact']:
                    curve = []
                    for fraction in config['risk_coverages']:
                        keep = selected_mask(units, measure, fraction, policy)
                        selected = units.loc[keep]
                        supported = len(units) >= config['minimum_selective_subgroup_compositions']
                        rng = np.random.default_rng(config['random_seed'])
                        random = [units.error.to_numpy()[rng.choice(len(units), len(selected), replace=False)].mean() for _ in range(config['random_rejection_replicates'])] if supported else []
                        risk = float(selected.error.mean()) if supported else None
                        curve.append(risk)
                        risks.append({'regime': regime, 'subgroup': subgroup, 'measure': measure, 'policy': policy,
                                      'requested_coverage': fraction, 'coverage': len(selected) / len(units),
                                      'population_compositions': len(units), 'compositions': len(selected),
                                      'records': int(selected.records.sum()), 'systems': selected.chemical_system.nunique(),
                                      'mae_eV': risk, 'median_ae_eV': float(selected.error.median()) if supported else None,
                                      'p90_ae_eV': float(selected.error.quantile(.9)) if supported else None,
                                      'p95_ae_eV': float(selected.error.quantile(.95)) if supported else None,
                                      'mean_predicted_gap_eV': selected.base_eV.mean(), 'median_predicted_gap_eV': selected.base_eV.median(),
                                      'p10_predicted_gap_eV': selected.base_eV.quantile(.1), 'p90_predicted_gap_eV': selected.base_eV.quantile(.9),
                                      'observed_zero_fraction': selected.zero_fraction.mean(), 'observed_positive_fraction': selected.positive_fraction.mean(),
                                      'observed_window_fraction': selected.window_fraction.mean(), 'strict_analogue_fraction': selected.strict_analogue.mean(),
                                      'random_mean_eV': float(np.mean(random)) if random else None,
                                      'random_p025_eV': float(np.quantile(random, .025)) if random else None,
                                      'random_p975_eV': float(np.quantile(random, .975)) if random else None})
                    if policy == 'exact':
                        areas.append({'regime': regime, 'subgroup': subgroup, 'measure': measure, 'records': len(part),
                                      'partial_AURC_eV': float(np.trapezoid(curve, config['risk_coverages'])) if all(value is not None for value in curve) else None,
                                      'coverage_start': .2, 'coverage_end': 1.})
            if subgroup in ['all', 'predicted_window', 'predicted_positive']:
                for reference in ['predicted_gap_proxy', 'fraction_distance', 'robust_distance']:
                    comparisons.append({'regime': regime, **selective_comparison(units, config, reference, subgroup)})
        # Equal composition allocation in every predicted-gap bin controls their mixture partially.
        units = unit_errors(source)
        for measure in MEASURES:
            for fraction in config['risk_coverages']:
                selected = units.loc[selected_mask(units, measure, fraction, 'exact', stratified=True)]
                risks.append({'regime': regime, 'subgroup': 'stratified_all', 'measure': measure, 'policy': 'exact_per_bin',
                              'requested_coverage': fraction, 'coverage': len(selected) / len(units),
                              'population_compositions': len(units), 'compositions': len(selected), 'records': int(selected.records.sum()),
                              'systems': selected.chemical_system.nunique(), 'mae_eV': float(selected.error.mean()),
                              'observed_zero_fraction': selected.zero_fraction.mean(), 'observed_positive_fraction': selected.positive_fraction.mean(),
                              'observed_window_fraction': selected.window_fraction.mean(), 'mean_predicted_gap_eV': selected.base_eV.mean()})
        comparisons.append({'regime': regime, **selective_comparison(units, config, 'predicted_gap_proxy', 'stratified_all', True)})
    return pd.DataFrame(correlations), pd.DataFrame(risks), pd.DataFrame(comparisons), pd.DataFrame(areas)


def block_mean_ci(frame, values, config):
    if not len(frame) or frame.chemical_system.nunique() < 2 or len(frame) < 10:
        return None, None
    table = pd.DataFrame({'system': frame.chemical_system.to_numpy(), 'value': np.asarray(values), 'n': 1}).groupby('system', sort=True).sum().to_numpy()
    rng = np.random.default_rng(config['bootstrap_seed'])
    statistics = []
    for start in range(0, config['bootstrap_replicates'], 100):
        index = rng.integers(len(table), size=(min(100, config['bootstrap_replicates'] - start), len(table)))
        sums = table[index].sum(axis=1)
        statistics.extend(sums[:, 0] / sums[:, 1])
    return tuple(float(value) for value in np.quantile(statistics, [.025, .975]))


def conformal_table(joined, config):
    output = []
    for (regime, measure, level), block in joined.groupby(['regime', 'measure', 'level'], sort=True):
        for subgroup, mask in subgroup_masks(block).items():
            part = block.loc[mask]
            row = interval_metrics(part)
            if subgroup == 'all' and level == .9:
                units = part.assign(covered=part.gap_eV.between(part.lower_eV, part.upper_eV), width=part.upper_eV - part.lower_eV).groupby('canonical_id').agg(chemical_system=('chemical_system', 'first'), covered=('covered', 'all'), width=('width', 'first')).reset_index()
                low, high = block_mean_ci(units, units.covered, config)
                wlow, whigh = block_mean_ci(units, units.width, config)
                row.update(coverage_ci_low=low, coverage_ci_high=high, mean_width_ci_low_eV=wlow, mean_width_ci_high_eV=whigh)
            output.append({'regime': regime, 'measure': measure, 'level': level, 'subgroup': subgroup, **row})
    return pd.DataFrame(output)


def evaluate_saved(out, outcomes, config):
    started = time.perf_counter()
    local = out / 'local'
    # Outcome joins are made only here, after the independent commitment has been checked.
    quantities = pd.read_csv(local / 'quantities.csv')
    predictions = pd.read_csv(local / 'predictions.csv')
    targets = outcomes[['sample_id', 'canonical_id', 'chemical_system', 'gap_eV']]
    predictions = predictions.merge(targets[['sample_id', 'gap_eV']], on='sample_id', validate='many_to_one')
    quantities = quantities.merge(targets[['sample_id', 'gap_eV']], on='sample_id', validate='many_to_one')
    metadata = quantities[['sample_id', 'regime', 'base_eV', 'predicted_bin']]
    predictions = predictions.merge(metadata, on=['sample_id', 'regime'], validate='many_to_one')
    predictions['absolute_error_eV'] = np.abs(predictions.predicted_gap_eV - predictions.gap_eV)
    predictions.to_csv(local / 'evaluated_predictions.csv', index=False)
    tables = {'metrics': regression_table(pd.read_csv(local / 'evaluated_predictions.csv'))}
    paired = []
    assignments = pd.read_csv(local / 'dependence_blocks.csv')
    for regime, block in predictions.groupby('regime'):
        by_name = dict(tuple(block.groupby('method')))
        comparisons = [('base_xgboost', name) for name in by_name if name != 'base_xgboost'] + [('strict_selected', 'generic_selected'), ('pure_strict', 'generic_one')]
        for reference, comparison in comparisons:
            a, b = by_name[reference], by_name[comparison]
            for subgroup in ['all', 'strict_eligible', 'fallback', 'positive', 'zero', 'primary_window']:
                aa = a.loc[subgroup_masks(a)[subgroup]]
                bb = b[b.sample_id.isin(aa.sample_id)]
                kinds = ['chemical_system']
                if comparison in ['strict_selected', 'generic_selected'] and subgroup in ['all', 'strict_eligible']:
                    kinds += ['analogue_graph', 'systems_and_anchors']
                for kind in kinds:
                    mapping = None if kind == 'chemical_system' else assignments[(assignments.regime == regime) & (assignments.kind == kind)].set_index('canonical_id').block_id.to_dict()
                    paired.extend({'regime': regime, 'reference': reference, 'comparison': comparison, 'subgroup': subgroup, 'block_kind': kind, **row}
                                  for row in paired_effect(aa, bb, config, mapping))
    tables['paired'] = pd.DataFrame(paired)
    tables['reliability_correlations'], tables['risk_coverage'], tables['selective_comparisons'], tables['partial_AURC'] = reliability(quantities, config)
    intervals = pd.read_csv(local / 'intervals.csv').merge(targets[['sample_id', 'gap_eV']], on='sample_id', validate='many_to_one')
    intervals.to_csv(local / 'evaluated_intervals.csv', index=False)
    tables['conformal'] = conformal_table(pd.read_csv(local / 'evaluated_intervals.csv'), config)
    elements = pd.read_csv(local / 'element_predictions.csv').merge(targets[['sample_id', 'gap_eV']], on='sample_id', validate='many_to_one')
    element_metrics, element_effects = [], []
    for (regime, element, representation), block in elements.groupby(['regime', 'element', 'representation']):
        methods = dict(tuple(block.groupby('condition')))
        for condition, part in methods.items():
            for subgroup, mask in [('all', np.ones(len(part), dtype=bool)), ('positive', part.gap_eV > 0), ('primary_window', part.gap_eV.between(.8, 2.5))]:
                for balanced in [False, True]:
                    element_metrics.append({'regime': regime, 'element': element, 'representation': representation, 'condition': condition,
                                            'subgroup': subgroup, 'weighting': 'composition' if balanced else 'record', **regression_metrics(part.loc[mask], balanced)})
        for reference in ['inclusive', *[f'control_{s}' for s in config['element_control_seeds']]]:
            element_effects.extend({'regime': regime, 'element': element, 'representation': representation, 'reference': reference, 'comparison': 'excluded', **row}
                                   for row in paired_effect(methods[reference], methods['excluded'], config))
    tables['element_metrics'], tables['element_paired'] = pd.DataFrame(element_metrics), pd.DataFrame(element_effects)
    rankings = pd.read_csv(local / 'rankings.csv')
    identities = pd.read_csv(local / 'identities.csv')
    fraction_frame = pd.read_csv(local / 'fractions.csv').set_index('canonical_id')
    fraction_map = {identity: row.to_numpy(float) for identity, row in fraction_frame.iterrows()}
    tables['screening'] = screening_metrics(rankings, outcomes, identities, fraction_map, config)
    anchors = pd.read_csv(local / 'selected_anchors.csv')
    coverage = []
    for regime, source in quantities.groupby('regime'):
        units = source.drop_duplicates('canonical_id')
        strict = anchors[(anchors.regime == regime) & (anchors.kind == 'strict')]
        coverage.append({'regime': regime, 'query_compositions': len(units), 'eligible_compositions': int(units.strict_analogue.sum()),
                         'coverage': units.strict_analogue.mean(), 'distinct_anchors': strict.anchor_id.nunique(),
                         'substitution_types': strict.substitution.nunique(), 'mean_anchors_eligible': units.loc[units.strict_analogue, 'strict_anchor_count'].mean(),
                         'maximum_anchors': int(units.strict_anchor_count.max()), 'query_systems': units.chemical_system.nunique()})
    tables['anchor_coverage'] = pd.DataFrame(coverage)
    substitution = []
    for regime, source in predictions.groupby('regime'):
        links = anchors[(anchors.regime == regime) & (anchors.kind == 'strict')].set_index('query_id').substitution
        for method, block in source[source.method.isin(['base_xgboost', 'pure_strict', 'generic_one', 'strict_selected'])].groupby('method'):
            block = block.assign(substitution=block.canonical_id.map(links))
            for kind, part in block.groupby('substitution'):
                substitution.append({'regime': regime, 'method': method, 'substitution': kind, **regression_metrics(part, True)})
    tables['substitution'] = pd.DataFrame(substitution)
    for name, table in tables.items():
        shareable(table).to_csv(out / (name + '.csv'), index=False)
    write_json(out / 'statistics_manifest.json', {'configuration': config, 'runtime_seconds': time.perf_counter() - started,
               'all_metrics_from_persisted_predictions': True, 'screening_generalisation_interval_claimed': False,
               'endpoint_hierarchy': config['primary_endpoints'], 'tables': list(tables),
               'source': 'frozen predictions and rankings joined to separately extracted outcomes'})
    return tables
