"""Fail-closed heldout phases: prepare -> freeze -> calibrate -> predict/commit -> evaluate."""

import argparse
import json
import pickle
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .analogy import historical_hashes as analogy_history
from .analogy import load_inputs
from .analogy import verify as verify_analogy
from .analogy_calibration import require_frozen
from .baselines import nonnegative, training_development
from .data import sha256, write_json
from .heldout_inference import (
    aligned,
    element_predictions,
    identities_and_features,
    predict_queries,
    prepare_models,
)
from .heldout_screening import membership, ranking_tables, screening_metrics
from .uncertainty import composition_scores, conformal_quantile, intervals

PREDICTION_FILES = ['predictions.csv', 'quantities.csv', 'selected_anchors.csv', 'eligible_anchors.csv',
                    'dependence_blocks.csv', 'element_predictions.csv', 'intervals.csv', 'rankings.csv', 'identities.csv', 'fractions.csv']


def history_hashes(root):
    hashes = analogy_history(root)
    for path in [root / 'configs/analogy.json', root / 'research/protocol_analogy.md', root / 'research/analogy_CHECKPOINT.md']:
        hashes[str(path.relative_to(root))] = sha256(path)
    for path in (root / 'results/analogy').rglob('*'):
        if path.is_file() and not any(part in path.parts for part in ['local', 'cache', 'smoke']):
            hashes[str(path.relative_to(root))] = sha256(path)
    return dict(sorted(hashes.items()))


def preflight(root):
    require_frozen(root, root / 'results/analogy')
    verify_analogy(root, root / 'results/analogy')
    receipt = json.loads((root / 'results/analogy/reserved_calibration.json').read_text())
    for field, name in [('predictions_sha256', 'reserved_calibration_predictions.csv'), ('scores_sha256', 'reserved_calibration_scores.csv')]:
        if sha256(root / 'results/analogy/local' / name) != receipt[field]:
            raise ValueError('analogy calibration artifact changed')
    if sha256(root / 'results/analogy/reserved_calibration_quantiles.csv') != receipt['quantiles_sha256']:
        raise ValueError('analogy constant quantiles changed')
    return history_hashes(root)


def constant_radii(root):
    table = pd.read_csv(root / 'results/analogy/reserved_calibration_quantiles.csv')
    return table[table.level == .9].set_index('regime')['quantile'].to_dict()


def prepare(root):
    out = root / 'results/heldout'
    local = out / 'local'
    local.mkdir(parents=True, exist_ok=True)
    if (out / 'method_freeze.json').exists() or (out / 'prediction_commitment.json').exists():
        raise ValueError('Do not reopen preparation after the method freeze')
    history = preflight(root)
    config = json.loads((root / 'configs/heldout.json').read_text())
    registry = prepare_models(root, out, config)
    rows, features, roles, pairs, _, _ = load_inputs(root)
    quantities, predictions = [], []
    for regime, assignment in roles.groupby('regime', sort=True):
        train, dev = training_development(rows, assignment)
        identity = dev.drop(columns=['gap_eV', 'target_valid'])
        result = predict_queries(root, regime, identity, aligned(rows, features, dev), train, aligned(rows, features, train), pairs, registry, config)
        predictions.append(result[0])
        quantities.append(result[1])
    quantities = pd.concat(quantities, ignore_index=True)
    pd.concat(predictions, ignore_index=True).to_csv(local / 'development_predictions.csv', index=False)
    quantities.to_csv(local / 'development_quantities.csv', index=False)
    q = constant_radii(root)
    grid, lambdas = [], {}
    for regime, block in quantities.groupby('regime'):
        labels = rows[rows.sample_id.isin(block.sample_id)]
        members = membership(labels, config['windows_eV']['primary'])
        for strength in config['lambda_grid']:
            ranks = ranking_tables(block, config, {regime: strength}, {regime: q[regime]})
            selected = ranks[(ranks.window == 'primary') & (ranks.method == 'ensemble_penalty') & (ranks['rank'] <= 20)]
            hits = int(members.loc[selected.canonical_id, 'definite'].sum())
            grid.append({'regime': regime, 'lambda': strength, 'records': len(selected), 'pessimistic_hits_at_20': hits,
                         'pessimistic_precision_at_20': hits / len(selected)})
        best = min([row for row in grid if row['regime'] == regime], key=lambda row: (-row['pessimistic_precision_at_20'], row['lambda']))
        lambdas[regime] = best['lambda']
    ranks = ranking_tables(quantities, config, lambdas, q)
    ranks.to_csv(local / 'development_rankings.csv', index=False)
    identities, full_features, _ = identities_and_features(root)
    fraction_map = dict(zip(identities.canonical_id, full_features['fractions'], strict=True))
    screening_metrics(ranks, rows, identities, fraction_map, config).to_csv(out / 'development_screening.csv', index=False)
    pd.DataFrame(grid).to_csv(out / 'development_lambda_grid.csv', index=False)
    write_json(out / 'development_selection.json', {'lambda_by_workflow': lambdas, 'objective': config['lambda_objective'],
               'classifier_configuration': config['classifier_parameters'], 'protected_labels_used': False,
               'history_sha256': history, 'secondary_adaptive_status': 'diagnostic only; analogy rejection preserved'})
    if history != history_hashes(root):
        raise ValueError('Historical science changed during preparation')
    return out


