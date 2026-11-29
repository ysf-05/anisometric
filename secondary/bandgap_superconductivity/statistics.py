"""Kelvin-specific saved-prediction metrics and exact-count system-bootstrap selection."""

import time

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from bandgap_atlas.data import write_json

MEASURES = ['fraction_L1', 'robust_RMS', 'predicted_Tc', 'error_scale', 'ensemble_sd', 'random']


def read_predictions(path):
    """Restore exact persisted floating scores so canonical tie ordering cannot drift."""
    return pd.read_csv(path, keep_default_na=False, float_precision='round_trip')


def bin_index(values, edges):
    return np.searchsorted(edges, values, side='right')


def fit_error_scale(predictions, targets, config):
    if len(predictions) != len(targets) or not np.isfinite(predictions).all() or not np.isfinite(targets).all():
        raise ValueError('Invalid grouped OOF scale inputs')
    edges = np.unique(np.quantile(predictions, config['predicted_bin_quantiles'])).tolist()
    groups = bin_index(predictions, edges)
    errors = np.abs(np.asarray(predictions) - targets)
    global_scale = max(config['error_scale_floor_K'], float(np.median(errors)))
    bins = []
    for group in range(len(edges) + 1):
        selected = errors[groups == group]
        supported = len(selected) >= config['minimum_error_bin_compositions']
        bins.append({'bin': group, 'compositions': len(selected), 'scale_K': max(config['error_scale_floor_K'], float(np.median(selected))) if supported else global_scale,
                     'fallback_to_global': not supported})
    return {'edges_K': edges, 'bins': bins, 'global_scale_K': global_scale, 'floor_K': config['error_scale_floor_K'],
            'origin': 'five chemical-system OOF training folds; no protected/development scale fitting'}


def predict_scale(predictions, scale):
    bins = bin_index(predictions, scale['edges_K'])
    return np.asarray([scale['bins'][i]['scale_K'] for i in bins]), bins


def orders(frame, measure, stratified=False):
    values = frame[measure].to_numpy()
    ids = frame.canonical_id.to_numpy()
    groups = frame.predicted_bin.to_numpy() if stratified else np.zeros(len(frame), int)
    return [np.flatnonzero(groups == group)[np.lexsort((ids[groups == group], values[groups == group]))] for group in np.unique(groups)]


def retained_weights(orderings, fraction, weights):
    """Exact integer composition occurrences, including a partial cutoff multiplicity."""
    weights = np.asarray(weights, dtype=int)
    selected = np.zeros(len(weights), int)
    for order in orderings:
        total = int(weights[order].sum())
        if total:
            count = int(np.ceil(fraction * total))
            before = np.cumsum(weights[order]) - weights[order]
            selected[order] = np.clip(count - before, 0, weights[order])
    return selected


def metric(y, prediction, weights=None):
    y, prediction = np.asarray(y, float), np.asarray(prediction, float)
    if not len(y):
        return {}
    if not np.isfinite(y).all() or not np.isfinite(prediction).all():
        raise ValueError('Nonfinite saved prediction/target')
    uniform = weights is None
    weights = np.ones(len(y)) if uniform else np.asarray(weights)
    average = lambda a: float(np.average(a, weights=weights))  # noqa: E731
    errors = prediction - y
    denominator = average((y - average(y)) ** 2)
    ordered = np.argsort(np.abs(errors), kind='stable')
    def quantile(q):
        if uniform:
            return float(np.quantile(np.abs(errors), q))
        position = np.searchsorted(np.cumsum(weights[ordered]), weights.sum() * q, side='left')
        return float(np.abs(errors)[ordered[position]])
    return {'MAE_K': average(np.abs(errors)), 'RMSE_K': average(errors ** 2) ** .5,
            'R2': 1 - average(errors ** 2) / denominator if denominator > 0 else None,
            'median_AE_K': quantile(.5),
            'mean_signed_K': average(errors), 'p90_AE_K': quantile(.9),
            'p95_AE_K': quantile(.95), 'p99_AE_K': quantile(.99),
            'maximum_AE_K': float(np.abs(errors).max())}


def masks(frame, config):
    result = {'all': np.ones(len(frame), bool), 'single_measurement': frame.measurement_count == 1, 'repeated_measurement': frame.measurement_count > 1}
    for name in sorted(frame.family.unique()):
        result['family_' + name] = frame.family == name
    for group in sorted(frame.predicted_bin.unique()):
        result[f'predicted_bin_{group}'] = frame.predicted_bin == group
    biggest = frame.groupby('chemical_system').size().rename('n').reset_index().sort_values(['n', 'chemical_system'], ascending=[False, True]).head(config['dominant_system_sensitivity_count']).chemical_system
    result['without_top5_systems'] = ~frame.chemical_system.isin(biggest)
    return result


