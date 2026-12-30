"""Start owned loopback API/frontend processes; never rebuild scientific artifacts."""

import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'apps/anisometric'


def port(value):
    number = int(value)
    if not 1 <= number <= 65535:
        raise argparse.ArgumentTypeError('Port must be from 1 to 65535.')
    return number


V2_BUNDLE = ROOT / 'results/serving/local/v2_bundle'
ATLAS_BUNDLE = ROOT / 'results/atlas/local/atlas_bundle'  # optional; the app runs without it
V2_REFERENCE = ROOT / 'results/serving/local/v2_application/application_reference.json'


def trusted_v2():
    """Committed serving digests only; never computed from the untrusted local files."""
    build = json.loads((ROOT / 'results/serving/receipt_build.json').read_text())
    check = json.loads((ROOT / 'results/serving/receipt_check.json').read_text())
    reference = json.loads((ROOT / 'results/serving/application_reference_receipt.json').read_text())
    if not check.get('all_passed') or check['bundle_manifest_sha256'] != build['bundle_manifest_sha256'] or reference['bundle_manifest_sha256'] != build['bundle_manifest_sha256']:
        raise ValueError('Version 2 receipts disagree or a construction check did not pass; the bundle is not trusted.')
    return build['bundle_manifest_sha256'], reference['application_reference_sha256']


def configuration(science_root, api_port, generation='v2'):
    if generation == 'v2':
        python = ROOT / '.venv-v2/bin/python'
        bundle = V2_BUNDLE
        if not python.is_file():
            raise ValueError('Missing the pinned Version 2 application runtime (.venv-v2); create it from requirements.lock and inference/local_scientific_api/requirements.lock.')
        if not (bundle / 'manifest.json').is_file() or not V2_REFERENCE.is_file():
            raise ValueError('Missing the trusted Version 2 bundle or application reference under results/serving/local; no automatic reconstruction is permitted.')
        digest, reference_digest = trusted_v2()
        library_root = ROOT
    else:
        python = science_root / '.venv/bin/python'
        bundle = science_root / 'artifacts/local/m7-reference-v1'
        if not python.is_file():
            raise ValueError('Missing operator scientific Python runtime (.venv/bin/python); supply --science-root with the preserved environment.')
        if not (bundle / 'manifest.json').is_file():
            raise ValueError('Missing preserved serving bundle (artifacts/local/m7-reference-v1/manifest.json); no automatic reconstruction is permitted.')
        digest = json.loads((ROOT / 'results/inference_v1/bundle_receipt.json').read_text())['manifest_sha256']
        reference_digest = None
        library_root = science_root
    if not (APP / 'node_modules/.bin/vite').is_file():
        raise ValueError('Missing local frontend dependencies; run npm --prefix apps/anisometric ci.')
    try:
        node = subprocess.check_output(['node', '--version'], text=True).strip().lstrip('v').split('.')
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError('Node 24.12+ within 24.x and npm are required.') from exc
    if int(node[0]) != 24 or int(node[1]) < 12:
        raise ValueError('Node must be 24.12+ within 24.x.')
    env = os.environ.copy()
    env['PYTHONPATH'] = os.pathsep.join(str(ROOT / folder) for folder in ['src', 'secondary', 'inference'])
    library = str(library_root / '.cache/openmp/libomp/23.1.6/lib')
    env['DYLD_FALLBACK_LIBRARY_PATH'] = library + (os.pathsep + env['DYLD_FALLBACK_LIBRARY_PATH'] if env.get('DYLD_FALLBACK_LIBRARY_PATH') else '')
    env['VITE_SCIENTIFIC_API_PORT'] = str(api_port)
    return python, bundle, digest, reference_digest, env


def verify_runtime(python, bundle, digest, env, reference_digest=None):
    # Operator-only preflight: same frozen validation as serving startup.
    # No queries, fitting, reconstruction or trusted-hash replacement.
    if reference_digest is None:
        check = """import sys
from bandgap_engine import Engine
try:
    Engine(sys.argv[1], expected_manifest_sha256=sys.argv[2])
except Exception as exc:
    print('Scientific prerequisite failed: ' + getattr(exc, 'code', type(exc).__name__), file=sys.stderr)
    raise SystemExit(2) from None
print('Version 1 bundle hashes and pinned runtime verified; no inference/refit.')
"""
        subprocess.run([str(python), '-c', check, str(bundle), digest], env=env, cwd=ROOT, check=True)
        return
    check = """import sys
from bandgap_engine.engine_v2 import EngineV2
try:
    EngineV2(sys.argv[1], expected_manifest_sha256=sys.argv[2], application_reference=sys.argv[3], expected_reference_sha256=sys.argv[4])
except Exception as exc:
    print('Scientific prerequisite failed: ' + getattr(exc, 'code', type(exc).__name__), file=sys.stderr)
    raise SystemExit(2) from None
print('Version 2 bundle, application reference and pinned runtime verified; no inference/refit.')
"""
    subprocess.run([str(python), '-c', check, str(bundle), digest, str(V2_REFERENCE), reference_digest], env=env, cwd=ROOT, check=True)


