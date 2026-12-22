"""analogy development runner and a separate, freeze-gated reserved calibration operation."""

import argparse
import json
import logging
import pickle
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from sklearn.impute import SimpleImputer

from .analogues import match_pairs, training_pairs
from .analogy_matching import (
    anchor_values,
    correction,
    crossfit,
    feasibility,
    select_anchors,
    system_bootstrap_indices,
)
from .analogy_statistics import (
    dependence_blocks,
    masks,
    metrics,
    paired_effect,
    rank_diagnostics,
    residual_summary,
    shared,
)
from .baselines import chemical_metadata, make_model, nonnegative, training_development
from .data import audit_rows, environment, load_official, sha256, write_json
from .domains import SupportScaler, risk_coverage
from .features import load_features
from .generalisation_design import assert_pair_population, ids_hash
from .uncertainty import (
    PredictedGapScale,
    pseudo_calibration,
    summarise_intervals,
)


def historical_hashes(root):
    paths = [root / p for p in ['research/protocol.md', 'research/protocol_generalisation.md',
             'research/audit_CHECKPOINT.md', 'research/baselines_CHECKPOINT.md',
             'research/generalisation_CHECKPOINT.md', 'configs/baselines.json', 'configs/generalisation.json']]
    for directory in ['results/features', 'results/baselines', 'results/generalisation']:
        paths.extend(p for p in (root / directory).rglob('*') if p.is_file() and not any(x in p.parts for x in ['local', 'cache', 'smoke']))
    return {str(p.relative_to(root)): sha256(p) for p in sorted(paths)}


def load_inputs(root, label_roles=('train', 'development')):
    """Mask targets in other roles before auditing/feature loading; never pass them downstream."""
    roles = pd.read_csv(root / 'results/baselines/local/active_roles.csv')
    raw, provenance = load_official(root)
    allowed = set(roles.loc[roles.role.isin(label_roles), 'sample_id'])
    safe = raw.copy()
    safe.loc[[f'mbeg-{i:05d}' not in allowed for i in range(len(safe))], 'gap expt'] = 0.
    rows = audit_rows(safe)
    features = load_features(root, rows)
    definitions = json.loads((root / 'results/features/feature_manifest.json').read_text())['features']
    # Matching receives composition identity only, never dataset targets.
    pairs = match_pairs(rows.drop_duplicates('canonical_id').drop(columns=['gap_eV', 'target_valid']))
    keep = rows.sample_id.isin(allowed)
    return rows.loc[keep].reset_index(drop=True), {k: v[keep.to_numpy()] for k, v in features.items()}, roles, pairs, provenance, definitions


