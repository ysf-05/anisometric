"""Separated superconductivity research phases: smoke/preflight -> fit -> freeze -> commit -> evaluate."""

import argparse
import hashlib
import json
import pickle
import subprocess
import time
from collections import defaultdict
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from pymatgen.core import Element
from scipy.spatial.distance import cdist
from sklearn.impute import SimpleImputer

from bandgap_atlas.analogues import graph_summary
from bandgap_atlas.analogy_matching import grouped_folds
from bandgap_atlas.analogy_statistics import dependence_blocks
from bandgap_atlas.baselines import make_model, nonnegative
from bandgap_atlas.data import environment, sha256, write_json
from bandgap_atlas.domains import SupportScaler
from bandgap_atlas.heldout import require_heldout_freeze

from .data import OUT, audit, exact_parts, labels, load_identities, retrieve, select_features
from .statistics import (
    MEASURES,
    evaluate_saved,
    fit_error_scale,
    orders,
    predict_scale,
    retained_weights,
)

SCIENCE_FILES = ['data.py', 'statistics.py', 'experiment.py']
FORBIDDEN = {'Tc_K', 'median_Tc_K', 'critical_temp', 'target', 'gap_eV', 'error_K'}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def ids_hash(values):
    return hashlib.sha256('\n'.join(sorted(values)).encode()).hexdigest()


def historical_hashes(root):
    names = subprocess.check_output(['git', 'ls-files'], cwd=root, text=True).splitlines()
    return {name: sha256(root / name) for name in names if name.startswith(('src/', 'results/features/', 'results/baselines/', 'results/generalisation/', 'results/analogy/', 'results/heldout/')) or
        (name.startswith('configs/') and name != 'configs/superconductivity.json') or name in ['research/protocol.md', 'research/protocol_generalisation.md', 'research/protocol_analogy.md', 'research/protocol_heldout.md'] or
        (name.startswith('research/study_') and name.endswith('_CHECKPOINT.md') and 'superconductivity_' not in name)}


def design_specification(root):
    out = root / OUT
    config = json.loads((root / 'configs/superconductivity.json').read_text())
    retrieve(root, config)
    require_heldout_freeze(root)
    feature_manifest = json.loads((out / 'feature_manifest.json').read_text())
    for name, value in feature_manifest['cache_sha256'].items():
        if sha256(out / 'local/features' / name) != value:
            raise ValueError('Secondary feature bytes changed')
    return {'configuration': config, 'configuration_sha256': sha256(root / 'configs/superconductivity.json'),
        'protocol_sha256': sha256(root / 'research/protocol_superconductivity.md'), 'history_sha256': historical_hashes(root),
        'scientific_code_sha256': {name: sha256(Path(__file__).parent / name) for name in SCIENCE_FILES},
        'dataset_sha256': config['raw_sha256'], 'roles_sha256': sha256(out / 'local/roles.csv'), 'identities_sha256': sha256(out / 'local/identities.csv'),
        'lineage_sha256': sha256(out / 'local/measurement_lineage.csv'), 'feature_manifest_sha256': sha256(out / 'feature_manifest.json'),
        'cache_sha256': json.loads((out / 'feature_manifest.json').read_text())['cache_sha256'], 'audit_sha256': sha256(out / 'audit.json')}


def verify_design(root):
    frozen = json.loads((root / OUT / 'design_freeze.json').read_text())
    if frozen['specification'] != design_specification(root):
        raise ValueError('Frozen secondary design/source/history changed')
    return frozen['specification']['configuration']


def strict_pairs(units):
    """Original chemical relationship, with exact decimal SC fractions and no targets."""
    if FORBIDDEN & set(units) or units.canonical_id.duplicated().any():
        raise ValueError('Strict matching requires unique label-free identities')
    buckets = defaultdict(list)
    metadata = units.set_index('canonical_id')
    for row in units.itertuples():
        parts = exact_parts(row.original_formula)
        if len(parts) < 2:
            continue
        for symbol, amount in parts.items():
            e = Element(symbol)
            if not e.is_lanthanoid and not e.is_actinoid:
                signature = (tuple((a, str(v)) for a, v in parts.items() if a != symbol), str(amount), e.group)
                buckets[signature].append((row.canonical_id, symbol))
    records = []
    for entries in buckets.values():
        for (a, ea), (b, eb) in combinations(sorted(entries), 2):
            if ea != eb:
                records.append({'id_a': a, 'id_b': b, 'substitution': '-'.join(sorted([ea, eb])),
                    'system_a': metadata.loc[a, 'chemical_system'], 'system_b': metadata.loc[b, 'chemical_system']})
    return pd.DataFrame(records, columns=['id_a', 'id_b', 'substitution', 'system_a', 'system_b']).sort_values(['id_a', 'id_b']).reset_index(drop=True)


