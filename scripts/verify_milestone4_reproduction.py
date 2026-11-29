"""Repeat development fits in ignored storage; no reserved-label use or history overwrite."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from bandgap_atlas.data import sha256, write_json
from bandgap_atlas.milestone4 import run, verify

root = Path(__file__).resolve().parents[1]
out = root / 'results/milestone4'
verify(root, out)
repeat = run(root, output_dir=out / 'local/reproduction')
verify(root, repeat)
keys = ['regime', 'sensitivity', 'method', 'sample_id']
a = pd.read_csv(out / 'local/predictions.csv').sort_values(keys).reset_index(drop=True)
b = pd.read_csv(repeat / 'local/predictions.csv').sort_values(keys).reset_index(drop=True)
pd.testing.assert_frame_equal(a, b, rtol=1e-12, atol=1e-12)
for name in ['metrics', 'paired', 'substitution_results', 'uncertainty_correlations', 'risk_coverage',
             'within_predicted_bins', 'delta_feasibility', 'residual_structure', 'interval_assessment', 'anchor_coverage']:
    pd.testing.assert_frame_equal(pd.read_csv(out / (name + '.csv')), pd.read_csv(repeat / (name + '.csv')), rtol=1e-12, atol=1e-12)
for name in ['oof_predictions.csv', 'oof_lineage.csv', 'selected_anchors.csv', 'eligible_anchors.csv', 'anchor_values.csv',
             'dependence_blocks.csv', 'ensemble_lineage.csv', 'uncertainty_features.csv', 'pseudo_intervals.csv', 'pseudo_roles.csv']:
    pd.testing.assert_frame_equal(pd.read_csv(out / 'local' / name), pd.read_csv(repeat / 'local' / name), rtol=1e-12, atol=1e-12)
assert json.loads((out / 'selection.json').read_text()) == json.loads((repeat / 'selection.json').read_text())
write_json(out / 'reproducibility.json', {'prediction_rows': len(a), 'maximum_prediction_difference_eV': float(np.abs(a.predicted_gap_eV - b.predicted_gap_eV).max()),
    'all_development_aggregates_reproduced': True, 'oof_anchors_ensemble_scales_intervals_reproduced': True,
    'same_selected_corrections_and_uncertainty': True, 'tolerance': 1e-12,
    'repeat_runtime_seconds': json.loads((repeat / 'manifest.json').read_text())['runtime_seconds'],
    'test_labels_used': False, 'reserved_calibration_labels_used': False,
    'source_manifest_sha256': sha256(out / 'manifest.json'), 'script_sha256': sha256(Path(__file__))})
print((out / 'reproducibility.json').read_text())
