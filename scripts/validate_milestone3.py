"""Final technical/scientific output audit; never reads protected targets."""

import json
import subprocess
from pathlib import Path
from xml.etree import ElementTree

import pandas as pd

from bandgap_atlas.data import sha256, write_json
from bandgap_atlas.milestone3 import verify

root = Path(__file__).resolve().parents[1]
out = root / 'results/milestone3'
result = verify(root, out)
repeat = verify(root, out / 'local/reproduction')
for name in ['metrics.csv', 'paired.csv', 'support.csv', 'distance_correlations.csv',
             'distance_quantiles.csv', 'risk_coverage.csv', 'analogue_support.csv']:
    pd.testing.assert_frame_equal(pd.read_csv(out / name), pd.read_csv(out / 'local/reproduction' / name), rtol=1e-12, atol=1e-12)
for dirname, key in [('figures', 'outputs')]:
    manifest = json.loads((out / dirname / 'manifest.json').read_text())
    for name, digest in manifest[key].items():
        assert sha256(out / dirname / name) == digest, name
    for name, digest in manifest['sources'].items():
        assert sha256(out / name) == digest, name
supplement = json.loads((out / 'supplementary_manifest.json').read_text())
for name, digest in supplement['outputs'].items():
    assert sha256(out / name) == digest, name
assert supplement['source_predictions_sha256'] == sha256(out / 'local/predictions.csv')
assert supplement['source_distances_sha256'] == sha256(out / 'local/distances.csv')
risk = pd.read_csv(out / 'risk_coverage.csv')
for key in ['mae_eV', 'record_mae_eV', 'random_mean_eV', 'random_low_eV', 'random_high_eV', 'threshold']:
    assert risk.loc[risk.records < 10, key].isna().all(), key
checks = pd.read_csv(out / 'population_checks.csv')
assert checks.canonical_groups_intact.all()
variants = json.loads((out / 'descriptor_variants.json').read_text())
assert len(variants['magpie_safe']['retained']) == 126
assert len(variants['without_electronic']['removed']) == 66
junit = ElementTree.parse(root / 'results/manifests/pytest.xml').getroot()
suites = list(junit.iter('testsuite'))
tests = {key: sum(int(s.attrib[key]) for s in suites) for key in ['tests', 'failures', 'errors', 'skipped']}
assert tests['tests'] >= 45 and tests['failures'] == tests['errors'] == tests['skipped'] == 0
lint = subprocess.run([str(root / '.venv/bin/ruff'), 'check', 'src', 'tests', 'scripts'], cwd=root, capture_output=True, text=True)
assert lint.returncode == 0, lint.stdout + lint.stderr
# Examine all potential delivery files, including currently untracked aggregate outputs.
files = subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard'], cwd=root, capture_output=True, text=True, check=True).stdout.splitlines()
for name in files:
    parts = Path(name).parts
    assert not (name.startswith(('data/raw/', 'data/processed/')) or 'local' in parts or 'cache' in parts or 'smoke' in parts), name
    assert Path(name).suffix not in ('.pkl', '.npy', '.npz', '.pem', '.key'), name
for name in ['results/milestone3/local/predictions.csv', 'results/milestone3/local/distances.csv',
             'results/milestone3/local/analogue_links.csv', 'results/milestone3/local/future_element_identities.csv']:
    assert subprocess.run(['git', 'check-ignore', '-q', name], cwd=root).returncode == 0
write_json(out / 'validation.json', {**result, 'repeat_output_verification': repeat, 'tests': tests,
    'lint_passed': True, 'figure_hashes_and_sources_verified': True,
    'supplementary_hashes_verified': True, 'small_risk_groups_suppressed': True,
    'restricted_paths_excluded': True, 'population_checks': len(checks),
    'script_sha256': sha256(Path(__file__)), 'junit_sha256': sha256(root / 'results/manifests/pytest.xml'),
    'final_code_sha256': {str(p.relative_to(root)): sha256(p) for directory in ['src', 'tests', 'scripts'] for p in sorted((root / directory).rglob('*.py'))},
    'checkpoint_sha256': sha256(root / 'research/MILESTONE_3_CHECKPOINT.md'),
    'learning_sha256': sha256(root / 'research/MILESTONE_3_LEARNING.md'),
    'fit_manifest_sha256': sha256(out / 'manifest.json'), 'reproducibility_sha256': sha256(out / 'reproducibility.json')})
print(json.dumps({**result, 'tests': tests, 'lint_passed': True, 'population_checks': len(checks)}, indent=2))