def analogue_feasibility(units, roles, pairs, config):
    train = units[units.canonical_id.isin(roles.loc[roles.role == 'train', 'canonical_id'])]
    gate = config['analogue_gate']
    populations = [('train', train)] + [(f'oof_fit_{i}', train.iloc[a]) for i, (a, _) in enumerate(grouped_folds(train, config['oof_folds'], config['oof_seed']))]
    summaries = []
    for name, population in populations:
        ids = set(population.canonical_id)
        edges = pairs[pairs.id_a.isin(ids) & pairs.id_b.isin(ids)]
        summary = graph_summary(edges)
        summary.pop('component_sizes')
        matched = set(edges.id_a) | set(edges.id_b)
        families = population.loc[population.canonical_id.isin(matched), 'family'].value_counts(normalize=True)
        summary.update(population=name, substitution_types=edges.substitution.nunique(),
            largest_component_fraction=summary['largest_component'] / len(matched) if matched else 1,
            largest_family_fraction=float(families.max()) if len(families) else 1)
        summary['passed'] = summary['pairs'] >= gate['minimum_training_pairs'] and summary['matched_materials'] >= gate['minimum_matched_compositions'] and summary['chemical_systems'] >= gate['minimum_systems'] and summary['connected_components'] >= gate['minimum_components'] and summary['substitution_types'] >= gate['minimum_substitution_types'] and summary['largest_component_fraction'] <= gate['maximum_component_fraction'] and summary['largest_family_fraction'] <= gate['maximum_family_fraction']
        summaries.append(summary)
    train_ids = set(train.canonical_id)
    available = set(pairs.loc[pairs.id_a.isin(train_ids), 'id_b']) | set(pairs.loc[pairs.id_b.isin(train_ids), 'id_a'])
    support = {}
    for role in ['development', 'test']:
        query = set(roles.loc[roles.role == role, 'canonical_id'])
        support[role + '_eligible'] = len(query & available)
        support[role + '_coverage'] = len(query & available) / len(query)
    passed = all(s['passed'] for s in summaries) and support['development_eligible'] >= gate['minimum_development_eligible'] and support['test_eligible'] >= gate['minimum_test_eligible'] and support['development_coverage'] >= gate['minimum_development_coverage']
    return {'passed': bool(passed), 'training_populations': summaries, 'query_support': support, 'criteria': gate,
            'test_outcomes_used': False, 'performance_used_to_decide_optional_experiment': False}


def estimator(config, kind):
    baseline = {'seed': config['seed'], 'fixed_parameters': {
        'xgboost': {k: v for k, v in config['xgboost_parameters'].items() if k != 'random_state'}, 'knn': config['knn_parameters']}}
    return make_model(kind, {}, baseline)


