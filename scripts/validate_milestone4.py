"""Final evidence audit: development lineage, frozen calibration and restricted delivery."""

import json
import subprocess
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import pandas as pd

from bandgap_atlas.data import sha256, write_json
from bandgap_atlas.m4_calibration import calibration_quantiles, require_frozen
from bandgap_atlas.m4_statistics import shared
from bandgap_atlas.milestone4 import load_inputs, verify
from bandgap_atlas.uncertainty import summarise_intervals

root = Path(__file__).resolve().parents[1]
out = root / 'results/milestone4'
local = out / 'local'
verification = verify(root, out)
require_frozen(root, out)
rows, _features, roles, _pairs, _provenance, _definitions = load_inputs(root)
forbidden = set(roles.loc[roles.role.isin(['test', 'calibration']), 'sample_id'])
lineage = pd.read_csv(local / 'oof_lineage.csv')
oof = pd.read_csv(local / 'oof_predictions.csv')
assert not set(oof.sample_id) & forbidden
for (regime, sensitivity), block in oof.groupby(['regime', 'sensitivity']):
    assert not block.sample_id.duplicated().any()
    lines = lineage[(lineage.regime == regime) & (lineage.sensitivity == sensitivity)]
    for fold, part in lines.groupby('fold'):
        fitting, query = part[part.role == 'fit'], part[part.role == 'oof']
        assert not set(fitting.chemical_system) & set(query.chemical_system)
        assert not set(fitting.canonical_id) & set(query.canonical_id)
        assert set(block.loc[block.fold == fold, 'sample_id']) == set(query.sample_id)
np.testing.assert_allclose(oof.residual_eV, oof.gap_eV - oof.oof_prediction_eV, rtol=1e-12, atol=1e-12)
pred = pd.read_csv(local / 'predictions.csv')
for (_regime, sensitivity), block in pred.groupby(['regime', 'sensitivity']):
    base = block[block.method == 'base_xgboost'].set_index('sample_id')
    if sensitivity == 'primary':
        for name in ['strict_alpha_0', 'generic_alpha_0']:
            np.testing.assert_array_equal(base.predicted_gap_eV.sort_index(), block[block.method == name].set_index('sample_id').predicted_gap_eV.sort_index())
    corrected = block[block.method == 'strict_selected'].set_index('sample_id')
    fallback = base.index[~base.strict_analogue]
    np.testing.assert_array_equal(base.loc[fallback, 'predicted_gap_eV'], corrected.loc[fallback, 'predicted_gap_eV'])
# Verify the unchanged conventional references against their historical source outputs.
history = pd.read_csv(root / 'results/baselines/local/development_predictions.csv')
for method, old_method in [('base_xgboost', 'xgboost'), ('historical_knn', 'knn')]:
    for regime in ['chemical_system', 'random_composition']:
        a = pred[(pred.regime == regime) & (pred.sensitivity == 'primary') & (pred.method == method)].sort_values('sample_id')
        b = history[(history.regime == regime) & (history.sensitivity == 'primary') & (history.model == old_method) & (history.representation == 'magpie_safe')].sort_values('sample_id')
        assert a.sample_id.tolist() == b.sample_id.tolist()
        np.testing.assert_allclose(a.predicted_gap_eV, b.predicted_gap_eV, rtol=1e-12, atol=1e-12)
anchors = pd.read_csv(local / 'selected_anchors.csv')
for (regime, sensitivity), block in anchors.groupby(['regime', 'sensitivity']):
    eligible_train = set(oof.loc[(oof.regime == regime) & (oof.sensitivity == sensitivity), 'canonical_id'])
    assert set(block.anchor_id) <= eligible_train
    assert not (block.query_id == block.anchor_id).any()
prepared_path = root / 'results/milestone3/local/analogue_links.csv'
if prepared_path.exists():
    prepared = pd.read_csv(prepared_path)
    for regime in ['chemical_system', 'random_composition']:
        a = anchors[(anchors.regime == regime) & (anchors.sensitivity == 'primary') & (anchors.kind == 'strict')].set_index('query_id').anchor_id.sort_index()
        b = prepared[(prepared.experiment == f'{regime}__ablation__magpie_safe') & (prepared.selection_rank == 1)].set_index('query_id').anchor_id.sort_index()
        pd.testing.assert_series_equal(a, b)
ensemble = pd.read_csv(local / 'ensemble_lineage.csv')
for (regime, _seed), sampled in ensemble.groupby(['regime', 'seed']):
    original = roles[(roles.regime == regime) & (roles.role == 'train')]
    for system, block in sampled.groupby('chemical_system'):
        counts = block.sample_id.value_counts()
        assert counts.nunique() == 1
        assert set(counts.index) == set(original.loc[original.chemical_system == system, 'sample_id'])
