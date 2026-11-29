"""Training/development lineage and fixed-model verification before the secondary test."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from bandgap_superconductivity.data import labels, load_identities, select_features
from bandgap_superconductivity.experiment import (
    ids_hash,
    method_specification,
    predict_queries,
    trusted,
)
from bandgap_superconductivity.statistics import fit_error_scale

from bandgap_atlas.data import sha256, write_json

root = Path(__file__).resolve().parents[1]
out = root / 'results/superconductivity'
if (out / 'prediction_commitment.json').exists():
    raise RuntimeError('Preparation verification must precede the protected commitment')
spec = method_specification(root)
config = spec['configuration']
units, features, roles = load_identities(root)
training_ids = set(roles.loc[roles.role == 'train', 'canonical_id'])
train = pd.read_csv(out / 'local/training_units.csv')
assert set(train.canonical_id) == training_ids and train.canonical_id.is_unique and train.role.eq('train').all()
permitted = labels(root)
medians = permitted.groupby('canonical_id').Tc_K.median()
np.testing.assert_allclose(train.median_Tc_K, train.canonical_id.map(medians), rtol=1e-12, atol=1e-12)
oof = pd.read_csv(out / 'local/oof_predictions.csv')
assert set(oof.canonical_id) == training_ids and oof.canonical_id.is_unique
np.testing.assert_allclose(oof.residual_K, oof.median_Tc_K - oof.oof_prediction_K, rtol=1e-12, atol=1e-12)
lineage = pd.read_csv(out / 'local/oof_lineage.csv')
manifest = json.loads((out / 'model_manifest.json').read_text())['models']
for fold, block in lineage.groupby('fold'):
    fitting, held = block[block.role == 'fit'], block[block.role == 'held']
    assert set(fitting.canonical_id) | set(held.canonical_id) == training_ids
    assert not set(fitting.chemical_system) & set(held.chemical_system)
    assert ids_hash(fitting.canonical_id) == manifest[f'oof_{fold}']['training_ids_sha256']
    assert set(oof.loc[oof.fold == fold, 'canonical_id']) == set(held.canonical_id)
draws = pd.read_csv(out / 'local/ensemble_draws.csv')
for seed, block in draws.groupby('seed'):
    assert len(block) == train.chemical_system.nunique()
    sampled = [value for system in block.chemical_system for value in train.loc[train.chemical_system == system, 'canonical_id']]
    assert ids_hash(sampled) == manifest[f'ensemble_{seed}']['training_ids_sha256']
    assert len(sampled) == manifest[f'ensemble_{seed}']['fit_composition_occurrences']
scale = json.loads((out / 'local/error_scale.json').read_text())
recalculated = fit_error_scale(oof.oof_prediction_K.to_numpy(), oof.median_Tc_K.to_numpy(), config)
np.testing.assert_allclose(scale['edges_K'], recalculated['edges_K'], rtol=1e-12, atol=1e-12)
np.testing.assert_allclose([v['scale_K'] for v in scale['bins']], [v['scale_K'] for v in recalculated['bins']], rtol=1e-12, atol=1e-12)
assert [v['compositions'] for v in scale['bins']] == [v['compositions'] for v in recalculated['bins']]
base = trusted(out / 'local', manifest['base'])
actual = base.named_steps['model'].get_params()
assert all(actual[key] == value for key, value in config['xgboost_parameters'].items())
query = units[units.canonical_id.isin(roles.loc[roles.role == 'development', 'canonical_id'])]
selection = json.loads((out / 'development_selection.json').read_text())
for kind, strength in selection['strengths'].items():
    if selection['analogue_experiment']:
        candidates = [row for row in selection['trials'] if row['kind'] == kind]
        assert strength == min(candidates, key=lambda row: (row['MAE_K'], row['alpha']))['alpha']
prediction, _, _ = predict_queries(query, select_features(units, features, query), out / 'local', manifest, config,
    pd.read_csv(out / 'local/strict_pairs.csv'), selection['analogue_experiment'], selection['strengths'])
saved = pd.read_csv(out / 'local/development_predictions.csv', keep_default_na=False)
raw_columns = [name for name in saved if name.endswith('_unclipped_K')]
pd.testing.assert_frame_equal(saved.drop(columns=raw_columns), prediction.drop(columns=raw_columns), rtol=1e-12, atol=1e-12)
# XGBoost raw outputs were float32 when serialised, unlike the explicitly
# float64 nonnegative scientific predictions. Compare at float32 precision.
np.testing.assert_allclose(saved[raw_columns], prediction[raw_columns], rtol=1e-7, atol=1e-6)
write_json(out / 'preparation_verification.json', {'passed': True, 'model_manifest_sha256': sha256(out / 'model_manifest.json'),
    'selection_sha256': sha256(out / 'development_selection.json'), 'training_compositions': len(train),
    'oof_system_isolation_verified': True, 'ensemble_draws_verified': True, 'development_predictions_reproduced': True,
    'raw_float32_csv_maximum_absolute_difference_K': float(np.abs(saved[raw_columns].to_numpy() - prediction[raw_columns].to_numpy()).max()),
    'frozen_bandgap_XGBoost_parameters_reused': True, 'Kelvin_scale_verified': True, 'test_outcomes_used': False,
    'script_sha256': sha256(Path(__file__))})
print('Secondary preparation verified: train-only medians/preprocessing/OOF/draws, exact development predictions, frozen choices.')
