"""Post-evaluation integrity check: in-memory test-label mutation cannot alter inference."""

import json
import time
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from bandgap_atlas.data import load_official, sha256, write_json
from bandgap_atlas.milestone5 import check_commitment, generate

root = Path(__file__).resolve().parents[1]
out = root / 'results/milestone5'
if not (out / 'outcome_receipt.json').exists():
    raise RuntimeError('This additional full inference check is run after the original fixed evaluation')
original = check_commitment(root, out)
raw, provenance = load_official(root)
roles = pd.read_csv(root / 'results/baselines/local/active_roles.csv')
ids = set(roles.loc[roles.role == 'test', 'sample_id'])
positions = [i for i in range(len(raw)) if f'mbeg-{i:05d}' in ids]
altered = raw.copy()
altered.loc[positions, 'gap expt'] = np.where(np.arange(len(positions)) % 2, 1e99, -1e99)
destination = out / 'local/label_mutation_verification'
if destination.exists():
    raise RuntimeError('Preserve the existing mutation verification; do not overwrite it')
started = time.perf_counter()
# Only loader return values are changed in memory. Official bytes, checksums,
# original committed predictions and observed outcome files are never written.
with patch('bandgap_atlas.m5_inference.load_official', return_value=(altered, provenance)), patch('bandgap_atlas.milestone4.load_official', return_value=(altered, provenance)):
    generate(root, destination=destination)
mutated = check_commitment(root, destination)
assert original['artifacts_sha256'] == mutated['artifacts_sha256']
assert original['auxiliary_sha256'] == mutated['auxiliary_sha256']
check_commitment(root, out)
write_json(out / 'label_mutation_verification.json', {
    'passed': True, 'timing': 'additional integrity verification after original protected evaluation',
    'mutated_test_labels_in_memory': len(positions), 'raw_bytes_changed': False,
    'predictions_scores_ranks_and_selected_id_artifacts_byte_identical': True,
    'all_14_prediction_artifacts_byte_identical': True,
    'outcome_evaluation_or_selection_repeated': False,
    'runtime_seconds': time.perf_counter() - started,
    'original_prediction_commitment_sha256': sha256(out / 'prediction_commitment.json'),
    'mutation_prediction_commitment_sha256': sha256(destination / 'prediction_commitment.json'),
    'script_sha256': sha256(Path(__file__)),
})
print(json.dumps({'passed': True, 'test_labels_mutated_in_memory': len(positions), 'all_14_artifacts_byte_identical': True}))