def fit_models(train, x, config, local):
    if train.canonical_id.duplicated().any() or not train.role.eq('train').all():
        raise ValueError('Fitting must use unique approved training medians')
    local.mkdir(parents=True, exist_ok=True)
    manifest, fits = {}, []

    def fit(name, kind, representation, positions):
        model = estimator(config, kind)
        started = time.perf_counter()
        model.fit(x[representation][positions], train.iloc[positions].median_Tc_K)
        path = local / (name + '.pkl')
        path.write_bytes(pickle.dumps(model, protocol=5))
        manifest[name] = {'filename': path.name, 'sha256': sha256(path), 'representation': representation,
            'training_ids_sha256': ids_hash(train.iloc[positions].canonical_id), 'fit_composition_occurrences': len(positions),
            'distinct_training_compositions': train.iloc[positions].canonical_id.nunique()}
        fits.append({'model': name, 'fit_seconds': time.perf_counter() - started, **manifest[name]})
        return model

    all_positions = np.arange(len(train))
    for name, kind, rep in [('base', 'xgboost', 'magpie_safe'), ('fractions', 'xgboost', 'fractions'), ('dummy', 'dummy', 'magpie_safe'), ('knn', 'knn', 'magpie_safe')]:
        fit(name, kind, rep, all_positions)
    oof, lineage = [], []
    for fold, (a, b) in enumerate(grouped_folds(train, config['oof_folds'], config['oof_seed'])):
        if set(train.iloc[a].chemical_system) & set(train.iloc[b].chemical_system):
            raise ValueError('OOF system leakage')
        model = fit(f'oof_{fold}', 'xgboost', 'magpie_safe', a)
        block = train.iloc[b][['canonical_id', 'chemical_system', 'median_Tc_K']].copy()
        block['oof_prediction_K'] = nonnegative(model.predict(x['magpie_safe'][b]))
        block['residual_K'] = block.median_Tc_K - block.oof_prediction_K
        block['fold'] = fold
        oof.append(block)
        fitting_positions = set(a)
        lineage.extend({'canonical_id': row.canonical_id, 'chemical_system': row.chemical_system, 'fold': fold, 'role': 'fit' if i in fitting_positions else 'held'} for i, row in enumerate(train.itertuples()))
    oof = pd.concat(oof).sort_values('canonical_id').reset_index(drop=True)
    if oof.canonical_id.duplicated().any() or set(oof.canonical_id) != set(train.canonical_id):
        raise ValueError('Incomplete grouped OOF predictions')
    oof.to_csv(local / 'oof_predictions.csv', index=False)
    pd.DataFrame(lineage).to_csv(local / 'oof_lineage.csv', index=False)
    scale = fit_error_scale(oof.oof_prediction_K.to_numpy(), oof.median_Tc_K.to_numpy(), config)
    write_json(local / 'error_scale.json', scale)
    systems = sorted(train.chemical_system.unique())
    draws = []
    for seed in config['ensemble_seeds']:
        selected = np.random.default_rng(seed).choice(systems, size=len(systems), replace=True)
        positions = np.concatenate([np.flatnonzero(train.chemical_system.to_numpy() == group) for group in selected])
        fit(f'ensemble_{seed}', 'xgboost', 'magpie_safe', positions)
        draws.extend({'seed': seed, 'draw_position': i, 'chemical_system': system} for i, system in enumerate(selected))
    pd.DataFrame(draws).to_csv(local / 'ensemble_draws.csv', index=False)
    imputer = SimpleImputer(strategy='median', keep_empty_features=True)
    imputed = imputer.fit_transform(x['magpie_safe'])
    scaler = SupportScaler(robust=True, floor_fraction=config['distance_support_floor_fraction']).fit(imputed)
    reference = {'imputer': imputer, 'scaler': scaler, 'scaled_training': scaler.transform(imputed),
        'fractions': x['fractions'], 'training_ids': train.canonical_id.tolist(), 'training_identity_sha256': ids_hash(train.canonical_id)}
    path = local / 'distance_reference.pkl'
    path.write_bytes(pickle.dumps(reference, protocol=5))
    manifest['distance_reference'] = {'filename': path.name, 'sha256': sha256(path), 'training_ids_sha256': ids_hash(train.canonical_id)}
    train.to_csv(local / 'training_units.csv', index=False)
    return manifest, fits, scale


def trusted(local, item):
    path = local / item['filename']
    if sha256(path) != item['sha256']:
        raise ValueError('Frozen secondary model/reference changed')
    return pickle.loads(path.read_bytes())


