"""Read-only acceptance of M7 receipts and frozen evidence; no scientific reevaluation."""

import hashlib
import json
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree

from bandgap_engine import Engine
from build_inference_bundle import verify_history

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/milestone7'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads((ROOT / path).read_text())


def saved(name):
    return read('results/milestone7/' + name + '.json')


def check(folder, mapping):
    for name, expected in mapping.items():
        assert sha(folder / name) == expected, str(folder / name)


verify_history()  # Fixed original inventories, caches, fitted models and training state.
inventory = saved('historical_inventory')
parent = inventory['parent_revision']
for name, expected in inventory['sha256'].items():
    original = subprocess.run(['git', 'show', f'{parent}:{name}'], cwd=ROOT, check=True, capture_output=True).stdout
    assert hashlib.sha256(original).hexdigest() == expected, name
assert len(inventory['sha256']) == 302
# Only checksum protected outcomes: do not parse their labels or repeat an experiment.
bg = read('results/milestone5/outcome_receipt.json')
assert sha(ROOT / 'results/milestone5/local/outcomes.csv') == bg['outcomes_sha256']
check(ROOT / 'results/milestone5', bg['outputs_sha256'])
tc = read('results/superconductivity/outcome_receipt.json')
check(ROOT / 'results/superconductivity', tc['statistics_sha256'])
check(ROOT / 'results/superconductivity/local', read('results/superconductivity/prediction_commitment.json')['files_sha256'])
assert sha(ROOT / 'results/superconductivity/local/protected_outcomes.csv') == tc['outcome_sha256']
assert sha(ROOT / 'results/superconductivity/local/protected_measurements.csv') == tc['measurement_sha256']
assert not bg['post_outcome_selection_performed'] and not tc['post_outcome_selection']
assert sha(ROOT / 'data/raw/matbench_expt_gap.json.gz') == read('results/manifests/audit.json')['raw_sha256']

check(ROOT / 'data/raw/superconductivity', read('data/raw/superconductivity/provenance.json')['sha256'])

bundle = saved('bundle_receipt')
folder = ROOT / 'artifacts/local/m7-reference-v1'
check(folder, bundle['files_sha256'])
assert sha(folder / 'manifest.json') == bundle['manifest_sha256']
assert bundle['models_exported'] == len(list(folder.glob('*.ubj'))) == 29
assert bundle['native_models_and_state_exported_without_predictor_refit']
check(ROOT / 'inference/bandgap_engine', bundle['package_code_sha256'])
engine = Engine(folder, expected_manifest_sha256=bundle['manifest_sha256'])
assert engine.registry() == read('inference/property_registry.json')
assert sha(folder / 'evidence.json') == sha(OUT / 'research_evidence.json')
for table in saved('research_evidence')['tables'].values():
    assert sha(ROOT / table['source']) == table['source_sha256']

parity = saved('parity')
assert parity['passed'] and not parity['protected_outcomes_loaded'] and not parity['scientific_evaluation_repeated']
assert parity['bundle_manifest_sha256'] == bundle['manifest_sha256']
assert parity['target_CSV_loaders_pickle_and_fit_methods_blocked']
assert parity['native_classifier_scores_exact_to_trusted_original']
check(ROOT / 'inference/bandgap_engine', parity['engine_code_sha256'])
assert parity['script_sha256'] == sha(ROOT / 'scripts/verify_inference_parity.py')
for prop, count in [('experimental_bandgap_eV', 921), ('critical_temperature_K', 3033)]:
    result = parity['properties'][prop]
    assert result['compositions'] == count and result['all_enabled_frozen_capabilities_passed'] and result['single_batch_parity_verified']
assert parity['properties']['experimental_bandgap_eV']['anchors_complete_rankings_and_K10_K20_K50_exact']

