"""Measured local inference stages; no training, optimisation or protected outcome scoring."""

import argparse
import json
import platform
import resource
import statistics
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bandgap_engine.__main__ import local_engine
from bandgap_engine.artifacts import sha, write_json
from bandgap_engine.formulas import features, validate_formula
from bandgap_engine.io import export_csv
from bandgap_engine.ranking import rank_response
from bandgap_engine.schemas import BANDGAP, TC

ROOT = Path(__file__).resolve().parents[1]


def measured(function, repeats=3):
    times = []
    value = None
    for _ in range(repeats):
        started = time.perf_counter()
        value = function()
        times.append(time.perf_counter() - started)
    return {'seconds': times, 'median_seconds': statistics.median(times), 'minimum_seconds': min(times), 'maximum_seconds': max(times)}, value


def peak_bytes():
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(rss if sys.platform == 'darwin' else rss * 1024)


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument('--cold', action='store_true')
    args = parser.parse_args()
    if args.cold:
        start = time.perf_counter()
        engine = local_engine()
        print(json.dumps({'constructor_seconds': time.perf_counter() - start, 'process_peak_RSS_bytes': peak_bytes(), 'manifest_sha256': engine.bundle.manifest_hash}))
        return
    cold = []
    for _ in range(3):
        tick = time.perf_counter()
        result = subprocess.run([sys.executable, str(Path(__file__)), '--cold'], check=True, capture_output=True, text=True, cwd=ROOT)
        cold.append({'fresh_process_wall_seconds': time.perf_counter() - tick, **json.loads(result.stdout)})
    engine = local_engine()
    bg = pd.read_csv(ROOT / 'results/milestone5/local/quantities.csv', keep_default_na=False)
    bg = bg[bg.regime == 'chemical_system']
    dev = pd.read_csv(ROOT / 'results/milestone5/local/development_quantities.csv', keep_default_na=False)
    dev = dev[dev.regime == 'chemical_system']
    pool = {BANDGAP: pd.concat([bg, dev]).drop_duplicates('canonical_id').original_formula.tolist(),
            TC: pd.read_csv(ROOT / 'results/superconductivity/local/predictions.csv').original_formula.tolist()}
    results = {}
    for prop in [BANDGAP, TC]:
        spec = engine.bundle.property(prop)
        models = engine.bundle.models[prop]
        for n in [1, 10, 100, 1000]:
            candidates = [{'formula': formula, 'user_id': str(i)} for i, formula in enumerate(pool[prop][:n])]
            parse, queries = measured(lambda prop=prop, candidates=candidates: [validate_formula(row['formula'], prop) for row in candidates])
            feature, x = measured(lambda candidates=candidates: features([row['formula'] for row in candidates], engine.bundle.manifest['feature_signature']))
            base, _ = measured(lambda models=models, x=x: models['base'].predict(x))
            ensemble, _ = measured(lambda models=models, x=x, spec=spec: np.asarray([models[name].predict(x) for name in spec['ensemble_members']]))
            fraction = np.asarray([q['fractions'] for q in queries])
            support, _ = measured(lambda prop=prop, queries=queries, x=x, fraction=fraction: engine.support[prop].diagnose(queries, x, fraction, engine.limits.distance_chunk_size, graph=True))
            projection, _ = measured(lambda prop=prop, x=x: engine.support[prop].project(x))
            total, response = measured(lambda prop=prop, candidates=candidates: engine.predict(prop, candidates))
            export, csv_text = measured(lambda response=response: export_csv(response))
            row = {'candidate_compositions': n, 'formula_parse': parse, 'feature_generation': feature, 'base_prediction': base, 'ensemble_prediction': ensemble,
                   'support_distances_and_dynamic_analogue_lookup': support, 'display_projection': projection, 'warm_default_end_to_end': total,
                   'CSV_export': export, 'CSV_export_bytes': len(csv_text.encode()), 'response_summary': response['summary'], 'process_lifetime_peak_RSS_bytes': peak_bytes()}
            if prop == BANDGAP:
                # Reuse real computed quantities; timing only ranking, not another feature pass.
                predicted = engine.predict(prop, candidates, requested_outputs=['base', 'ensemble', 'analogue', 'classifiers', 'support'])
                rank, _ = measured(lambda predicted=predicted, spec=spec, n=n: rank_response(predicted, spec, [.8, 2.5], min(20, n), 'ensemble_penalty'))
                row['candidate_ranking'] = rank
            results[prop + ':' + str(n)] = row
    cpu = subprocess.check_output(['sysctl', '-n', 'machdep.cpu.brand_string'], text=True).strip() if sys.platform == 'darwin' else platform.processor()
    write_json(ROOT / 'results/milestone7/benchmarks.json', {'hardware': {'architecture': platform.machine(), 'CPU': cpu, 'platform': platform.platform()},
               'python': sys.version, 'cold_load_fresh_processes': cold, 'warm_repeats_per_stage': 3, 'cases': results,
               'batch_limit_supported_by_measurement': 1000, 'formula_limit_characters': 2000, 'nesting_limit': 20,
               'memory_measurement': 'resource.getrusage RUSAGE_SELF process-lifetime peak RSS; macOS reports bytes. Not an incremental model allocation or concurrency guarantee.',
               'pool': 'Existing label-free research identities/formulas, no new candidate acquisition/generation or scientific outcome analysis.',
               'stages_not_additive': True, 'no_persistent_prediction_cache': True, 'bundle_manifest_sha256': engine.bundle.manifest_hash,
               'runtime_versions': engine.bundle.manifest['runtime_versions'], 'script_sha256': sha(Path(__file__))})
    print(json.dumps({key: value['warm_default_end_to_end']['median_seconds'] for key, value in results.items()}, indent=2))


if __name__ == '__main__':
    run()
