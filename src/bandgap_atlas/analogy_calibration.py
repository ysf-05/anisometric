"""Freeze first, then calibrate; never evaluates protected empirical test coverage."""

import argparse
import json
import pickle
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .analogy import load_inputs, verify
from .baselines import nonnegative
from .data import sha256, write_json
from .uncertainty import PredictedGapScale, composition_scores, conformal_quantile

INFERENCE_FILES = ['baselines.py', 'features.py', 'domains.py', 'analogy_matching.py', 'uncertainty.py',
                   'analogy_statistics.py', 'analogy.py', 'analogy_calibration.py', 'screening.py']


def frozen_spec(root, out):
    config = json.loads((root / 'configs/analogy.json').read_text())
    selected = json.loads((out / 'selection.json').read_text())
    model_files = json.loads((out / 'fits.json').read_text())['saved_models']
    return {'configuration': config, 'selected_methods': selected,
            'development_manifest_sha256': sha256(out / 'manifest.json'),
            'roles_sha256': sha256(root / 'results/baselines/local/active_roles.csv'),
            'primary_point_model': 'base_xgboost', 'calibration_unit': config['calibration_unit'],
            'calibration_levels': config['nominal_levels'], 'model_files': model_files,
            'model_sha256': {name: sha256(out / 'local' / name) for name in model_files.values()},
            'error_bin_sha256': {regime: sha256(out / 'local' / f'{regime}__primary__error_bins.json') for regime in selected['correction']},
            'inference_code_sha256': {name: sha256(root / 'src/bandgap_atlas' / name) for name in INFERENCE_FILES},
            'screening_status': 'interfaces frozen; no protected rankings/outcomes',
            'test_evaluation_authorised': False}


def freeze_methods(root, out):
    verify(root, out)
    if json.loads((out / 'manifest.json').read_text())['smoke']:
        raise ValueError('Cannot freeze production methods from smoke results')
    spec = frozen_spec(root, out)
    path = out / 'final_method_freeze.json'
    if path.exists():
        frozen = json.loads(path.read_text())
        if frozen['specification'] != spec:
            raise ValueError('Frozen point/uncertainty procedures changed')
    else:
        write_json(path, {'frozen_at_utc': datetime.now(timezone.utc).isoformat(), 'specification': spec,
                          'reserved_calibration_labels_used_before_freeze': False})
    return path


def require_frozen(root, out):
    path = out / 'final_method_freeze.json'
    if not path.exists():
        raise ValueError('Method freeze required before reserved calibration access')
    frozen = json.loads(path.read_text())
    if frozen['specification'] != frozen_spec(root, out):
        raise ValueError('Frozen procedure, models, code or selection changed')
    return frozen['specification']


def calibration_quantiles(frame, levels):
    scores = composition_scores(frame)
    output = []
    for level in levels:
        q, k = conformal_quantile(scores.to_numpy(), level)
        output.append({'level': level, 'quantile': q, 'quantile_rank': k,
                       'calibration_records': len(frame), 'calibration_compositions': len(scores),
                       'calibration_systems': frame.chemical_system.nunique()})
    return output, scores


def calibrate(root, out):
    # All scientific selection and code/model verification precedes label extraction.
    spec = require_frozen(root, out)
    path = out / 'final_method_freeze.json'
    config = spec['configuration']
    local = out / 'local'
    rows, features, roles, _pairs, provenance, _definitions = load_inputs(root, label_roles=('calibration',))
    cal_ids = set(roles.loc[roles.role == 'calibration', 'sample_id'])
    test_ids = set(roles.loc[roles.role == 'test', 'sample_id'])
    if set(rows.sample_id) != cal_ids or set(rows.sample_id) & test_ids:
        raise ValueError('Reserved calibration extraction crossed test boundary')
    quantiles, predictions, score_tables = [], [], []
    adaptive = spec['selected_methods']['uncertainty']['selected_adaptive_scale']
    for regime in spec['selected_methods']['correction']:
        model = pickle.loads((local / spec['model_files'][f'{regime}__primary__base']).read_bytes())
        point = nonnegative(model.predict(features['magpie_safe']))
        scales = {'constant_scale': np.ones(len(rows))}
        if adaptive == 'predicted_gap_scale':
            fitted = json.loads((local / f'{regime}__primary__error_bins.json').read_text())
            scale = PredictedGapScale(config['predicted_gap_bin_edges_eV'], config['minimum_error_bin_compositions'], config['uncertainty_floor_eV'])
            scale.bins_, scale.global_scale_ = fitted['bins'], fitted['global_scale_eV']
            scales[adaptive] = scale.predict(point)
        elif adaptive == 'ensemble_scale':
            members = []
            for seed in config['ensemble_seeds']:
                member = pickle.loads((local / spec['model_files'][f'{regime}__primary__ensemble_{seed}']).read_bytes())
                members.append(nonnegative(member.predict(features['magpie_safe'])))
            scales[adaptive] = np.maximum(config['uncertainty_floor_eV'], np.asarray(members).std(axis=0, ddof=1))
        for measure, values in scales.items():
            frame = rows[['sample_id', 'canonical_id', 'chemical_system', 'gap_eV']].copy()
            frame['point_eV'], frame['scale_eV'], frame['measure'], frame['regime'] = point, values, measure, regime
            summary, scores = calibration_quantiles(frame, config['nominal_levels'])
            predictions.append(frame)
            scores = scores.rename('conformity_score').reset_index()
            scores['regime'], scores['measure'] = regime, measure
            score_tables.append(scores)
            quantiles.extend({'regime': regime, 'measure': measure, **row} for row in summary)
    destination = out / 'reserved_calibration_quantiles.csv'
    table = pd.DataFrame(quantiles)
    if destination.exists():
        pd.testing.assert_frame_equal(table, pd.read_csv(destination), rtol=1e-12, atol=1e-12)
    table.to_csv(destination, index=False)
    pd.concat(predictions, ignore_index=True).to_csv(local / 'reserved_calibration_predictions.csv', index=False)
    pd.concat(score_tables, ignore_index=True).to_csv(local / 'reserved_calibration_scores.csv', index=False)
    receipt = {'method_freeze_sha256': sha256(path), 'raw_sha256': provenance['sha256'], 'roles_sha256': spec['roles_sha256'],
               'use': 'construct reserved composition-unit conformal quantiles only',
               'empirical_coverage_computed': False, 'selection_performed': False, 'test_predictions_generated': False,
               'calibration_records': len(rows), 'calibration_compositions': rows.canonical_id.nunique(),
               'quantiles_sha256': sha256(destination),
               'predictions_sha256': sha256(local / 'reserved_calibration_predictions.csv'),
               'scores_sha256': sha256(local / 'reserved_calibration_scores.csv')}
    receipt_path = out / 'reserved_calibration.json'
    if receipt_path.exists() and json.loads(receipt_path.read_text()) != receipt:
        raise ValueError('Reserved calibration provenance changed')
    write_json(receipt_path, receipt)
    return table


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['freeze', 'calibrate'])
    args = parser.parse_args()
    root, out = Path.cwd(), Path.cwd() / 'results/analogy'
    print(freeze_methods(root, out) if args.command == 'freeze' else calibrate(root, out).to_string(index=False))


if __name__ == '__main__':
    main()