tests = saved('tests')
assert tests['passed'] and tests['tests'] == 137 and tests['historical_tests'] == 93 and tests['new_parameterised_cases'] == 44
assert not any(tests[k] for k in ['failures', 'errors', 'skipped'])
junit = OUT / 'local/final_pytest.xml'
assert sha(junit) == tests['junit_sha256']
tree = ElementTree.parse(junit)
assert len(list(tree.iter('testcase'))) == 137
assert not any(list(tree.iter(tag)) for tag in ['failure', 'error', 'skipped'])

schema = saved('schema_validation')
assert schema['passed'] and schema['definitions'] == 32 and schema['synthetic_payloads_validated'] == 19
assert schema['schema_sha256'] == sha(ROOT / 'inference/schemas/v1.0.0.json')
assert schema['script_sha256'] == sha(ROOT / 'scripts/validate_application_schema.py')
fixtures = read('inference/fixtures/v1/manifest.json')
assert fixtures['never_default_live_fallback'] and len(fixtures['fixtures']) == 19
for item in fixtures['fixtures'].values():
    path = ROOT / 'inference/fixtures/v1' / item['file']
    assert sha(path) == item['sha256']
    assert read(str(path.relative_to(ROOT)))['fixture_mode'] == 'synthetic_fixture'
demo = saved('demonstration_receipt')
assert demo['genuine_live_examples_generated'] and not demo['model_fallback_to_fixture']
assert demo['serving_manifest_sha256'] == bundle['manifest_sha256']
assert demo['script_sha256'] == sha(ROOT / 'scripts/build_inference_fixtures.py')
check(OUT / 'local/demo', demo['local_outputs_sha256'])
cli = saved('cli_validation')
assert cli['passed'] and len(cli['commands']) == 6

bench = saved('benchmarks')
assert bench['bundle_manifest_sha256'] == bundle['manifest_sha256']
assert bench['script_sha256'] == sha(ROOT / 'scripts/benchmark_inference.py')
assert len(bench['cases']) == 8 and len(bench['cold_load_fresh_processes']) == 3 and bench['warm_repeats_per_stage'] == 3
assert bench['batch_limit_supported_by_measurement'] == 1000

pdf = saved('manuscript_validation')
assert pdf['passed'] and pdf['all_pages_visually_inspected'] and pdf['figure_source_traceability_verified']
assert pdf['script_sha256'] == sha(ROOT / 'scripts/validate_manuscript.py')
assert pdf['compiler_sha256'] == sha(ROOT / 'scripts/compile_manuscript.py')
reproduce = saved('manuscript_reproduction')
assert reproduce['passed'] and reproduce['repeat_compilation_byte_identical']
for item in pdf['documents']:
    assert sha(ROOT / item['pdf']) == item['sha256'] == reproduce['PDF_sha256'][item['pdf']]
    assert (ROOT / item['pdf']).read_bytes() == (ROOT / 'research/manuscript' / Path(item['pdf']).name).read_bytes()
assert [d['pages'] for d in pdf['documents']] == [13, 23]
assert pdf['main_source_words'] == 4085
claims = saved('claim_values')
assert claims['all_tokens_bound_to_saved_evidence'] and len(claims['claims']) == 95
assert claims['manuscript_sha256'] == sha(ROOT / 'research/manuscript/main.md')
for value in claims['claims'].values():
    assert sha(ROOT / value['source']) == value['source_sha256']
tables = read('research/manuscript/table_source_manifest.json')
assert len(tables) == 19 and sum(t['rows'] for t in tables.values()) == 707
for table in tables.values():
    assert sha(ROOT / table['source']) == table['source_sha256']

notice = saved('notice_audit')
assert not notice['bundles_and_genuine_examples_publicly_distributed'] and not notice['external_parties_contacted']
assert notice['script_sha256'] == sha(ROOT / 'scripts/audit_milestone7_notices.py')
for key in ['font_notice', 'native_runtime_notice']:
    assert sha(ROOT / notice[key]['source']) == notice[key]['sha256']