def selective_effect(frame, reference, config, stratified=False):
    a = orders(frame, 'ensemble_sd', stratified)
    b = orders(frame, reference, stratified)
    w = np.ones(len(frame), int)
    error = frame.error_K.to_numpy()
    wa, wb = retained_weights(a, .5, w), retained_weights(b, .5, w)
    ma, mb = np.average(error, weights=wa), np.average(error, weights=wb)
    codes, systems = pd.factorize(frame.chemical_system, sort=True)
    sizes = np.bincount(codes)
    suppressed = len(systems) < config['minimum_system_blocks'] or sizes.max() / len(frame) > config['maximum_system_fraction']
    values, relative = [], []
    if not suppressed:
        rng = np.random.default_rng(config['bootstrap_seed'])
        for _ in range(config['bootstrap_replicates']):
            multiplicity = np.bincount(rng.integers(len(systems), size=len(systems)), minlength=len(systems))[codes]
            aa, bb = retained_weights(a, .5, multiplicity), retained_weights(b, .5, multiplicity)
            ea, eb = np.average(error, weights=aa), np.average(error, weights=bb)
            values.append(ea - eb)
            relative.append(100 * (ea / eb - 1) if eb else np.nan)
    return {'reference': reference, 'comparison': 'ensemble_sd', 'stratified': stratified, 'compositions': len(frame),
        'systems': len(systems), 'largest_system_compositions': int(sizes.max()), 'retained_ensemble': int(wa.sum()), 'retained_reference': int(wb.sum()),
        'ensemble_MAE_K': ma, 'reference_MAE_K': mb, 'delta_MAE_K': ma - mb, 'relative_delta_pct': 100 * (ma / mb - 1) if mb else None,
        'ci_low_K': float(np.quantile(values, .025)) if values else None, 'ci_high_K': float(np.quantile(values, .975)) if values else None,
        'relative_ci_low_pct': float(np.nanquantile(relative, .025)) if relative else None, 'relative_ci_high_pct': float(np.nanquantile(relative, .975)) if relative else None,
        'interval_suppressed': bool(suppressed), 'replicates': config['bootstrap_replicates'], 'seed': config['bootstrap_seed']}


def paired_point(frame, a, b, config, block_column='chemical_system', graph=False):
    first = np.abs(frame[a].to_numpy() - frame.median_Tc_K.to_numpy())
    second = np.abs(frame[b].to_numpy() - frame.median_Tc_K.to_numpy())
    codes, blocks = pd.factorize(frame[block_column], sort=True)
    sizes = np.bincount(codes)
    minimum = 20 if graph else config['minimum_system_blocks']
    suppressed = len(blocks) < minimum or sizes.max() / len(frame) > config['maximum_system_fraction']
    effects = []
    if not suppressed:
        sums = np.bincount(codes, weights=second - first)
        rng = np.random.default_rng(config['bootstrap_seed'])
        for start in range(0, config['bootstrap_replicates'], 100):
            index = rng.integers(len(blocks), size=(min(100, config['bootstrap_replicates'] - start), len(blocks)))
            effects.extend(sums[index].sum(axis=1) / sizes[index].sum(axis=1))
    delta = second - first
    return {'reference': a, 'comparison': b, 'compositions': len(frame), 'blocks': len(blocks), 'largest_block': int(sizes.max()),
        'delta_MAE_K': float(delta.mean()), 'relative_delta_pct': float(100 * (second.mean() / first.mean() - 1)) if first.mean() else None,
        'ci_low_K': float(np.quantile(effects, .025)) if effects else None, 'ci_high_K': float(np.quantile(effects, .975)) if effects else None,
        'interval_suppressed': bool(suppressed), 'improved_fraction': float((delta < -1e-12).mean()), 'harmed_fraction': float((delta > 1e-12).mean()),
        'tied_fraction': float((np.abs(delta) <= 1e-12).mean()), 'replicates': config['bootstrap_replicates'], 'seed': config['bootstrap_seed']}


def rho(a, b):
    return float(spearmanr(a, b).statistic) if len(a) >= 10 and len(np.unique(a)) > 1 and len(np.unique(b)) > 1 else None


