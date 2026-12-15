"""generalisation CPU experiments. Protected labels never enter run_permitted."""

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
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline

from .analogues import graph_summary, training_pairs
from .baselines import chemical_metadata, make_model, nonnegative, training_development
from .data import audit_rows, environment, load_official, sha256, write_json
from .domains import SupportScaler, distances, risk_coverage, summarise_distances
from .features import load_features
from .generalisation_design import descriptor_variants, element_mask, ids_hash, matched_control
from .generalisation_statistics import metrics, paired_bootstrap, shareable


def history_hashes(root):
    paths = [root / 'research/protocol.md', root / 'configs/baselines.json',
             root / 'research/audit_CHECKPOINT.md', root / 'research/baselines_CHECKPOINT.md']
    paths += [p for directory in ('results/baselines', 'results/features')
              for p in (root / directory).rglob('*') if p.is_file()
              and 'local' not in p.parts and 'smoke' not in p.parts and 'cache' not in p.parts]
    return {str(p.relative_to(root)): sha256(p) for p in sorted(paths)}


def permitted_inputs(rows, features, roles):
    protected = set(roles.loc[roles.role.isin(['calibration', 'test']), 'sample_id'])
    mask = ~rows.sample_id.isin(protected)
    return rows.loc[mask].reset_index(drop=True), {k: v[mask.to_numpy()] for k, v in features.items()}