def run_permitted(rows, features, roles, pairs, config, baseline_config, local, smoke=False):
    forbidden = set(roles.loc[roles.role.isin(['test', 'calibration']), 'sample_id'])
    if set(rows.sample_id) & forbidden:
        raise ValueError('Protected labels supplied to analogy development engine')
    permitted = set(roles.loc[roles.role.isin(['train', 'development']), 'sample_id'])
    if set(rows.sample_id) != permitted or rows.sample_id.duplicated().any() or any(len(v) != len(rows) for v in features.values()):
        raise ValueError('Development population or feature alignment mismatch')
    local.mkdir(parents=True, exist_ok=True)
    position = {s: i for i, s in enumerate(rows.sample_id)}
    arrays = lambda frame, rep='magpie_safe': features[rep][[position[s] for s in frame.sample_id]]  # noqa: E731
    predictions, fit_records, fold_parts, oof_parts = [], [], [], []
    selected_links, all_links, gates, residuals, anchor_tables = [], [], [], [], []
    uncertainty_frames, interval_frames, interval_summaries, pseudo_roles = [], [], [], []
    selections, scale_models, model_paths, block_assignments, ensemble_records = {}, {}, {}, [], []
    contexts = {}
    conflicts = set(rows.groupby('canonical_id').gap_eV.agg(lambda x: x.max() - x.min()).loc[lambda x: x > 1e-12].index)

    def fit_base(train, query, name, model_name='xgboost'):
        if set(train.canonical_id) & set(query.canonical_id):
            raise ValueError('Equivalent composition fitting leakage')
        model = make_model(model_name, config['xgboost_parameters'] if model_name == 'xgboost' else {'n_neighbors': 5}, baseline_config)
        started = time.perf_counter()
        model.fit(arrays(train), train.gap_eV)
        raw = model.predict(arrays(query))
        path = local / (name + '.pkl')
        path.write_bytes(pickle.dumps(model, protocol=5))
        model_paths[name] = path.name
        fit_records.append({'name': name, 'model': model_name, 'train_records': len(train), 'query_records': len(query),
                            'train_ids_sha256': ids_hash(train.sample_id), 'query_ids_sha256': ids_hash(query.sample_id),
                            'fit_predict_seconds': time.perf_counter() - started, 'model_sha256': sha256(path)})
        return model, nonnegative(raw), raw

    def save_prediction(frame, values, method, regime, sensitivity, raw=None):
        block = frame.copy()
        block['method'], block['regime'], block['sensitivity'] = method, regime, sensitivity
        block['partition'] = 'development'
        block['predicted_gap_eV'] = values
        block['unclipped_gap_eV'] = values if raw is None else raw
        block['absolute_error_eV'] = np.abs(block.predicted_gap_eV - block.gap_eV)
        predictions.append(block)
        return block

    for regime, assignment in roles.groupby('regime', sort=True):
        original_train, original_dev = training_development(rows, assignment)
        selections[regime] = {}
        for sensitivity in ['primary', 'exclude_conflicts']:
            train = original_train if sensitivity == 'primary' else original_train[~original_train.canonical_id.isin(conflicts)].copy()
            dev = original_dev if sensitivity == 'primary' else original_dev[~original_dev.canonical_id.isin(conflicts)].copy()
            context = f'{regime}__{sensitivity}'
            logging.info('analogy %s: %d training / %d development', context, len(train), len(dev))
            base_model, base, raw = fit_base(train, dev, context + '__base')
            oof, lineage, oof_fits = crossfit(train, arrays(train), baseline_config, config, forbidden)
            oof['regime'], oof['sensitivity'] = regime, sensitivity
            lineage['regime'], lineage['sensitivity'] = regime, sensitivity
            oof_parts.append(oof)
            fold_parts.append(lineage)
            fit_records.extend({'name': context + f'__oof_{f["fold"]}', 'model': 'xgboost', **f} for f in oof_fits)
            gate = feasibility(train, pairs, config)
            gate['regime'], gate['sensitivity'] = regime, sensitivity
            gates.append(gate)
            values = anchor_values(train, oof)
            values = values.reset_index()
            values['regime'], values['sensitivity'] = regime, sensitivity
            anchor_tables.append(values)
            links, candidates, scaling = select_anchors(train, dev, arrays(train), arrays(dev), arrays(train, 'fractions'), arrays(dev, 'fractions'), pairs, config['scale_floor_fraction'])
            write_json(local / (context + '__anchor_scaling.json'), scaling)
            for frame in [links, candidates]:
                frame['regime'], frame['sensitivity'] = regime, sensitivity
            selected_links.append(links)
            all_links.append(candidates)
            metadata = chemical_metadata(dev, train, pairs)
            metadata['base_eV'] = base
            strict = links[links.kind == 'strict'].set_index('query_id')
            generic = links[links.kind == 'generic'].set_index('query_id')
            by_anchor = values.set_index('canonical_id')
            sa, ga = metadata.canonical_id.map(strict.anchor_id), metadata.canonical_id.map(generic.anchor_id)
            metadata['strict_anchor_id'], metadata['generic_anchor_id'] = sa, ga
            metadata['strict_anchor_count'] = metadata.canonical_id.map(strict.anchor_count).fillna(0).astype(int)
            if not metadata.strict_analogue.eq(sa.notna()).all():
                raise ValueError('Strict eligibility mismatch')
            base_block = save_prediction(metadata, base, 'base_xgboost', regime, sensitivity, raw)
            pure = sa.map(by_anchor.anchor_gap_eV).fillna(float(train.gap_eV.median())).to_numpy()
            save_prediction(metadata, nonnegative(pure), 'pure_strict', regime, sensitivity)
            save_prediction(metadata, nonnegative(ga.map(by_anchor.anchor_gap_eV)), 'generic_one', regime, sensitivity)
            _, knn, knn_raw = fit_base(train, dev, context + '__knn', 'knn')
            save_prediction(metadata, knn, 'historical_knn', regime, sensitivity, knn_raw)
            sr, gr = sa.map(by_anchor.anchor_residual_eV).to_numpy(), ga.map(by_anchor.anchor_residual_eV).to_numpy()
            eligible = metadata.strict_analogue.to_numpy()
            alpha_scores = []
            for kind, residual in [('strict', sr), ('generic', gr)]:
                for alpha in (config['correction_strengths'] if sensitivity == 'primary' else [selections[regime][kind + '_alpha']]):
                    predicted = correction(base, residual, alpha)
                    if sensitivity == 'primary':
                        save_prediction(metadata, predicted, f'{kind}_alpha_{alpha:g}', regime, sensitivity)
                    eligible_errors = pd.DataFrame({'canonical_id': metadata.canonical_id[eligible],
                                                    'error': np.abs(predicted[eligible] - metadata.gap_eV.to_numpy()[eligible])})
                    score = float(eligible_errors.groupby('canonical_id').error.mean().mean())
                    alpha_scores.append({'kind': kind, 'alpha': alpha, 'eligible_composition_mae_eV': score})
                if sensitivity == 'primary':
                    selected = min((r for r in alpha_scores if r['kind'] == kind), key=lambda r: (r['eligible_composition_mae_eV'], r['alpha']))['alpha']
                    selections[regime][kind + '_alpha'] = selected
                alpha = selections[regime][kind + '_alpha']
                save_prediction(metadata, correction(base, residual, alpha), kind + '_selected', regime, sensitivity)
                if kind == 'generic':
                    masked = np.where(eligible, correction(base, residual, alpha), base)
                    save_prediction(metadata, masked, 'generic_eligible_masked', regime, sensitivity)
            if sensitivity == 'primary':
                selections[regime]['grid_scores'] = alpha_scores
            for kind, combine in [('analogue_graph', False), ('systems_and_anchors', True)]:
                blocks = dependence_blocks(train, dev, pairs, links, combine)
                block_assignments.extend({'regime': regime, 'sensitivity': sensitivity, 'kind': kind,
                                          'canonical_id': identity, 'block_id': block} for identity, block in blocks.items())
            contexts[(regime, sensitivity)] = {'train': train, 'query': metadata}
            if sensitivity == 'primary':
                # Descriptive residual relationships, not simulated-query correction evaluation.
                retained = training_pairs(pairs, set(train.canonical_id))
                strict_pairs, summary = residual_summary(retained, oof)
                summary['regime'], summary['kind'] = regime, 'strict'
                residuals.append(summary)
                strict_pairs.to_csv(local / (context + '__strict_residual_pairs.csv'), index=False)
                unique = train.drop_duplicates('canonical_id').sort_values('canonical_id')
                xx = arrays(unique)
                xx = SimpleImputer(strategy='median', keep_empty_features=True).fit_transform(xx)
                scale = SupportScaler(robust=True, floor_fraction=config['scale_floor_fraction']).fit(xx)
                matrix = cdist(scale.transform(xx), scale.transform(xx))
                np.fill_diagonal(matrix, np.inf)
                fraction = cdist(arrays(unique, 'fractions'), arrays(unique, 'fractions'), metric='cityblock')
                ids = unique.canonical_id.to_numpy()
                edges = set()
                for i in range(len(ids)):
                    j = min(range(len(ids)), key=lambda j, i=i: (matrix[i, j], fraction[i, j], ids[j]))
                    edges.add(tuple(sorted([ids[i], ids[j]])))
                generic_edges = pd.DataFrame(sorted(edges), columns=['id_a', 'id_b']).assign(substitution='generic')
                generic_pairs, summary = residual_summary(generic_edges, oof)
                summary['regime'], summary['kind'] = regime, 'generic'
                residuals.append(summary)
                generic_pairs.to_csv(local / (context + '__generic_residual_pairs.csv'), index=False)
                scale_model = PredictedGapScale(config['predicted_gap_bin_edges_eV'], config['minimum_error_bin_compositions'], config['uncertainty_floor_eV']).fit(oof)
                scale_models[regime] = scale_model
                write_json(local / (context + '__error_bins.json'), {'bins': scale_model.bins_, 'global_scale_eV': scale_model.global_scale_})
                ensemble = []
                for seed in config['ensemble_seeds']:
                    indices, draw = system_bootstrap_indices(train, seed)
                    sampled = train.iloc[indices]
                    _, member, _ = fit_base(sampled, dev, context + f'__ensemble_{seed}')
                    ensemble.append(member)
                    line = sampled[['sample_id', 'canonical_id', 'chemical_system']].copy()
                    line['seed'], line['regime'] = seed, regime
                    ensemble_records.append(line)
                    write_json(local / (context + f'__draw_{seed}.json'), {'systems': draw.tolist(), 'seed': seed})
                members = np.asarray(ensemble)
                np.save(local / (context + '__ensemble_predictions.npy'), members, allow_pickle=False)
                mean, dispersion = members.mean(axis=0), members.std(axis=0, ddof=1)
                save_prediction(metadata, mean, 'ensemble_mean', regime, sensitivity)
                uncertainty = base_block.copy()
                uncertainty['constant_scale'] = 1.
                uncertainty['ensemble_sd'] = dispersion
                uncertainty['ensemble_scale'] = np.maximum(config['uncertainty_floor_eV'], dispersion)
                uncertainty['predicted_gap_scale'] = scale_model.predict(base)
                uncertainty['predicted_gap_proxy'] = base
                uncertainty['fraction_distance'] = cdist(arrays(dev, 'fractions'), arrays(train.drop_duplicates('canonical_id'), 'fractions'), metric='cityblock').min(axis=1)
                uncertainty['robust_distance'] = metadata.canonical_id.map(generic.distance).to_numpy()
                uncertainty_frames.append(uncertainty)
                interval, summaries, assignments = pseudo_calibration(uncertainty, config, ['constant_scale', 'ensemble_scale', 'predicted_gap_scale'])
                for frame in [interval, summaries, assignments]:
                    frame['regime'] = regime
                interval_frames.append(interval)
                interval_summaries.append(summaries)
                pseudo_roles.append(assignments)
    prediction_frame = pd.concat(predictions, ignore_index=True)
    if set(prediction_frame.sample_id) & forbidden or prediction_frame.duplicated(['regime', 'sensitivity', 'method', 'sample_id']).any():
        raise ValueError('Forbidden/duplicate analogy prediction lineage')
    prediction_frame.to_csv(local / 'predictions.csv', index=False)
    pd.concat(oof_parts, ignore_index=True).to_csv(local / 'oof_predictions.csv', index=False)
    pd.concat(fold_parts, ignore_index=True).to_csv(local / 'oof_lineage.csv', index=False)
    pd.concat(selected_links, ignore_index=True).to_csv(local / 'selected_anchors.csv', index=False)
    pd.concat(all_links, ignore_index=True).to_csv(local / 'eligible_anchors.csv', index=False)
    pd.concat(anchor_tables, ignore_index=True).to_csv(local / 'anchor_values.csv', index=False)
    pd.DataFrame(block_assignments).to_csv(local / 'dependence_blocks.csv', index=False)
    pd.concat(ensemble_records, ignore_index=True).to_csv(local / 'ensemble_lineage.csv', index=False)
    pd.concat(uncertainty_frames, ignore_index=True).to_csv(local / 'uncertainty_features.csv', index=False)
    pd.concat(interval_frames, ignore_index=True).to_csv(local / 'pseudo_intervals.csv', index=False)
    pd.concat(pseudo_roles, ignore_index=True).to_csv(local / 'pseudo_roles.csv', index=False)
    # Aggregate only persisted numerical predictions, including interval outcomes.
    tables = aggregate(local, config)
    tables.update(delta_feasibility=pd.concat(gates, ignore_index=True), residual_structure=pd.concat(residuals, ignore_index=True),
                  interval_assessment=summarise_intervals(pd.read_csv(local / 'pseudo_intervals.csv')))
    coverage = []
    for (regime, sensitivity), context in contexts.items():
        query = context['query'].drop_duplicates('canonical_id')
        eligible = query[query.strict_analogue]
        coverage.append({'regime': regime, 'sensitivity': sensitivity, 'query_compositions': len(query), 'eligible_compositions': len(eligible),
                         'coverage': len(eligible) / len(query), 'mean_anchors_eligible': eligible.strict_anchor_count.mean(),
                         'maximum_anchors': eligible.strict_anchor_count.max(), 'train_compositions': context['train'].canonical_id.nunique()})
    tables['anchor_coverage'] = pd.DataFrame(coverage)
    return tables, selections, fit_records, model_paths