def neighbours(query, x, reference, pairs):
    train_ids = np.asarray(reference['training_ids'])
    by_id = {value: i for i, value in enumerate(train_ids)}
    eligible = defaultdict(dict)
    for row in pairs.itertuples():
        eligible[row.id_a][row.id_b] = row.substitution
        eligible[row.id_b][row.id_a] = row.substitution
    fraction_min, robust_min, links = [], [], []
    transformed = reference['scaler'].transform(reference['imputer'].transform(x['magpie_safe']))
    for start in range(0, len(query), 128):
        stop = min(start + 128, len(query))
        rms = cdist(transformed[start:stop], reference['scaled_training']) / np.sqrt(transformed.shape[1])
        distance = cdist(x['fractions'][start:stop], reference['fractions'], metric='cityblock')
        fraction_min.extend(distance.min(axis=1))
        robust_min.extend(rms.min(axis=1))
        for offset, identity in enumerate(query.canonical_id.iloc[start:stop]):
            if identity in by_id:
                raise ValueError('Query composition cannot be its own training anchor')
            strict = np.asarray([by_id[v] for v in eligible[identity] if v in by_id], int)
            tied = np.flatnonzero(rms[offset] == rms[offset].min())
            for kind, positions in [('strict', strict), ('generic', tied)]:
                if len(positions):
                    order = positions[np.lexsort((train_ids[positions], distance[offset, positions], rms[offset, positions]))]
                    j = order[0]
                    links.append({'query_id': identity, 'anchor_id': train_ids[j], 'kind': kind, 'distance': rms[offset, j],
                        'fraction_l1': distance[offset, j], 'anchor_count': len(strict) if kind == 'strict' else len(train_ids),
                        'substitution': eligible[identity].get(train_ids[j], 'generic')})
    return np.asarray(fraction_min), np.asarray(robust_min), pd.DataFrame(links, columns=['query_id', 'anchor_id', 'kind', 'distance', 'fraction_l1', 'anchor_count', 'substitution'])


def predict_queries(query, x, local, manifest, config, pairs, analogue, strengths):
    if FORBIDDEN & set(query):
        raise ValueError('Secondary inference received outcome-bearing queries')
    frame = query[['unit_id', 'canonical_id', 'chemical_system', 'family', 'original_formula', 'measurement_count']].copy().reset_index(drop=True)
    for name in ['base', 'fractions', 'dummy', 'knn']:
        model = trusted(local, manifest[name])
        raw = model.predict(x[manifest[name]['representation']])
        frame[name + '_K'], frame[name + '_unclipped_K'] = nonnegative(raw), raw
    members = np.asarray([nonnegative(trusted(local, manifest[f'ensemble_{seed}']).predict(x['magpie_safe'])) for seed in config['ensemble_seeds']])
    frame['ensemble_mean_K'], frame['ensemble_sd'] = members.mean(axis=0), members.std(axis=0, ddof=1)
    reference = trusted(local, manifest['distance_reference'])
    frame['fraction_L1'], frame['robust_RMS'], links = neighbours(query, x, reference, pairs)
    scale = json.loads((local / 'error_scale.json').read_text())
    frame['error_scale'], frame['predicted_bin'] = predict_scale(frame.base_K, scale)
    frame['predicted_Tc'] = frame.base_K
    frame['random'] = np.random.default_rng(config['random_seed']).permutation(len(frame))
    if analogue:
        training = pd.read_csv(local / 'training_units.csv').set_index('canonical_id')
        oof = pd.read_csv(local / 'oof_predictions.csv').set_index('canonical_id')
        strict = links[links.kind == 'strict'].set_index('query_id').anchor_id
        generic = links[links.kind == 'generic'].set_index('query_id').anchor_id
        sa, ga = frame.canonical_id.map(strict), frame.canonical_id.map(generic)
        eligible = sa.notna()
        frame['strict_eligible'] = eligible
        frame['pure_strict_K'] = nonnegative(sa.map(training.median_Tc_K).fillna(training.median_Tc_K.median()))
        frame['generic_one_K'] = nonnegative(ga.map(training.median_Tc_K))
        frame['strict_corrected_K'] = nonnegative(frame.base_K + strengths['strict'] * sa.map(oof.residual_K).fillna(0))
        frame['generic_corrected_K'] = nonnegative(frame.base_K + strengths['generic'] * ga.map(oof.residual_K))
        frame['generic_matched_K'] = np.where(eligible, frame.generic_corrected_K, frame.base_K)
    return frame, members, links


def ranking_table(predictions, config):
    if FORBIDDEN & set(predictions):
        raise ValueError('Reliability ranking received outcome columns')
    records = []
    for measure in MEASURES:
        order = np.concatenate(orders(predictions, measure))
        block = predictions.iloc[order][['canonical_id', 'chemical_system', 'predicted_bin']].copy()
        block['measure'], block['score'], block['rank'] = measure, predictions[measure].to_numpy()[order], np.arange(1, len(order) + 1)
        for coverage in config['risk_coverages']:
            chosen = retained_weights(orders(predictions, measure), coverage, np.ones(len(predictions), int))
            stratified = retained_weights(orders(predictions, measure, True), coverage, np.ones(len(predictions), int))
            block[f'selected_{coverage:.1f}'] = chosen[order].astype(bool)
            block[f'stratified_selected_{coverage:.1f}'] = stratified[order].astype(bool)
        records.append(block)
    return pd.concat(records, ignore_index=True)