def specification(root, out):
    return {'config_sha256': sha256(root / 'configs/heldout.json'), 'configuration': json.loads((root / 'configs/heldout.json').read_text()),
            'protocol_sha256': sha256(root / 'research/protocol_heldout.md'), 'history_sha256': history_hashes(root),
            'model_registry_sha256': sha256(out / 'model_registry.json'), 'development_selection_sha256': sha256(out / 'development_selection.json'),
            'model_sha256': {key: sha256(root / item['path']) for key, item in json.loads((out / 'model_registry.json').read_text())['models'].items()},
            'inference_and_evaluation_code_sha256': {str(path.relative_to(root)): sha256(path) for path in sorted((root / 'src').rglob('*.py')) if not path.name.endswith('_figures.py') and path.name != 'visualisation.py'},
            'analogy_method_freeze_sha256': sha256(root / 'results/analogy/final_method_freeze.json'),
            'analogy_calibration_receipt_sha256': sha256(root / 'results/analogy/reserved_calibration.json'),
            'roles_sha256': sha256(root / 'results/baselines/local/active_roles.csv'),
            'feature_manifest_sha256': sha256(root / 'results/features/feature_manifest.json'),
            'feature_cache_sha256': json.loads((root / 'results/features/quality.json').read_text())['cache_sha256']}


def freeze(root):
    out = root / 'results/heldout'
    preflight(root)
    if not (out / 'smoke_verification.json').exists() or not json.loads((out / 'smoke_verification.json').read_text())['passed']:
        raise ValueError('Complete development smoke verification before freezing')
    if not (out / 'pretest_validation.json').exists() or not json.loads((out / 'pretest_validation.json').read_text())['passed']:
        raise ValueError('Pre-test automated checks must pass before freezing')
    spec = specification(root, out)
    validated = json.loads((out / 'pretest_validation.json').read_text())
    digest = __import__('hashlib').sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()
    if validated.get('specification_sha256') != digest:
        raise ValueError('Pre-test validation is stale for the current scientific specification')
    path = out / 'method_freeze.json'
    if path.exists():
        if json.loads(path.read_text())['specification'] != spec:
            raise ValueError('Frozen heldout specification changed')
    else:
        write_json(path, {'frozen_at_utc': datetime.now(timezone.utc).isoformat(), 'specification': spec,
                         'test_labels_used': False, 'additional_calibration_labels_used': False,
                         'secondary_adaptive': 'pre-test amendment; not acceptance under analogy rule'})
    return path


def require_heldout_freeze(root):
    out = root / 'results/heldout'
    path = out / 'method_freeze.json'
    if not path.exists():
        raise ValueError('heldout method freeze required')
    if json.loads(path.read_text())['specification'] != specification(root, out):
        raise ValueError('heldout methods/configuration/history/model/code changed after freeze')
    return json.loads(path.read_text())['specification']['configuration']