def evaluate_saved(out, outcomes, measurements, config):
    started = time.perf_counter()
    frame = read_predictions(out / 'local/predictions.csv').merge(outcomes[['canonical_id', 'median_Tc_K']], on='canonical_id', validate='one_to_one')
    frame['error_K'] = np.abs(frame.base_K - frame.median_Tc_K)
    source_errors = measurements.merge(frame[['canonical_id', 'base_K']], on='canonical_id', validate='many_to_one').assign(error=lambda f: np.abs(f.base_K - f.Tc_K)).groupby('canonical_id').error.mean()
    frame['measurement_error_K'] = frame.canonical_id.map(source_errors)
    frame.to_csv(out / 'local/evaluated_predictions.csv', index=False)
    methods = [name for name in frame if name.endswith('_K') and name in ['base_K', 'fractions_K', 'dummy_K', 'knn_K', 'ensemble_mean_K', 'pure_strict_K', 'generic_one_K', 'strict_corrected_K', 'generic_corrected_K', 'generic_matched_K']]
    groups = masks(frame, config)
    if 'strict_eligible' in frame:
        groups.update(strict_eligible=frame.strict_eligible.astype(bool), fallback=~frame.strict_eligible.astype(bool))
    metrics, correlations, risks, areas, distances = [], [], [], [], []
    for name, mask in groups.items():
        part = frame.loc[mask].reset_index(drop=True)
        n = len(part)
        for method in methods:
            row = {'method': method, 'subgroup': name, 'compositions': n, 'systems': part.chemical_system.nunique()}
            if n >= 10:
                point = metric(part.median_Tc_K, part[method])
                system_mae = part.assign(ae=np.abs(part[method] - part.median_Tc_K)).groupby('chemical_system').ae.mean().mean()
                metrics.append({**row, 'estimand': 'composition_median_label', 'records': n, **point, 'macro_system_MAE_K': system_mae})
                source = measurements[measurements.canonical_id.isin(part.canonical_id)].merge(part[['canonical_id', method]], on='canonical_id', validate='many_to_one')
                weights = 1 / source.groupby('canonical_id').canonical_id.transform('size')
                metrics.append({**row, 'estimand': 'composition_balanced_measurement', 'records': len(source), **metric(source.Tc_K, source[method], weights)})
        for measure in MEASURES:
            correlations.append({'subgroup': name, 'measure': measure, 'compositions': n, 'systems': part.chemical_system.nunique(),
                'rho_error': rho(part[measure], part.error_K), 'rho_predicted_temperature': rho(part[measure], part.predicted_Tc), 'rho_reported_median_temperature': rho(part[measure], part.median_Tc_K)})
            if n < config['minimum_subgroup_compositions']:
                continue
            ordering = orders(part, measure)
            full = part.error_K.mean()
            values = []
            for coverage in config['risk_coverages']:
                chosen = retained_weights(ordering, coverage, np.ones(n, int)).astype(bool)
                selected = part.loc[chosen]
                error = float(selected.error_K.mean())
                values.append(error)
                random = np.random.default_rng(config['random_seed'])
                random_values = [part.error_K.to_numpy()[random.choice(n, len(selected), replace=False)].mean() for _ in range(config['random_rejection_replicates'])]
                risks.append({'subgroup': name, 'measure': measure, 'requested_coverage': coverage, 'coverage': len(selected) / n,
                    'population_compositions': n, 'retained_compositions': len(selected), 'MAE_K': error, 'full_MAE_K': full, 'normalised_risk': error / full if full else None,
                    'p90_AE_K': selected.error_K.quantile(.9), 'p95_AE_K': selected.error_K.quantile(.95),
                    'measurement_MAE_K': selected.measurement_error_K.mean(), 'mean_predicted_Tc_K': selected.base_K.mean(),
                    'median_predicted_Tc_K': selected.base_K.median(), 'mean_reported_Tc_K': selected.median_Tc_K.mean(),
                    'median_reported_Tc_K': selected.median_Tc_K.median(), 'p10_reported_Tc_K': selected.median_Tc_K.quantile(.1), 'p90_reported_Tc_K': selected.median_Tc_K.quantile(.9),
                    'repeated_fraction': (selected.measurement_count > 1).mean(), 'random_mean_K': np.mean(random_values), 'random_p025_K': np.quantile(random_values, .025), 'random_p975_K': np.quantile(random_values, .975)})
            area = float(np.trapezoid(values, config['risk_coverages']))
            areas.append({'subgroup': name, 'measure': measure, 'compositions': n, 'partial_AURC_K': area, 'normalised_partial_AURC': area / (.8 * full) if full else None})
        if name == 'all':
            for measure in ['fraction_L1', 'robust_RMS']:
                bins = pd.qcut(part[measure], 5, labels=False, duplicates='drop')
                for group, selected in part.groupby(bins):
                    distances.append({'measure': measure, 'quintile': int(group), 'compositions': len(selected),
                        'distance_min': selected[measure].min(), 'distance_max': selected[measure].max(), 'MAE_K': selected.error_K.mean(),
                        'mean_predicted_Tc_K': selected.base_K.mean(), 'mean_reported_median_Tc_K': selected.median_Tc_K.mean()})
    comparisons = []
    for reference in [name for name in MEASURES if name != 'ensemble_sd']:
        comparisons.append({'subgroup': 'all', **selective_effect(frame, reference, config)})
        comparisons.append({'subgroup': 'stratified_all', **selective_effect(frame, reference, config, True)})
    comparisons.append({'subgroup': 'without_top5_systems', **selective_effect(frame.loc[groups['without_top5_systems']].reset_index(drop=True), 'error_scale', config)})
    for measure in MEASURES:
        for coverage in config['risk_coverages']:
            selected = retained_weights(orders(frame, measure, True), coverage, np.ones(len(frame), int)).astype(bool)
            part = frame.loc[selected]
            risks.append({'subgroup': 'stratified_all', 'measure': measure, 'requested_coverage': coverage, 'coverage': selected.mean(), 'population_compositions': len(frame),
                'retained_compositions': len(part), 'MAE_K': part.error_K.mean(), 'full_MAE_K': frame.error_K.mean(), 'normalised_risk': part.error_K.mean() / frame.error_K.mean(),
                'mean_predicted_Tc_K': part.base_K.mean(), 'mean_reported_Tc_K': part.median_Tc_K.mean(), 'measurement_MAE_K': part.measurement_error_K.mean()})
    point_pairs = [{'subgroup': 'all', 'block_kind': 'chemical_system', **paired_point(frame, 'base_K', method, config)} for method in methods if method not in ['base_K', 'strict_corrected_K']]
    if 'strict_eligible' in frame:
        blocks = pd.read_csv(out / 'local/dependence_blocks.csv')
        for subgroup in ['all', 'strict_eligible']:
            part = frame if subgroup == 'all' else frame.loc[frame.strict_eligible].copy()
            for kind in ['chemical_system', 'analogue_graph', 'systems_and_anchors']:
                column = 'chemical_system'
                if kind != column:
                    part[kind] = part.canonical_id.map(blocks[blocks.kind == kind].set_index('canonical_id').block_id)
                    column = kind
                point_pairs.append({'subgroup': subgroup, 'block_kind': kind, **paired_point(part, 'base_K', 'strict_corrected_K', config, column, kind != 'chemical_system')})
                if subgroup == 'strict_eligible':
                    point_pairs.append({'subgroup': subgroup, 'block_kind': kind, **paired_point(part, 'generic_matched_K', 'strict_corrected_K', config, column, kind != 'chemical_system')})
    target_ranges = []
    target_bins = bin_index(frame.median_Tc_K, config['target_diagnostic_edges_K'][1:])
    for group, part in frame.groupby(target_bins):
        if len(part) >= 10:
            target_ranges.append({'target_bin': int(group), 'compositions': len(part), **metric(part.median_Tc_K, part.base_K)})
    tables = {'metrics': pd.DataFrame(metrics), 'correlations': pd.DataFrame(correlations), 'risk_coverage': pd.DataFrame(risks), 'partial_AURC': pd.DataFrame(areas),
        'selective_comparisons': pd.DataFrame(comparisons), 'paired_models': pd.DataFrame(point_pairs), 'distance_quintiles': pd.DataFrame(distances), 'target_ranges': pd.DataFrame(target_ranges)}
    for name, table in tables.items():
        table.to_csv(out / (name + '.csv'), index=False)
    write_json(out / 'statistics_manifest.json', {'runtime_seconds': time.perf_counter() - started, 'configuration': config,
        'tables': list(tables), 'primary_endpoint': config['primary_endpoint'], 'source': 'persisted committed predictions joined to separately authorised outcomes',
        'median_label_estimand_distinct_from_measurement_estimand': True})
    return tables