def run_permitted(rows, features, roles, pairs, definitions, config, baseline_config, original,
                  local: Path, smoke=False):
    """Only unlocked targets supplied; all partitions designed from identity/features."""
    local.mkdir(parents=True, exist_ok=True)
    forbidden = set(roles.loc[roles.role.isin(['calibration', 'test']), 'sample_id'])
    if set(rows.sample_id) & forbidden:
        raise ValueError('Protected labels passed to generalisation')
    if rows.sample_id.duplicated().any() or any(len(x) != len(rows) for x in features.values()):
        raise ValueError('Feature/sample alignment mismatch')
    allowed = set(roles.loc[roles.role.isin(['train', 'development']), 'sample_id'])
    if set(rows.sample_id) != allowed:
        raise ValueError('Incomplete or unknown unlocked population')
    if set(original.sample_id) & forbidden:
        raise ValueError('Protected historical prediction')
    variants = descriptor_variants(definitions, config['supplementary_electronic_ablation'])
    positions = {s: i for i, s in enumerate(rows.sample_id)}
    output, fits, partitions, supports, comparisons, distance_blocks = [], [], [], [], [], []
    scaler_diagnostics, analogue_summaries, links = {}, [], []
    predictions_by_name = {}
    train_by_name = {}
    arrays = lambda frame, rep: features[rep][[positions[s] for s in frame.sample_id]]  # noqa: E731

    def fit(experiment, train, query, regime, family, variant, rep, spec=None, ridge=False):
        if set(train.sample_id) & set(query.sample_id):
            raise ValueError('Train/evaluation source leakage')
        if set(train.canonical_id) & set(query.canonical_id):
            raise ValueError('Train/evaluation canonical leakage')
        assignment = roles[roles.regime == regime]
        if not set(train.sample_id) <= set(assignment.loc[assignment.role == 'train', 'sample_id']):
            raise ValueError('Ineligible training partition')
        if not set(query.sample_id) <= set(assignment.loc[assignment.role == 'development', 'sample_id']):
            raise ValueError('Ineligible evaluation partition')
        model = (Pipeline([('imputer', SimpleImputer(strategy='median', add_indicator=True, keep_empty_features=True)),
                           ('scaler', SupportScaler(floor_fraction=config['scale_floor_fraction'])),
                           ('model', Ridge(**config['ridge_parameters']))]) if ridge
                 else make_model('xgboost', config['xgboost_parameters'], baseline_config))
        spec = spec or variants[rep]
        x_train, x_query = arrays(train, spec['source'])[:, spec['indices']], arrays(query, spec['source'])[:, spec['indices']]
        started = time.perf_counter()
        model.fit(x_train, train.gap_eV)
        seconds = time.perf_counter() - started
        raw = model.predict(x_query)
        block = chemical_metadata(query, train, pairs)
        block['experiment'], block['regime'], block['family'] = experiment, regime, family
        block['variant'], block['representation'] = variant, rep
        block['partition'] = 'development'
        block['predicted_gap_eV'], block['unclipped_gap_eV'] = nonnegative(raw), raw
        block['absolute_error_eV'] = np.abs(block.predicted_gap_eV - block.gap_eV)
        output.append(block)
        predictions_by_name[experiment], train_by_name[experiment] = block, train
        fits.append({'experiment': experiment, 'model': 'ridge_support_floor' if ridge else 'xgboost',
                     'parameters': {k: ('NaN' if isinstance(v, float) and np.isnan(v) else v)
                                    for k, v in model.named_steps['model'].get_params().items()}, 'fit_seconds': seconds,
                     'train_records': len(train), 'train_compositions': train.canonical_id.nunique(),
                     'query_records': len(query), 'query_compositions': query.canonical_id.nunique(),
                     'train_ids_sha256': ids_hash(train.sample_id), 'query_ids_sha256': ids_hash(query.sample_id),
                     'retained_features': spec['retained']})
        for role, frame in [('train', train), ('development', query)]:
            part = frame[['sample_id', 'canonical_id', 'chemical_system']].copy()
            part['experiment'], part['role'] = experiment, role
            partitions.append(part)
        train_fraction, query_fraction = arrays(train, 'fractions'), arrays(query, 'fractions')
        train_elements = set(np.flatnonzero(train_fraction.sum(axis=0) > 0))
        query_elements = set(np.flatnonzero(query_fraction.sum(axis=0) > 0))
        supports.append({'experiment': experiment, 'regime': regime, 'family': family, 'variant': variant,
                         'representation': rep, 'train_records': len(train), 'train_compositions': train.canonical_id.nunique(),
                         'train_systems': train.chemical_system.nunique(), 'query_records': len(query),
                         'query_compositions': query.canonical_id.nunique(), 'query_systems': query.chemical_system.nunique(),
                         'seen_query_compositions': block.loc[block.seen_system, 'canonical_id'].nunique(),
                         'train_elements': len(train_elements), 'unseen_query_elements': len(query_elements - train_elements),
                         'train_target_mean_eV': train.gap_eV.mean(), 'train_target_median_eV': train.gap_eV.median(),
                         'train_zero_fraction': (train.gap_eV == 0).mean(),
                         'query_target_mean_eV': query.gap_eV.mean(), 'query_zero_fraction': (query.gap_eV == 0).mean(),
                         'removed_train_records': int((assignment.role == 'train').sum() - len(train)),
                         'removed_train_compositions': rows.loc[rows.sample_id.isin(assignment.loc[assignment.role == 'train', 'sample_id']), 'canonical_id'].nunique() - train.canonical_id.nunique(),
                         'training_element_Z': ';'.join(str(z + 1) for z in sorted(train_elements))})
        if family.startswith('element_'):
            held_symbol = family.removeprefix('element_')
            supports[-1]['held_element_train_records'] = int(element_mask(train_fraction, held_symbol).sum())
            supports[-1]['held_element_train_compositions'] = train.loc[element_mask(train_fraction, held_symbol), 'canonical_id'].nunique()
        logging.info('%s: %d train / %d development; %.3fs', experiment, len(train), len(query), seconds)
        if ridge or (family == 'ablation' and variant == 'magpie_safe'):
            path = local / f'{experiment}.pkl'
            path.write_bytes(pickle.dumps(model, protocol=5))
            fits[-1]['model_sha256'] = sha256(path)
        if ridge:
            s = model.named_steps['scaler']
            scaler_diagnostics[experiment] = {'centre': s.center_.tolist(), 'scale': s.scale_.tolist(),
                                               'floor': s.floor_.tolist(), 'std': s.std_.tolist(),
                                               'floored_features': np.flatnonzero(s.floored_).tolist(),
                                               'feature_names': spec['retained']}
        return block

    def pair(a, b, family, subgroups=False):
        comparisons.append({'reference': a, 'comparison': b, 'family': family, 'subgroups': subgroups})

    def analyse_domain(experiment):
        query = predictions_by_name[experiment]
        train = train_by_name[experiment].drop_duplicates('canonical_id')
        d, diagnostics = distances(arrays(train, 'fractions'), arrays(query, 'fractions'),
                                    arrays(train, 'magpie_safe'), arrays(query, 'magpie_safe'),
                                    ks=config['distance_neighbours'], floor=config['scale_floor_fraction'])
        scaler_diagnostics[experiment + '_distances'] = diagnostics
        for measure, values in d.items():
            block = query.copy()
            block['measure'], block['distance'] = measure, values
            distance_blocks.append(block)

    def prepare_analogy(experiment):
        query, train = predictions_by_name[experiment], train_by_name[experiment]
        train_ids, query_ids = set(train.canonical_id), set(query.canonical_id)
        edges = training_pairs(pairs, train_ids)
        eligible = pd.concat([
            pairs.loc[pairs.id_a.isin(query_ids) & pairs.id_b.isin(train_ids), ['id_a', 'id_b', 'substitution']].rename(columns={'id_a': 'query_id', 'id_b': 'anchor_id'}),
            pairs.loc[pairs.id_b.isin(query_ids) & pairs.id_a.isin(train_ids), ['id_b', 'id_a', 'substitution']].rename(columns={'id_b': 'query_id', 'id_a': 'anchor_id'})], ignore_index=True)
        eligible['experiment'] = experiment
        # Distances and deterministic anchor order use only training/query composition features.
        if len(eligible):
            train_unique = train.drop_duplicates('canonical_id')
            query_unique = query.drop_duplicates('canonical_id')
            a, b = arrays(train_unique, 'magpie_safe'), arrays(query_unique, 'magpie_safe')
            scaler = SupportScaler(robust=True, floor_fraction=config['scale_floor_fraction']).fit(a)
            ap = dict(zip(train_unique.canonical_id, scaler.transform(a), strict=True))
            bp = dict(zip(query_unique.canonical_id, scaler.transform(b), strict=True))
            af = dict(zip(train_unique.canonical_id, arrays(train_unique, 'fractions'), strict=True))
            bf = dict(zip(query_unique.canonical_id, arrays(query_unique, 'fractions'), strict=True))
            eligible['robust_rms_distance'] = [np.linalg.norm(bp[r.query_id] - ap[r.anchor_id]) / np.sqrt(a.shape[1]) for r in eligible.itertuples()]
            eligible['fraction_l1_distance'] = [np.abs(bf[r.query_id] - af[r.anchor_id]).sum() for r in eligible.itertuples()]
            eligible = eligible.sort_values(['query_id', 'robust_rms_distance', 'fraction_l1_distance', 'anchor_id'])
            eligible['selection_rank'] = eligible.groupby('query_id').cumcount() + 1
        links.append(eligible)
        summary = graph_summary(edges)
        analogue_summaries.append({'experiment': experiment, 'query_compositions': len(query_ids),
                                    'eligible_queries': eligible.query_id.nunique(), 'anchors': eligible.anchor_id.nunique(),
                                    'query_anchor_edges': len(eligible), 'substitution_types': eligible.substitution.nunique(),
                                    'shared_anchors': int((eligible.groupby('anchor_id').query_id.nunique() > 1).sum()),
                                    **{f'training_{k}': v for k, v in summary.items() if k != 'component_sizes'}})
        # Only identity-based training edges, for future grouped OOF eligibility.
        edges.assign(experiment=experiment).to_csv(local / f'{experiment}_training_edges.csv', index=False)

    for regime, assignment in roles.groupby('regime', sort=True):
        train, dev = training_development(rows, assignment)
        for name, spec in variants.items():
            fit(f'{regime}__ablation__{name}', train, dev, regime, 'ablation', name,
                name if name in ('fractions', 'combined') else 'magpie_safe', spec=spec)
        ref = f'{regime}__ablation__magpie_safe'
        for name in variants:
            if name != 'magpie_safe':
                pair(ref, f'{regime}__ablation__{name}', 'ablation', subgroups=True)
        if not smoke:
            for rep in ('fractions', 'magpie_safe', 'combined'):
                old = original[(original.regime == regime) & (original.model == 'xgboost') &
                               (original.representation == rep) & (original.sensitivity == 'primary')].sort_values('sample_id')
                new = predictions_by_name[f'{regime}__ablation__{rep}'].sort_values('sample_id')
                from .generalisation_design import assert_pair_population
                assert_pair_population(old, new)
                np.testing.assert_allclose(old.predicted_gap_eV, new.predicted_gap_eV, rtol=1e-12, atol=1e-12)
        analyse_domain(ref)
        prepare_analogy(ref)
        robust = f'{regime}__ridge__support_floor'
        fit(robust, train, dev, regime, 'ridge', 'support_floor', 'combined', ridge=True)
        old = original[(original.regime == regime) & (original.model == 'ridge') &
                       (original.representation == 'combined') & (original.sensitivity == 'primary')].copy()
        old['experiment'], old['family'], old['variant'] = f'{regime}__ridge__original', 'ridge', 'original'
        output.append(old)
        predictions_by_name[old.experiment.iloc[0]] = old
        pair(old.experiment.iloc[0], robust, 'ridge')
        pair(ref, robust, 'ridge')
        for element in config['element_holdouts']:
            query = dev.loc[element_mask(arrays(dev, 'fractions'), element)]
            held = element_mask(arrays(train, 'fractions'), element)
            excluded = train.loc[~held]
            controls = {f'control_{seed}': matched_control(train, excluded, seed, held_ids=set(train.loc[held, 'canonical_id']))
                        for seed in config['control_seeds']}
            if element_mask(arrays(excluded, 'fractions'), element).any():
                raise ValueError('Element holdout leakage')
            for rep in config['element_representations']:
                prefix = f'{regime}__element_{element}__{rep}__'
                for condition, fit_train in {'inclusive': train, 'excluded': excluded, **controls}.items():
                    fit(prefix + condition, fit_train, query, regime, f'element_{element}', condition, rep)
                pair(prefix + 'inclusive', prefix + 'excluded', f'element_{element}')
                for condition in controls:
                    pair(prefix + 'inclusive', prefix + condition, f'element_{element}')
                    pair(prefix + condition, prefix + 'excluded', f'element_{element}')
                if rep == 'magpie_safe':
                    analyse_domain(prefix + 'excluded')
                    prepare_analogy(prefix + 'excluded')
            for condition in ['inclusive', 'excluded', *controls]:
                pair(f'{regime}__element_{element}__fractions__{condition}',
                     f'{regime}__element_{element}__magpie_safe__{condition}', f'element_{element}_representation')
        if regime == 'random_composition':
            query = dev[dev.chemical_system.isin(train.chemical_system)]
            systems = set(query.chemical_system)
            excluded = train[~train.chemical_system.isin(systems)]
            if set(excluded.chemical_system) & systems:
                raise ValueError('System-exclusion leakage')
            prefix = f'{regime}__system__'
            for condition, fit_train in {'familiar': train, 'unfamiliar': excluded,
                         **{f'control_{seed}': matched_control(train, excluded, seed, preserve_systems=systems)
                            for seed in config['control_seeds']}}.items():
                fit(prefix + condition, fit_train, query, regime, 'system', condition, 'magpie_safe')
                prepare_analogy(prefix + condition)
                if condition != 'familiar':
                    pair(prefix + 'familiar', prefix + condition, 'system')
                if condition.startswith('control'):
                    pair(prefix + condition, prefix + 'unfamiliar', 'system')

    all_predictions = pd.concat(output, ignore_index=True)
    if set(all_predictions.sample_id) & forbidden or all_predictions.duplicated(['experiment', 'sample_id']).any():
        raise ValueError('Protected/duplicate output lineage')
    all_predictions.to_csv(local / 'predictions.csv', index=False)
    pd.concat(partitions, ignore_index=True).to_csv(local / 'partitions.csv', index=False)
    # Every aggregate and inference reads the persisted numerical predictions.
    persisted = pd.read_csv(local / 'predictions.csv')
    metric_table = metrics(persisted)
    metric_table.to_csv(local / 'metrics_complete.csv', index=False)
    by_name = dict(tuple(persisted.groupby('experiment', sort=True)))
    paired = []
    for design in comparisons:
        a, b = by_name[design['reference']], by_name[design['comparison']]
        masks = {'all': np.ones(len(a), dtype=bool)}
        if design['subgroups']:
            masks.update({'positive': a.gap_eV > 0, 'zero': a.gap_eV == 0,
                          'primary_window': a.gap_eV.between(.8, 2.5), 'seen_system': a.seen_system,
                          'unseen_system': ~a.seen_system})
        for subgroup, mask in masks.items():
            aa = a.loc[mask]
            bb = b[b.sample_id.isin(aa.sample_id)]
            for balanced in (False, True):
                paired.append({**{k: v for k, v in design.items() if k != 'subgroups'}, 'subgroup': subgroup,
                               **paired_bootstrap(aa, bb, config['bootstrap_seed'], config['bootstrap_replicates'], balanced)})
    distance_frame = pd.concat(distance_blocks, ignore_index=True)
    distance_frame.to_csv(local / 'distances.csv', index=False)
    distance_frame = pd.read_csv(local / 'distances.csv')
    correlations, quantiles = summarise_distances(distance_frame, config['distance_quantiles'])
    risk = risk_coverage(distance_frame, config['risk_coverages'], config['random_rejection_seed'], config['random_rejection_replicates'])
    pd.concat(links, ignore_index=True).to_csv(local / 'analogue_links.csv', index=False)
    write_json(local / 'scalers.json', scaler_diagnostics)
    return {'metrics': shareable(metric_table), 'paired': pd.DataFrame(paired), 'support': pd.DataFrame(supports),
            'distance_correlations': shareable(correlations), 'distance_quantiles': shareable(quantiles),
            'risk_coverage': shareable(risk), 'analogue_support': pd.DataFrame(analogue_summaries), 'fits': fits,
            'variants': variants}


