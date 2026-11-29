"""Recompute all development statistics from persisted evidence before method freeze."""

import json
from pathlib import Path

import pandas as pd

from bandgap_atlas.data import sha256, write_json
from bandgap_atlas.m4_statistics import shared
from bandgap_atlas.milestone4 import aggregate, select_adaptive
from bandgap_atlas.uncertainty import summarise_intervals

root = Path(__file__).resolve().parents[1]
out = root / 'results/milestone4'
if (out / 'final_method_freeze.json').exists():
    raise RuntimeError('Do not mutate development outputs after the method freeze')
config = json.loads((out / 'manifest.json').read_text())['configuration']
tables = aggregate(out / 'local', config)
tables['interval_assessment'] = summarise_intervals(pd.read_csv(out / 'local/pseudo_intervals.csv'))
for name, table in tables.items():
    shared(table).to_csv(out / (name + '.csv'), index=False)
assert select_adaptive(out, config) == json.loads((out / 'selection.json').read_text())['uncertainty']
manifest = json.loads((out / 'manifest.json').read_text())
for name in tables:
    manifest['aggregate_sha256'][name + '.csv'] = sha256(out / (name + '.csv'))
manifest['aggregate_verification'] = {'source': 'persisted predictions, anchors, intervals and block assignments',
    'graph_point_estimates_retained_when_intervals_suppressed': True, 'model_fits_changed': False,
    'script_sha256': sha256(Path(__file__)), 'statistics_sha256': sha256(root / 'src/bandgap_atlas/m4_statistics.py')}
write_json(out / 'manifest.json', manifest)
