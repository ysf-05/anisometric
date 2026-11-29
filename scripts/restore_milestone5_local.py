"""Reconstruct missing M5 models in isolation, enforcing the original frozen bytes."""

import argparse
import json
import shutil
import time
from pathlib import Path

import pandas as pd

from bandgap_atlas.data import sha256, write_json
from bandgap_atlas.m5_inference import prepare_models
from bandgap_atlas.milestone5 import history_hashes

parser = argparse.ArgumentParser()
parser.add_argument('--verify-refit', action='store_true', help='Also reconstruct when all frozen models exist')
parser.add_argument('--source', type=Path, help='Verify an already completed isolated refit without repeating fitting')
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
out = root / 'results/milestone5'
spec = json.loads((out / 'method_freeze.json').read_text())['specification']
assert sha256(root / 'configs/milestone5.json') == spec['config_sha256']
assert sha256(root / 'research/protocol_milestone5.md') == spec['protocol_sha256']
assert history_hashes(root) == spec['history_sha256']
for path, digest in spec['inference_and_evaluation_code_sha256'].items():
    assert sha256(root / path) == digest, path
registry = json.loads((out / 'model_registry.json').read_text())['models']
assert sha256(out / 'model_registry.json') == spec['model_registry_sha256']
missing = []
for key, item in registry.items():
    path = root / item['path']
    if not path.exists():
        if not path.is_relative_to(out / 'local'):
            raise RuntimeError('Restore historical M2/M4 inputs/models first')
        missing.append(key)
    else:
        assert sha256(path) == item['sha256'] == spec['model_sha256'][key], key
started = time.perf_counter()
destination = args.source.resolve() if args.source else out / 'local/model_reconstruction'
refit_verified = args.verify_refit or bool(missing) or args.source is not None
if refit_verified:
    if args.source:
        actual = json.loads((destination / 'model_registry.json').read_text())['models']
    else:
        if destination.exists():
            raise RuntimeError('Preserve existing reconstruction; use --source to verify it without another refit')
        actual = prepare_models(root, destination, spec['configuration'])
    assert set(actual) == set(registry)
    for key, item in actual.items():
        assert sha256(root / item['path']) == item['sha256'], key
        assert item['sha256'] == registry[key]['sha256'], key
        assert item['training_ids_sha256'] == registry[key]['training_ids_sha256'], key
        assert item['indices'] == registry[key]['indices'], key
        assert item['representation'] == registry[key]['representation'], key
    keys = ['regime', 'window', 'threshold']
    # JSON freeze key sorting changes window iteration order only.
    expected_metrics = pd.read_csv(out / 'development_classification.csv').sort_values(keys).reset_index(drop=True)
    actual_metrics = pd.read_csv(destination / 'development_classification.csv').sort_values(keys).reset_index(drop=True)
    pd.testing.assert_frame_equal(expected_metrics, actual_metrics, rtol=1e-12, atol=1e-12)
    # Transfer only missing models after every reconstructed model has passed.
    for key in missing:
        path = root / registry[key]['path']
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / actual[key]['path'], path)
for key, item in registry.items():
    assert sha256(root / item['path']) == item['sha256'] == spec['model_sha256'][key]
write_json(out / 'model_restoration.json', {
    'passed': True, 'registered_models_verified': len(registry),
    'distinct_models_verified': len({item['path'] for item in registry.values()}),
    'isolated_refit_verified': refit_verified,
    'isolated_refit_preparation_runtime_seconds': json.loads((destination / 'preparation.json').read_text())['runtime_seconds'] if refit_verified else None,
    'restored_models': len(missing), 'runtime_seconds': time.perf_counter() - started,
    'calibration_or_test_labels_used_for_refitting': False,
    'historical_evidence_unchanged': history_hashes(root) == spec['history_sha256'],
    'script_sha256': sha256(Path(__file__)),
})
print('M5 model reconstruction verified against frozen bytes and original fitting identities.')