def run_output_hashes(out: Path):
    """Hash only this runner's outputs; later reporting/rerun evidence has its own manifests."""
    names = ['metrics.csv', 'paired.csv', 'support.csv', 'distance_correlations.csv',
             'distance_quantiles.csv', 'risk_coverage.csv', 'analogue_support.csv',
             'descriptor_variants.json', 'fits.json', 'freeze.json']
    return {name: sha256(out / name) for name in sorted(names)}


def run(root: Path, smoke=False, output_dir=None):
    start = time.perf_counter()
    out = output_dir or root / 'results/generalisation' / ('smoke' if smoke else '')
    local = out / 'local'
    local.mkdir(parents=True, exist_ok=True)
    config = json.loads((root / 'configs/generalisation.json').read_text())
    baseline_config = json.loads((root / 'configs/baselines.json').read_text())
    raw, provenance = load_official(root)
    rows = audit_rows(raw)
    roles = pd.read_csv(root / 'results/baselines/local/active_roles.csv')
    features = load_features(root, rows)
    definitions = json.loads((root / 'results/features/feature_manifest.json').read_text())['features']
    pairs = pd.read_csv(root / 'results/audits/substitution_pairs.csv').drop(columns=['gap_a_eV', 'gap_b_eV'], errors='ignore')
    # Explicit field whitelist: never carry audit pair deltas/targets to matching infrastructure.
    pairs = pairs[['id_a', 'id_b', 'system_a', 'system_b', 'substitution']]
    history = history_hashes(root)
    inputs = {'protocol_sha256': sha256(root / 'research/protocol_generalisation.md'),
              'config_sha256': sha256(root / 'configs/generalisation.json'),
              'active_roles_sha256': sha256(root / 'results/baselines/local/active_roles.csv'),
              'raw_sha256': provenance['sha256'], 'historical_outputs': history,
              'feature_cache_hashes': json.loads((root / 'results/features/quality.json').read_text())['cache_sha256']}
    if inputs['active_roles_sha256'] != json.loads((root / 'results/baselines/freeze.json').read_text())['active_roles_sha256']:
        raise ValueError('M2 role freeze changed')
    freeze_path = out / 'freeze.json'
    if freeze_path.exists():
        freeze = json.loads(freeze_path.read_text())
        if freeze['inputs'] != inputs:
            raise ValueError('generalisation frozen inputs changed; version a scientific amendment')
    else:
        freeze = {'inputs': inputs, 'frozen_at_utc': datetime.now(timezone.utc).isoformat(), 'smoke': smoke}
        write_json(freeze_path, freeze)
    if smoke:
        baseline_config['fixed_parameters']['xgboost']['n_estimators'] = 5
        config['bootstrap_replicates'] = 30
        config['random_rejection_replicates'] = 10
    original = pd.read_csv(root / 'results/baselines/local/development_predictions.csv')
    permitted, unlocked_features = permitted_inputs(rows, features, roles)
    result = run_permitted(permitted, unlocked_features, roles, pairs, definitions, config, baseline_config, original, local, smoke)
    for name, table in result.items():
        if isinstance(table, pd.DataFrame):
            table.to_csv(out / f'{name}.csv', index=False)
    write_json(out / 'descriptor_variants.json', result['variants'])
    write_json(out / 'fits.json', {'fits': result['fits']})
    # Label-independent manifests for future protected element evaluation only.
    identities = rows.drop(columns=['gap_eV', 'target_valid'])
    future = []
    for element in config['element_holdouts']:
        ids = set(identities.loc[element_mask(features['fractions'], element), 'sample_id'])
        part = roles[roles.sample_id.isin(ids)].copy()
        part['held_element'] = element
        part['eligible_future_query'] = part.role.isin(['test', 'calibration'])
        future.append(part)
    pd.concat(future).to_csv(local / 'future_element_identities.csv', index=False)
    if history_hashes(root) != history:
        raise ValueError('Historical scientific outputs changed')
    env = environment()
    env['packages']['xgboost'] = version('xgboost')
    write_json(out / 'manifest.json', {'environment': env, 'inputs': inputs, 'configuration': config,
               'baseline_fixed_parameters': baseline_config['fixed_parameters']['xgboost'],
               'runtime_seconds': time.perf_counter() - start,
               'fit_seconds': sum(f['fit_seconds'] for f in result['fits']), 'fits': len(result['fits']),
               'predictions_rows': len(pd.read_csv(local / 'predictions.csv')),
               'calibration_predictions_generated': False, 'test_predictions_generated': False,
               'code_sha256': {str(p.relative_to(root)): sha256(p) for p in sorted((root / 'src').rglob('*.py'))},
               'aggregate_sha256': run_output_hashes(out),
               'local_sha256': {p.name: sha256(p) for p in sorted(local.iterdir()) if p.is_file()},
               'historical_outputs_preserved': True, 'partition': 'development', 'smoke': smoke})
    return out


