"""Read-only final integration gate against the exact approved functional baseline."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 'f1d80b575df65e44dcfdb32f14b54967e72c749e'
DESIGN = '50323adb74d4b0b42904e9e905ffec8d359d3b27'
CSS = {
    'apps/anisometric/src/styles.css',
    'apps/anisometric/src/components/projects.css',
    'apps/anisometric/src/components/review-evidence.css',
    'apps/anisometric/src/components/exploration/exploration.css',
    'apps/anisometric/src/viewer/viewer.css',
}
ALLOWED = CSS | {
    '.gitignore', 'AGENTS.md', 'README.md', 'research/RESEARCH_LOG.md',
    'apps/anisometric/README.md', 'apps/anisometric/DESIGN_SYSTEM.md',
    'apps/anisometric/tests/browser/projects.spec.ts',
    'apps/anisometric/tests/browser/unified.spec.ts',
    'apps/anisometric/tests/browser/prototype.spec.ts',
    'apps/anisometric/src/components/MaterialComparison.tsx',
    'apps/anisometric/src/components/candidate-sources.css',
    'scripts/verify_milestone8d4_exploration_parity.py',
    'scripts/run_anisometric.py',
}


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    baseline = git('ls-tree', '-r', '--name-only', BASE).decode().splitlines()
    protected = {name: sha(git('show', BASE + ':' + name))
                 for name in baseline if name not in ALLOWED}
    changed = [name for name, digest in protected.items()
               if not (ROOT / name).is_file() or sha((ROOT / name).read_bytes()) != digest]
    assert not changed, f'Protected functional baseline changed: {changed}'
    original = git('show', BASE + ':AGENTS.md').decode()
    current = (ROOT / 'AGENTS.md').read_text()
    start, end = '## Scientific safeguards', '## Implementation and operations'
    assert original[original.index(start):original.index(end)] == current[current.index(start):current.index(end)]
    receipt = json.loads((ROOT / 'results/milestone7/bundle_receipt.json').read_text())
    bundle = ROOT / 'artifacts/local/m7-reference-v1'
    assert all(sha((bundle / name).read_bytes()) == digest
               for name, digest in receipt['files_sha256'].items())
    inventory = json.loads((ROOT / 'results/milestone7/historical_inventory.json').read_text())['sha256']
    assert all(sha((ROOT / name).read_bytes()) == digest for name, digest in inventory.items())
    css_equal = {name: (ROOT / name).read_bytes() == git('show', DESIGN + ':' + name)
                 for name in sorted(CSS)}
    assert all(css_equal.values()), 'Approved five-file visual direction changed.'
    sources = git('ls-files', '--cached', '--others', '--exclude-standard').decode().splitlines()
    sources = {name: sha((ROOT / name).read_bytes()) for name in sources
               if name.startswith(('apps/anisometric/src/', 'apps/anisometric/tests/',
                                   'inference/', 'scripts/verify_milestone9b',
                                   'scripts/verify_milestone8d4_exploration_parity.py',
                                   'scripts/run_anisometric.py'))}
    result = {
        'passed': True, 'functional_baseline': BASE, 'approved_design': DESIGN,
        'code_revision': git('rev-parse', 'HEAD').decode().strip(),
        'branch': git('branch', '--show-current').decode().strip(),
        'protected_functional_baseline_paths_unchanged': len(protected),
        'protected_inventory_sha256': sha(json.dumps(protected, sort_keys=True).encode()),
        'serving_files_unchanged': len(receipt['files_sha256']),
        'historical_artifacts_unchanged': len(inventory),
        'trusted_manifest_sha256': receipt['manifest_sha256'],
        'scientific_safeguards_byte_exact': True,
        'css_equal_approved_design': css_equal,
        'tested_source_sha256': sources,
        'scope': 'Actual working bytes compared to functional baseline and native/historical receipts. No model fitting, external evaluation or artifact reconstruction.',
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(f'Integrity passed: {len(protected)} protected paths, {len(receipt["files_sha256"])} serving files, {len(inventory)} historical artifacts.')


if __name__ == '__main__':
    main()
