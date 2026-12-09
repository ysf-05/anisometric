"""Single source of quantitative claims for the M10D paper, brief, supplement and claim inventory.

Every value is read from a committed aggregate file. ``claims()`` returns, for each claim, the value,
the display string, the source path and the population/evidence class it belongs to.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / 'apps/anisometric/src/data/researchV2.json').read_text())


def rows(path):
    with open(ROOT / path, newline='') as handle:
        return list(csv.DictReader(handle))


def pick(table, **match):
    return next(r for r in table if all(str(r.get(k)) == str(v) for k, v in match.items()))


BG_POINTS = 'results/milestone10b/stage_b/point_metrics.csv'
BG_INT = 'results/milestone10b/stage_b/intervals.csv'
BG_PROMO = 'results/milestone10b/stage_b/promotion_point.csv'
BG_IPROMO = 'results/milestone10b/stage_b/promotion_interval.csv'
BG_UNITS = 'results/milestone10b/stage_b/stability_by_unit.csv'
BG_SCREEN = 'results/milestone10b/stage_b/screening.csv'
BG_SECOND = 'results/milestone10b/stage_b/secondary_results.csv'
BG_A = 'results/milestone10b/stage_a/point_metrics.csv'
BG_ABL = 'results/milestone10b/stage_a/descriptor_ablation.csv'
TC_POINTS = 'results/milestone10b/tc/stage_b/point_metrics.csv'
TC_PROMO = 'results/milestone10b/tc/stage_b/promotion_point.csv'
TC_FR = 'results/milestone10b/tc/stage_b/posthoc_vs_FR.csv'
TC_UNITS = 'results/milestone10b/tc/stage_b/stability_by_unit.csv'
TC_HIGH = 'results/milestone10b/tc/stage_b/high_tc_underprediction.csv'
TC_A = 'results/milestone10b/tc/stage_a/point_metrics.csv'
POP = 'results/milestone10b/audit/population.csv'
BUILD = 'results/milestone10c/receipt_build.json'
CHECK = 'results/milestone10c/receipt_check.json'
PARITY = 'results/milestone10c/integration_parity_receipt.json'
PERF = 'results/milestone10c/performance_receipt.json'


def claims():
    c = {}

    def add(key, value, text, source, evidence, population=''):
        c[key] = {'value': value, 'text': text, 'source': source, 'evidence': evidence, 'population': population}

    pop = pick(rows(POP), population='all')
    add('bg_records', int(pop['records']), f"{int(pop['records']):,}", POP, 'dataset audit', 'all band-gap records')
    add('bg_compositions', int(pop['compositions']), f"{int(pop['compositions']):,}", POP, 'dataset audit', 'canonical compositions')
    add('bg_systems', int(pop['systems']), f"{int(pop['systems']):,}", POP, 'dataset audit', 'chemical systems')
    add('tc_measurements', 21263, '21,263', 'research/M10B_TC_PROTOCOL_AMENDMENT.md', 'dataset audit', 'reported Tc measurements')
    add('tc_compositions', 15164, '15,164', 'research/M10B_TC_PROTOCOL_AMENDMENT.md', 'dataset audit', 'exact canonical compositions')
    add('tc_systems', 3365, '3,365', 'research/M10B_TC_PROTOCOL_AMENDMENT.md', 'dataset audit', 'chemical systems')
    add('total_records', int(pop['records']) + 21263, f"{int(pop['records']) + 21263:,}", POP, 'dataset audit', 'source records across both datasets (not deduplicated across datasets)')

    bp = rows(BG_POINTS)
    for key, population in [('all', 'all'), ('window', 'O0_predicted_window_fixed'), ('oxide', 'tag_oxide'), ('halide', 'tag_halide'),
                            ('gt3', 'reported_gt3'), ('positive', 'reported_positive'), ('zero', 'reported_zero')]:
        o, e = pick(bp, candidate='O0', population=population), pick(bp, candidate='E1a_mean', population=population)
        add(f'bg_{key}_o0', float(o['mae_mean']), f"{float(o['mae_mean']):.3f}", BG_POINTS, 'Stage B internal confirmation', population)
        add(f'bg_{key}_e1a', float(e['mae_mean']), f"{float(e['mae_mean']):.3f}", BG_POINTS, 'Stage B internal confirmation', population)
        rel = (float(e['mae_mean']) - float(o['mae_mean'])) / float(o['mae_mean'])
        add(f'bg_{key}_rel', rel, f"{abs(rel) * 100:.1f}%", BG_POINTS, 'Stage B internal confirmation', population)
        add(f'bg_{key}_n', int(float(e['compositions_per_repeat'])), f"{int(float(e['compositions_per_repeat'])):,}", BG_POINTS, 'Stage B internal confirmation', population)
    gt3 = pick(bp, candidate='E1a_mean', population='reported_gt3')
    add('bg_gt3_bias', float(gt3['bias_mean']), f"{float(gt3['bias_mean']):.2f}", BG_POINTS, 'Stage B internal confirmation', 'reported_gt3')
    far, near = pick(bp, candidate='E1a_mean', population='farthest_distance_tertile'), pick(bp, candidate='E1a_mean', population='nearest_distance_tertile')
    add('bg_far_e1a', float(far['mae_mean']), f"{float(far['mae_mean']):.3f}", BG_POINTS, 'Stage B internal confirmation', 'farthest_distance_tertile')
    add('bg_near_e1a', float(near['mae_mean']), f"{float(near['mae_mean']):.3f}", BG_POINTS, 'Stage B internal confirmation', 'nearest_distance_tertile')
    a1 = pick(bp, candidate='A1_E1a_mean', population='all')
    add('bg_a1_all', float(a1['mae_mean']), f"{float(a1['mae_mean']):.3f}", BG_POINTS, 'Stage B internal confirmation', 'all')
    promo = pick(rows(BG_PROMO), candidate='E1a_mean')
    add('bg_delta', float(promo['delta_all']), f"{float(promo['delta_all']):.3f}", BG_PROMO, 'Stage B internal confirmation', 'all')
    add('bg_delta_ci', (float(promo['ci95_low']), float(promo['ci95_high'])), f"[{float(promo['ci95_low']):.3f}, {float(promo['ci95_high']):.3f}]", BG_PROMO, 'Stage B internal confirmation', 'paired system bootstrap 95% CI')
    units = rows(BG_UNITS)
    deltas = [float(u['delta_E1a_mean']) for u in units]
    add('bg_units', (sum(d < 0 for d in deltas), len(deltas)), f"{sum(d < 0 for d in deltas)} of {len(deltas)}", BG_UNITS, 'Stage B internal confirmation', 'fold × repeat units')
    add('bg_unit_range', (min(deltas), max(deltas)), f"{min(deltas):.3f} to {max(deltas):.3f}", BG_UNITS, 'Stage B internal confirmation', 'per-unit deltas (eV)')

    iv = rows(BG_INT)
    for key, base, method in [('v1', 'O0', 'U0_constant'), ('u4', 'E1a_mean', 'U4_mondrian_zero'), ('u2', 'E1a_mean', 'U2_learned_scale'), ('u0', 'E1a_mean', 'U0_constant')]:
        for population in ['all', 'O0_predicted_window_fixed', 'reported_positive', 'reported_gt3']:
            r = pick(iv, base=base, method=method, level='0.9', population=population)
            add(f'iv_{key}_{population}_cov', float(r['coverage_mean']), f"{float(r['coverage_mean']) * 100:.1f}%", BG_INT, 'Stage B internal confirmation', population)
            add(f'iv_{key}_{population}_width', float(r['mean_width']), f"{float(r['mean_width']):.3f}", BG_INT, 'Stage B internal confirmation', population)
    for level in ['0.8', '0.95']:
        r = pick(iv, base='E1a_mean', method='U4_mondrian_zero', level=level, population='all')
        add(f'iv_u4_all_cov_{level}', float(r['coverage_mean']), f"{float(r['coverage_mean']) * 100:.1f}%", BG_INT, 'Stage B internal confirmation', 'all')
    ipromo = pick(rows(BG_IPROMO), base='E1a_mean', method='U4_mondrian_zero')
    add('iv_width_delta', float(ipromo['width_delta']), f"{float(ipromo['width_delta']):.3f}", BG_IPROMO, 'Stage B internal confirmation', 'all')
    add('iv_width_ci', (float(ipromo['width_ci95_low']), float(ipromo['width_ci95_high'])), f"[{float(ipromo['width_ci95_low']):.3f}, {float(ipromo['width_ci95_high']):.3f}]", BG_IPROMO, 'Stage B internal confirmation', 'all')
    add('iv_window_delta_ci', (float(ipromo['window_coverage_ci95_low']), float(ipromo['window_coverage_ci95_high'])),
        f"+{float(ipromo['window_coverage_delta']):.3f} [{float(ipromo['window_coverage_ci95_low']):+.3f}, {float(ipromo['window_coverage_ci95_high']):+.3f}]", BG_IPROMO, 'Stage B internal confirmation', 'fixed window')

    sc = rows(BG_SCREEN)
    for cand in ['O0', 'E1a_mean']:
        r = pick(sc, window='primary', candidate=cand, K='50')
        add(f'screen_{cand}_p50', float(r['precision_mean']), f"{float(r['precision_mean']):.3f}", BG_SCREEN, 'Stage B retrospective screening (descriptive)', 'primary window, K = 50')
        add(f'screen_{cand}_zeros', float(r['reported_zero_selected_mean']), f"{float(r['reported_zero_selected_mean']):.1f}", BG_SCREEN, 'Stage B retrospective screening (descriptive)', 'primary window, K = 50')
    r = pick(sc, window='primary', candidate='E1a_mean', K='50')
    add('screen_range', (float(r['precision_min']), float(r['precision_max'])), f"{float(r['precision_min']):.2f}–{float(r['precision_max']):.2f}", BG_SCREEN, 'Stage B retrospective screening (descriptive)', 'repeat range')
    add('screen_random', float(r['random_expected_hits']) / 50, f"{float(r['random_expected_hits']) / 50:.3f}", BG_SCREEN, 'Stage B retrospective screening (descriptive)', 'random expectation')

    a = rows(BG_A)
    for cand in ['O0', 'lgbm_D0', 'et_D1', 'F1_lgbm_D2', 'F1_lgbm_D3', 'E1a_mean']:
        r = pick(a, candidate=cand, population='all')
        add(f'stageA_{cand}', float(r['mae']), f"{float(r['mae']):.3f}", BG_A, 'Stage A exploratory development', 'design pool')
    abl = pick(rows(BG_ABL), ablation='F1abl_lgbm_D2_noCompoundPossible', population='all')
    add('abl_compound', float(abl['delta']), f"+{float(abl['delta']):.3f} eV [{float(abl['ci95_low']):.3f}, {float(abl['ci95_high']):.3f}]", BG_ABL, 'Stage A exploratory development', 'design pool')
    abl2 = pick(rows(BG_ABL), ablation='F1abl_lgbm_D2_noGapHeuristics', population='all')
    add('abl_gap', float(abl2['delta']), f"+{float(abl2['delta']):.3f} eV [{float(abl2['ci95_low']):.3f}, {float(abl2['ci95_high']):.3f}]", BG_ABL, 'Stage A exploratory development', 'design pool')

    tp = rows(TC_POINTS)
    for cand in ['O0_Tc', 'T_lgbm_D3', 'FR_Tc']:
        r = pick(tp, pipeline=cand, population='all')
        add(f'tc_{cand}_mae', float(r['MAE_K']), f"{float(r['MAE_K']):.2f}", TC_POINTS, 'Tc Stage B internal confirmation', 'all')
        add(f'tc_{cand}_wmae', float(r['measurement_weighted_MAE_K']), f"{float(r['measurement_weighted_MAE_K']):.2f}", TC_POINTS, 'Tc Stage B internal confirmation', 'all')
        add(f'tc_{cand}_r2', float(r['R2']), f"{float(r['R2']):.2f}", TC_POINTS, 'Tc Stage B internal confirmation', 'all')
    tpromo = pick(rows(TC_PROMO), candidate='T_lgbm_D3')
    add('tc_delta', float(tpromo['delta_K']), f"{float(tpromo['delta_K']):.2f}", TC_PROMO, 'Tc Stage B internal confirmation', 'all')
    add('tc_delta_ci', (float(tpromo['ci95_low']), float(tpromo['ci95_high'])), f"[{float(tpromo['ci95_low']):.2f}, {float(tpromo['ci95_high']):.2f}]", TC_PROMO, 'Tc Stage B internal confirmation', 'paired system bootstrap 95% CI')
    add('tc_rel', float(tpromo['relative']), f"{abs(float(tpromo['relative'])) * 100:.1f}%", TC_PROMO, 'Tc Stage B internal confirmation', 'all')
    fr = pick(rows(TC_FR), candidate='T_lgbm_D3', population='all')
    add('tc_vs_fr', float(fr['delta_K']), f"{float(fr['delta_K']):+.2f} K [{float(fr['ci95_low']):.2f}, {float(fr['ci95_high']):.2f}]", TC_FR, 'Tc Stage B post hoc (descriptive)', 'all')
    tu = [float(u['delta_T_lgbm_D3_K']) for u in rows(TC_UNITS)]
    add('tc_units', (sum(d < 0 for d in tu), len(tu)), f"{sum(d < 0 for d in tu)} of {len(tu)}", TC_UNITS, 'Tc Stage B internal confirmation', 'fold × repeat units')
    hi = pick(rows(TC_HIGH), population='high_Tc_ge77', pipeline='T_lgbm_D3')
    hi0 = pick(rows(TC_HIGH), population='high_Tc_ge77', pipeline='O0_Tc')
    add('tc_high_bias', float(hi['bias_K']), f"{float(hi['bias_K']):.1f}", TC_HIGH, 'Tc Stage B internal confirmation', 'Tc ≥ 77 K')
    add('tc_high_bias_o0', float(hi0['bias_K']), f"{float(hi0['bias_K']):.1f}", TC_HIGH, 'Tc Stage B internal confirmation', 'Tc ≥ 77 K')
    add('tc_high_gt20', float(hi['fraction_underpredicted_by_gt20K']), f"{float(hi['fraction_underpredicted_by_gt20K']) * 100:.0f}%", TC_HIGH, 'Tc Stage B internal confirmation', 'Tc ≥ 77 K')
    ta = rows(TC_A)
    for cand in ['O0_Tc', 'T_xgb_D0', 'T_xgb_D1', 'T_lgbm_D2', 'T_lgbm_D3', 'FR_Tc']:
        r = pick(ta, pipeline=cand, population='all')
        add(f'tcA_{cand}', float(r['MAE_K']), f"{float(r['MAE_K']):.2f}", TC_A, 'Tc Stage A exploratory development', 'design pool')

    build = json.loads((ROOT / BUILD).read_text())
    check = json.loads((ROOT / CHECK).read_text())
    bgc = build['band_gap']['calibration']
    add('u4_q90', (bgc['u4']['levels']['0.9']['predicted_zero'], bgc['u4']['levels']['0.9']['predicted_positive']),
        f"{bgc['u4']['levels']['0.9']['predicted_zero']:.3f} and {bgc['u4']['levels']['0.9']['predicted_positive']:.3f} eV", BUILD, 'M10C.1 construction', 'U4 90% half-widths')
    add('cal_n', bgc['unique_compositions'], f"{bgc['unique_compositions']}", BUILD, 'M10C.1 construction', 'calibration compositions')
    add('cal_mae', bgc['composition_balanced_MAE_eV'], f"{bgc['composition_balanced_MAE_eV']:.3f}", BUILD, 'M10C.1 construction diagnostic', 'single calibration split')
    add('cal_tc_mae', build['tc']['calibration']['MAE_K'], f"{build['tc']['calibration']['MAE_K']:.2f}", BUILD, 'M10C.1 construction diagnostic', 'single calibration split')
    add('build_checks', (sum(check['checks'].values()), len(check['checks'])), f"{sum(check['checks'].values())} of {len(check['checks'])}", CHECK, 'M10C.1 construction', 'stop checks')
    parity = json.loads((ROOT / PARITY).read_text())
    add('parity_checks', (sum(parity['checks'].values()), len(parity['checks'])), f"{sum(parity['checks'].values())} of {len(parity['checks'])}", PARITY, 'M10C.2 integration', 'native/engine/HTTP')
    perf = json.loads((ROOT / PERF).read_text())['results']
    add('perf_single', perf['single_investigation_cold']['median_s'], f"{perf['single_investigation_cold']['median_s'] * 1000:.0f} ms", PERF, 'local timing (this hardware)', 'single new composition')
    add('perf_repeat', perf['single_investigation_repeated']['median_s'], f"{perf['single_investigation_repeated']['median_s'] * 1000:.0f} ms", PERF, 'local timing (this hardware)', 'repeated composition')
    add('perf_128', perf['batch_128_cold']['median_s'], f"{perf['batch_128_cold']['median_s']:.2f} s", PERF, 'local timing (this hardware)', '128-row HTTP batch')
    add('perf_1000', R['performance']['engine_1000_band_gap_cold_s'], f"{R['performance']['engine_1000_band_gap_cold_s']:.2f} s", PERF, 'local timing (this hardware)', '1,000-row in-process batch')
    add('train_bg', R['aggregates']['band_gap']['training_compositions'], f"{R['aggregates']['band_gap']['training_compositions']:,}", 'results/milestone10c/application_reference_receipt.json', 'M10C.1 construction', 'Version 2 band-gap training compositions')
    add('train_tc', R['aggregates']['tc']['training_compositions'], f"{R['aggregates']['tc']['training_compositions']:,}", 'results/milestone10c/application_reference_receipt.json', 'M10C.1 construction', 'Version 2 Tc training compositions')
    sec = rows(BG_SECOND)
    anchor = pick(sec, analysis='historical_anchor', candidate='E1a_mean') if any(r['candidate'] == 'E1a_mean' and r['analysis'] == 'historical_anchor' for r in sec) else None
    if anchor:
        add('anchor_e1a', float(anchor['record_mae']), f"{float(anchor['record_mae']):.4f}", BG_SECOND, 'Stage B secondary (consumed historical test, descriptive)', 'Version 1 test set')
    return c


if __name__ == '__main__' and __import__('sys').argv[1:] != ['--markdown']:
    for k, v in claims().items():
        print(k, v['text'], '|', v['evidence'])


QUALITATIVE = [
    ('Composition-only estimand', 'Predictions use composition only; no structure, phase, pressure or processing; no phase-specific prediction.', 'design constraint', 'research/MILESTONE_10C2_VERSION2_INTEGRATION.md'),
    ('Reported zeros', 'A reported zero band gap is a label, not verified metallicity.', 'dataset audit', 'research/MILESTONE_10B1_SCIENTIFIC_AUDIT.md'),
    ('Conditional Tc', 'Tc is predicted conditional on a known superconductor; superconductivity is not detected; no calibrated Tc interval is served.', 'design constraint', 'research/MILESTONE_10C1_SERVING_CONSTRUCTION.md'),
    ('Internal confirmation', 'Stage B is a pre-registered internal confirmation on previously examined, re-partitioned data; not independent or external validation.', 'protocol', 'research/MILESTONE_10B_STAGE_B_RESULTS.md'),
    ('Procedure, not bundle', 'Stage B figures describe evaluated procedures; the serving bundle was fitted on more data and its own accuracy is not separately measured.', 'protocol', 'research/MILESTONE_10C1_SERVING_CONSTRUCTION.md'),
    ('Fractions baseline', 'The confirmed Tc model is not distinguishable from the fractions-only baseline (post hoc).', 'Tc Stage B post hoc (descriptive)', TC_FR),
    ('Element shift', 'Holding out oxygen roughly triples error for every procedure; with sulfur held out, D2 pipelines are worse than Version 1.', 'Stage B secondary (descriptive)', BG_SECOND),
    ('Screening', 'Retrospective screening is descriptive; no paired screening inference; no prospective discovery or ranking superiority claimed.', 'Stage B retrospective screening (descriptive)', BG_SCREEN),
    ('Analogues', 'Substitution relationships are descriptive; Version 2 applies no analogue correction; structures are display references, not model inputs.', 'design constraint', 'research/MILESTONE_10C1_SERVING_CONSTRUCTION.md'),
    ('Coverage meaning', 'Conformal coverage is marginal over compositions under exchangeability; not an individual probability; not guaranteed under chemistry shift.', 'method', 'research/M10C1_SERVING_CONSTRUCTION_PROTOCOL.md'),
    ('Landscape', 'Research-page landscape cells and distributions aggregate at least five compositions; smaller cells are withheld; the projection is a display aid.', 'M10D aggregates', 'results/milestone10d/research_aggregates_receipt.json'),
    ('No novelty claim', 'No algorithmic novelty, external validation, peer review, acceptance or institutional endorsement is claimed.', 'positioning', 'research/MILESTONE_10D_RESEARCH_COMMUNICATION.md'),
]


def markdown():
    lines = ['# M10D claim-to-evidence inventory', '',
             'Generated by `scripts/m10d_evidence.py --markdown` from committed aggregate files. Every quantitative claim on the Research page, in the '
             'Version 2 paper, the supplement and the two-page brief is drawn from these bindings (the page reads the same values from '
             '`apps/anisometric/src/data/researchV2.json`).', '',
             '**Evidence classes.** *Stage A exploratory development* (design pool, model selection); *Stage B internal confirmation* (pre-registered, '
             're-partitioned previously examined data, matched against the Version 1 method refit on identical data); *descriptive / post hoc* '
             '(no inference claimed); *M10C construction* (serving bundle facts and single-split diagnostics); *local timing*; *dataset audit*. '
             'Live predictions on the Research page are a separate class (live inference) and are never presented as evaluation.', '',
             '## Quantitative claims', '', '| Claim key | Value | Evidence class | Population | Source |', '|---|---|---|---|---|']
    for key, v in claims().items():
        lines.append(f"| `{key}` | {v['text']} | {v['evidence']} | {v['population']} | `{v['source']}` |")
    lines += ['', '## Qualitative claims and required qualifications', '', '| Claim | Statement | Basis | Source |', '|---|---|---|---|']
    for name, text, basis, source in QUALITATIVE:
        lines.append(f'| {name} | {text} | {basis} | `{source}` |')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__' and __import__('sys').argv[1:] == ['--markdown']:
    (ROOT / 'research/M10D_CLAIM_EVIDENCE_INVENTORY.md').write_text(markdown())