def ensure_free(number):
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind(('127.0.0.1', number))
        except OSError as exc:
            raise ValueError(f'Loopback port {number} is occupied. No existing process will be terminated; stop only a process you own or select an allowed port.') from exc


def stop_owned(children):
    for child in reversed(children):
        if child.poll() is None:
            try:
                if os.name == 'posix':
                    os.killpg(child.pid, signal.SIGTERM)
                else:
                    child.terminate()
            except ProcessLookupError:
                pass
    for child in reversed(children):
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            if os.name == 'posix':
                os.killpg(child.pid, signal.SIGKILL)
            else:
                child.kill()
            child.wait()


def launch(args):
    if args.project_store.resolve().is_relative_to(ROOT) or args.project_store.is_symlink():
        raise ValueError('Project storage must be an ordinary private SQLite file outside the repository/static workspace.')
    python, bundle, digest, reference_digest, env = configuration(args.science_root.resolve(), args.api_port, args.generation)
    verify_runtime(python, bundle, digest, env, reference_digest)
    structural_env = env.copy()
    structural_env['PYTHONPATH'] = str(ROOT / '.cache/structural-deps') + os.pathsep + env['PYTHONPATH']
    env['VITE_STRUCTURE_API_PORT'] = str(args.structural_port)
    if not args.no_structures:
        check = "import gemmi; assert gemmi.__version__ == '0.7.5'"
        try:
            subprocess.run([str(python), '-c', check], env=structural_env, cwd=ROOT, check=True, capture_output=True)
        except subprocess.CalledProcessError:
            raise ValueError('Missing pinned structural parser. Install inference/local_crystallography/requirements.lock into .cache/structural-deps, or explicitly use --no-structures for scientific-only operation.') from None
    if args.check:
        print('Local prerequisites ready. Check-only mode started no servers.')
        return
    selected_ports = [args.api_port, args.frontend_port] + ([] if args.no_structures else [args.structural_port])
    if len(set(selected_ports)) != len(selected_ports):
        raise ValueError('Scientific, structural and frontend ports must differ.')
    ensure_free(args.frontend_port)
    ensure_free(args.api_port)
    if not args.no_structures:
        ensure_free(args.structural_port)
    if args.production:
        # Build only application assets. Never rebuild scientific artifacts.
        # Preview serves a stable local session without development HMR reloads.
        subprocess.run(['npm', 'run', 'build'], cwd=APP, env=env, check=True)
    children = []
    try:
        generation = ['--generation', args.generation] + (['--application-reference', str(V2_REFERENCE), '--trusted-reference-sha256', reference_digest] if args.generation == 'v2' else [])
        version1 = args.science_root.resolve() / 'artifacts/local/m7-reference-v1'
        if args.generation == 'v2' and (version1 / 'manifest.json').is_file():
            # Optional: the preserved Version 1 bundle powers only the labelled research comparison.
            generation += ['--research-version1-bundle', str(version1), '--research-version1-sha256',
                           json.loads((ROOT / 'results/inference_v1/bundle_receipt.json').read_text())['manifest_sha256']]
        # Critical temperature always comes from the main bundle. With the atlas present, band gaps come from the atlas bundle.
        trusted = dict.fromkeys(('experimental_bandgap_eV', 'critical_temperature_K'), digest)
        receipt = ROOT / 'results/atlas/receipt.json'
        if args.generation == 'v2' and receipt.is_file() and (ATLAS_BUNDLE / 'manifest.json').is_file():
            trusted['experimental_bandgap_eV'] = json.loads(receipt.read_text())['manifest_sha256']
            generation += ['--atlas-bundle', str(ATLAS_BUNDLE), '--atlas-sha256', trusted['experimental_bandgap_eV']]
        api = subprocess.Popen([str(python), '-m', 'local_scientific_api', *generation, '--bundle', str(bundle), '--trusted-manifest-sha256', digest, '--port', str(args.api_port), '--project-store', str(args.project_store)], cwd=ROOT, env=env, start_new_session=os.name == 'posix')
        children.append(api)
        deadline = time.monotonic() + 20
        while True:
            if api.poll() is not None:
                raise ValueError('Owned scientific API exited before becoming ready.')
            try:
                with urlopen(f'http://127.0.0.1:{args.api_port}/v1/properties', timeout=1) as response:
                    registry = json.load(response)
                    if registry.get('schema_version') != ('2.0.0' if args.generation == 'v2' else '1.0.0') or {entry['property_id']: entry['serving_manifest_sha256'] for entry in registry.get('properties', [])} != trusted:
                        raise ValueError('Owned API registry is incompatible with the trusted scientific contract.')
                break
            except (URLError, TimeoutError):
                if time.monotonic() >= deadline:
                    raise ValueError('Owned scientific API did not become ready; inspect its startup diagnostic. No frontend or fixture fallback started.') from None
                time.sleep(.1)
        structural = None
        if not args.no_structures:
            structural = subprocess.Popen([str(python), '-m', 'local_crystallography', '--port', str(args.structural_port), '--provider', args.provider, '--cache-dir', str(args.structure_cache), '--project-store', str(args.project_store)], cwd=ROOT, env=structural_env, start_new_session=os.name == 'posix')
            children.append(structural)
            deadline = time.monotonic() + 15
            while structural.poll() is None:
                try:
                    with urlopen(f'http://127.0.0.1:{args.structural_port}/structures/v1/status', timeout=1) as response:
                        if json.load(response).get('contract') != 'anisometric-structures-v1':
                            raise ValueError('Owned structural service returned an incompatible contract.')
                    break
                except (URLError, TimeoutError):
                    if time.monotonic() > deadline:
                        print('Structural startup is unavailable; scientific prediction and offline catalogue remain separate.', flush=True)
                        break
                    time.sleep(.1)
            if structural.poll() is not None:
                print('Structural service is unavailable; scientific prediction and offline catalogue remain usable.', flush=True)
        frontend_command = ['npm', 'exec', 'vite', '--'] + (['preview'] if args.production else [])
        frontend = subprocess.Popen([*frontend_command, '--host', '127.0.0.1', '--port', str(args.frontend_port), '--strictPort'], cwd=APP, env=env, start_new_session=os.name == 'posix')
        children.append(frontend)
        print(f'Unified LIVE application: http://127.0.0.1:{args.frontend_port}/', flush=True)
        print(f'Scientific API: http://127.0.0.1:{args.api_port}; Ctrl-C stops only this launcher\'s processes.', flush=True)
        print(f'Independent structural API: http://127.0.0.1:{args.structural_port}' if not args.no_structures else 'Independent structural API disabled explicitly by operator.', flush=True)
        structural_reported = False
        while api.poll() is None and frontend.poll() is None:
            if structural is not None and structural.poll() is not None and not structural_reported:
                print('Structural service exited; scientific API/frontend remain running without fixture fallback.', flush=True)
                structural_reported = True
            time.sleep(.2)
        raise ValueError('An owned local server exited; stopping its companion process.')
    finally:
        stop_owned(children)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generation', choices=['v2', 'v1'], default='v2', help='Scientific model generation. Version 2 (trusted serving bundle) is the default; v1 serves the preserved Version 1 bundle for historical regression.')
    parser.add_argument('--science-root', type=Path, default=ROOT, help='Version 1 only: operator checkout holding the existing .venv, Version 1 bundle and OpenMP; no artifact copies are made.')
    parser.add_argument('--frontend-port', type=int, choices=[4173, 5173], default=4173, help='Existing allowlisted loopback browser origin only.')
    parser.add_argument('--api-port', type=port, default=8769)
    parser.add_argument('--structural-port', type=port, default=8770)
    parser.add_argument('--provider', choices=['granada', 'cod'], default='cod', help='Fixed COD destination; no URL input.')
    parser.add_argument('--structure-cache', type=Path, default=Path.home() / '.cache/anisometric/structures-v1', help='Bounded structural cache outside the repository/static workspace.')
    parser.add_argument('--no-structures', action='store_true', help='Explicit scientific-only operation; no structural service or fixture substitution.')
    parser.add_argument('--project-store', type=Path, default=Path.home() / '.local/share/anisometric/projects-v1/projects.sqlite', help='Private persistent project store outside the repository; separate from structural cache.')
    parser.add_argument('--check', action='store_true', help='Validate dependencies, serving hashes and pinned runtime without starting servers.')
    parser.add_argument('--production', action='store_true', help='Build local frontend assets and serve them without development hot reload. Scientific artifacts are never rebuilt.')
    args = parser.parse_args()
    try:
        launch(args)
    except KeyboardInterrupt:
        print('\nStopped owned application processes.')
    except (ValueError, subprocess.CalledProcessError, OSError) as exc:
        message = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
        print('Application not started: ' + message, file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