def aggregate(local, config):
    predictions = pd.read_csv(local / 'predictions.csv')
    blocks = pd.read_csv(local / 'dependence_blocks.csv')
    metric_table = metrics(predictions)
    comparisons, substitution = [], []
    for (regime, sensitivity), block in predictions.groupby(['regime', 'sensitivity']):
        by_method = dict(tuple(block.groupby('method')))
        base = by_method['base_xgboost']
        pairs = [('base_xgboost', method) for method in by_method if method != 'base_xgboost']
        pairs += [('pure_strict', 'generic_one'), ('strict_selected', 'generic_eligible_masked'), ('strict_selected', 'generic_selected')]
        for a_name, b_name in pairs:
            a, b = by_method[a_name], by_method[b_name]
            subgroups = masks(a)
            for subgroup in ['all', 'strict_eligible', 'fallback', 'eligible_positive', 'eligible_zero']:
                aa = a.loc[subgroups[subgroup]]
                bb = b[b.sample_id.isin(aa.sample_id)]
                kinds = ['chemical_system']
                if b_name in ['pure_strict', 'generic_one', 'strict_selected', 'generic_selected', 'generic_eligible_masked'] and subgroup in ['all', 'strict_eligible']:
                    kinds += ['analogue_graph', 'systems_and_anchors']
                for kind in kinds:
                    assignment = None
                    if kind != 'chemical_system':
                        assignment = blocks[(blocks.regime == regime) & (blocks.sensitivity == sensitivity) & (blocks.kind == kind)].set_index('canonical_id').block_id.to_dict()
                    for result in paired_effect(aa, bb, config, assignment):
                        comparisons.append({'regime': regime, 'sensitivity': sensitivity, 'reference': a_name, 'comparison': b_name,
                                            'subgroup': subgroup, 'block_kind': kind, **result})
        links = pd.read_csv(local / 'selected_anchors.csv')
        strict = links[(links.regime == regime) & (links.sensitivity == sensitivity) & (links.kind == 'strict')].set_index('query_id')
        for name in ['base_xgboost', 'pure_strict', 'generic_one', 'strict_selected', 'generic_eligible_masked']:
            working = by_method[name].copy()
            working['substitution'] = working.canonical_id.map(strict.substitution)
            for sub, part in working.groupby('substitution'):
                units = part.assign(error=np.abs(part.predicted_gap_eV - part.gap_eV)).groupby('canonical_id').error.mean()
                substitution.append({'regime': regime, 'sensitivity': sensitivity, 'method': name, 'substitution': sub,
                                     'records': len(part), 'compositions': len(units), 'mae_eV': units.mean()})
        assert_pair_population(base, by_method['pure_strict'])
    uncertainty = pd.read_csv(local / 'uncertainty_features.csv')
    measures = ['constant_scale', 'fraction_distance', 'robust_distance', 'ensemble_sd', 'predicted_gap_scale', 'predicted_gap_proxy']
    correlations = rank_diagnostics(uncertainty, measures)
    risk_frames = []
    for measure in measures:
        frame = uncertainty.copy()
        frame['experiment'], frame['measure'], frame['distance'] = frame.regime, measure, frame[measure]
        risk_frames.append(frame)
    risk = risk_coverage(pd.concat(risk_frames), config['risk_coverages'], config['random_rejection_seed'], config['random_rejection_replicates'])
    within = []
    for _regime, block in uncertainty.groupby('regime'):
        index = np.searchsorted(config['predicted_gap_bin_edges_eV'][1:], block.predicted_gap_eV, side='right')
        for group in np.unique(index):
            sub = block.loc[index == group]
            table = rank_diagnostics(sub, measures)
            table['predicted_bin'] = int(group)
            within.append(table)
    return {'metrics': metric_table, 'paired': pd.DataFrame(comparisons), 'substitution_results': pd.DataFrame(substitution),
            'uncertainty_correlations': correlations, 'risk_coverage': risk, 'within_predicted_bins': pd.concat(within, ignore_index=True)}


