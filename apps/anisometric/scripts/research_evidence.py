"""Extract selected, already published aggregates. No scientific dependencies."""
import csv
import hashlib
import json
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parents[1]
OUTPUT = APP / 'src/data/reviewed.json'
sources = {}


def table(name, tc=False):
    path = ROOT / 'results/milestone10b' / ('tc' if tc else '') / 'stage_b' / (name + '.csv')
    sources['tc_points' if tc and name == 'point_metrics' else name] = dict(path=path.relative_to(ROOT).as_posix(),
                         sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    with path.open() as file:
        return list(csv.DictReader(file))


def one(rows, **keys):
    row, = (row for row in rows if all(row[k] == v for k, v in keys.items()))
    return row


def difference(row, field='delta'):
    return dict(delta=float(row[field]), lower=float(row['ci95_low']), upper=float(row['ci95_high']))


points = table('point_metrics')
pairs = table('paired_bootstrap')
gaps = {}
for pop in ('all', 'O0_predicted_window_fixed', 'reported_window'):
    old, new = [one(points, population=pop, candidate=c) for c in ('O0', 'E1a_mean')]
    paired = one(pairs, population=pop, candidate='E1a_mean', reference='O0')
    assert old['compositions_per_repeat'] == new['compositions_per_repeat']
    gaps[pop] = dict(n=float(old['compositions_per_repeat']), reference=float(old['mae_mean']),
                     selected=float(new['mae_mean']), **difference(paired))
units = table('stability_by_unit')
assert len({(r['repeat'], r['fold']) for r in units}) == len(units) == 15
wins = sum(float(row['delta_E1a_mean']) < 0 for row in units)
intervals = table('intervals')
coverage = {}
for pop in ('all', 'reported_gt3'):
    row = one(intervals, base='E1a_mean', method='U4_mondrian_zero', level='0.9', population=pop)
    coverage[pop] = {k: float(row[k]) for k in ('coverage_mean', 'coverage_min', 'coverage_max', 'mean_width')}
tc = one(table('promotion_point', True), candidate='T_lgbm_D3')
post = one(table('posthoc_vs_FR', True), candidate='T_lgbm_D3', reference='FR_Tc',
           estimand='composition_median', population='all')
tc_points = table('point_metrics', True)
fr = one(tc_points, pipeline='FR_Tc', population='all')
temperature = dict(n=float(fr['compositions_per_repeat']), selected=float(tc['MAE_K']),
                   reference=float(tc['O0_MAE_K']), fractions=float(fr['MAE_K']),
                   **difference(tc, 'delta_K'), posthoc=difference(post, 'delta_K'))
assert abs(temperature['selected'] - temperature['fractions'] - temperature['posthoc']['delta']) < 1e-10
assert wins == 15 and gaps['reported_window']['lower'] < 0 < gaps['reported_window']['upper']
assert gaps['O0_predicted_window_fixed']['upper'] < 0
assert all(row['n'] >= 5 for row in [*gaps.values(), temperature])
content = json.dumps(dict(gaps=gaps, wins=wins, coverage=coverage, tc=temperature,
                          sources=sources), indent=2, allow_nan=False) + '\n'
if sys.argv[1:] == ['--write']:
    OUTPUT.write_text(content)
elif json.loads(OUTPUT.read_text()) != json.loads(content):
    sys.exit('Reviewed aggregate extract differs from source tables.')