def verify(root: Path, out: Path):
    """Persisted metrics/lineage/paired inference are independently recomputable."""
    local = out / 'local'
    predictions = pd.read_csv(local / 'predictions.csv')
    pd.testing.assert_frame_equal(metrics(predictions), pd.read_csv(local / 'metrics_complete.csv'), rtol=1e-12, atol=1e-12)
    pd.testing.assert_frame_equal(shareable(metrics(predictions)), pd.read_csv(out / 'metrics.csv'), rtol=1e-12, atol=1e-12)
    roles = pd.read_csv(root / 'results/baselines/local/active_roles.csv')
    joined = predictions.merge(roles[['sample_id', 'regime', 'role']], on=['sample_id', 'regime'], validate='many_to_one')
    if not joined.role.eq('development').all():
        raise ValueError('Forbidden output partition')
    np.testing.assert_allclose(predictions.absolute_error_eV, np.abs(predictions.predicted_gap_eV - predictions.gap_eV), atol=1e-12, rtol=1e-12)
    manifest = json.loads((out / 'manifest.json').read_text())
    for name, digest in manifest['aggregate_sha256'].items():
        if sha256(out / name) != digest:
            raise ValueError(f'Aggregate hash mismatch: {name}')
    for name, digest in manifest['local_sha256'].items():
        if sha256(local / name) != digest:
            raise ValueError(f'Local hash mismatch: {name}')
    if history_hashes(root) != manifest['inputs']['historical_outputs']:
        raise ValueError('Historical results changed')
    return {'prediction_rows': len(predictions), 'metrics_recomputed': True, 'protected_predictions': 0,
            'historical_outputs_preserved': True, 'output_hashes_verified': True}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['run', 'smoke', 'verify'])
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    root = Path.cwd()
    if args.command == 'verify':
        print(json.dumps(verify(root, root / 'results/generalisation'), indent=2))
    else:
        print(run(root, smoke=args.command == 'smoke'))


if __name__ == '__main__':
    main()
