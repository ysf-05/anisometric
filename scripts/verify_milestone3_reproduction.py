"""Repeat complete M3 fits in an ignored directory without overwriting original evidence."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from bandgap_atlas.data import sha256, write_json
from bandgap_atlas.milestone3 import run, verify

root = Path(__file__).resolve().parents[1]
original = root / 'results/milestone3'
verify(root, original)
repeat = run(root, output_dir=original / 'local/reproduction')
verification = verify(root, repeat)
a = pd.read_csv(original / 'local/predictions.csv').sort_values(['experiment', 'sample_id']).reset_index(drop=True)
b = pd.read_csv(repeat / 'local/predictions.csv').sort_values(['experiment', 'sample_id']).reset_index(drop=True)
pd.testing.assert_frame_equal(a.drop(columns=['predicted_gap_eV', 'unclipped_gap_eV', 'absolute_error_eV']),
                              b.drop(columns=['predicted_gap_eV', 'unclipped_gap_eV', 'absolute_error_eV']))
for column in ['predicted_gap_eV', 'unclipped_gap_eV', 'absolute_error_eV']:
    np.testing.assert_allclose(a[column], b[column], rtol=1e-12, atol=1e-12)
for name in ['metrics.csv', 'paired.csv', 'support.csv', 'distance_correlations.csv',
             'distance_quantiles.csv', 'risk_coverage.csv', 'analogue_support.csv']:
    pd.testing.assert_frame_equal(pd.read_csv(original / name), pd.read_csv(repeat / name), rtol=1e-12, atol=1e-12)
fa = json.loads((original / 'fits.json').read_text())['fits']
fb = json.loads((repeat / 'fits.json').read_text())['fits']
for x, y in zip(fa, fb, strict=True):
    for key in ['experiment', 'parameters', 'train_ids_sha256', 'query_ids_sha256', 'retained_features']:
        assert x[key] == y[key]
write_json(original / 'reproducibility.json', {
    'predictions_rows': len(a), 'maximum_absolute_prediction_difference_eV': float(np.abs(a.predicted_gap_eV - b.predicted_gap_eV).max()),
    'rtol': 1e-12, 'atol': 1e-12, 'fits_compared': len(fa),
    'same_parameters_features_training_and_evaluation_ids': True,
    'aggregate_tables_numerically_reproduced': True, 'verification': verification,
    'repeat_runtime_seconds': json.loads((repeat / 'manifest.json').read_text())['runtime_seconds'],
    'source_manifest_sha256': sha256(original / 'manifest.json'), 'script_sha256': sha256(Path(__file__))})
print((original / 'reproducibility.json').read_text())