def select_adaptive(out, config):
    intervals = pd.read_csv(out / 'interval_assessment.csv')
    all_intervals = intervals[intervals.subgroup == 'all']
    correlations = pd.read_csv(out / 'uncertainty_correlations.csv')
    risk = pd.read_csv(out / 'risk_coverage.csv')
    policy = config['adaptive_acceptance']
    decisions = []
    for candidate, ranking in [('predicted_gap_scale', 'predicted_gap_scale'), ('ensemble_scale', 'ensemble_sd')]:
        failures, ratios = [], []
        for regime in ['chemical_system', 'random_composition']:
            rho = correlations[(correlations.regime == regime) & (correlations.measure == ranking) & (correlations.subgroup == 'all')].spearman.iloc[0]
            if pd.isna(rho) or rho < policy['minimum_all_population_spearman']:
                failures.append(regime + ':rank_correlation')
            half = risk[(risk.experiment == regime) & (risk.measure == ranking) & (risk.requested_coverage == .5)].iloc[0]
            full = risk[(risk.experiment == regime) & (risk.measure == ranking) & (risk.requested_coverage == 1)].iloc[0]
            if half.mae_eV >= full.mae_eV:
                failures.append(regime + ':half_risk')
            per = all_intervals[(all_intervals.regime == regime) & (all_intervals.measure == candidate)].groupby('level').agg(coverage=('composition_coverage', 'mean'), width=('mean_width_eV', 'mean'))
            const = all_intervals[(all_intervals.regime == regime) & (all_intervals.measure == 'constant_scale')].groupby('level').mean(numeric_only=True)
            ratio = per.loc[.9, 'width'] / const.loc[.9, 'mean_width_eV']
            ratios.append(float(ratio))
            if ratio > policy['maximum_90_width_ratio_each_workflow']:
                failures.append(regime + ':90_width')
            if any(per.loc[level, 'coverage'] < level - policy['maximum_mean_coverage_deficit'] for level in config['nominal_levels']):
                failures.append(regime + ':coverage_deficit')
        decisions.append({'candidate': candidate, 'accepted': not failures, 'failed_criteria': failures, 'mean_90_width_ratio': float(np.mean(ratios))})
    accepted = [item for item in decisions if item['accepted']]
    selected = min(accepted, key=lambda item: (item['mean_90_width_ratio'], item['candidate'] != 'predicted_gap_scale'))['candidate'] if accepted else None
    return {'selected_adaptive_scale': selected, 'candidate_assessments': decisions, 'selected_using': 'development_only'}


