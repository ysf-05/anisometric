"""Verify local integration without rerunning or rewriting any frozen experiment."""

import argparse
import hashlib
import json
import platform
import subprocess
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = '81a6babe11f698139226f26ffdc4fb7b08f31c62'
REVIEWED = '495549d1d4b186a341f07a5bb6babcbd90778264'


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT).decode().strip()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(output):
    baseline_files = git('ls-tree', '-r', '--name-only', BASE).splitlines()
    # Only these two operational documents were explicitly authorised for the
    # completion update. No scientific path or serving-hash exception exists.
    amended = {'AGENTS.md', 'README.md'}
    amendments = json.loads((ROOT / 'research/milestone8b/operational_document_amendments.json').read_text())
    assert amendments['baseline'] == BASE and set(amendments['documents']) == amended
    for name, record in amendments['documents'].items():
        original = subprocess.check_output(['git', 'show', f'{BASE}:{name}'], cwd=ROOT)
        current = (ROOT / name).read_bytes()
        assert hashlib.sha256(original).hexdigest() == record['baseline_sha256']
        assert sha(ROOT / name) == record['authorised_current_sha256'], f'Unrecorded instruction change: {name}'
        if name == 'README.md':
            marker = b'## Milestone 7 paper and local inference'
            before, after = original[original.index(marker):], current[current.index(marker):]
        else:
            start, end = b'## Scientific safeguards', b'## Implementation and operations'
            before = original[original.index(start):original.index(end)]
            after = current[current.index(start):current.index(end)]
        assert before == after and hashlib.sha256(after).hexdigest() == record['preserved_scientific_section_sha256']
    protected = [p for p in baseline_files if not p.startswith('apps/anisometric/') and p != '.gitignore' and p not in amended]
    assert not git('diff', BASE, '--', *protected), 'A frozen baseline path changed.'
    reviewed_app = git('ls-tree', '-r', '--name-only', REVIEWED, '--', 'apps/anisometric').splitlines()
    app_protected = [p for p in reviewed_app if p.startswith('apps/anisometric/public/') or p in {
        'apps/anisometric/src/data/adapter.ts', 'apps/anisometric/src/data/fixtures.json',
        'apps/anisometric/src/data/evidence.json', 'apps/anisometric/src/data/source_manifest.json',
        'apps/anisometric/src/brand.ts', 'apps/anisometric/src/components/Backdrop.tsx',
        'apps/anisometric/package.json', 'apps/anisometric/package-lock.json', 'apps/anisometric/vite.config.ts'}]
    assert not git('diff', REVIEWED, '--', *app_protected), 'Approved identity/fixtures/evidence/dependencies changed.'
    original_ignore = subprocess.check_output(['git', 'show', f'{REVIEWED}:.gitignore'], cwd=ROOT)
    assert (ROOT / '.gitignore').read_bytes() == original_ignore + b'results/milestone8b/local/\n'
    receipt = json.loads((ROOT / 'results/milestone7/bundle_receipt.json').read_text())
    bundle = ROOT / 'artifacts/local/m7-reference-v1'
    for name, digest in receipt['files_sha256'].items():
        assert sha(bundle / name) == digest, f'Serving hash changed: {name}'
    manifest = json.loads((bundle / 'manifest.json').read_text())
    runtime = {name: version(name) for name in manifest['runtime_versions']}
    assert runtime == manifest['runtime_versions'], 'Frozen runtime compatibility changed.'
    inventory = {p: sha(ROOT / p) for p in protected + app_protected}
    code_paths = git('ls-files', '--cached', '--others', '--exclude-standard').splitlines()
    source_inputs = {p: sha(ROOT / p) for p in code_paths if p.startswith(('apps/anisometric/src/', 'apps/anisometric/tests/', 'inference/local_scientific_api/', 'tests/test_local_http.py')) and Path(p).suffix in {'.py', '.ts', '.tsx', '.css', '.json', '.mjs', '.lock'}}
    result = {
        'verified': True, 'baseline': BASE, 'reviewed_design_head': REVIEWED,
        'code_revision': git('rev-parse', 'HEAD'), 'branch': git('branch', '--show-current'),
        'authorised_operational_document_updates': amendments,
        'protected_baseline_paths': len(protected), 'protected_application_paths': len(app_protected),
        'protected_inventory_sha256': hashlib.sha256(json.dumps(inventory, sort_keys=True).encode()).hexdigest(),
        'serving_file_hashes_verified': len(receipt['files_sha256']),
        'trusted_manifest_sha256': receipt['manifest_sha256'], 'frozen_runtime_versions': runtime,
        'transport_versions': {name: version(name) for name in ['jsonschema', 'attrs', 'referencing', 'rpds-py', 'jsonschema-specifications']},
        'python': platform.python_version(), 'platform': platform.platform(),
        'node': subprocess.check_output(['node', '--version']).decode().strip(),
        'npm': subprocess.check_output(['npm', '--version']).decode().strip(),
        'source_inputs_sha256': source_inputs,
        'verification_tools_sha256': {name: sha(ROOT / name) for name in ['scripts/verify_milestone8b_integrity.py', 'scripts/verify_milestone8b_api_parity.py']},
        'operator_configuration': {'host': '127.0.0.1', 'port': 8765, 'browser_origins': ['http://127.0.0.1:5173', 'http://127.0.0.1:4173'], 'max_input_rows': 128, 'max_body_bytes': 2100000, 'scientific_workers': 1},
        'scientific_artifacts_rebuilt_or_refitted': False,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(f'Integrity passed: {len(protected)} frozen baseline paths, {len(app_protected)} application paths, {len(receipt["files_sha256"])} serving files.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=ROOT / 'results/milestone8b/local/integrity.json')
    verify(parser.parse_args().output)
