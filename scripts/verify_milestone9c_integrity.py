"""M9C integrity gate: only presentation/test/documentation paths changed.

Compares the working tree with the M9B baseline commit. Fails if any scientific,
service, model, configuration, data, historical-result or protected display-data
path changed, or if the five approved stylesheets differ from the baseline.
"""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = '9c430f690b17f24b84a777c9a5c7d2307368f512'
ALLOWED_PREFIXES = (
    'apps/anisometric/src/',
    'apps/anisometric/tests/',
    'results/milestone9c/',
)
ALLOWED_FILES = {
    '.gitignore',
    'AGENTS.md',
    'apps/anisometric/README.md',
    'apps/anisometric/index.html',
    'apps/anisometric/playwright.config.ts',
    'research/MILESTONE_9C_USER_EXPERIENCE.md',
    'research/RESEARCH_LOG.md',
    'research/DECISIONS.md',
    'scripts/verify_milestone9c_integrity.py',
}
APPROVED_CSS = [
    'apps/anisometric/src/styles.css',
    'apps/anisometric/src/components/projects.css',
    'apps/anisometric/src/components/review-evidence.css',
    'apps/anisometric/src/components/exploration/exploration.css',
    'apps/anisometric/src/viewer/viewer.css',
]
# Scientific/attributed data rendered by the frontend: must stay byte-exact.
PROTECTED_DISPLAY_DATA = [
    'apps/anisometric/src/data/evidence.json',
    'apps/anisometric/src/data/review1Evidence.json',
    'apps/anisometric/src/data/fixtures.json',
    'apps/anisometric/src/viewer/structures.json',
    'apps/anisometric/src/integration/curatedStructures.json',
    'apps/anisometric/src/data/live.ts',
    'apps/anisometric/src/data/discovery.ts',
    'apps/anisometric/src/data/eligibility.ts',
    'apps/anisometric/src/data/exploration.ts',
    'apps/anisometric/src/viewer/model.ts',
]


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, check=True, capture_output=True).stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    changed = sorted(set(git('diff', '--name-only', BASELINE).decode().split())
                     | set(git('ls-files', '--others', '--exclude-standard').decode().split()))
    outside = [p for p in changed if p not in ALLOWED_FILES and not p.startswith(ALLOWED_PREFIXES)]
    assert not outside, f'Changed paths outside the M9C presentation scope: {outside}'
    css = {p: (ROOT / p).read_bytes() == git('show', f'{BASELINE}:{p}') for p in APPROVED_CSS}
    assert all(css.values()), f'Approved stylesheets changed: {css}'
    data = {p: (ROOT / p).read_bytes() == git('show', f'{BASELINE}:{p}') for p in PROTECTED_DISPLAY_DATA}
    assert all(data.values()), f'Protected display data changed: {data}'
    receipts = sorted((ROOT / 'results/milestone9c').glob('*_parity.json'))
    result = {
        'contract': 'anisometric-m9c-integrity-v1',
        'baseline': BASELINE,
        'changed_paths': {p: sha((ROOT / p).read_bytes()) if (ROOT / p).is_file() else None
                          for p in changed if p != args.output.as_posix()},
        'outside_scope': outside,
        'approved_css_byte_exact': css,
        'protected_display_data_byte_exact': data,
        'parity_receipts_sha256': {p.relative_to(ROOT).as_posix(): sha(p.read_bytes()) for p in receipts},
        'qualification': 'Scope gate only: no scientific source, service, model, configuration, data or historical result differs from the M9B baseline.',
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(f'M9C integrity: {len(changed)} changed paths, all within presentation scope; '
          f'{len(APPROVED_CSS)} approved stylesheets and {len(PROTECTED_DISPLAY_DATA)} protected data/transport files byte-exact.')


if __name__ == '__main__':
    main()