def run(root, smoke=False, output_dir=None):
    started = time.perf_counter()
    out = output_dir or root / 'results/analogy' / ('smoke' if smoke else '')
    local = out / 'local'
    local.mkdir(parents=True, exist_ok=True)
    config = json.loads((root / 'configs/analogy.json').read_text())
    baseline = json.loads((root / 'configs/baselines.json').read_text())
    rows, features, roles, pairs, provenance, _ = load_inputs(root)
    history = historical_hashes(root)
    inputs = {'config_sha256': sha256(root / 'configs/analogy.json'), 'protocol_sha256': sha256(root / 'research/protocol_analogy.md'),
              'roles_sha256': sha256(root / 'results/baselines/local/active_roles.csv'), 'raw_sha256': provenance['sha256'],
              'feature_hashes': json.loads((root / 'results/features/quality.json').read_text())['cache_sha256'], 'historical_outputs': history}
    path = out / 'freeze.json'
    if path.exists():
        freeze = json.loads(path.read_text())
        if freeze['inputs'] != inputs:
            raise ValueError('Frozen analogy scientific inputs changed')
    else:
        write_json(path, {'inputs': inputs, 'frozen_at_utc': datetime.now(timezone.utc).isoformat(), 'smoke': smoke})
    if smoke:
        baseline['fixed_parameters']['xgboost']['n_estimators'] = 5
        config['ensemble_seeds'] = config['ensemble_seeds'][:3]
        config['bootstrap_replicates'] = 30
        config['random_rejection_replicates'] = 10
    tables, selections, fits, models = run_permitted(rows, features, roles, pairs, config, baseline, local, smoke)
    for name, table in tables.items():
        shared(table).to_csv(out / (name + '.csv'), index=False)
    write_json(out / 'selection.json', {'correction': selections, 'uncertainty': select_adaptive(out, config)})
    write_json(out / 'fits.json', {'fits': fits, 'saved_models': models})
    if history != historical_hashes(root):
        raise ValueError('Historical outputs changed during analogy')
    env = environment()
    env['packages']['xgboost'] = version('xgboost')
    write_json(out / 'manifest.json', {'inputs': inputs, 'configuration': config, 'environment': env,
               'baseline_fixed_parameters': baseline['fixed_parameters']['xgboost'], 'runtime_seconds': time.perf_counter() - started,
               'fit_count': len(fits), 'fit_predict_seconds': sum(f['fit_predict_seconds'] for f in fits),
               'prediction_rows': len(pd.read_csv(local / 'predictions.csv')), 'smoke': smoke,
               'calibration_used': False, 'test_predictions_generated': False, 'historical_outputs_preserved': True,
               'code_sha256': {str(p.relative_to(root)): sha256(p) for p in sorted((root / 'src').rglob('*.py'))},
               'aggregate_sha256': {name: sha256(out / name) for name in [*[key + '.csv' for key in tables], 'selection.json', 'fits.json', 'freeze.json']},
               'local_sha256': {p.name: sha256(p) for p in sorted(local.iterdir()) if p.is_file()}})
    return out


