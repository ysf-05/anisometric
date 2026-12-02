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


def configuration(science_root, api_port):
    python = science_root / '.venv/bin/python'
    bundle = science_root / 'artifacts/local/m7-reference-v1'
    if not python.is_file():
        raise ValueError('Missing operator scientific Python runtime (.venv/bin/python); supply --science-root with the preserved environment.')
    if not (bundle / 'manifest.json').is_file():
        raise ValueError('Missing preserved serving bundle (artifacts/local/m7-reference-v1/manifest.json); no automatic reconstruction is permitted.')
    if not (APP / 'node_modules/.bin/vite').is_file():
        raise ValueError('Missing local frontend dependencies; run npm --prefix apps/anisometric ci.')
    try:
        node = subprocess.check_output(['node', '--version'], text=True).strip().lstrip('v').split('.')
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError('Node 24.12+ within 24.x and npm are required.') from exc
    if int(node[0]) != 24 or int(node[1]) < 12:
        raise ValueError('Node must be 24.12+ within 24.x.')
    digest = json.loads((ROOT / 'results/milestone7/bundle_receipt.json').read_text())['manifest_sha256']
    env = os.environ.copy()
    env['PYTHONPATH'] = os.pathsep.join(str(ROOT / folder) for folder in ['src', 'secondary', 'inference'])
    library = str(science_root / '.cache/openmp/libomp/23.1.6/lib')
    env['DYLD_FALLBACK_LIBRARY_PATH'] = library + (os.pathsep + env['DYLD_FALLBACK_LIBRARY_PATH'] if env.get('DYLD_FALLBACK_LIBRARY_PATH') else '')
    env['VITE_SCIENTIFIC_API_PORT'] = str(api_port)
    return python, bundle, digest, env


def verify_runtime(python, bundle, digest, env):
    # Operator-only preflight: same frozen Engine validation as serving startup.
    # No queries, fitting, reconstruction or trusted-hash replacement.
    check = """import sys
from bandgap_engine import Engine
try:
    Engine(sys.argv[1], expected_manifest_sha256=sys.argv[2])
except Exception as exc:
    print('Scientific prerequisite failed: ' + getattr(exc, 'code', type(exc).__name__), file=sys.stderr)
    raise SystemExit(2) from None
print('Scientific bundle hashes and pinned runtime verified; no inference/refit.')
"""
    subprocess.run([str(python), '-c', check, str(bundle), digest], env=env, cwd=ROOT, check=True)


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
    python, bundle, digest, env = configuration(args.science_root.resolve(), args.api_port)
    verify_runtime(python, bundle, digest, env)
    if args.check:
        print('Local prerequisites ready. Check-only mode started no servers.')
        return
    if args.api_port == args.frontend_port:
        raise ValueError('API and frontend ports must differ.')
    ensure_free(args.frontend_port)
    ensure_free(args.api_port)
    children = []
    try:
        api = subprocess.Popen([str(python), '-m', 'local_scientific_api', '--bundle', str(bundle), '--trusted-manifest-sha256', digest, '--port', str(args.api_port)], cwd=ROOT, env=env, start_new_session=os.name == 'posix')
        children.append(api)
        deadline = time.monotonic() + 20
        while True:
            if api.poll() is not None:
                raise ValueError('Owned scientific API exited before becoming ready.')
            try:
                with urlopen(f'http://127.0.0.1:{args.api_port}/v1/properties', timeout=1) as response:
                    registry = json.load(response)
                    if registry.get('schema_version') != '1.0.0' or {entry['property_id'] for entry in registry.get('properties', [])} != {'experimental_bandgap_eV', 'critical_temperature_K'} or any(entry['serving_manifest_sha256'] != digest for entry in registry['properties']):
                        raise ValueError('Owned API registry is incompatible with the trusted scientific contract.')
                break
            except (URLError, TimeoutError):
                if time.monotonic() >= deadline:
                    raise ValueError('Owned scientific API did not become ready; inspect its startup diagnostic. No frontend or fixture fallback started.') from None
                time.sleep(.1)
        frontend = subprocess.Popen(['npm', 'exec', 'vite', '--', '--host', '127.0.0.1', '--port', str(args.frontend_port), '--strictPort'], cwd=APP, env=env, start_new_session=os.name == 'posix')
        children.append(frontend)
        print(f'Unified LIVE application: http://127.0.0.1:{args.frontend_port}/', flush=True)
        print(f'Scientific API: http://127.0.0.1:{args.api_port}; Ctrl-C stops only this launcher\'s processes.', flush=True)
        while all(child.poll() is None for child in children):
            time.sleep(.2)
        raise ValueError('An owned local server exited; stopping its companion process.')
    finally:
        stop_owned(children)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--science-root', type=Path, default=ROOT, help='Operator checkout holding the existing .venv, native bundle and OpenMP; no artifact copies are made.')
    parser.add_argument('--frontend-port', type=int, choices=[4173, 5173], default=4173, help='Existing allowlisted loopback browser origin only.')
    parser.add_argument('--api-port', type=port, default=8767)
    parser.add_argument('--check', action='store_true', help='Validate dependencies, serving hashes and pinned runtime without starting servers.')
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
