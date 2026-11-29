"""No protected outcomes: check open-data smoke, method lineage and automated preconditions."""

import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import pandas as pd

from bandgap_atlas.data import sha256, write_json
from bandgap_atlas.m5_evaluation import evaluate_saved
from bandgap_atlas.m5_inference import identities_and_features
from bandgap_atlas.m5_screening import screening_metrics
from bandgap_atlas.milestone4 import load_inputs
from bandgap_atlas.milestone5 import PREDICTION_FILES, check_commitment, preflight, specification

root = Path(__file__).resolve().parents[1]
out = root / 'results/milestone5'
if (out / 'prediction_commitment.json').exists() or (out / 'outcome_receipt.json').exists():
    raise RuntimeError('Pre-test checks must precede protected generation/evaluation')
preflight(root)
smoke = out / 'smoke'
commitment = check_commitment(root, smoke)
assert commitment['partition'] == 'development_smoke'
rows, _, roles, _, _, _ = load_inputs(root)
forbidden = set(roles.loc[roles.role.isin(['test', 'calibration']), 'sample_id'])
identity = pd.read_csv(smoke / 'local/identities.csv')
assert not set(identity.sample_id) & forbidden
old4 = pd.read_csv(root / 'results/milestone4/local/predictions.csv')
current = pd.read_csv(out / 'local/development_predictions.csv')
for regime in ['chemical_system', 'random_composition']:
    for method in ['base_xgboost', 'historical_knn', 'pure_strict', 'generic_one', 'strict_selected', 'generic_selected', 'ensemble_mean']:
        a = current[(current.regime == regime) & (current.method == method)].sort_values('sample_id')
        b = old4[(old4.regime == regime) & (old4.sensitivity == 'primary') & (old4.method == method)].sort_values('sample_id')
        assert a.sample_id.tolist() == b.sample_id.tolist()
        np.testing.assert_allclose(a.predicted_gap_eV, b.predicted_gap_eV, rtol=1e-12, atol=1e-12)
lineage = pd.read_csv(out / 'local/classifier_lineage.csv')
for regime, block in lineage.groupby('regime'):
    assert set(block.sample_id) <= set(roles.loc[(roles.regime == regime) & (roles.role == 'train'), 'sample_id'])
    for _, fit in block.groupby('window'):
        assert not fit.canonical_id.duplicated().any()
# Recompute all smoke statistics from its persisted outcomes, never from protected data.
settings = dict(json.loads((root / 'configs/milestone5.json').read_text()), bootstrap_replicates=30, random_rejection_replicates=10)
with tempfile.TemporaryDirectory(prefix='m5_smoke_verify_', dir=root / '.cache') as directory:
    repeat = Path(directory)
    (repeat / 'local').mkdir()
    for name in PREDICTION_FILES:
        shutil.copy2(smoke / 'local' / name, repeat / 'local' / name)
    tables = evaluate_saved(repeat, pd.read_csv(smoke / 'local/outcomes.csv'), settings)
    for name in tables:
        pd.testing.assert_frame_equal(pd.read_csv(smoke / (name + '.csv')), pd.read_csv(repeat / (name + '.csv')), rtol=1e-12, atol=1e-12)
# Refresh the predeclared development screening summaries without model/selection changes.
identities, features, _ = identities_and_features(root)
fractions = dict(zip(identities.canonical_id, features['fractions'], strict=True))
ranks = pd.read_csv(out / 'local/development_rankings.csv')
screening_metrics(ranks, rows, identities, fractions, settings).to_csv(out / 'development_screening.csv', index=False)
selected = json.loads((out / 'development_selection.json').read_text())
assert selected['history_sha256'] == preflight(root)
for regime, strength in selected['lambda_by_workflow'].items():
    grid = pd.read_csv(out / 'development_lambda_grid.csv')
    grid = grid[grid.regime == regime]
    best = grid.sort_values(['pessimistic_precision_at_20', 'lambda'], ascending=[False, True]).iloc[0]
    assert strength == best['lambda']
xml = root / 'results/manifests/pytest.xml'
suites = list(ElementTree.parse(xml).getroot().iter('testsuite'))
tests = {name: sum(int(s.attrib[name]) for s in suites) for name in ['tests', 'failures', 'errors', 'skipped']}
assert tests['tests'] >= 73 and tests['failures'] == tests['errors'] == tests['skipped'] == 0
assert any(t.attrib.get('name') == 'test_method_freeze_rejects_stale_pretest_validation' for t in ElementTree.parse(xml).getroot().iter('testcase'))
subprocess.run([str(root / '.venv/bin/ruff'), 'check', 'src', 'tests', 'scripts'], cwd=root, check=True)
write_json(out / 'smoke_verification.json', {'passed': True, 'partition': 'development_only', 'all_smoke_statistics_reproduced': True,
    'historical_M4_development_predictions_matched': True, 'classifier_training_boundaries_verified': True,
    'protected_labels_used': False, 'smoke_commitment_sha256': sha256(smoke / 'prediction_commitment.json')})
spec = specification(root, out)
write_json(out / 'pretest_validation.json', {'passed': True, 'tests': tests, 'junit_sha256': sha256(xml),
    'specification_sha256': hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest(),
    'script_sha256': sha256(Path(__file__)), 'history_preserved': True, 'protected_predictions_generated': False,
    'development_selection_complete': True})
shutil.copy2(xml, out / 'local/pretest_pytest.xml')
print(json.dumps({'passed': True, 'tests': tests, 'protected_outcomes_used': False}, indent=2))