def secondary_calibrate(root):
    config = require_heldout_freeze(root)
    out = root / 'results/heldout'
    local = out / 'local'
    m4 = require_frozen(root, root / 'results/analogy')
    rows, features, roles, _, _, _ = load_inputs(root, label_roles=('calibration',))
    if set(rows.sample_id) != set(roles.loc[roles.role == 'calibration', 'sample_id']):
        raise ValueError('Wrong secondary calibration population')
    output, scores = [], []
    for regime in ['chemical_system', 'random_composition']:
        base = pickle.loads((root / 'results/analogy/local' / m4['model_files'][f'{regime}__primary__base']).read_bytes())
        point = nonnegative(base.predict(features['magpie_safe']))
        members = [nonnegative(pickle.loads((root / 'results/analogy/local' / m4['model_files'][f'{regime}__primary__ensemble_{seed}']).read_bytes()).predict(features['magpie_safe'])) for seed in m4['configuration']['ensemble_seeds']]
        scale = np.maximum(config['adaptive_scale_floor_eV'], np.asarray(members).std(axis=0, ddof=1))
        frame = rows[['sample_id', 'canonical_id', 'chemical_system', 'gap_eV']].assign(point_eV=point, scale_eV=scale)
        values = composition_scores(frame)
        for level in config['nominal_levels']:
            quantile, rank = conformal_quantile(values, level)
            output.append({'regime': regime, 'measure': 'secondary_ensemble_scale', 'level': level, 'quantile': quantile,
                           'quantile_rank': rank, 'calibration_records': len(frame), 'calibration_compositions': len(values)})
        frame['regime'] = regime
        scores.append(frame)
    table = pd.DataFrame(output)
    path = out / 'secondary_calibration_quantiles.csv'
    if path.exists():
        pd.testing.assert_frame_equal(table, pd.read_csv(path), rtol=1e-12, atol=1e-12)
    table.to_csv(path, index=False)
    pd.concat(scores, ignore_index=True).to_csv(local / 'secondary_calibration_scores.csv', index=False)
    write_json(out / 'secondary_calibration_receipt.json', {'method_freeze_sha256': sha256(out / 'method_freeze.json'),
               'quantiles_sha256': sha256(path), 'scores_sha256': sha256(local / 'secondary_calibration_scores.csv'),
               'selection_performed': False, 'test_labels_used': False, 'analogy_adaptive_rejection_preserved': True})
    return path


