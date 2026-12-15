"""Rebuild ignored inputs in scratch, preserve every tracked historical byte."""

import json
import shutil
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

from .analogues import duplicate_nodes, match_pairs
from .baselines import active_roles, run_permitted
from .data import audit_rows, load_official, sha256, write_json
from .features import generate_features, load_features
from .splits import make_splits


def reconstruct(root: Path, force_check=False):
    start = time.perf_counter()
    raw, provenance = load_official(root, download=True)
    rows = audit_rows(raw)
    baseline = json.loads((root / 'configs/baselines.json').read_text())
    expected = json.loads((root / 'results/features/quality.json').read_text())
    cache = root / 'results/features/cache'
    roles_path = root / 'results/baselines/local/active_roles.csv'
    pred_path = root / 'results/baselines/local/development_predictions.csv'
    historical = {str(p.relative_to(root)): sha256(p) for directory in ['results/features', 'results/baselines', 'results/generalisation'] for p in (root / directory).rglob('*')
                  if p.is_file() and not any(x in p.parts for x in ['local', 'cache', 'smoke'])}
    scratch_parent = root / '.cache'
    scratch_parent.mkdir(exist_ok=True)
    copied = []
    did_refit = force_check or not pred_path.exists()

    def install(source, dest):
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            if sha256(source) != sha256(dest):
                raise ValueError(f'Existing ignored input differs; no overwrite: {dest}')
        else:
            shutil.copy2(source, dest)
            copied.append(str(dest.relative_to(root)))

    with tempfile.TemporaryDirectory(prefix='analogy_reconstruct_', dir=scratch_parent) as tmp:
        stage = Path(tmp)
        (stage / 'data/raw').mkdir(parents=True)
        shutil.copy2(root / 'data/raw/matbench_expt_gap.json.gz', stage / 'data/raw/matbench_expt_gap.json.gz')
        prospective = make_splits(rows, json.loads((root / 'configs/audit.json').read_text()))
        roles = active_roles(rows, prospective, baseline)
        roles.to_csv(stage / 'roles.csv', index=False)
        if sha256(stage / 'roles.csv') != json.loads((root / 'results/baselines/freeze.json').read_text())['active_roles_sha256']:
            raise ValueError('Reconstructed roles differ from historical freeze')
        if force_check or not cache.exists():
            features = generate_features(stage, rows)
            for name, digest in expected['cache_sha256'].items():
                path = stage / 'results/features/cache' / name
                if sha256(path) != digest:
                    raise ValueError(f'Reconstructed feature bytes differ: {name}')
                install(path, cache / name)
        else:
            features = load_features(root, rows)
        install(stage / 'roles.csv', roles_path)
        rows.to_csv(stage / 'rows.csv', index=False)
        install(stage / 'rows.csv', root / 'data/processed/audited_compositions.csv')
        prospective.to_csv(stage / 'prospective.csv', index=False)
        install(stage / 'prospective.csv', root / 'results/splits/prospective_roles.csv')
        pairs = match_pairs(duplicate_nodes(rows).drop(columns='gap_eV'))
        # Existing richer audit files need no replacement. New file is deliberately label-free.
        pair_path = root / 'results/audits/substitution_pairs.csv'
        if pair_path.exists():
            saved = pd.read_csv(pair_path, keep_default_na=False)
            pd.testing.assert_frame_equal(pairs, saved[pairs.columns], check_dtype=False)
        else:
            pair_path.parent.mkdir(parents=True, exist_ok=True)
            pairs.to_csv(pair_path, index=False)
            copied.append(str(pair_path.relative_to(root)))
        if did_refit:
            protected = set(roles.loc[roles.role.isin(['test', 'calibration']), 'sample_id'])
            mask = ~rows.sample_id.isin(protected)
            permitted = rows.loc[mask].reset_index(drop=True)
            conflicts = set(permitted.groupby('canonical_id').gap_eV.agg(lambda x: x.max() - x.min()).loc[lambda x: x > 1e-12].index)
            local = stage / 'baseline_local'
            local.mkdir()
            result = run_permitted(permitted, {k: v[mask.to_numpy()] for k, v in features.items()}, roles, pairs, conflicts, baseline, local)
            # Suppression exactly matches historical M2 sharing, without replacing its manifest.
            metrics = result['metrics'].copy()
            columns = [c for c in metrics if c.endswith('eV') or c in ['r2', 'overprediction_fraction', 'underprediction_fraction']]
            metrics.loc[metrics.records < 10, columns] = np.nan
            pd.testing.assert_frame_equal(metrics, pd.read_csv(root / 'results/baselines/metrics.csv'), rtol=1e-12, atol=1e-12)
            old = json.loads((root / 'results/baselines/search_results.json').read_text())['selected_fits']
            for a, b in zip(result['fitted'], old, strict=True):
                for key in ['regime', 'model', 'representation', 'sensitivity', 'parameters', 'training_ids_sha256']:
                    if a[key] != b[key]:
                        raise ValueError(f'Historical selected fit differs: {key}')
            for source in local.iterdir():
                dest = root / 'results/baselines/local' / source.name
                if dest.exists():
                    if source.name.endswith('.csv'):
                        pd.testing.assert_frame_equal(pd.read_csv(source), pd.read_csv(dest), rtol=1e-12, atol=1e-12)
                else:
                    install(source, dest)
        for name, digest in historical.items():
            if sha256(root / name) != digest:
                raise ValueError(f'Historical tracked evidence changed: {name}')
    receipt = {'raw_sha256': provenance['sha256'], 'feature_bytes_verified': True,
               'active_roles_match_freeze': True, 'historical_outputs_preserved': True,
               'baseline_refit_checked': did_refit,
               'copied_ignored_paths': copied, 'runtime_seconds': time.perf_counter() - start,
               'historical_sha256': historical, 'code_sha256': sha256(Path(__file__))}
    write_json(root / 'results/baselines/local/reconstruction.json', receipt)
    return receipt
