"""Verify saved M6 evidence without training, selecting methods or replacing outcomes."""

import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import pandas as pd
from bandgap_superconductivity.experiment import check_commitment, ranking_table, require_frozen
from bandgap_superconductivity.statistics import (
    masks,
    metric,
    orders,
    read_predictions,
    retained_weights,
    rho,
    selective_effect,
)
from PIL import Image

from bandgap_atlas.data import sha256, write_json

root = Path(__file__).resolve().parents[1]
out = root / 'results/superconductivity'
started = time.perf_counter()


def read(name):
    return json.loads((out / name).read_text())


def close(actual, expected):
    if isinstance(actual, str):
        actual = float(actual) if actual else np.nan
    if expected is None:
        assert pd.isna(actual)
    else:
        np.testing.assert_allclose(actual, expected, rtol=1e-11, atol=1e-11)


def check_files(folder, hashes):
    for name, value in hashes.items():
        assert sha256(folder / name) == value, name


config = require_frozen(root)  # Also verifies the original M5 freeze, history, raw bytes and model state.
design, freeze = read('design_freeze.json'), read('method_freeze.json')
commitment = check_commitment(root, out)
receipt = read('outcome_receipt.json')
assert design['frozen_at_utc'] < freeze['frozen_at_utc'] < commitment['created_at_utc'] < receipt['evaluation_started_at_utc'] < receipt['completed_at_utc']
assert receipt['prediction_commitment_sha256'] == sha256(out / 'prediction_commitment.json')
assert receipt['post_outcome_selection'] is False and commitment['test_labels_used'] is False
check_files(out, receipt['statistics_sha256'])
assert sha256(out / 'local/protected_outcomes.csv') == receipt['outcome_sha256']
assert sha256(out / 'local/protected_measurements.csv') == receipt['measurement_sha256']
assert read('feasibility.json')['passed']
assert read('development_selection.json')['analogue_experiment'] is False

# Preserved pre-outcome revision and amendment; neither receipt can be silently rewritten.
old = out / 'local/pre_reveal_revision_1'
assert not (old / 'outcome_receipt.json').exists()
amendment = read('pre_reveal_amendment.json')
assert amendment['discovered_at_utc'] < freeze['frozen_at_utc']
assert amendment['new_method_freeze_sha256'] == sha256(out / 'method_freeze.json')
assert amendment['new_prediction_commitment_sha256'] == sha256(out / 'prediction_commitment.json')
for name in ['design_freeze', 'method_freeze', 'prediction_commitment', 'preparation']:
    assert sha256(old / f'{name}.json') == sha256(out / f'pre_reveal_v1_{name}.json')
old_design = read('pre_reveal_v1_design_freeze.json')['specification']
check_files(old, {'original_' + name: value for name, value in old_design['scientific_code_sha256'].items()})
assert sha256(old / 'original_protocol_milestone6.md') == old_design['protocol_sha256']
assert old_design['configuration'] == design['specification']['configuration']
assert read('pre_reveal_v1_method_freeze.json')['specification']['model_sha256'] == freeze['specification']['model_sha256']
assert read('pre_reveal_v1_prediction_commitment.json')['files_sha256'] == commitment['files_sha256']
check_files(old / 'local', commitment['files_sha256'])

# Pretest result is archived separately so future test runs cannot rewrite its evidence.
pretest = read('pretest_validation.json')
xml = out / 'local/pretest_pytest.xml'
assert sha256(xml) == pretest['junit_sha256']
tree = ElementTree.parse(xml)
assert len(list(tree.iter('testcase'))) == pretest['tests_passed'] == 93
assert not any(list(tree.iter(tag)) for tag in ['failure', 'error', 'skipped'])
assert pretest['validated_at_utc'] < freeze['frozen_at_utc']
for name, script in [('pretest_validation.json', 'validate_superconductivity_pretest.py'), ('preparation_verification.json', 'validate_superconductivity_preparation.py'), ('prediction_verification.json', 'verify_superconductivity_predictions.py'), ('reproducibility.json', 'verify_superconductivity_reproduction.py')]:
    assert read(name)['passed']
    assert read(name)['script_sha256'] == sha256(root / 'scripts' / script)
verification = read('prediction_verification.json')
assert verification['full_inference_identical_with_target_loaders_forbidden']
assert verification['prediction_commitment_sha256'] == sha256(out / 'prediction_commitment.json')

