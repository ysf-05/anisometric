"""Independent-review1 frozen-byte/application integrity and real exploration parity; no refit."""

import argparse
import copy
import hashlib
import json
import math
import platform
import subprocess
from http.client import HTTPConnection
from importlib.metadata import version
from pathlib import Path

from bandgap_engine import Engine
from bandgap_engine.schemas import BANDGAP, TC
from bandgap_engine.service import ScientificService

ROOT = Path(__file__).resolve().parents[1]
BASE = '3772c3c30e5bf5c7f16f0c6cc2e152e0e1bfdb5f'
VIEWER = 'd27a964296a984723a3a463685f9b8dfd8379cc2'
COMMON = '6d4b25be9cd95be0bb743a1cd94ace679dc81c97'
# Explicit operational/transport integration changes only. Everything else
# already tracked at M8B, including every historical receipt, remains exact.
ALLOWED = {'.gitignore', 'AGENTS.md', 'README.md', 'apps/anisometric/README.md', 'apps/anisometric/REPLIT_INTERFACE.md',
           'research/MILESTONE_8D2_INSTRUCTIONS.md', 'apps/anisometric/src/LiveApp.tsx',
           'apps/anisometric/src/components/LiveAnalysis.tsx', 'apps/anisometric/src/components/LiveDiscovery.tsx',
           'apps/anisometric/src/components/Research.tsx', 'apps/anisometric/src/components/CandidateSources.tsx',
           'apps/anisometric/src/data/discovery.ts', 'apps/anisometric/tests/browser/live.spec.ts',
           'apps/anisometric/tests/browser/materials-discovery.spec.ts', 'inference/local_crystallography/discovery.py',
           'inference/local_scientific_api/server.py', 'inference/local_scientific_api/__main__.py'}
# Reviewed renderer, geometry, catalogue, fixtures and contracts remain byte-exact.
VIEWER_EXACT = ['apps/anisometric/src/viewer', 'apps/anisometric/public/structures',
                'apps/anisometric/src/integration/structureDisplay.ts', 'apps/anisometric/src/integration/curatedCatalogue.ts',
                'inference/fixtures', 'inference/schemas', 'apps/anisometric/src/data/fixtures.ts']

POLICY = 'Private measurement-derived pure-copy values withheld from exploration transport; composition relationships and applied correction only.'


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT).decode().strip()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def numeric(value):
    if isinstance(value, dict):
        return [n for key in sorted(value) for n in numeric(value[key])]
    if isinstance(value, list):
        return [n for item in value for n in numeric(item)]
    return [float(value)] if isinstance(value, (int, float)) and not isinstance(value, bool) else []


def keys(value):
    if isinstance(value, dict):
        return set(value) | {key for item in value.values() for key in keys(item)}
    if isinstance(value, list):
        return {key for item in value for key in keys(item)}
    return set()


