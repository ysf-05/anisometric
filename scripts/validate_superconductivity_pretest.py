"""Check smoke/lineage/tests and bind them to the secondary design before fitting."""

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import pandas as pd
from bandgap_superconductivity.data import load_identities
from bandgap_superconductivity.experiment import design_specification, digest
from bandgap_superconductivity.statistics import metric, predict_scale

from bandgap_atlas.data import sha256, write_json

root = Path(__file__).resolve().parents[1]
out = root / 'results/superconductivity'
if (out / 'design_freeze.json').exists() or (out / 'prediction_commitment.json').exists():
    raise RuntimeError('Pretest validation must precede full preparation and protected evaluation')
units, features, roles = load_identities(root)
assert not {'Tc_K', 'median_Tc_K', 'critical_temp'} & set(units)
assert all(len(matrix) == len(units) for matrix in features.values())
for role, block in roles.groupby('role'):
    assert not set(block.chemical_system) & set(roles.loc[roles.role != role, 'chemical_system'])
report = json.loads((out / 'feasibility.json').read_text())
assert report['passed']
smoke = out / 'smoke'
assert json.loads((smoke / 'preparation.json').read_text())['test_outcomes_used'] is False
train = pd.read_csv(smoke / 'local/training_units.csv')
dev = pd.read_csv(smoke / 'local/development_predictions.csv')
assert set(train.canonical_id) <= set(roles.loc[roles.role == 'train', 'canonical_id'])
assert set(dev.canonical_id) <= set(roles.loc[roles.role == 'development', 'canonical_id'])
assert not set(train.canonical_id) & set(dev.canonical_id)
evaluated = pd.read_csv(smoke / 'local/development_evaluation/local/evaluated_predictions.csv')
saved = pd.read_csv(smoke / 'local/development_evaluation/metrics.csv')
for method in ['base_K', 'fractions_K', 'dummy_K', 'knn_K', 'ensemble_mean_K']:
    row = saved[(saved.method == method) & (saved.subgroup == 'all') & (saved.estimand == 'composition_median_label')].iloc[0]
    expected = metric(evaluated.median_Tc_K, evaluated[method])
    for key in expected:
        np.testing.assert_allclose(row[key], expected[key], rtol=1e-12, atol=1e-12)
scale = json.loads((smoke / 'local/error_scale.json').read_text())
np.testing.assert_allclose(predict_scale(dev.base_K, scale)[0], dev.error_scale, rtol=1e-12, atol=1e-12)
xml = root / 'results/manifests/pytest.xml'
tree = ElementTree.parse(xml)
cases = list(tree.getroot().iter('testcase'))
assert len(cases) >= 93
assert not list(tree.getroot().iter('failure')) and not list(tree.getroot().iter('error')) and not list(tree.getroot().iter('skipped'))
names = {case.attrib['name'] for case in cases}
assert {'test_secondary_namespace_preserves_original_bandgap_freeze', 'test_protected_label_mutation_does_not_change_training_development_targets', 'test_grouped_oof_lineage_and_heldfold_target_mutation', 'test_exact_count_retention_preserves_integer_copies_and_strata', 'test_secondary_freeze_rejects_stale_preparation_verification'} <= names
assert 'test_saved_score_roundtrip_preserves_near_tie_rankings' in names
subprocess.run([str(root / '.venv/bin/ruff'), 'check', 'src', 'secondary', 'tests', 'scripts'], cwd=root, check=True)
spec = design_specification(root)
write_json(out / 'pretest_validation.json', {'passed': True, 'validated_at_utc': datetime.now(timezone.utc).isoformat(),
    'tests_passed': len(cases), 'junit_sha256': sha256(xml), 'specification_sha256': digest(spec),
    'smoke_saved_metrics_verified': True, 'original_bandgap_freeze_preserved': True,
    'test_predictive_outcomes_used': False, 'script_sha256': sha256(Path(__file__))})
(out / 'local/pretest_pytest.xml').write_bytes(xml.read_bytes())
print(json.dumps({'passed': True, 'tests': len(cases), 'test_predictive_outcomes_used': False}))