def prepare(root, smoke=False):
    main = root / OUT
    config = json.loads((root / 'configs/superconductivity.json').read_text())
    units, features, roles = load_identities(root)
    if not json.loads((main / 'feasibility.json').read_text())['passed']:
        raise ValueError('Secondary feasibility gate failed; do not model')
    out = main / 'smoke' if smoke else main
    if not smoke:
        if (main / 'design_freeze.json').exists():
            raise ValueError('Preserve first preparation; replay in isolated storage')
        spec = design_specification(root)
        pretest = json.loads((main / 'pretest_validation.json').read_text())
        if not pretest['passed'] or pretest['specification_sha256'] != digest(spec):
            raise ValueError('Pretest validation absent/stale')
        write_json(main / 'design_freeze.json', {'frozen_at_utc': datetime.now(timezone.utc).isoformat(), 'specification': spec,
            'test_predictive_outcomes_used': False, 'git_revision_at_start': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()})
    measurements = labels(root)
    targets = measurements.groupby('canonical_id').Tc_K.median()
    train = units[units.canonical_id.isin(roles.loc[roles.role == 'train', 'canonical_id'])].copy()
    query = units[units.canonical_id.isin(roles.loc[roles.role == 'development', 'canonical_id'])].copy()
    if smoke:
        train, query = train.head(200).copy(), query.head(80).copy()
        config = dict(config, xgboost_parameters=dict(config['xgboost_parameters'], n_estimators=5), ensemble_seeds=config['ensemble_seeds'][:3], bootstrap_replicates=30, random_rejection_replicates=10)
    train['median_Tc_K'], train['role'] = train.canonical_id.map(targets), 'train'
    pairs = strict_pairs(units)
    feasibility = analogue_feasibility(units, roles, pairs, config) if not smoke else {'passed': False, 'smoke': True}
    local = out / 'local'
    local.mkdir(parents=True, exist_ok=True)
    write_json(out / 'analogue_feasibility.json', feasibility)
    pairs.to_csv(local / 'strict_pairs.csv', index=False)
    started = time.perf_counter()
    manifest, fits, scale = fit_models(train.reset_index(drop=True), select_features(units, features, train), config, local)
    strengths = {'strict': 0., 'generic': 0.}
    prediction, members, links = predict_queries(query, select_features(units, features, query), local, manifest, config, pairs, feasibility['passed'], strengths)
    trials = []
    if feasibility['passed']:
        oof = pd.read_csv(local / 'oof_predictions.csv').set_index('canonical_id').residual_K
        eligible = prediction.strict_eligible
        actual = prediction.canonical_id.map(targets)
        for kind in ['strict', 'generic']:
            anchor = prediction.canonical_id.map(links[links.kind == kind].set_index('query_id').anchor_id)
            for alpha in config['correction_strengths']:
                corrected = nonnegative(prediction.base_K + alpha * anchor.map(oof).fillna(0))
                trials.append({'kind': kind, 'alpha': alpha, 'eligible_compositions': int(eligible.sum()), 'MAE_K': float(np.abs(corrected[eligible] - actual[eligible]).mean())})
            options = [row for row in trials if row['kind'] == kind]
            strengths[kind] = min(options, key=lambda row: (row['MAE_K'], row['alpha']))['alpha']
        prediction, members, links = predict_queries(query, select_features(units, features, query), local, manifest, config, pairs, True, strengths)
    write_json(out / 'model_manifest.json', {'models': manifest, 'configuration': config})
    write_json(out / 'development_selection.json', {'analogue_experiment': feasibility['passed'], 'strengths': strengths,
        'trials': trials, 'test_outcomes_used': False, 'no_core_model_search': True})
    pd.DataFrame(scale['bins']).to_csv(out / 'error_bin_summary.csv', index=False)
    prediction.to_csv(local / 'development_predictions.csv', index=False)
    # Development statistics live in a distinct local evaluation directory.
    development = local / 'development_evaluation'
    (development / 'local').mkdir(parents=True, exist_ok=True)
    prediction.to_csv(development / 'local/predictions.csv', index=False)
    _save_blocks(development, train, query, pairs, links, feasibility['passed'])
    selected_measurements = measurements[measurements.canonical_id.isin(query.canonical_id)]
    observed = selected_measurements.groupby('canonical_id').Tc_K.median().rename('median_Tc_K').reset_index()
    # Full conditional uncertainty is reserved for protected evaluation; development
    # uses the same formulas with reduced bootstrap counts, never for model tuning.
    evaluate_saved(development, observed, selected_measurements, dict(config, bootstrap_replicates=30, random_rejection_replicates=10))
    pd.read_csv(development / 'metrics.csv').to_csv(out / 'development_metrics.csv', index=False)
    pd.read_csv(development / 'correlations.csv').to_csv(out / 'development_correlations.csv', index=False)
    write_json(out / 'preparation.json', {'runtime_seconds': time.perf_counter() - started, 'fits': fits,
        'fit_count': len(fits), 'test_outcomes_used': False, 'environment': environment(),
        'model_manifest_sha256': sha256(out / 'model_manifest.json')})
    return out