def generate(root, smoke=False, destination=None):
    started = time.perf_counter()
    main = root / 'results/heldout'
    config = json.loads((root / 'configs/heldout.json').read_text()) if smoke else require_heldout_freeze(root)
    out = destination or (main / 'smoke' if smoke else main)
    local = out / 'local'
    if not smoke and destination is None and (main / 'prediction_commitment.json').exists():
        raise ValueError('Preserve existing protected prediction commitment; replay in isolated storage')
    local.mkdir(parents=True, exist_ok=True)
    if (main / 'outcome_receipt.json').exists() and not destination and not smoke:
        raise ValueError('Protected evaluation already performed; use isolated deterministic replay')
    registry = json.loads((main / 'model_registry.json').read_text())['models']
    selection = json.loads((main / 'development_selection.json').read_text())['lambda_by_workflow']
    identities, features, _ = identities_and_features(root)
    unlocked, unlocked_features, roles, pairs, _, _ = load_inputs(root)
    pred, quantities, links, candidates, blocks, elements = [], [], [], [], [], []
    for regime, assignment in roles.groupby('regime', sort=True):
        train, _ = training_development(unlocked, assignment)
        ids = set(assignment.loc[assignment.role == ('development' if smoke else 'test'), 'sample_id'])
        query = identities[identities.sample_id.isin(ids)].copy()
        qx = aligned(identities, features, query)
        result = predict_queries(root, regime, query, qx, train, aligned(unlocked, unlocked_features, train), pairs, registry, config)
        pred.append(result[0])
        quantities.append(result[1])
        links.append(result[2])
        candidates.append(result[3])
        blocks.append(result[4])
        elements.append(element_predictions(root, regime, query, qx, registry, config))
        np.save(local / f'{regime}__ensemble_predictions.npy', result[5], allow_pickle=False)
        write_json(local / f'{regime}__anchor_scale.json', result[6])
    table = pd.concat(quantities, ignore_index=True)
    rankings = ranking_tables(table, config, selection, constant_radii(root))
    interval_rows = []
    standard = pd.read_csv(root / 'results/analogy/reserved_calibration_quantiles.csv')
    secondary_path = main / 'secondary_calibration_quantiles.csv'
    if not smoke and not secondary_path.exists():
        raise ValueError('Frozen secondary calibration must precede protected prediction commitment')
    if smoke:
        # Unlocked pseudo-calibration scores only; never access additional reserved outcomes for debugging.
        old = pd.read_csv(root / 'results/analogy/local/uncertainty_features.csv')
        secondary = []
        for regime, block in old.groupby('regime'):
            values = composition_scores(block.assign(point_eV=block.predicted_gap_eV, scale_eV=block.ensemble_scale))
            secondary.extend({'regime': regime, 'level': level, 'quantile': conformal_quantile(values, level)[0]} for level in config['nominal_levels'])
        secondary = pd.DataFrame(secondary)
    else:
        secondary = pd.read_csv(secondary_path)
        receipt = json.loads((main / 'secondary_calibration_receipt.json').read_text())
        if receipt['method_freeze_sha256'] != sha256(main / 'method_freeze.json') or receipt['quantiles_sha256'] != sha256(secondary_path):
            raise ValueError('Secondary calibration freeze mismatch')
    for regime, block in table.groupby('regime'):
        for measure, source, scale in [('constant_scale', standard, np.ones(len(block))), ('secondary_ensemble_scale', secondary, np.maximum(.05, block.ensemble_sd.to_numpy()))]:
            for level in config['nominal_levels']:
                q = float(source[(source.regime == regime) & (source.level == level)]['quantile'].iloc[0])
                lower, upper = intervals(block.base_eV, scale, q)
                interval_rows.append(block.assign(measure=measure, level=level, lower_eV=lower, upper_eV=upper, conformal_quantile=q, scale_eV=scale))
    pd.concat(pred, ignore_index=True).to_csv(local / 'predictions.csv', index=False)
    table.to_csv(local / 'quantities.csv', index=False)
    pd.concat(links, ignore_index=True).to_csv(local / 'selected_anchors.csv', index=False)
    pd.concat(candidates, ignore_index=True).to_csv(local / 'eligible_anchors.csv', index=False)
    pd.concat(blocks, ignore_index=True).to_csv(local / 'dependence_blocks.csv', index=False)
    pd.concat(elements, ignore_index=True).to_csv(local / 'element_predictions.csv', index=False)
    pd.concat(interval_rows, ignore_index=True).to_csv(local / 'intervals.csv', index=False)
    rankings.to_csv(local / 'rankings.csv', index=False)
    candidate_ids = set(table.sample_id)
    selected_identities = identities[identities.sample_id.isin(candidate_ids)]
    selected_identities.to_csv(local / 'identities.csv', index=False)
    fractions = aligned(identities, features, selected_identities)['fractions']
    pd.DataFrame(fractions, index=selected_identities.canonical_id).to_csv(local / 'fractions.csv', index_label='canonical_id')
    commitment = {'partition': 'development_smoke' if smoke else 'protected_test', 'test_labels_used': False,
                  'prediction_runtime_seconds': time.perf_counter() - started,
                  'candidate_compositions_by_workflow': table.groupby('regime').canonical_id.nunique().to_dict(),
                  'artifacts_sha256': {name: sha256(local / name) for name in PREDICTION_FILES},
                  'auxiliary_sha256': {path.name: sha256(path) for path in local.iterdir() if path.name.endswith('__ensemble_predictions.npy') or path.name.endswith('__anchor_scale.json')},
                  'models_sha256': {key: item['sha256'] for key, item in registry.items()},
                  'created_at_utc': datetime.now(timezone.utc).isoformat(),
                  'method_freeze_sha256': None if smoke else sha256(main / 'method_freeze.json'),
                  'secondary_quantiles_sha256': None if smoke else sha256(secondary_path),
                  'analogy_constant_quantiles_sha256': sha256(root / 'results/analogy/reserved_calibration_quantiles.csv')}
    path = out / 'prediction_commitment.json'
    if path.exists() and not smoke and not destination:
        raise ValueError('Do not replace an existing protected prediction commitment')
    write_json(path, commitment)
    return out


