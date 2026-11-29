"""Final read-only scientific checks against the original protected evidence."""

import importlib.metadata
import json
import platform
import re
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import pandas as pd

from bandgap_atlas.data import load_official, sha256, write_json
from bandgap_atlas.m5_evaluation import conformal_table, regression_table, shareable
from bandgap_atlas.m5_screening import screening_metrics
from bandgap_atlas.milestone5 import check_commitment, preflight, require_m5_freeze
from bandgap_atlas.uncertainty import composition_scores, conformal_quantile

root = Path(__file__).resolve().parents[1]
out = root / 'results/milestone5'
config = require_m5_freeze(root)
historical = preflight(root)
commitment = check_commitment(root, out)
receipt = json.loads((out / 'outcome_receipt.json').read_text())
assert receipt['prediction_commitment_sha256'] == sha256(out / 'prediction_commitment.json')
assert commitment['created_at_utc'] < receipt['first_evaluated_at_utc']
assert not receipt['post_outcome_selection_performed']
for name, digest in receipt['outputs_sha256'].items():
    assert sha256(out / name) == digest, name
assert receipt['outcomes_sha256'] == sha256(out / 'local/outcomes.csv')
statistics = json.loads((out / 'statistics_manifest.json').read_text())
assert statistics['configuration'] == config
assert statistics['endpoint_hierarchy'] == config['primary_endpoints']
raw, provenance = load_official(root)
assert len(raw) == 4604
outcomes = pd.read_csv(out / 'local/outcomes.csv')
identities = pd.read_csv(out / 'local/identities.csv')
assert len(outcomes) == outcomes.canonical_id.nunique() == 921
assert outcomes.chemical_system.nunique() == 740
assert set(outcomes.sample_id) == set(identities.sample_id)
roles = pd.read_csv(root / 'results/baselines/local/active_roles.csv')
assert set(outcomes.sample_id) == set(roles.loc[roles.role == 'test', 'sample_id'])
assert ((outcomes.gap_eV == 0).sum(), (outcomes.gap_eV > 0).sum(), outcomes.gap_eV.between(.8, 2.5).sum()) == (473, 448, 241)
for name, frame in [('metrics', regression_table(pd.read_csv(out / 'local/evaluated_predictions.csv'))),
                    ('conformal', conformal_table(pd.read_csv(out / 'local/evaluated_intervals.csv'), config))]:
    pd.testing.assert_frame_equal(pd.read_csv(out / (name + '.csv')), shareable(frame), rtol=1e-12, atol=1e-12)
fraction_frame = pd.read_csv(out / 'local/fractions.csv').set_index('canonical_id')
fraction_map = {identity: row.to_numpy(float) for identity, row in fraction_frame.iterrows()}
screen = screening_metrics(pd.read_csv(out / 'local/rankings.csv'), outcomes, identities, fraction_map, config)
pd.testing.assert_frame_equal(pd.read_csv(out / 'screening.csv'), shareable(screen), rtol=1e-12, atol=1e-12)
assert screen.pool_ambiguous.eq(0).all()
assert screen.selected_compositions.eq(screen.budget).all()
np.testing.assert_allclose(screen.expected_random_hits_low, screen.budget * screen.pool_definite_hits / 921, rtol=1e-12)
np.testing.assert_allclose(screen.enrichment_low, screen.precision_low / (screen.pool_definite_hits / 921), rtol=1e-12)
scores = pd.read_csv(out / 'local/secondary_calibration_scores.csv')
quantiles = pd.read_csv(out / 'secondary_calibration_quantiles.csv')
for regime, block in scores.groupby('regime'):
    values = composition_scores(block)
    assert len(block) == 754 and len(values) == 753
    assert not set(block.sample_id) & set(outcomes.sample_id)
    for level in config['nominal_levels']:
        q, rank = conformal_quantile(values, level)
        row = quantiles[(quantiles.regime == regime) & (quantiles.level == level)].iloc[0]
        np.testing.assert_allclose(q, row['quantile'], rtol=1e-12, atol=1e-12)
        assert rank == row.quantile_rank