def verify(root, out):
    manifest = json.loads((out / 'manifest.json').read_text())
    if historical_hashes(root) != manifest['inputs']['historical_outputs']:
        raise ValueError('Historical M1–generalisation evidence changed')
    for name, digest in manifest['aggregate_sha256'].items():
        if sha256(out / name) != digest:
            raise ValueError(f'analogy aggregate changed: {name}')
    for name, digest in manifest['local_sha256'].items():
        if sha256(out / 'local' / name) != digest:
            raise ValueError(f'analogy local output changed: {name}')
    predictions = pd.read_csv(out / 'local/predictions.csv')
    pd.testing.assert_frame_equal(shared(metrics(predictions)), pd.read_csv(out / 'metrics.csv'), rtol=1e-12, atol=1e-12)
    roles = pd.read_csv(root / 'results/baselines/local/active_roles.csv')
    joined = predictions.merge(roles[['sample_id', 'regime', 'role']], on=['sample_id', 'regime'], validate='many_to_one')
    if not joined.role.eq('development').all():
        raise ValueError('Protected analogy prediction in development results')
    np.testing.assert_allclose(predictions.absolute_error_eV, np.abs(predictions.predicted_gap_eV - predictions.gap_eV), rtol=1e-12, atol=1e-12)
    return {'prediction_rows': len(predictions), 'metrics_recomputed': True, 'protected_development_predictions': 0,
            'historical_outputs_preserved': True, 'hashes_verified': True}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['run', 'smoke', 'verify'])
    args = parser.parse_args()
    root = Path.cwd()
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    print(verify(root, root / 'results/analogy') if args.command == 'verify' else run(root, smoke=args.command == 'smoke'))


if __name__ == '__main__':
    main()
