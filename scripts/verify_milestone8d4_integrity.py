"""Read-only final application integrity gate; no model or outcome execution."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 'a0b369ec5cb17c7b451c65d446cb0c42d67ede63'
ALLOWED = {'.gitignore', 'AGENTS.md', 'README.md', 'research/RESEARCH_LOG.md',
           'apps/anisometric/README.md', 'apps/anisometric/REPLIT_INTERFACE.md',
           'apps/anisometric/src/LiveApp.tsx', 'apps/anisometric/src/brand.ts',
           'apps/anisometric/src/components/CandidateSources.tsx', 'apps/anisometric/src/components/CuratedCrystal.tsx',
           'apps/anisometric/src/components/DynamicStructures.tsx', 'apps/anisometric/src/components/LiveAnalysis.tsx',
           'apps/anisometric/src/components/LiveDiscovery.tsx', 'apps/anisometric/src/components/LiveExplore.tsx',
           'apps/anisometric/src/components/exploration/ProjectionView.tsx', 'apps/anisometric/src/data/eligibility.ts',
           'apps/anisometric/src/data/live.ts', 'apps/anisometric/tests/browser/live.spec.ts',
           'apps/anisometric/tests/browser/materials-discovery.spec.ts', 'apps/anisometric/vite.config.ts',
           'apps/anisometric/playwright.config.ts', 'inference/local_crystallography/__main__.py',
           'inference/local_crystallography/discovery.py', 'inference/local_scientific_api/__main__.py',
           'inference/local_scientific_api/server.py', 'scripts/run_anisometric.py'}


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    baseline = git('ls-tree', '-r', '--name-only', BASE).splitlines()
    protected = [p for p in baseline if p not in ALLOWED]
    assert not git('diff', BASE, '--', *protected), 'Unexpected change to protected baseline source/evidence.'
    # Compare actual bytes too: unstaged files and trusted symlink targets matter.
    expected = subprocess.check_output(['git', 'show', BASE+':AGENTS.md'], cwd=ROOT).decode()
    current = (ROOT/'AGENTS.md').read_text()
    a, b = '## Scientific safeguards', '## Implementation and operations'
    assert expected[expected.index(a):expected.index(b)] == current[current.index(a):current.index(b)]
    receipt = json.loads((ROOT/'results/milestone7/bundle_receipt.json').read_text())
    bundle = ROOT/'artifacts/local/m7-reference-v1'
    assert all(sha(bundle/name) == value for name, value in receipt['files_sha256'].items())
    inventory = {name: sha(ROOT/name) for name in protected}
    source = git('ls-files', '--cached', '--others', '--exclude-standard').splitlines()
    source = {name: sha(ROOT/name) for name in source if name.startswith(('inference/local_projects/', 'inference/local_scientific_api/', 'inference/local_crystallography/', 'apps/anisometric/src/', 'apps/anisometric/tests/')) or name in {'scripts/run_anisometric.py', 'scripts/verify_milestone8d4_integrity.py', 'scripts/verify_milestone8d4_exploration_parity.py', 'tests/test_projects.py'}}
    result = {'passed': True, 'baseline': BASE, 'code_revision': git('rev-parse', 'HEAD'), 'branch': git('branch', '--show-current'),
              'protected_baseline_paths_unchanged': len(protected), 'protected_inventory_sha256': hashlib.sha256(json.dumps(inventory, sort_keys=True).encode()).hexdigest(),
              'serving_files_unchanged': len(receipt['files_sha256']), 'trusted_manifest_sha256': receipt['manifest_sha256'],
              'scientific_safeguards_byte_exact': True, 'tested_source_sha256': source,
              'scope': 'Frozen engine/schema/configuration/models/scientific history/renderer and original evidence preserved. Application wrappers, local research storage and view state only. No evaluation/refit/outcome execution.'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2)+'\n')
    print(f'Integrity passed: {len(protected)} baseline paths and {len(receipt["files_sha256"])} native serving files unchanged.')


if __name__ == '__main__':
    main()