intervals = pd.read_csv(local / 'pseudo_intervals.csv')
pd.testing.assert_frame_equal(shared(summarise_intervals(intervals)), pd.read_csv(out / 'interval_assessment.csv'), rtol=1e-12, atol=1e-12)
pseudo_roles = pd.read_csv(local / 'pseudo_roles.csv')
for (regime, seed), block in pseudo_roles.groupby(['regime', 'seed']):
    calibration = block[block.role == 'pseudo_calibration']
    evaluation = block[block.role == 'interval_evaluation']
    assert not set(calibration.chemical_system) & set(evaluation.chemical_system)
    assert set(intervals.loc[(intervals.regime == regime) & (intervals.seed == seed), 'sample_id']) == set(evaluation.sample_id)
cal = pd.read_csv(local / 'reserved_calibration_predictions.csv')
assert set(cal.sample_id) == set(roles.loc[roles.role == 'calibration', 'sample_id'])
assert not set(cal.sample_id) & set(roles.loc[roles.role == 'test', 'sample_id'])
q = pd.read_csv(out / 'reserved_calibration_quantiles.csv')
for (regime, measure), block in cal.groupby(['regime', 'measure']):
    calculated, _ = calibration_quantiles(block, [.8, .9, .95])
    saved = q[(q.regime == regime) & (q.measure == measure)]
    np.testing.assert_allclose([row['quantile'] for row in calculated], saved['quantile'], rtol=1e-12, atol=1e-12)
receipt = json.loads((out / 'reserved_calibration.json').read_text())
assert not receipt['test_predictions_generated'] and not receipt['empirical_coverage_computed'] and not receipt['selection_performed']
assert receipt['method_freeze_sha256'] == sha256(out / 'final_method_freeze.json')
assert receipt['quantiles_sha256'] == sha256(out / 'reserved_calibration_quantiles.csv')
assert receipt['predictions_sha256'] == sha256(local / 'reserved_calibration_predictions.csv')
assert receipt['scores_sha256'] == sha256(local / 'reserved_calibration_scores.csv')
fig = json.loads((out / 'figures/manifest.json').read_text())
for name, digest in fig['sources'].items():
    assert sha256(out / name) == digest
for name, digest in fig['outputs'].items():
    assert sha256(out / 'figures' / name) == digest
sensitivity = json.loads((out / 'conflict_sensitivity_manifest.json').read_text())
assert sensitivity['source_predictions_sha256'] == sha256(local / 'predictions.csv')
assert sensitivity['output_sha256'] == sha256(out / 'conflict_common_eligible.csv')
suites = list(ElementTree.parse(root / 'results/manifests/pytest.xml').getroot().iter('testsuite'))
tests = {key: sum(int(s.attrib[key]) for s in suites) for key in ['tests', 'failures', 'errors', 'skipped']}
assert tests['tests'] >= 59 and tests['failures'] == tests['errors'] == tests['skipped'] == 0
lint = subprocess.run([str(root / '.venv/bin/ruff'), 'check', 'src', 'tests', 'scripts'], capture_output=True, text=True, cwd=root)
assert lint.returncode == 0, lint.stdout + lint.stderr
paths = subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard'], capture_output=True, text=True, cwd=root, check=True).stdout.splitlines()
for name in paths:
    assert not name.startswith(('data/raw/', 'data/processed/'))
    assert not any(part in Path(name).parts for part in ['local', 'cache', 'smoke']), name
    assert Path(name).suffix not in ['.pkl', '.npy', '.pem', '.key'], name
write_json(out / 'validation.json', {**verification, 'tests': tests, 'lint_passed': True,
    'oof_system_and_canonical_lineage_verified': True, 'alpha_zero_and_fallback_verified': True,
    'historical_base_and_knn_predictions_verified': True, 'training_only_anchors_verified': True,
    'complete_ensemble_sampling_verified': True, 'independent_pseudo_interval_metrics_recomputed': True,
    'frozen_reserved_quantiles_recomputed': True, 'reserved_coverage_not_computed': True,
    'calibration_compositions': cal.canonical_id.nunique(), 'protected_test_predictions': 0,
    'restricted_delivery_paths_excluded': True, 'figures_and_supplementary_hashes_verified': True,
    'checkpoint_sha256': sha256(root / 'research/MILESTONE_4_CHECKPOINT.md'),
    'learning_sha256': sha256(root / 'research/MILESTONE_4_LEARNING.md'),
    'junit_sha256': sha256(root / 'results/manifests/pytest.xml'), 'script_sha256': sha256(Path(__file__)),
    'final_method_freeze_sha256': sha256(out / 'final_method_freeze.json'),
    'final_code_sha256': {str(p.relative_to(root)): sha256(p) for directory in ['src', 'tests', 'scripts'] for p in sorted((root / directory).rglob('*.py'))}})
print(json.dumps({**verification, 'tests': tests, 'reserved_quantiles_verified': True, 'protected_test_predictions': 0}, indent=2))
