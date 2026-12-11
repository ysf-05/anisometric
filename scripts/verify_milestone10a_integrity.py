"""M10A integrity gate: presentation corrections only.

Compares the working tree with the M9C delivery commit. Fails if any path
outside the presentation/test/documentation scope changed, if the approved
stylesheets or scientific display data differ, or if the structure geometry
and validation functions in viewer/model.ts changed (only the colour palette
may change there).
"""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = '795558f43ffa1bee5c693f5d67afc28ae7e6e4ad'
ALLOWED_PREFIXES = ('apps/anisometric/src/', 'apps/anisometric/tests/', 'results/milestone10a/')
ALLOWED_FILES = {
    '.gitignore', 'AGENTS.md', 'apps/anisometric/README.md',
    'research/MILESTONE_10A_PRODUCT_CORRECTIONS.md', 'research/RESEARCH_LOG.md', 'research/DECISIONS.md',
    'scripts/verify_milestone10a_integrity.py',
}
APPROVED_CSS = [
    'apps/anisometric/src/styles.css',
    'apps/anisometric/src/components/projects.css',
    'apps/anisometric/src/components/review-evidence.css',
    'apps/anisometric/src/components/exploration/exploration.css',
    'apps/anisometric/src/viewer/viewer.css',
]
PROTECTED = [
    'apps/anisometric/src/data/evidence.json',
    'apps/anisometric/src/data/review1Evidence.json',
    'apps/anisometric/src/data/fixtures.json',
    'apps/anisometric/src/viewer/structures.json',
    'apps/anisometric/src/integration/curatedStructures.json',
    'apps/anisometric/src/data/live.ts',
    'apps/anisometric/src/data/discovery.ts',
    'apps/anisometric/src/data/eligibility.ts',
    'apps/anisometric/src/data/exploration.ts',
    'apps/anisometric/src/data/structures.ts',
    'apps/anisometric/src/data/structureSelection.ts',
    'apps/anisometric/src/data/structureLookup.ts',
]
MODEL = 'apps/anisometric/src/viewer/model.ts'
GEOMETRY_FUNCTIONS = ['validateStructure', 'cartesian', 'displaySites']


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, check=True, capture_output=True).stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def function_source(text, name):
    match = re.search(rf'export function {name}\(.*?\n}}\n', text, re.S)
    assert match, f'{name} not found'
    return match.group(0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    changed = sorted(set(git('diff', '--name-only', BASELINE).decode().split())
                     | set(git('ls-files', '--others', '--exclude-standard').decode().split()))
    outside = [p for p in changed if p not in ALLOWED_FILES and not p.startswith(ALLOWED_PREFIXES)]
    assert not outside, f'Changed paths outside the M10A presentation scope: {outside}'
    css = {p: (ROOT / p).read_bytes() == git('show', f'{BASELINE}:{p}') for p in APPROVED_CSS}
    assert all(css.values()), f'Approved stylesheets changed: {css}'
    data = {p: (ROOT / p).read_bytes() == git('show', f'{BASELINE}:{p}') for p in PROTECTED}
    assert all(data.values()), f'Protected data/transport changed: {data}'
    now, before = (ROOT / MODEL).read_text(), git('show', f'{BASELINE}:{MODEL}').decode()
    geometry = {name: function_source(now, name) == function_source(before, name) for name in GEOMETRY_FUNCTIONS}
    assert all(geometry.values()), f'Structure geometry/validation changed: {geometry}'
    result = {
        'contract': 'anisometric-m10a-integrity-v1',
        'baseline': BASELINE,
        'changed_paths': {p: sha((ROOT / p).read_bytes()) if (ROOT / p).is_file() else None
                          for p in changed if p != args.output.as_posix()},
        'outside_scope': outside,
        'approved_css_byte_exact': css,
        'protected_data_transport_byte_exact': data,
        'model_geometry_functions_unchanged': geometry,
        'qualification': 'Scope gate only: no scientific source, service, model, calibration, structure data or geometry differs from the M9C delivery.',
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(f'M10A integrity: {len(changed)} changed paths within scope; approved CSS, '
          f'{len(PROTECTED)} protected files and {len(GEOMETRY_FUNCTIONS)} geometry functions unchanged.')


if __name__ == '__main__':
    main()