assert sha(ROOT / 'research/manuscript/STIX_FONT_NOTICE.txt') == notice['font_notice']['sha256']
docs = saved('documentation')
assert docs['checkpoint_sections'] == 38
assert docs['script_sha256'] == sha(ROOT / 'scripts/build_milestone7_documents.py')
assert docs['checkpoint_sha256'] == sha(ROOT / 'research/MILESTONE_7_CHECKPOINT.md')
assert docs['current_report_revision_sha256'] == sha(ROOT / 'research/report_draft.md')
check(OUT, {name + '.json': digest for name, digest in docs['completed_validation_sources_sha256'].items()})
consolidation = read('results/superconductivity/consolidation_sources.json')
for name, entry in docs['M6_document_snapshots'].items():
    original = subprocess.run(['git', 'show', f'{parent}:research/{name}'], cwd=ROOT, check=True, capture_output=True).stdout
    assert original == (ROOT / entry['path']).read_bytes()
    assert sha(ROOT / entry['path']) == entry['sha256']
    if name in consolidation['documents_sha256']:
        assert entry['sha256'] == consolidation['documents_sha256'][name]
check(ROOT / 'results/superconductivity', consolidation['source_sha256'])
checkpoint = (ROOT / 'research/MILESTONE_7_CHECKPOINT.md').read_text()
assert len(re.findall(r'^## \d+\.', checkpoint, re.M)) == 38
required = ['MILESTONE_8_HANDOFF.md', 'MILESTONE_7_LEARNING.md', 'INFERENCE_DEMO.md', 'SCIENTIFIC_CLAIM_AUDIT.md',
            'PLATFORM_SPECIFICATION.md', 'INFERENCE_CONTRACT.md', 'RELEASE_READINESS.md', 'DESIGN_SYSTEM_BRIEF.md', 'protocol_milestone7.md']
for name in required:
    assert len((ROOT / 'research' / name).read_text()) > 1000
# Confirm the configured private-only delivery exclusions remain effective.
for path in ['artifacts/local/m7-reference-v1/manifest.json', 'results/milestone7/local/demo/bandgap.json', 'data/raw/matbench_expt_gap.json.gz']:
    assert subprocess.run(['git', 'check-ignore', '-q', path], cwd=ROOT).returncode == 0
assert not subprocess.run(['git', 'ls-files', 'artifacts/local', 'results/milestone7/local', 'data/raw'], cwd=ROOT, check=True, capture_output=True).stdout

receipt = {'passed': True, 'validated_at_utc': datetime.now(timezone.utc).isoformat(), 'parent_revision': parent,
           'historical_scientific_paths_unchanged': len(inventory['sha256']), 'original_protected_outcomes_checksummed_without_parsing': True,
           'original_models_caches_commitments_unchanged': True, 'M6_documents_archived_exactly': 5,
           'enabled_capabilities_full_population_parity': True, 'tests': 137, 'failures': 0, 'synthetic_fixtures': 19,
           'main_and_supplementary_pages': [13, 23], 'native_models': 29, 'no_frontend_or_production_API': True,
           'licensing_public_release_clearance_claimed': False, 'script_sha256': sha(Path(__file__)),
           'python': sys.version, 'platform': platform.platform(), 'bundle_manifest_sha256': bundle['manifest_sha256'],
           'engine_code_sha256': parity['engine_code_sha256'],
           'acceptance_receipts_sha256': {p.name: sha(p) for p in OUT.glob('*.json') if p.name != 'final_validation.json'},
           'handoff_documents_sha256': {name: sha(ROOT / 'research' / name) for name in required}}
(OUT / 'final_validation.json').write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n')
print('M7 acceptance passed: fixed historical evidence, exact archived documents, trusted bundles, full parity, 137 tests, schemas/fixtures/demos, benchmarks and 36 reviewed PDF pages.')