# Exact predictions, complete ranks, member summaries and composition identity.
predictions = read_predictions(out / 'local/predictions.csv')
assert len(predictions) == 3033 and predictions.canonical_id.is_unique and predictions.chemical_system.nunique() == 672
assert not {'Tc_K', 'median_Tc_K', 'critical_temp', 'error_K'} & set(predictions)
rankings = read_predictions(out / 'local/rankings.csv')
pd.testing.assert_frame_equal(rankings, ranking_table(predictions, config), rtol=0, atol=0)
for _, block in rankings.groupby('measure'):
    assert len(block) == 3033 and block['selected_0.5'].sum() == 1517
    assert block['stratified_selected_0.5'].sum() == 1518
members = np.load(out / 'local/members.npy', allow_pickle=False)
assert members.shape == (12, 3033)
close(predictions.ensemble_mean_K, members.mean(axis=0))
close(predictions.ensemble_sd, members.std(axis=0, ddof=1))
outcomes = read_predictions(out / 'local/protected_outcomes.csv')
measurements = read_predictions(out / 'local/protected_measurements.csv')
assert len(outcomes) == 3033 and len(measurements) == 4395
pd.testing.assert_series_equal(measurements.groupby('canonical_id').Tc_K.median(), outcomes.set_index('canonical_id').median_Tc_K, check_names=False)
frame = predictions.merge(outcomes, on='canonical_id', validate='one_to_one')
frame['error_K'] = np.abs(frame.base_K - frame.median_Tc_K)
groups = masks(frame, config)
metrics = read_predictions(out / 'metrics.csv')
for row in metrics.to_dict('records'):
    part = frame.loc[groups[row['subgroup']]]
    method = row['method']
    if row['estimand'] == 'composition_median_label':
        expected = metric(part.median_Tc_K, part[method])
        close(row['macro_system_MAE_K'], part.assign(error=np.abs(part[method] - part.median_Tc_K)).groupby('chemical_system').error.mean().mean())
    else:
        source = measurements.merge(part[['canonical_id', method]], on='canonical_id', validate='many_to_one')
        expected = metric(source.Tc_K, source[method], 1 / source.groupby('canonical_id').canonical_id.transform('size'))
    assert row['compositions'] == len(part) and row['systems'] == part.chemical_system.nunique()
    for key, value in expected.items():
        close(row[key], value)
correlations = read_predictions(out / 'correlations.csv')
for row in correlations.to_dict('records'):
    part = frame.loc[groups[row['subgroup']]]
    for key, target in [('rho_error', 'error_K'), ('rho_predicted_temperature', 'predicted_Tc'), ('rho_reported_median_temperature', 'median_Tc_K')]:
        close(row[key] if row[key] != '' else np.nan, rho(part[row['measure']], part[target]))
risks = read_predictions(out / 'risk_coverage.csv')
for row in risks.to_dict('records'):
    stratified = row['subgroup'] == 'stratified_all'
    part = frame if stratified else frame.loc[groups[row['subgroup']]]
    part = part.reset_index(drop=True)
    keep = retained_weights(orders(part, row['measure'], stratified), row['requested_coverage'], np.ones(len(part), int)).astype(bool)
    assert row['retained_compositions'] == keep.sum()
    close(row['coverage'], keep.mean())
    close(row['MAE_K'], part.loc[keep].error_K.mean())
    close(row['normalised_risk'], part.loc[keep].error_K.mean() / part.error_K.mean())
comparisons = read_predictions(out / 'selective_comparisons.csv')
for subgroup, stratified in [('all', False), ('stratified_all', True)]:
    expected = selective_effect(frame, 'error_scale', config, stratified)
    actual = comparisons[(comparisons.subgroup == subgroup) & (comparisons.reference == 'error_scale')].iloc[0]
    for key, value in expected.items():
        if isinstance(value, (int, float, np.number)):
            close(actual[key], value)
        else:
            assert actual[key] == value

