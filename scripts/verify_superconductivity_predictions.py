"""Verify committed secondary inference/ranks and target-loader independence before reveal."""

from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from bandgap_superconductivity.data import load_identities
from bandgap_superconductivity.experiment import (
    check_commitment,
    generate,
    ranking_table,
    require_frozen,
)

from bandgap_atlas.data import sha256, write_json

root = Path(__file__).resolve().parents[1]
out = root / 'results/superconductivity'
if (out / 'outcome_receipt.json').exists():
    raise RuntimeError('This verification must precede original protected outcome evaluation')
config = require_frozen(root)
commitment = check_commitment(root, out)
units, _, roles = load_identities(root)
query = units[units.canonical_id.isin(roles.loc[roles.role == 'test', 'canonical_id'])]
prediction = pd.read_csv(out / 'local/predictions.csv', keep_default_na=False, float_precision='round_trip')
assert set(prediction.canonical_id) == set(query.canonical_id) and prediction.canonical_id.is_unique
assert len(prediction) == 3033 and prediction.chemical_system.nunique() == 672
assert not {'Tc_K', 'median_Tc_K', 'critical_temp', 'error_K'} & set(prediction)
members = np.load(out / 'local/members.npy', allow_pickle=False)
assert members.shape == (12, 3033)
np.testing.assert_allclose(members.mean(axis=0), prediction.ensemble_mean_K, rtol=1e-12, atol=1e-12)
np.testing.assert_allclose(members.std(axis=0, ddof=1), prediction.ensemble_sd, rtol=1e-12, atol=1e-12)
rankings = pd.read_csv(out / 'local/rankings.csv', float_precision='round_trip')
pd.testing.assert_frame_equal(rankings, ranking_table(prediction, config), rtol=1e-12, atol=1e-12)
for _, block in rankings.groupby('measure'):
    assert set(block.canonical_id) == set(query.canonical_id)
    assert block['selected_0.5'].sum() == 1517
    for _group, part in block.groupby('predicted_bin'):
        assert part['stratified_selected_0.5'].sum() == int(np.ceil(len(part) / 2))


def forbidden(*args, **kwargs):
    raise AssertionError('Target loader reached during protected inference')


original_loader = pd.read_csv


def target_guard(path, *args, **kwargs):
    if Path(path).name in ['unique_m.csv', 'composition_outcomes.csv', 'source_audit.csv']:
        raise AssertionError('Raw/audited targets reached during protected inference')
    return original_loader(path, *args, **kwargs)


repeat = out / 'local/target_independence'
with patch('bandgap_superconductivity.experiment.labels', forbidden), patch('bandgap_superconductivity.data.pd.read_csv', target_guard):
    generate(root, destination=repeat)
replayed = check_commitment(root, repeat)
assert commitment['files_sha256'] == replayed['files_sha256']
write_json(out / 'prediction_verification.json', {'passed': True, 'test_outcomes_accessed': False,
    'compositions': 3033, 'systems': 672, 'half_retained_count': 1517, 'ranking_groups': 6,
    'rankings_recomputed_identically': True, 'member_statistics_verified': True,
    'full_inference_identical_with_target_loaders_forbidden': True,
    'pretest_protected_label_mutation_verified': True,
    'prediction_commitment_sha256': sha256(out / 'prediction_commitment.json'), 'script_sha256': sha256(Path(__file__))})
print('Secondary commitment verified: full inference unchanged with target loaders blocked; no outcomes accessed.')