assert commitment['M4_constant_quantiles_sha256'] == sha256(root / 'results/milestone4/reserved_calibration_quantiles.csv')
intervals = pd.read_csv(out / 'local/intervals.csv')
constant = pd.read_csv(root / 'results/milestone4/reserved_calibration_quantiles.csv')
for (regime, measure, level), block in intervals.groupby(['regime', 'measure', 'level']):
    source = constant if measure == 'constant_scale' else quantiles
    q = source[(source.regime == regime) & (source.level == level)]['quantile'].iloc[0]
    np.testing.assert_allclose(block.conformal_quantile, q, rtol=1e-12, atol=1e-12)
    expected_scale = np.ones(len(block)) if measure == 'constant_scale' else np.maximum(.05, block.ensemble_sd)
    np.testing.assert_allclose(block.scale_eV, expected_scale, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(block.lower_eV, np.maximum(0, block.base_eV - q * expected_scale), rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(block.upper_eV, block.base_eV + q * expected_scale, rtol=1e-12, atol=1e-12)
repeat = json.loads((out / 'reproducibility.json').read_text())
assert repeat['passed'] and repeat['prediction_artifacts_byte_identical'] and repeat['original_evidence_unchanged']
assert repeat['script_sha256'] == sha256(root / 'scripts/verify_milestone5_reproduction.py')
for name, check in repeat['statistics'].items():
    assert check['numerically_identical'] and check['byte_identical']
    assert sha256(out / (name + '.csv')) == sha256(out / 'local/reproduction' / (name + '.csv'))
for name, digest in {**commitment['artifacts_sha256'], **commitment['auxiliary_sha256']}.items():
    assert sha256(out / 'local/reproduction/local' / name) == digest
model_check = json.loads((out / 'model_restoration.json').read_text())
assert model_check['passed'] and model_check['isolated_refit_verified']
assert model_check['script_sha256'] == sha256(root / 'scripts/restore_milestone5_local.py')
reconstructed = json.loads((out / 'local/model_reconstruction/model_registry.json').read_text())['models']
registry = json.loads((out / 'model_registry.json').read_text())['models']
for key, item in reconstructed.items():
    assert sha256(root / item['path']) == registry[key]['sha256']
mutation = json.loads((out / 'label_mutation_verification.json').read_text())
assert mutation['passed'] and mutation['all_14_prediction_artifacts_byte_identical']
assert mutation['script_sha256'] == sha256(root / 'scripts/verify_milestone5_mutation.py')
mutated_commitment = check_commitment(root, out / 'local/label_mutation_verification')
assert mutated_commitment['artifacts_sha256'] == commitment['artifacts_sha256']
assert mutated_commitment['auxiliary_sha256'] == commitment['auxiliary_sha256']
element_predictions = pd.read_csv(out / 'local/element_predictions.csv')
for _, block in element_predictions.groupby(['regime', 'element', 'representation']):
    populations = [set(part.sample_id) for _, part in block.groupby('condition')]
    assert len(populations) == 5 and all(ids == populations[0] for ids in populations)
manifest = json.loads((out / 'figures/manifest.json').read_text())
assert manifest['code_sha256'] == sha256(root / 'src/bandgap_atlas/milestone5_figures.py')
for name, digest in manifest['sources'].items():
    assert sha256(out / name) == digest
for name, digest in manifest['outputs'].items():
    assert sha256(out / 'figures' / name) == digest
assert len(list((out / 'figures').glob('*.png'))) == len(list((out / 'figures').glob('*.pdf'))) == len(list((out / 'figures').glob('*.svg'))) == 7
checkpoint = root / 'research/MILESTONE_5_CHECKPOINT.md'
assert [int(n) for n in re.findall(r'^## (\d+)\.', checkpoint.read_text(), re.M)] == list(range(1, 35))
sources = json.loads((out / 'checkpoint_sources.json').read_text())
assert sources['checkpoint_sha256'] == sha256(checkpoint)
assert sources['script_sha256'] == sha256(root / 'scripts/build_milestone5_checkpoint.py')
for name, digest in sources['evidence_sha256'].items():
    assert sha256(out / name) == digest
pretest = json.loads((out / 'pretest_validation.json').read_text())
xml = out / 'local/pretest_pytest.xml'
assert sha256(xml) == pretest['junit_sha256']
testcases = list(ElementTree.parse(xml).getroot().iter('testcase'))
assert len(testcases) == 73 and not list(ElementTree.parse(xml).getroot().iter('failure'))
assert not list(ElementTree.parse(xml).getroot().iter('error'))
assert not list(ElementTree.parse(xml).getroot().iter('skipped'))
subprocess.run([str(root / '.venv/bin/ruff'), 'check', 'src', 'tests', 'scripts'], cwd=root, check=True)
for path in (out).glob('*.csv'):
    columns = set(pd.read_csv(path, nrows=0).columns)
    assert not columns & {'sample_id', 'canonical_id', 'original_formula', 'gap_eV', 'anchor_id', 'query_id'}, path
packages = {name: importlib.metadata.version(name) for name in ['numpy', 'pandas', 'scipy', 'scikit-learn', 'matminer', 'pymatgen', 'xgboost', 'matplotlib', 'pytest', 'ruff']}
parent = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
write_json(out / 'validation.json', {
    'passed': True, 'checks': ['M4_M5_freezes', 'historical_scientific_hashes', 'protected_commitment_and_order',
        'raw_checksum', 'roles_and_canonical_units', 'saved_regression_and_interval_metrics', 'all_fixed_budget_metrics',
        'secondary_calibration_quantiles', 'primary_quantile_reuse', 'interval_endpoints', 'full_fixed_replay',
        'model_reconstruction_bytes_and_training_ids', 'full_inference_label_mutation', 'element_query_matching', 'figure_hashes_and_visual_QA',
        '34_checkpoint_sections_and_sources', '73_preoutcome_tests', 'lint', 'aggregate_schemas'],
    'historical_files_verified': len(historical), 'tests_passed': 73,
    'protected_compositions': 921, 'protected_systems': 740, 'screening_cells': len(screen),
    'test_outcomes_used_for_selection': False, 'independent_platform_reproduction_claimed': False,
    'python': sys.version, 'platform': platform.platform(), 'packages': packages,
    'precommit_parent_revision': parent, 'revision_note': 'Scientific code is bound by pretest SHA-256; the containing delivery commit identifies the final revision.',
    'requirements_sha256': sha256(root / 'requirements.lock'), 'dataset_provenance': provenance,
    'evidence_sha256': {name: sha256(out / name) for name in ['method_freeze.json', 'prediction_commitment.json', 'prediction_validation.json', 'outcome_receipt.json', 'reproducibility.json', 'model_restoration.json', 'label_mutation_verification.json', 'checkpoint_sources.json']},
    'documentation_sha256': {name: sha256(root / name) for name in ['README.md', 'AGENTS.md', 'research/MILESTONE_5_CHECKPOINT.md', 'research/MILESTONE_5_LEARNING.md', 'research/DECISIONS.md', 'research/RESEARCH_LOG.md', 'research/limitations.md']},
    'script_sha256': sha256(Path(__file__)),
})
print('M5 final scientific validation passed: historical evidence unchanged, 73 pretest tests, exact replay, fixed metrics and permitted schemas.')