def check_commitment(root, out):
    path = out / 'prediction_commitment.json'
    if not path.exists():
        raise ValueError('Prediction/ranking commitment required before outcome access')
    commitment = json.loads(path.read_text())
    for name, digest in commitment['artifacts_sha256'].items():
        if sha256(out / 'local' / name) != digest:
            raise ValueError(f'Frozen prediction/ranking artifact changed: {name}')
    for name, digest in commitment.get('auxiliary_sha256', {}).items():
        if sha256(out / 'local' / name) != digest:
            raise ValueError(f'Frozen member-prediction/scaling artifact changed: {name}')
    if commitment['partition'] == 'protected_test':
        require_heldout_freeze(root)
        if commitment['secondary_quantiles_sha256'] != sha256(root / 'results/heldout/secondary_calibration_quantiles.csv'):
            raise ValueError('Secondary quantiles changed after prediction commitment')
        receipt = json.loads((root / 'results/heldout/secondary_calibration_receipt.json').read_text())
        if receipt['scores_sha256'] != sha256(root / 'results/heldout/local/secondary_calibration_scores.csv'):
            raise ValueError('Secondary calibration score provenance changed')
        if commitment['method_freeze_sha256'] != sha256(root / 'results/heldout/method_freeze.json'):
            raise ValueError('Protected commitment refers to a different method freeze')
    return commitment


def evaluate(root, out, smoke=False):
    from .heldout_evaluation import evaluate_saved

    commitment = check_commitment(root, out)
    expected = 'development_smoke' if smoke else 'protected_test'
    if commitment['partition'] != expected:
        raise ValueError('Wrong partition for requested outcome evaluation')
    receipt_path = out / 'outcome_receipt.json'
    if receipt_path.exists():
        raise ValueError('Preserve first outcome evidence; reproduce only in an isolated directory')
    # This is the sole protected-outcome extraction call, after the commitment checks.
    rows, _, roles, _, _, _ = load_inputs(root, label_roles=('train', 'development') if smoke else ('test',))
    ids = set(pd.read_csv(out / 'local/identities.csv').sample_id)
    outcomes = rows[rows.sample_id.isin(ids)].copy()
    if set(outcomes.sample_id) != ids:
        raise ValueError('Missing/extra outcome IDs')
    config = json.loads((root / 'configs/heldout.json').read_text())
    if smoke:
        config = dict(config, bootstrap_replicates=30, random_rejection_replicates=10)
    receipt_path = out / 'outcome_receipt.json'
    if receipt_path.exists():
        raise ValueError('Preserve first outcome evidence; reproduce only in an isolated directory')
    started = time.perf_counter()
    outcomes.to_csv(out / 'local/outcomes.csv', index=False)
    evaluate_saved(out, outcomes, config)
    write_json(receipt_path, {'partition': expected, 'prediction_commitment_sha256': sha256(out / 'prediction_commitment.json'),
               'outcome_source_ids_sha256': __import__('hashlib').sha256('\n'.join(sorted(ids)).encode()).hexdigest(),
               'outcomes_sha256': sha256(out / 'local/outcomes.csv'), 'outcome_evaluation_runtime_seconds': time.perf_counter() - started,
               'first_evaluated_at_utc': datetime.now(timezone.utc).isoformat(), 'post_outcome_selection_performed': False,
               'outputs_sha256': {p.name: sha256(p) for p in sorted(out.glob('*.csv'))}})
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['prepare', 'smoke', 'freeze', 'calibrate', 'predict', 'evaluate'])
    args = parser.parse_args()
    root, out = Path.cwd(), Path.cwd() / 'results/heldout'
    if args.command == 'prepare':
        print(prepare(root))
    elif args.command == 'smoke':
        destination = generate(root, smoke=True)
        # Repeated debugging smoke owns only its ignored development outputs.
        receipt = destination / 'outcome_receipt.json'
        if receipt.exists():
            receipt.unlink()
        print(evaluate(root, destination, smoke=True))
    elif args.command == 'freeze':
        print(freeze(root))
    elif args.command == 'calibrate':
        print(secondary_calibrate(root))
    elif args.command == 'predict':
        print(generate(root))
    else:
        print(evaluate(root, out))


if __name__ == '__main__':
    main()