def method_specification(root):
    config = verify_design(root)
    out = root / OUT
    manifest = json.loads((out / 'model_manifest.json').read_text())['models']
    for item in manifest.values():
        if sha256(out / 'local' / item['filename']) != item['sha256']:
            raise ValueError('Prepared model bytes changed')
    return {'design_freeze_sha256': sha256(out / 'design_freeze.json'), 'configuration': config,
        'model_manifest_sha256': sha256(out / 'model_manifest.json'), 'model_sha256': {key: item['sha256'] for key, item in manifest.items()},
        'selection_sha256': sha256(out / 'development_selection.json'), 'analogue_feasibility_sha256': sha256(out / 'analogue_feasibility.json'),
        'local_sha256': {name: sha256(out / 'local' / name) for name in ['training_units.csv', 'oof_predictions.csv', 'oof_lineage.csv', 'ensemble_draws.csv', 'error_scale.json', 'strict_pairs.csv']}}


def freeze(root):
    out = root / OUT
    verified = json.loads((out / 'preparation_verification.json').read_text())
    if not verified['passed']:
        raise ValueError('Verify prepared lineage/development statistics before protected freeze')
    spec = method_specification(root)
    if verified.get('model_manifest_sha256') != spec['model_manifest_sha256'] or verified.get('selection_sha256') != spec['selection_sha256']:
        raise ValueError('Secondary preparation verification is stale')
    path = out / 'method_freeze.json'
    if path.exists():
        if json.loads(path.read_text())['specification'] != spec:
            raise ValueError('Existing secondary method freeze differs')
    else:
        write_json(path, {'frozen_at_utc': datetime.now(timezone.utc).isoformat(), 'specification': spec, 'test_outcomes_used': False})
    return path


def require_frozen(root):
    path = root / OUT / 'method_freeze.json'
    if not path.exists():
        raise ValueError('Secondary method freeze required before test inference')
    if json.loads(path.read_text())['specification'] != method_specification(root):
        raise ValueError('Secondary frozen methods changed')
    return json.loads(path.read_text())['specification']['configuration']


def _save_blocks(out, train, query, pairs, links, analogue):
    blocks = []
    if analogue:
        for kind, combine in [('analogue_graph', False), ('systems_and_anchors', True)]:
            mapping = dependence_blocks(train, query, pairs, links, combine)
            blocks.extend({'kind': kind, 'canonical_id': key, 'block_id': value} for key, value in mapping.items())
    pd.DataFrame(blocks, columns=['kind', 'canonical_id', 'block_id']).to_csv(out / 'local/dependence_blocks.csv', index=False)


