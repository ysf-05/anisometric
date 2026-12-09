"""M10C.2 end-to-end latency of the running local Version 2 API (featurisation included).

Measures wall-clock HTTP round trips against a running loopback service (no fitting, no bundle
access). Cold timings use freshly generated compositions that the bounded feature cache has not
seen; warm timings repeat the same request. Only aggregate timings are written; no prediction
values are recorded.

Usage: python scripts/m10c2_measure_performance.py --port 8791 [--output results/milestone10c/performance_receipt.json]
"""

import argparse
import itertools
import json
import platform
import random
import statistics
import time
from datetime import datetime, timezone
from http.client import HTTPConnection
from pathlib import Path

BG = 'experimental_bandgap_eV'
CATIONS = ['Li', 'Na', 'K', 'Mg', 'Ca', 'Sr', 'Ba', 'Zn', 'Cd', 'Ga', 'In', 'Al', 'Sn', 'Pb', 'Cu', 'Ag', 'Ti', 'Zr', 'Nb', 'Ta', 'Mo', 'W', 'Fe', 'Co', 'Ni', 'Mn', 'Bi', 'Sb', 'Y', 'La']
ANIONS = ['O', 'S', 'Se', 'Te', 'N', 'P', 'As', 'F', 'Cl', 'Br', 'I']


def call(port, path, body=None):
    conn = HTTPConnection('127.0.0.1', port, timeout=300)
    payload = json.dumps(body).encode() if body is not None else None
    start = time.perf_counter()
    conn.request('POST' if body is not None else 'GET', path, payload, {'Content-Type': 'application/json'})
    response = conn.getresponse()
    data = response.read()
    elapsed = time.perf_counter() - start
    conn.close()
    if response.status != 200:
        raise SystemExit(f'{path} returned {response.status}: {data[:200]!r}')
    return elapsed, json.loads(data) if data.startswith(b'{') else data


def fresh(rng, n):
    """Distinct, valid, uncommon ternary compositions (timing inputs only)."""
    seen, out = set(), []
    while len(out) < n:
        a, b = rng.sample(CATIONS, 2)
        x = rng.choice(ANIONS)
        p, q, r = rng.randint(1, 9), rng.randint(1, 9), rng.randint(1, 12)
        formula = f'{a}{p}{b}{q}{x}{r}'
        if formula not in seen:
            seen.add(formula)
            out.append(formula)
    return out


def summary(values):
    values = sorted(values)
    return {'n': len(values), 'median_s': round(statistics.median(values), 4), 'min_s': round(values[0], 4), 'max_s': round(values[-1], 4)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8791)
    parser.add_argument('--repeats', type=int, default=5)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    seed = time.time_ns() % 2**31
    rng = random.Random(seed)
    port, reps = args.port, args.repeats
    registry = call(port, '/v1/properties')[1]
    assert registry['schema_version'] == '2.0.0'
    def cand(formulas):
        return [{'formula': f, 'user_id': str(i)} for i, f in enumerate(formulas)]

    outputs = ['base', 'intervals', 'support', 'analogue', 'projection']
    results = {}

    # Single-material investigations: cold (new composition) and repeated (cached features).
    cold, warm = [], []
    for formula in fresh(rng, reps):
        body = {'property_id': BG, 'candidates': cand([formula]), 'requested_outputs': outputs}
        cold.append(call(port, '/v1/predictions', body)[0])
        warm.extend(call(port, '/v1/predictions', body)[0] for _ in range(3))
    results['single_investigation_cold'] = summary(cold)
    results['single_investigation_repeated'] = summary(warm)
    tc_cold = [call(port, '/v1/predictions', {'property_id': 'critical_temperature_K', 'candidates': cand([f]), 'requested_outputs': ['base', 'support', 'projection']})[0] for f in fresh(rng, reps)]
    results['single_tc_investigation_cold'] = summary(tc_cold)

    # Small and maximum HTTP batches (the local transport accepts 128 rows per complete pool).
    for size in [10, 32, 128]:
        times, warm_times = [], []
        for _ in range(3):
            formulas = fresh(rng, size)
            body = {'property_id': BG, 'candidates': cand(formulas), 'requested_outputs': outputs}
            times.append(call(port, '/v1/predictions', body)[0])
            warm_times.append(call(port, '/v1/predictions', body)[0])
        results[f'batch_{size}_cold'] = summary(times) | {'per_composition_s': round(statistics.median(times) / size, 4)}
        results[f'batch_{size}_repeated'] = summary(warm_times)
    # Each of 64 new compositions supplied twice: equivalent rows are featurised once.
    dup = fresh(rng, 64)
    body = {'property_id': BG, 'candidates': cand(list(itertools.chain.from_iterable((f, f) for f in dup))), 'requested_outputs': outputs}
    results['batch_128_rows_64_unique_cold'] = summary([call(port, '/v1/predictions', body)[0]])

    # Discover: eligibility review + strategy comparison on a complete 128-row pool.
    pool = cand(fresh(rng, 128))
    review_time, review = call(port, '/v1/discovery/eligibility', {'property_id': BG, 'candidates': pool, 'eligibility_mode': 'research'})
    compare_time, _ = call(port, '/v1/discovery/comparisons', {'property_id': BG, 'candidates': pool, 'target_range': [1.1, 1.8], 'budget': 20,
                                                               'strategies': ['point', 'random'], 'eligibility_mode': 'research', 'review_sha256': review['review_sha256']})
    results['discover_128_eligibility_review'] = summary([review_time])
    results['discover_128_strategy_comparison'] = summary([compare_time])

    # Explore: projection + periodic summary of the same pool, and one relationship network.
    project_time, _ = call(port, '/v1/projections', {'property_id': BG, 'candidates': pool})
    periodic_time, _ = call(port, '/v1/periodic-summary', {'property_id': BG, 'candidates': pool})
    network_time, _ = call(port, '/v1/analogue-networks', {'property_id': BG, 'candidates': [{'formula': 'CdSe', 'user_id': 'x'}]})
    results['explore_128_projection'] = summary([project_time])
    results['explore_128_periodic'] = summary([periodic_time])
    results['explore_network_single'] = summary([network_time])

    receipt = {'contract': 'anisometric-m10c2-performance-1', 'measured_utc': datetime.now(timezone.utc).isoformat(), 'schema_version': registry['schema_version'],
               'model_versions': [p['model_version'] for p in registry['properties']], 'serving_manifest_sha256': registry['properties'][0]['serving_manifest_sha256'],
               'machine': {'platform': platform.platform(), 'processor': platform.processor() or platform.machine(), 'python': platform.python_version()},
               'method': 'Wall-clock loopback HTTP round trips including validation, featurisation, inference, support diagnostics and JSON transport. '
                         'Cold = compositions new to the bounded feature cache; repeated = identical request again. Timing inputs are generated '
                         'ternary formulas (seeded per run); no prediction values are recorded.',
               'generator_seed': seed, 'results': results}
    text = json.dumps(receipt, indent=2) + '\n'
    if args.output:
        args.output.write_text(text)
    print(text)


if __name__ == '__main__':
    main()
