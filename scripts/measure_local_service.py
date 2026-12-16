"""Operator-only loopback benchmark on macOS. Report timing, sizes and status counts only."""
import argparse
import collections
import concurrent.futures
import json
import resource
import subprocess
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from run_anisometric import ROOT, V2_REFERENCE, configuration


def run(port, threads):
    python, bundle, digest, ref_digest, env = configuration(ROOT, port)
    if threads:
        env.update({var: str(threads) for var in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS')})
    base = f'http://127.0.0.1:{port}/v1/'
    args = [str(python), '-m', 'local_scientific_api', '--bundle', str(bundle),
            '--trusted-manifest-sha256', digest, '--application-reference', str(V2_REFERENCE),
            '--trusted-reference-sha256', ref_digest, '--port', str(port)]
    started = time.perf_counter()
    process = subprocess.Popen(args, env=env, cwd=ROOT, stdout=subprocess.PIPE, text=True)
    try:
        if not process.stdout.readline().strip().endswith('; ready'):
            raise RuntimeError('Service failed startup verification')
        with urlopen(base+'properties', timeout=10) as reply:
            assert all(p['serving_manifest_sha256'] == digest for p in json.load(reply)['properties'])
        startup = time.perf_counter()-started

        def query(formulas):
            body = {'property_id': 'experimental_bandgap_eV',
                    'candidates': [{'formula': f, 'user_id': str(i)} for i, f in enumerate(formulas)],
                    'requested_outputs': ['base', 'intervals']}
            start = time.perf_counter()
            try:
                with urlopen(Request(base+'predictions', data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json'}), timeout=60) as reply:
                    payload = json.load(reply)
                    assert payload['mode'] == 'live' and len(payload['results']) == len(formulas)
                    assert all(r['point'] and r['uncertainty']['intervals'] for r in payload['results'])
                return 200, round(1000*(time.perf_counter()-start), 1)
            except HTTPError as e:
                return e.code, None

        first, repeat = query(['ZnO']), query(['ZnO'])
        pool = query(['Si','GaAs','AlN','MgO','InP','ZnS','CdS','Ge','CdTe','GaN','ZnO','TiO2'])
        with concurrent.futures.ThreadPoolExecutor(4) as executor:
            statuses = collections.Counter(s for s, _ in executor.map(query, [['ZnO']]*4))
        print(dict(threads=threads or 'native', startup_s=round(startup, 3),
                   first_ms=first, repeat_ms=repeat, twelve_ms=pool, concurrent=dict(statuses)))
    finally:
        process.terminate()
        process.wait(timeout=10)
        print('Child peak RSS (macOS bytes)',resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--threads', type=int, choices=[1, 2])
    parser.add_argument('--port', type=int, default=18995)
    options = parser.parse_args()
    run(options.port, options.threads)
