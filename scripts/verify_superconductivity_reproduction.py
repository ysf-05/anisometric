"""Isolated fixed secondary inference/statistics replay and training-only model reconstruction."""

import json
import pickle
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bandgap_superconductivity.data import load_identities, select_features
from bandgap_superconductivity.experiment import (
    check_commitment,
    evaluate,
    fit_models,
    generate,
    require_frozen,
)

from bandgap_atlas.data import sha256, write_json

root = Path(__file__).resolve().parents[1]
out = root / 'results/superconductivity'
config = require_frozen(root)
if not (out / 'outcome_receipt.json').exists():
    raise RuntimeError('Complete the original protected evaluation before deterministic replay')
original = check_commitment(root, out)
before = {path.name: sha256(path) for path in out.glob('*') if path.is_file()}
repeat = out / 'local/reproduction'
started = time.perf_counter()
if not repeat.exists():
    generate(root, destination=repeat)
assert original['files_sha256'] == check_commitment(root, repeat)['files_sha256']
if not (repeat / 'outcome_receipt.json').exists():
    evaluate(root, repeat)
tables = json.loads((out / 'statistics_manifest.json').read_text())['tables']
checks = {}
for name in tables:
    pd.testing.assert_frame_equal(pd.read_csv(out / (name + '.csv')), pd.read_csv(repeat / (name + '.csv')), rtol=1e-12, atol=1e-12)
    checks[name] = sha256(out / (name + '.csv')) == sha256(repeat / (name + '.csv'))
assert all(checks.values())
assert sha256(out / 'local/protected_outcomes.csv') == sha256(repeat / 'local/protected_outcomes.csv')
verification_seconds = time.perf_counter() - started
model_destination = out / 'local/model_reproduction'
train = pd.read_csv(out / 'local/training_units.csv', float_precision='round_trip')
units, features, _ = load_identities(root)
model_started = time.perf_counter()
expected = json.loads((out / 'model_manifest.json').read_text())['models']
if not model_destination.exists():
    manifest, fits, _ = fit_models(train, select_features(units, features, train), config, model_destination)
    write_json(model_destination / 'manifest.json', {'models': manifest, 'fits': fits})
# Verify existing completed refits without fitting again; never replace originals.
byte_checks = {key: sha256(model_destination / item['filename']) == item['sha256'] for key, item in expected.items()}
semantic = {}
for key, item in expected.items():
    if byte_checks[key]:
        semantic[key] = True
        continue
    first = pickle.loads((out / 'local' / item['filename']).read_bytes())
    second = pickle.loads((model_destination / item['filename']).read_bytes())
    if key == 'distance_reference':
        for name in ['scaled_training', 'fractions']:
            np.testing.assert_array_equal(first[name], second[name])
        assert first['training_ids'] == second['training_ids']
        for name in ['center_', 'scale_', 'floor_', 'std_', 'iqr_', 'minimum_', 'maximum_']:
            np.testing.assert_array_equal(getattr(first['scaler'], name), getattr(second['scaler'], name))
        np.testing.assert_array_equal(first['imputer'].statistics_, second['imputer'].statistics_)
    else:
        np.testing.assert_array_equal(first.named_steps['imputer'].statistics_, second.named_steps['imputer'].statistics_)
        if key == 'dummy':
            np.testing.assert_array_equal(first.named_steps['model'].constant_, second.named_steps['model'].constant_)
        elif key == 'knn':
            for name in ['mean_', 'var_', 'scale_']:
                np.testing.assert_array_equal(getattr(first.named_steps['scaler'], name), getattr(second.named_steps['scaler'], name))
            for name in ['_fit_X', '_y']:
                np.testing.assert_array_equal(getattr(first.named_steps['model'], name), getattr(second.named_steps['model'], name))
        else:
            assert first.named_steps['model'].get_booster().save_raw() == second.named_steps['model'].get_booster().save_raw()
    semantic[key] = True
model_files = ['oof_predictions.csv', 'oof_lineage.csv', 'ensemble_draws.csv', 'error_scale.json', 'training_units.csv']
for name in model_files:
    assert sha256(model_destination / name) == sha256(out / 'local' / name), name
for name, value in before.items():
    assert sha256(out / name) == value, name
source = out / 'local/model_reproduction_from_source'
source_bytes, source_boosters = {}, {}
if source.exists():
    for key, item in expected.items():
        source_bytes[key] = sha256(source / item['filename']) == item['sha256']
        if key not in ['dummy', 'knn', 'distance_reference']:
            first = pickle.loads((out / 'local' / item['filename']).read_bytes())
            second = pickle.loads((source / item['filename']).read_bytes())
            source_boosters[key] = first.named_steps['model'].get_booster().save_raw() == second.named_steps['model'].get_booster().save_raw()
    assert all(source_boosters.values())
replay_commitment = json.loads((repeat / 'prediction_commitment.json').read_text())
replay_receipt = json.loads((repeat / 'outcome_receipt.json').read_text())
write_json(out / 'reproducibility.json', {'passed': True, 'prediction_rank_member_artifacts_byte_identical': True,
    'all_statistics_byte_identical': checks, 'protected_outcomes_byte_identical': True,
    'model_artifact_byte_checks_CSV_reconstruction': byte_checks,
    'all_refitted_model_numeric_states_identical': semantic,
    'source_reconstruction_pickle_byte_checks': source_bytes,
    'source_reconstruction_native_XGBoost_buffers_identical': source_boosters,
    'pickle_serialisation_limit': 'Original frozen artifacts remain unchanged. Reconstructed Python pickle bytes vary for some routes despite identical checked numerical fitted state; differing files are never copied over originals.',
    'OOF_draw_scale_and_training_lineage_byte_identical': True,
    'refit_count_per_full_reconstruction': 21, 'registered_artifacts': len(expected),
    'fixed_replay_inference_plus_statistics_recorded_seconds': replay_commitment['inference_runtime_seconds'] + replay_receipt['runtime_seconds'],
    'replay_verification_seconds': verification_seconds,
    'model_state_verification_seconds': time.perf_counter() - model_started,
    'original_evidence_preserved': True, 'selection_reopened': False, 'same_environment_only': True,
    'original_commitment_sha256': sha256(out / 'prediction_commitment.json'),
    'original_outcome_receipt_sha256': sha256(out / 'outcome_receipt.json'), 'script_sha256': sha256(Path(__file__))})
print('Secondary replay: five committed artifacts and eight statistics tables byte-identical; all refitted numerical states verified, with pickle-byte limits disclosed.')
