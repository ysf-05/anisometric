"""Verify the protected commitment using identities and predictions, without outcomes."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from bandgap_atlas.data import sha256, write_json
from bandgap_atlas.m5_screening import ranking_tables
from bandgap_atlas.milestone5 import check_commitment, constant_radii, preflight, require_m5_freeze

root = Path(__file__).resolve().parents[1]
out = root / 'results/milestone5'
if (out / 'outcome_receipt.json').exists():
    raise RuntimeError('This pre-outcome verification must precede the first evaluation')
config = require_m5_freeze(root)
preflight(root)
commitment = check_commitment(root, out)
assert commitment['partition'] == 'protected_test' and not commitment['test_labels_used']
local = out / 'local'
identities = pd.read_csv(local / 'identities.csv')
roles = pd.read_csv(root / 'results/baselines/local/active_roles.csv')
expected = set(roles.loc[roles.role == 'test', 'sample_id'])
assert set(identities.sample_id) == expected
assert len(identities) == identities.canonical_id.nunique() == 921
assert identities.chemical_system.nunique() == 740
tables = {name: pd.read_csv(local / name) for name in commitment['artifacts_sha256'] if name != 'fractions.csv'}
for name, frame in tables.items():
    assert not {'gap_eV', 'target', 'outcome', 'absolute_error', 'definite_hit', 'possible_hit'} & set(frame.columns), name
predictions, quantities = tables['predictions.csv'], tables['quantities.csv']
for regime, block in quantities.groupby('regime', sort=True):
    assert set(block.sample_id) == expected and block.canonical_id.is_unique
    for method, fitted in predictions[predictions.regime == regime].groupby('method'):
        assert set(fitted.sample_id) == expected and fitted.canonical_id.is_unique, method
    members = np.load(local / f'{regime}__ensemble_predictions.npy', allow_pickle=False)
    assert members.shape == (12, 921)
    np.testing.assert_allclose(members.std(axis=0, ddof=1), block.ensemble_sd, rtol=1e-12, atol=1e-12)
    mean = predictions[(predictions.regime == regime) & (predictions.method == 'ensemble_mean')]
    assert mean.sample_id.tolist() == block.sample_id.tolist()
    np.testing.assert_allclose(members.mean(axis=0), mean.predicted_gap_eV, rtol=1e-12, atol=1e-12)
    base = predictions[(predictions.regime == regime) & (predictions.method == 'base_xgboost')]
    generic = predictions[(predictions.regime == regime) & (predictions.method == 'generic_selected')]
    np.testing.assert_array_equal(base.predicted_gap_eV, generic.predicted_gap_eV)
selection = json.loads((out / 'development_selection.json').read_text())['lambda_by_workflow']
reranked = ranking_tables(quantities, config, selection, constant_radii(root))
pd.testing.assert_frame_equal(tables['rankings.csv'].drop(columns='score'), reranked.drop(columns='score'), check_dtype=False, rtol=1e-12, atol=1e-12)
# Classifier outputs were float32 before CSV serialisation; quantities use its
# short decimal representation, while ranking negation promoted it to float64.
# Verify exact identities/order above, then the documented numeric round trip.
classifier = reranked.method == 'classifier'
np.testing.assert_allclose(tables['rankings.csv'].loc[classifier, 'score'], reranked.loc[classifier, 'score'], rtol=1e-7, atol=1e-8)
np.testing.assert_allclose(tables['rankings.csv'].loc[~classifier, 'score'], reranked.loc[~classifier, 'score'], rtol=1e-12, atol=1e-12)
for _, ranks in tables['rankings.csv'].groupby(['regime', 'window', 'method']):
    assert set(ranks.sample_id) == expected
    assert sorted(ranks['rank']) == list(range(1, 922))
    for budget in config['budgets']:
        assert ranks[f'selected_K{budget}'].sum() == budget
        assert (ranks[f'selected_K{budget}'] == (ranks['rank'] <= budget)).all()
write_json(out / 'prediction_validation.json', {
    'passed': True, 'protected_labels_used': False, 'candidate_records': 921,
    'candidate_compositions': 921, 'candidate_systems': 740,
    'methods_per_workflow': int(predictions.method.nunique()),
    'complete_ranking_groups': tables['rankings.csv'].groupby(['regime', 'window', 'method']).ngroups,
    'ranking_order_and_selections_recomputed_identically': True,
    'classifier_score_roundtrip_maximum_absolute_difference': float(np.abs(tables['rankings.csv'].loc[classifier, 'score'] - reranked.loc[classifier, 'score']).max()),
    'ensemble_member_statistics_verified': True,
    'M1_M4_history_preserved': True,
    'prediction_commitment_sha256': sha256(out / 'prediction_commitment.json'),
    'method_freeze_sha256': sha256(out / 'method_freeze.json'),
    'script_sha256': sha256(Path(__file__)),
})
print('Protected prediction commitment verified: 921 compositions, 740 systems; no outcomes accessed.')
