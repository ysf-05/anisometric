"""Predetermined common-eligible conflict sensitivity; no fitting or method selection."""

from pathlib import Path

import pandas as pd

from bandgap_atlas.data import sha256, write_json
from bandgap_atlas.evaluation import regression_metrics
from bandgap_atlas.m3_design import assert_pair_population

root = Path(__file__).resolve().parents[1]
out = root / 'results/milestone4'
predictions = pd.read_csv(out / 'local/predictions.csv')
results = []
for regime, block in predictions.groupby('regime'):
    primary = block[(block.sensitivity == 'primary') & (block.method == 'base_xgboost')]
    sensitivity = block[(block.sensitivity == 'exclude_conflicts') & (block.method == 'base_xgboost')]
    eligible = set(primary.loc[primary.strict_analogue, 'canonical_id']) & set(sensitivity.loc[sensitivity.strict_analogue, 'canonical_id'])
    methods = ['base_xgboost', 'pure_strict', 'generic_one', 'strict_selected', 'generic_selected', 'generic_eligible_masked']
    for method in methods:
        a = block[(block.sensitivity == 'primary') & (block.method == method) & block.canonical_id.isin(eligible)]
        b = block[(block.sensitivity == 'exclude_conflicts') & (block.method == method) & block.canonical_id.isin(eligible)]
        assert_pair_population(a, b)
        for label, part in [('primary', a), ('exclude_conflicts', b)]:
            for balanced in (False, True):
                results.append({'regime': regime, 'sensitivity': label, 'method': method, 'weighting': 'composition' if balanced else 'record', **regression_metrics(part, balanced)})
pd.DataFrame(results).to_csv(out / 'conflict_common_eligible.csv', index=False)
write_json(out / 'conflict_sensitivity_manifest.json', {'analysis': 'predetermined common strict-eligible queries; primary strengths unchanged',
    'selection_performed': False, 'reserved_calibration_used': False, 'new_fits': 0,
    'source_predictions_sha256': sha256(out / 'local/predictions.csv'),
    'output_sha256': sha256(out / 'conflict_common_eligible.csv'), 'script_sha256': sha256(Path(__file__))})