# Independent fixed replay is checked from preserved files, not trusted solely from booleans.
reproduction = read('reproducibility.json')
assert reproduction['original_evidence_preserved'] and not reproduction['selection_reopened']
assert reproduction['original_outcome_receipt_sha256'] == sha256(out / 'outcome_receipt.json')
assert reproduction['original_commitment_sha256'] == sha256(out / 'prediction_commitment.json')
check_files(out / 'local/reproduction/local', commitment['files_sha256'])
check_files(out / 'local/reproduction', receipt['statistics_sha256'])
assert sha256(out / 'local/reproduction/local/protected_outcomes.csv') == receipt['outcome_sha256']
assert all(reproduction['all_refitted_model_numeric_states_identical'].values())
assert len(reproduction['source_reconstruction_native_XGBoost_buffers_identical']) == 19
assert all(reproduction['source_reconstruction_native_XGBoost_buffers_identical'].values())
assert not all(reproduction['model_artifact_byte_checks_CSV_reconstruction'].values())  # Limit must remain disclosed.

# Figure output hashes, input hashes, resolution and completed consolidation documents.
figure_manifest = read('figures/manifest.json')
assert figure_manifest['code_sha256'] == sha256(root / 'secondary/bandgap_superconductivity/figures.py')
assert figure_manifest['outcome_receipt_sha256'] == sha256(out / 'outcome_receipt.json')
check_files(out / 'figures', figure_manifest['outputs_sha256'])
for name, value in figure_manifest['sources_sha256'].items():
    if name.startswith('M5_'):
        path = root / 'results/milestone5' / (name.removeprefix('M5_') + '.csv')
    else:
        path = out / (name.removeprefix('M6_') + '.csv' if name.startswith('M6_') else name)
    assert sha256(path) == value
for png in (out / 'figures').glob('*.png'):
    with Image.open(png) as image:
        assert min(image.size) >= 1000 and min(image.info['dpi']) >= 299
assert len(list((out / 'figures').glob('*.png'))) == 4
assert not list((out / 'figures').glob('AC*'))
consolidation = read('consolidation_sources.json')
check_files(out, consolidation['source_sha256'])
check_files(root / 'research', consolidation['documents_sha256'])
assert consolidation['script_sha256'] == sha256(root / 'scripts/build_milestone6_documents.py')
assert len(re.findall(r'^## \d+\.', (root / 'research/MILESTONE_6_CHECKPOINT.md').read_text(), re.M)) == 37
assert len(re.findall(r'^## \d+\.', (root / 'research/report_draft.md').read_text(), re.M)) == 20
assert (root / 'research/ROADMAP.md').exists()
keys = re.findall(r'^@\w+\{([^,]+),', (root / 'research/references.bib').read_text(), re.M)
assert len(keys) == len(set(keys))
deployment = read('deployment_audit.json')
assert deployment['script_sha256'] == sha256(root / 'scripts/audit_deployment_readiness.py')
for bundle in deployment['bundles'].values():
    for artifact in bundle['artifacts']:
        path = root / artifact['path']
        assert path.stat().st_size == artifact['bytes'] and sha256(path) == artifact['sha256']
for path in out.glob('*.csv'):
    columns = set(pd.read_csv(path, nrows=0).columns)
    assert not columns & {'canonical_id', 'sample_id', 'unit_id', 'original_formula', 'formula', 'source_position', 'median_Tc_K', 'Tc_K'}

write_json(out / 'final_validation.json', {
    'passed': True, 'validated_at_utc': datetime.now(timezone.utc).isoformat(), 'script_sha256': sha256(Path(__file__)),
    'runtime_seconds': time.perf_counter() - started, 'history_files_unchanged': len(design['specification']['history_sha256']),
    'scientific_code_protocol_configuration_and_model_hashes_unchanged': True,
    'archived_pretest_tests_passed': 93, 'protected_compositions': 3033, 'protected_systems': 672,
    'all_saved_metric_estimands_correlations_and_risk_counts_verified': True, 'primary_and_stratified_system_intervals_recomputed': True,
    'five_committed_artifacts_and_eight_replay_tables_byte_identical': True,
    'pre_reveal_amendment_archives_verified': True, 'four_figure_families_verified': True,
    'consolidation_documents_verified': True, 'permitted_CSV_schemas_verified': True,
    'outcome_receipt_sha256': sha256(out / 'outcome_receipt.json'), 'method_freeze_sha256': sha256(out / 'method_freeze.json'),
    'environment': read('preparation.json')['environment'], 'git_revision_at_start': design['git_revision_at_start'],
    'output_sha256': {path.name: sha256(path) for path in out.glob('*') if path.is_file() and path.name != 'final_validation.json'},
})
print('M6 passed: preserved history/freezes, exact ranks, both estimands, correlations/risks, primary intervals, replay, figures and documents.')
