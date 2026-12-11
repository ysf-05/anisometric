"""M10D research-page evidence: publication-safe aggregates only.

Builds ``apps/anisometric/src/data/researchV2.json`` from
  * committed aggregate result tables (M10B Stage A/B, Tc Stage A/B, M10C receipts), and
  * local record-level data, reduced here to suppressed aggregates (every published cell
    describes at least K_MIN compositions; smaller cells are withheld as null).

No record, formula, identity, label or individual prediction is written. Landscape cells are
counts and medians over Version 2 training compositions in the Version 2 display PCA (the same
basis the live /v1/projections route uses for user compositions). Deterministic; re-running
reproduces the file byte-for-byte for the same inputs.
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'apps/anisometric/src/data/researchV2.json'
RECEIPT = ROOT / 'results/milestone10d/research_aggregates_receipt.json'
BUNDLE = ROOT / 'results/milestone10c/local/v2_bundle'
REFERENCE = ROOT / 'results/milestone10c/local/v2_application/application_reference.json'
K_MIN = 5
GRID = 26
R10B = ROOT / 'results/milestone10b'

# Descriptors shown in the representation explorer (names exactly as in the bundle feature list).
REPRESENTATION = {
    'Stoichiometry': ['0-norm', '2-norm', '3-norm', '10-norm'],
    'Valence orbitals': ['frac s valence electrons', 'frac p valence electrons', 'frac d valence electrons', 'frac f valence electrons'],
    'Ionic character': ['compound possible', 'max ionic char', 'avg ionic char'],
    'Electronic heuristics': ['band center', 'gap_AO'],
    'Transition metals': ['transition metal fraction'],
    'Elemental statistics': ['MagpieData mean Electronegativity', 'MagpieData range Electronegativity', 'MagpieData mean NValence',
                             'MagpieData mean CovalentRadius', 'MagpieData mean MeltingT', 'MagpieData mean Number'],
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rows(path):
    with open(path, newline='') as handle:
        return list(csv.DictReader(handle))


def num(value, digits=4):
    if value in (None, '', 'nan'):
        return None
    value = float(value)
    return None if not np.isfinite(value) else round(value, digits)


def suppressed(count):
    return int(count) if count >= K_MIN else None


# ------------------------------------------------------------- committed tables
def stage_b_band_gap():
    keep = ['O0', 'F1_lgbm_D3', 'F1_lgbm_D2', 'E1a_mean', 'A1_E1a_mean', 'Z1_lgbm_D0', 'E1b_stack']
    points = [{'candidate': r['candidate'], 'label': r['label'], 'population': r['population'], 'compositions': int(float(r['compositions_per_repeat'])),
               'mae': num(r['mae_mean']), 'mae_min': num(r['mae_min']), 'mae_max': num(r['mae_max']), 'rmse': num(r['rmse_mean']),
               'bias': num(r['bias_mean']), 'r2': num(r['r2_mean'])}
              for r in rows(R10B / 'stage_b/point_metrics.csv') if r['candidate'] in keep]
    intervals = [{'base': r['base'], 'method': r['method'], 'level': float(r['level']), 'population': r['population'],
                  'records': int(float(r['records_per_repeat'])), 'coverage': num(r['coverage_mean']), 'coverage_min': num(r['coverage_min']),
                  'coverage_max': num(r['coverage_max']), 'mean_width': num(r['mean_width']), 'median_width': num(r['median_width'])}
                 for r in rows(R10B / 'stage_b/intervals.csv')]
    screening = [{'window': r['window'], 'candidate': r['candidate'], 'label': r['label'], 'K': int(r['K']), 'precision': num(r['precision_mean']),
                  'precision_min': num(r['precision_min']), 'precision_max': num(r['precision_max']), 'enrichment': num(r['enrichment_mean']),
                  'hits': num(r['hits_mean'], 2), 'random_expected_hits': num(r['random_expected_hits'], 2),
                  'distinct_systems': num(r['distinct_systems_mean'], 1), 'reported_zero_selected': num(r['reported_zero_selected_mean'], 1)}
                 for r in rows(R10B / 'stage_b/screening.csv') if r['candidate'] in keep]
    units = [{'repeat': int(r['repeat']), 'fold': int(r['fold']), 'O0': num(r['O0_cb_mae']),
              'delta': {k.removeprefix('delta_'): num(v) for k, v in r.items() if k.startswith('delta_')}}
             for r in rows(R10B / 'stage_b/stability_by_unit.csv')]
    secondary = [{k: (num(v) if k not in ('analysis', 'candidate') else v) for k, v in r.items() if v not in ('', None)}
                 for r in rows(R10B / 'stage_b/secondary_results.csv')]
    return {'points': points, 'intervals': intervals, 'screening': screening, 'units': units, 'secondary': secondary}


def stage_a_band_gap():
    points = [{'candidate': r['candidate'], 'label': r['label'], 'population': r['population'], 'n': int(float(r['n'])), 'mae': num(r['mae'])}
              for r in rows(R10B / 'stage_a/point_metrics.csv') if r['population'] == 'all']
    ablation = [{'ablation': r['ablation'], 'reference': r['reference'], 'population': r['population'], 'n': int(r['n']), 'delta': num(r['delta']),
                 'ci95_low': num(r['ci95_low']), 'ci95_high': num(r['ci95_high'])} for r in rows(R10B / 'stage_a/descriptor_ablation.csv')]
    return {'points': points, 'ablation': ablation}


def tc_tables():
    points = [{'pipeline': r['pipeline'], 'label': r['label'], 'population': r['population'], 'compositions': num(r['compositions_per_repeat'], 0),
               'suppressed': r['suppressed'] == 'True', 'mae': num(r['MAE_K']), 'mae_min': num(r['MAE_K_repeat_min']), 'mae_max': num(r['MAE_K_repeat_max']),
               'bias': num(r['bias_K']), 'r2': num(r['R2']), 'weighted_mae': num(r['measurement_weighted_MAE_K'])}
              for r in rows(R10B / 'tc/stage_b/point_metrics.csv')]
    stage_a = [{'pipeline': r['pipeline'], 'mae': num(r['MAE_K']), 'compositions': num(r['compositions'], 0)}
               for r in rows(R10B / 'tc/stage_a/point_metrics.csv') if r['population'] == 'all']
    units = [{'repeat': int(r['repeat']), 'fold': int(r['fold']), 'O0': num(r['O0_MAE_K']),
              'delta': {k.removeprefix('delta_').removesuffix('_K'): num(v) for k, v in r.items() if k.startswith('delta_')}}
             for r in rows(R10B / 'tc/stage_b/stability_by_unit.csv')]
    high = [{k: (num(v) if k not in ('population', 'pipeline', 'label') else v) for k, v in r.items()}
            for r in rows(R10B / 'tc/stage_b/high_tc_underprediction.csv')]
    intervals = [{'base': r['base'], 'method': r['method'], 'level': float(r['level']), 'population': r['population'], 'coverage': num(r['coverage']),
                  'mean_width': num(r['mean_width_K'])} for r in rows(R10B / 'tc/stage_b/intervals.csv')]
    return {'points': points, 'stage_a': stage_a, 'units': units, 'high_tc': high, 'intervals': intervals}


# --------------------------------------------------------- local -> aggregates
def landscape(arrays, values, zero=None):
    coords = (arrays['scaled_training'] - arrays['pca_mean']) @ arrays['pca_components'].T
    lo, hi = np.percentile(coords, 1, axis=0), np.percentile(coords, 99, axis=0)
    pad = (hi - lo) * 0.04
    lo, hi = lo - pad, hi + pad
    inside = np.all((coords >= lo) & (coords <= hi), axis=1)
    ix = np.clip(((coords[:, 0] - lo[0]) / (hi[0] - lo[0]) * GRID).astype(int), 0, GRID - 1)
    iy = np.clip(((coords[:, 1] - lo[1]) / (hi[1] - lo[1]) * GRID).astype(int), 0, GRID - 1)
    cells = defaultdict(list)
    for i in np.flatnonzero(inside):
        cells[(int(ix[i]), int(iy[i]))].append(i)
    grid = []
    for (x, y), members in sorted(cells.items()):
        if len(members) < K_MIN:
            continue
        cell = {'x': x, 'y': y, 'n': len(members), 'median': round(float(np.median(values[members])), 3)}
        if zero is not None:
            cell['zero_fraction'] = round(float(np.mean(zero[members])), 3)
        grid.append(cell)
    withheld = sum(len(m) for m in cells.values() if len(m) < K_MIN)
    return {'grid': GRID, 'x_range': [round(float(lo[0]), 4), round(float(hi[0]), 4)], 'y_range': [round(float(lo[1]), 4), round(float(hi[1]), 4)],
            'variance_ratio': [round(float(v), 4) for v in arrays['pca_variance_ratio']], 'cells': grid,
            'compositions': int(len(coords)), 'in_range': int(inside.sum()), 'withheld_in_small_cells': int(withheld)}


def histogram(values, edges):
    counts, _ = np.histogram(values, bins=edges)
    return [{'lo': round(float(a), 3), 'hi': round(float(b), 3), 'n': suppressed(int(c))} for a, b, c in zip(edges[:-1], edges[1:], counts, strict=True)]


def element_summary(identities, values):
    by = defaultdict(list)
    for identity, value in zip(identities, values, strict=True):
        for part in identity.split('|'):
            by[part.split(':')[0]].append(value)
    return {e: {'n': suppressed(len(v)), 'median': round(float(np.median(v)), 3) if len(v) >= K_MIN else None} for e, v in sorted(by.items())}


def quantiles(matrix, names, wanted):
    out = {}
    for group, features in wanted.items():
        for name in features:
            j = names.index(name)
            column = matrix[:, j]
            column = column[np.isfinite(column)]
            out[name] = {'group': group, 'q': [round(float(v), 4) for v in np.percentile(column, [5, 25, 50, 75, 95])], 'n': int(len(column))}
    return out


def local_aggregates():
    from bandgap_atlas import m10c_serving as sv

    manifest = json.loads((BUNDLE / 'manifest.json').read_text())
    reference = json.loads(REFERENCE.read_text())['properties']
    out, inputs = {}, {}
    # Band gap: composition-level median of reported gaps, training compositions only.
    data = sv.band_gap_data()
    frame = data.rows[['canonical_id', 'gap_eV', 'n_elements']].copy()
    frame['row'] = np.arange(len(frame))
    by_comp = frame.groupby('canonical_id').agg(gap=('gap_eV', 'median'), n_elements=('n_elements', 'first'), row=('row', 'first'))
    training = json.loads((BUNDLE / 'band_gap_training.json').read_text())
    ids = [r['canonical_id'] for r in training]
    assert sorted(ids) == reference['band_gap']['training']
    gaps = by_comp.loc[ids, 'gap'].to_numpy(float)
    with np.load(BUNDLE / 'band_gap_support.npz', allow_pickle=False) as arrays:
        support = {k: arrays[k] for k in arrays.files}
    names = manifest['properties']['band_gap']['feature_names']
    d2 = data.X['D2'][by_comp.loc[ids, 'row'].to_numpy(int)]
    out['band_gap'] = {
        'landscape': landscape(support, gaps, (gaps == 0).astype(float)),
        'labels': {'reported_zero': suppressed(int((gaps == 0).sum())), 'positive': histogram(gaps[gaps > 0], np.r_[np.arange(0, 6.01, 0.25), 13.0])},
        'elements': element_summary(ids, gaps),
        'complexity': {str(k): suppressed(int(v)) for k, v in sorted(Counter(by_comp.loc[ids, 'n_elements'].astype(int)).items())},
        'descriptors': quantiles(d2, names, REPRESENTATION),
        'training_compositions': len(ids), 'calibration_compositions': len(reference['band_gap']['calibration'])}
    inputs['band_gap_records'] = int(len(frame))
    # Tc: composition-median reported Tc (the frozen target), training compositions only.
    tcd = sv.tc_data()
    tc_ids = tcd.units.canonical_id.tolist()
    position = {identity: i for i, identity in enumerate(tc_ids)}
    training = json.loads((BUNDLE / 'tc_training.json').read_text())
    ids = [r['canonical_id'] for r in training]
    assert sorted(ids) == reference['tc']['training']
    idx = np.array([position[i] for i in ids])
    tcs = np.asarray(tcd.y, float)[idx]
    with np.load(BUNDLE / 'tc_support.npz', allow_pickle=False) as arrays:
        support = {k: arrays[k] for k in arrays.files}
    families = tcd.units.family.to_numpy()[idx]
    out['tc'] = {
        'landscape': landscape(support, tcs),
        'labels': {'histogram': histogram(tcs, np.r_[np.arange(0, 140.01, 5), 200.0])},
        'elements': element_summary(ids, tcs),
        'complexity': {str(k): suppressed(int(v)) for k, v in sorted(Counter(tcd.units.n_elements.to_numpy()[idx].astype(int)).items())},
        'families': {str(k): {'n': suppressed(int(v)), 'median': round(float(np.median(tcs[families == k])), 2) if v >= K_MIN else None}
                     for k, v in sorted(Counter(families).items())},
        'training_compositions': len(ids), 'calibration_compositions': len(reference['tc']['calibration'])}
    inputs['tc_measurements'] = int(len(tcd.measurements))
    return out, inputs


def main():
    build = json.loads((ROOT / 'results/milestone10c/receipt_build.json').read_text())
    performance = json.loads((ROOT / 'results/milestone10c/performance_receipt.json').read_text())
    population = {r['population']: r for r in rows(R10B / 'audit/population.csv')}
    local, inputs = local_aggregates()
    value = {
        'contract': 'anisometric-research-aggregates-1', 'k_min': K_MIN,
        'statement': ('Aggregates only. Every published count or median describes at least five compositions; smaller cells are withheld. '
                      'Landscape cells use Version 2 training compositions in the Version 2 display PCA; they are not individual materials.'),
        'dataset': {'band_gap': {'records': int(population['all']['records']), 'compositions': int(population['all']['compositions']),
                                 'systems': int(population['all']['systems']), 'source': 'matbench_expt_gap (Zhuo, Mansouri Tehrani and Brgoch, 2018)'},
                    'tc': {'measurements': 21263, 'compositions': 15164, 'systems': 3365, 'source': 'UCI Superconductivity Data (Hamidieh, 2018)'},
                    'total_source_records': int(population['all']['records']) + 21263},
        'u4': {'threshold_eV': 0.1, 'levels': build['band_gap']['calibration']['u4']['levels'],
               'groups': build['band_gap']['calibration']['u4']['groups'],
               'calibration_compositions': build['band_gap']['calibration']['unique_compositions'],
               'construction_check_cb_mae_eV': round(build['band_gap']['calibration']['composition_balanced_MAE_eV'], 4),
               'tc_construction_check_mae_K': round(build['tc']['calibration']['MAE_K'], 3)},
        'performance': {k: v['median_s'] for k, v in performance['results'].items()} | {'engine_1000_band_gap_cold_s': performance['engine_in_process_max_batch']['engine_1000_band_gap_cold_s']},
        'band_gap_stage_b': stage_b_band_gap(), 'band_gap_stage_a': stage_a_band_gap(), 'tc': tc_tables(),
        'aggregates': local}
    assert value['dataset']['tc']['measurements'] == inputs['tc_measurements'] and value['dataset']['band_gap']['records'] == inputs['band_gap_records']
    text = json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n'
    OUT.write_text(text)
    RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    sources = ['results/milestone10b/stage_b/point_metrics.csv', 'results/milestone10b/stage_b/intervals.csv', 'results/milestone10b/stage_b/screening.csv',
               'results/milestone10b/stage_b/stability_by_unit.csv', 'results/milestone10b/stage_b/secondary_results.csv', 'results/milestone10b/stage_a/point_metrics.csv',
               'results/milestone10b/stage_a/descriptor_ablation.csv', 'results/milestone10b/tc/stage_b/point_metrics.csv', 'results/milestone10b/tc/stage_a/point_metrics.csv',
               'results/milestone10b/tc/stage_b/stability_by_unit.csv', 'results/milestone10b/tc/stage_b/high_tc_underprediction.csv',
               'results/milestone10b/tc/stage_b/intervals.csv', 'results/milestone10b/audit/population.csv', 'results/milestone10c/receipt_build.json',
               'results/milestone10c/performance_receipt.json']
    RECEIPT.write_text(json.dumps({'contract': 'anisometric-m10d-aggregates-receipt-1', 'output': str(OUT.relative_to(ROOT)), 'output_sha256': hashlib.sha256(text.encode()).hexdigest(),
                                   'k_min': K_MIN, 'bundle_manifest_sha256': build['bundle_manifest_sha256'],
                                   'committed_sources_sha256': {s: sha(ROOT / s) for s in sources},
                                   'local_inputs': 'Version 2 bundle support arrays and training identities; audited band-gap records; frozen Tc composition table (all local, ignored)',
                                   'landscape_withheld': {p: local[p]['landscape']['withheld_in_small_cells'] for p in local}}, indent=2) + '\n')
    print(f"wrote {OUT.relative_to(ROOT)} ({len(text) / 1024:.0f} KiB)")


if __name__ == '__main__':
    main()