def generate(root, destination=None):
    config = require_frozen(root)
    main = root / OUT
    out = destination or main
    if (out / 'prediction_commitment.json').exists() or (out / 'outcome_receipt.json').exists():
        raise ValueError('Preserve existing secondary test commitment/outcomes; use new isolated storage')
    local = out / 'local'
    local.mkdir(parents=True, exist_ok=True)
    units, features, roles = load_identities(root)
    query = units[units.canonical_id.isin(roles.loc[roles.role == 'test', 'canonical_id'])].copy()
    manifest = json.loads((main / 'model_manifest.json').read_text())['models']
    selection = json.loads((main / 'development_selection.json').read_text())
    pairs = pd.read_csv(main / 'local/strict_pairs.csv')
    started = time.perf_counter()
    predicted, members, links = predict_queries(query, select_features(units, features, query), main / 'local', manifest, config, pairs, selection['analogue_experiment'], selection['strengths'])
    predicted.to_csv(local / 'predictions.csv', index=False)
    ranking_table(predicted, config).to_csv(local / 'rankings.csv', index=False)
    np.save(local / 'members.npy', members, allow_pickle=False)
    links.to_csv(local / 'selected_anchors.csv', index=False)
    train = units[units.canonical_id.isin(roles.loc[roles.role == 'train', 'canonical_id'])]
    _save_blocks(out, train, query, pairs, links, selection['analogue_experiment'])
    files = ['predictions.csv', 'rankings.csv', 'members.npy', 'selected_anchors.csv', 'dependence_blocks.csv']
    write_json(out / 'prediction_commitment.json', {'created_at_utc': datetime.now(timezone.utc).isoformat(),
        'method_freeze_sha256': sha256(main / 'method_freeze.json'), 'files_sha256': {name: sha256(local / name) for name in files},
        'compositions': len(predicted), 'systems': predicted.chemical_system.nunique(), 'inference_runtime_seconds': time.perf_counter() - started,
        'test_labels_used': False, 'complete_reliability_rankings': True})
    return out


def check_commitment(root, out):
    require_frozen(root)
    path = out / 'prediction_commitment.json'
    if not path.exists():
        raise ValueError('Secondary prediction commitment required before outcome access')
    metadata = json.loads(path.read_text())
    if metadata['method_freeze_sha256'] != sha256(root / OUT / 'method_freeze.json'):
        raise ValueError('Commitment points to another method freeze')
    for name, value in metadata['files_sha256'].items():
        if sha256(out / 'local' / name) != value:
            raise ValueError('Secondary committed prediction/ranking artifact changed')
    return metadata


def evaluate(root, out):
    check_commitment(root, out)
    if (out / 'outcome_receipt.json').exists():
        raise ValueError('Preserve original secondary outcome receipt; replay in isolated storage')
    started = datetime.now(timezone.utc).isoformat()
    measurements = labels(root, allowed_roles=('test',))
    predictions = pd.read_csv(out / 'local/predictions.csv')
    if set(predictions.canonical_id) != set(measurements.canonical_id):
        raise ValueError('Protected outcomes do not match committed candidate population')
    measurements.to_csv(out / 'local/protected_measurements.csv', index=False)
    outcomes = measurements.groupby('canonical_id').Tc_K.median().rename('median_Tc_K').reset_index()
    outcomes.to_csv(out / 'local/protected_outcomes.csv', index=False)
    tick = time.perf_counter()
    config = require_frozen(root)
    evaluate_saved(out, outcomes, measurements, config)
    write_json(out / 'outcome_receipt.json', {'evaluation_started_at_utc': started, 'completed_at_utc': datetime.now(timezone.utc).isoformat(),
        'runtime_seconds': time.perf_counter() - tick, 'prediction_commitment_sha256': sha256(out / 'prediction_commitment.json'),
        'outcome_sha256': sha256(out / 'local/protected_outcomes.csv'), 'measurement_sha256': sha256(out / 'local/protected_measurements.csv'),
        'statistics_sha256': {table_name + '.csv': sha256(out / (table_name + '.csv')) for table_name in json.loads((out / 'statistics_manifest.json').read_text())['tables']},
        'post_outcome_selection': False})
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['audit', 'smoke', 'prepare', 'freeze', 'predict', 'evaluate'])
    args = parser.parse_args()
    root = Path.cwd()
    config = json.loads((root / 'configs/superconductivity.json').read_text())
    if args.command == 'audit':
        print(audit(root, config))
    elif args.command in ['prepare', 'smoke']:
        print(prepare(root, smoke=args.command == 'smoke'))
    elif args.command == 'freeze':
        print(freeze(root))
    elif args.command == 'predict':
        print(generate(root))
    else:
        print(evaluate(root, root / OUT))


if __name__ == '__main__':
    main()