def verify(output, private_output, port):
    assert 1 <= port <= 65535
    assert private_output.resolve().is_relative_to(ROOT / 'results/milestone8d2-review1/local'), 'Genuine results must stay ignored/local.'
    for name in ['configs/application_candidate_review1.json', 'research/M8D2_CANDIDATE_PROTOCOL_REVIEW1.md']:
        assert (ROOT / name).read_bytes() == subprocess.check_output(['git', 'show', '2e45ea5:'+name], cwd=ROOT), 'Frozen review protocol changed.'
    baseline = git('ls-tree', '-r', '--name-only', BASE).splitlines()
    protected = [name for name in baseline if name not in ALLOWED]
    assert not git('diff', BASE, '--', *protected), 'A frozen or non-authorised baseline path changed.'
    viewer_protected = [name for name in git('ls-tree', '-r', '--name-only', VIEWER, '--', *VIEWER_EXACT).splitlines()]
    assert not git('diff', VIEWER, '--', *viewer_protected), 'Reviewed viewer/catalogue/fixtures/contracts changed.'
    from verify_milestone8c3_catalogue import DEST, association
    assert json.loads(DEST.read_text()) == association(), 'Display association differs from frozen Python canonical identities.'
    original_ignore = subprocess.check_output(['git', 'show', f'{BASE}:.gitignore'], cwd=ROOT)
    assert (ROOT / '.gitignore').read_bytes() == original_ignore + b'results/milestone8d2-review1/local/\n'
    instruction_hashes = {}
    for name in ['AGENTS.md', 'README.md']:
        original = subprocess.check_output(['git', 'show', f'{BASE}:{name}'], cwd=ROOT)
        current = (ROOT / name).read_bytes()
        if name == 'AGENTS.md':
            a, b = b'## Scientific safeguards', b'## Implementation and operations'
            before, after = original[original.index(a):original.index(b)], current[current.index(a):current.index(b)]
        else:
            marker = b'## Milestone 7 paper and local inference'
            before, after = original[original.index(marker):], current[current.index(marker):]
        assert before == after, f'Frozen scientific instruction/result text changed: {name}'
        instruction_hashes[name] = {'baseline': hashlib.sha256(original).hexdigest(), 'current_operational_update': sha(ROOT / name), 'scientific_section': hashlib.sha256(after).hexdigest()}
    receipt = json.loads((ROOT / 'results/milestone7/bundle_receipt.json').read_text())
    directory = ROOT / 'artifacts/local/m7-reference-v1'
    for name, digest in receipt['files_sha256'].items():
        assert sha(directory / name) == digest, f'Frozen serving hash mismatch: {name}'
    manifest = json.loads((directory / 'manifest.json').read_text())
    runtime = {name: version(name) for name in manifest['runtime_versions']}
    assert runtime == manifest['runtime_versions']
    reference = ScientificService(Engine(directory, expected_manifest_sha256=receipt['manifest_sha256']))
    comparisons, private = [], {}
    for prop in [BANDGAP, TC]:
        candidates = [{'formula': 'GaAs' if prop == BANDGAP else 'MgB2', 'user_id': 'first'},
                      {'formula': 'Ga2As2' if prop == BANDGAP else 'Mg2B4', 'user_id': 'alias'},
                      {'formula': 'ZnO', 'user_id': '=input'}, {'formula': 'ZnO0', 'user_id': 'invalid'}]
        request = {'property_id': prop, 'candidates': candidates, 'model_version': reference.engine.bundle.property(prop)['model_version']}
        for route, operation in [('projections', 'project'), ('analogue-networks', 'network'), ('periodic-summary', 'periodic')]:
            if operation == 'periodic':
                validated = reference.predict({**request, 'requested_outputs': ['base']})
                expected = reference.engine.periodic_table(prop, validated)
            else:
                expected = getattr(reference, operation)(request)
            authoritative = copy.deepcopy(expected)
            conn = HTTPConnection('127.0.0.1', port, timeout=30)
            try:
                conn.request('POST', '/v1/' + route, json.dumps(request), {'Origin': 'http://127.0.0.1:4173', 'Content-Type': 'application/json'})
                response = conn.getresponse()
                actual = json.loads(response.read())
                assert response.status == 200, f'{route}: HTTP {response.status}'
            finally:
                conn.close()
            assert actual['mode'] == 'live'
            if operation == 'network':
                for row in expected['results']:
                    if row['point'] is not None:
                        row['point']['pure_strict'] = None
                    if row['analogue'] is not None:
                        row['analogue']['experimental_anchor_values_exposed'] = False
                        row['analogue']['anchor_value_policy'] = POLICY
                assert not {'anchor_gap_eV', 'anchor_residual_eV', 'training_position'} & keys(actual)
                assert all(row['point'] is None or row['point']['pure_strict'] is None for row in actual['results'])
            assert actual == expected, f'{route}: response differs beyond the explicitly declared privacy redaction.'
            a, b = numeric(actual), numeric(expected)
            assert len(a) == len(b) and all(math.isfinite(n) for n in a + b)
            difference = max((abs(x - y) for x, y in zip(a, b, strict=True)), default=0.)
            assert difference == 0.
            case = prop + '/' + route
            comparisons.append({'case': case, 'response_equal_after_declared_redaction': True, 'numeric_values_compared': len(a), 'max_absolute_difference': difference,
                                'privacy_redaction_only': operation == 'network', 'private_anchor_measurements_transported': False})
            private[case] = {'actual': actual, 'independent_authoritative_reference': authoritative}
    private_output.parent.mkdir(parents=True, exist_ok=True)
    private_output.write_text(json.dumps(private, indent=2, sort_keys=True, allow_nan=False) + '\n')
    inventory = {name: sha(ROOT / name) for name in protected}
    source_paths = git('ls-files', '--cached', '--others', '--exclude-standard').splitlines()
    inputs = {name: sha(ROOT / name) for name in source_paths if name.startswith(('apps/anisometric/src/', 'apps/anisometric/tests/', 'inference/local_scientific_api/', 'inference/local_crystallography/')) or name in {'scripts/verify_review1_integrity.py', 'scripts/verify_review1_evidence.py', 'scripts/verify_review1_parity.py', 'tests/test_review1.py', 'tests/review1_browser_inputs.py', 'configs/application_candidate_review1.json', 'scripts/verify_milestone8c3_catalogue.py', 'scripts/run_anisometric.py', 'tests/test_unified_display.py', 'tests/test_exploration_http.py', 'apps/anisometric/playwright.config.ts', 'apps/anisometric/vite.config.ts', 'apps/anisometric/package.json', 'apps/anisometric/package-lock.json'}}
    result = {'passed': True, 'baseline': BASE, 'code_revision': git('rev-parse', 'HEAD'), 'working_tree_dirty': bool(git('status', '--porcelain')), 'branch': git('branch', '--show-current'),
              'protected_baseline_paths_unchanged': len(protected), 'reviewed_viewer_revision': VIEWER, 'common_baseline': COMMON, 'reviewed_viewer_paths_unchanged': len(viewer_protected), 'verified_curated_structures': 5, 'python_property_composition_associations': 8, 'protected_inventory_sha256': hashlib.sha256(json.dumps(inventory, sort_keys=True).encode()).hexdigest(),
              'authorised_operational_instruction_hashes': instruction_hashes, 'serving_files_unchanged': len(receipt['files_sha256']), 'trusted_manifest_sha256': receipt['manifest_sha256'],
              'scientific_runtime': runtime, 'python': platform.python_version(), 'platform': platform.platform(), 'application_port': port, 'checks': comparisons,
              'tested_source_sha256': inputs, 'private_outputs_sha256': sha(private_output), 'all_genuine_results_saved_ignored_only': True,
              'scientific_service_engine_schema_structure_contract_and_branding_unchanged': True,
              'scope': 'Bounded inference/transport agreement; network pure-copy value and exposure-policy fields alone are redacted. No refit, bundle reconstruction or protected experiment.'}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(f'Review1 integrity/parity passed: {len(protected)} unchanged baseline paths; {len(receipt["files_sha256"])} serving files; {len(comparisons)} route/property cases; {sum(c["numeric_values_compared"] for c in comparisons)} numeric values; max difference 0.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True, help='Aggregate receipt only')
    parser.add_argument('--private-output', type=Path, required=True, help='Must remain under ignored results/milestone8d2-review1/local/')
    parser.add_argument('--application-port', type=int, default=8771, help='Existing loopback API; no public host option')
    args = parser.parse_args()
    verify(args.output, args.private_output, args.application_port)
