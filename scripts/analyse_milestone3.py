"""Supplementary post-result diagnostics; no fitting, tuning or protected outcomes."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from bandgap_atlas.data import sha256, write_json
from bandgap_atlas.m3_design import assert_pair_population
from bandgap_atlas.m3_statistics import shareable

root = Path(__file__).resolve().parents[1]
out = root / 'results/milestone3'
local = out / 'local'
config = json.loads((root / 'configs/milestone3.json').read_text())
pred = pd.read_csv(local / 'predictions.csv')
parts = pd.read_csv(local / 'partitions.csv')
# Explicitly read permitted rows only; protected targets cannot enter this script.
rows = pred.drop_duplicates('sample_id').set_index('sample_id')
# Training targets are not needed for these identity-only integrity checks.
roles = pd.read_csv(root / 'results/baselines/local/active_roles.csv')
identity = roles.drop_duplicates('sample_id').set_index('sample_id')
forbidden = set(roles.loc[roles.role.isin(['test', 'calibration']), 'sample_id'])
assert not set(parts.sample_id) & forbidden
checks = []
for experiment, pp in parts.groupby('experiment'):
    train, query = pp[pp.role == 'train'], pp[pp.role == 'development']
    assert not set(train.canonical_id) & set(query.canonical_id)
    regime = experiment.split('__')[0]
    original_train = roles[(roles.regime == regime) & (roles.role == 'train')]
    # Retaining any canonical ID must retain all original training measurements.
    expect = original_train[original_train.canonical_id.isin(train.canonical_id)]
    assert set(expect.sample_id) == set(train.sample_id)
    seen = set(train.chemical_system) & set(query.chemical_system)
    checks.append({'experiment': experiment, 'same_system_training_records': int(train.chemical_system.isin(query.chemical_system).sum()),
                   'same_system_training_compositions': train.loc[train.chemical_system.isin(query.chemical_system), 'canonical_id'].nunique(),
                   'supported_query_systems': len(seen), 'query_systems': query.chemical_system.nunique(),
                   'canonical_groups_intact': True})
    if '__system__unfamiliar' in experiment:
        assert not seen
    if '__system__control' in experiment:
        assert seen == set(query.chemical_system)
    if '__element_' in experiment:
        element = experiment.split('__')[1].removeprefix('element_')
        # chemical_system uses hyphen-separated element symbols.
        present = train.chemical_system.str.split('-').map(lambda x, element=element: element in x)
        if experiment.endswith('__excluded'):
            assert not present.any()
        if '__control_' in experiment:
            assert present.any()
            excluded_name = experiment.rsplit('__', 1)[0] + '__excluded'
            excluded = parts[(parts.experiment == excluded_name) & (parts.role == 'train')]
            assert train.canonical_id.nunique() == excluded.canonical_id.nunique()
pd.DataFrame(checks).to_csv(out / 'population_checks.csv', index=False)

# Difference of generalisation penalties distinguishes absolute representation accuracy
# from the extra loss attributable to the exclusion condition within each fitted design.
contrasts = []
for regime in config.get('development_regimes', ['random_composition', 'chemical_system']):
    for element in config['element_holdouts']:
        blocks = [pred[pred.experiment == f'{regime}__element_{element}__{rep}__{condition}'].sort_values('sample_id').reset_index(drop=True)
                  for rep, condition in [('fractions', 'inclusive'), ('fractions', 'excluded'),
                                         ('magpie_safe', 'inclusive'), ('magpie_safe', 'excluded')]]
        for b in blocks[1:]:
            assert_pair_population(blocks[0], b)
        value = blocks[3].absolute_error_eV - blocks[2].absolute_error_eV - blocks[1].absolute_error_eV + blocks[0].absolute_error_eV
        a = blocks[0]
        for balanced in (False, True):
            w = 1 / a.groupby('canonical_id').canonical_id.transform('size') if balanced else np.ones(len(a))
            grouped = pd.DataFrame({'system': a.chemical_system, 'sum': value * w, 'weight': w}).groupby('system', sort=True).sum()
            rng = np.random.default_rng(config['bootstrap_seed'])
            sums = grouped.to_numpy()
            boot = []
            for start in range(0, config['bootstrap_replicates'], 100):
                sample = rng.integers(len(sums), size=(min(100, config['bootstrap_replicates'] - start), len(sums)))
                totals = sums[sample].sum(axis=1)
                boot.extend(totals[:, 0] / totals[:, 1])
            lo, hi = np.quantile(boot, [.025, .975])
            contrasts.append({'regime': regime, 'element': element, 'records': len(a), 'systems': len(sums),
                              'weighting': 'composition' if balanced else 'record',
                              'magpie_minus_fraction_penalty_eV': np.average(value, weights=w),
                              'ci_low_eV': lo, 'ci_high_eV': hi, 'replicates': config['bootstrap_replicates'],
                              'seed': config['bootstrap_seed']})
pd.DataFrame(contrasts).to_csv(out / 'element_penalty_contrasts.csv', index=False)

# Negative all-population distance correlations prompted target-mixture stratification.
d = pd.read_csv(local / 'distances.csv')
strata = []
mixture = []
for (experiment, measure), block in d.groupby(['experiment', 'measure']):
    if '__ablation__' not in experiment:
        continue
    for name, mask in [('all', np.ones(len(block), dtype=bool)), ('zero', block.gap_eV == 0),
                       ('positive', block.gap_eV > 0), ('primary_window', block.gap_eV.between(.8, 2.5))]:
        units = block.loc[mask].groupby('canonical_id').agg(distance=('distance', 'first'), error=('absolute_error_eV', 'mean'), records=('sample_id', 'size'))
        strata.append({'experiment': experiment, 'measure': measure, 'subgroup': name,
                       'records': int(units.records.sum()), 'compositions': len(units),
                       'spearman': float(spearmanr(units.distance, units.error).statistic) if units.distance.nunique() > 1 else None})
    units = block.groupby('canonical_id').agg(distance=('distance', 'first'), positive_fraction=('gap_eV', lambda x: (x > 0).mean()), target=('gap_eV', 'mean'))
    units['quantile'] = pd.qcut(units.distance, 5, duplicates='drop', labels=False)
    for q, sub in units.groupby('quantile'):
        mixture.append({'experiment': experiment, 'measure': measure, 'quantile': int(q) + 1,
                        'compositions': len(sub), 'positive_fraction': sub.positive_fraction.mean(), 'target_mean_eV': sub.target.mean()})
shareable(pd.DataFrame(strata)).to_csv(out / 'distance_target_strata.csv', index=False)
pd.DataFrame(mixture).to_csv(out / 'distance_target_mixture.csv', index=False)
# Minimal shared scale diagnostics retain no record identities or individual values.
scalers = json.loads((local / 'scalers.json').read_text())
summary = []
for experiment, settings in scalers.items():
    for kind, setting in (settings.items() if experiment.endswith('_distances') else [('ridge_support_floor', settings)]):
        summary.append({'experiment': experiment, 'kind': kind, 'floored_features': len(setting['floored_features']),
                        'minimum_scale': min(setting['scale']), 'maximum_scale': max(setting['scale']),
                        'constant_features': setting.get('constant_features'),
                        'queries_outside_training_support': setting.get('queries_outside_training_support'),
                        'max_absolute_scaled_query': setting.get('max_absolute_scaled_query')})
pd.DataFrame(summary).to_csv(out / 'scaling_diagnostics.csv', index=False)
write_json(out / 'supplementary_manifest.json', {'status': 'post-result descriptive diagnostics; no new fitting or tuning',
    'script_sha256': sha256(Path(__file__)), 'source_predictions_sha256': sha256(local / 'predictions.csv'),
    'source_distances_sha256': sha256(local / 'distances.csv'),
    'population_checks': len(checks), 'protected_records': 0,
    'outputs': {name: sha256(out / name) for name in ['population_checks.csv', 'element_penalty_contrasts.csv',
               'distance_target_strata.csv', 'distance_target_mixture.csv', 'scaling_diagnostics.csv']}})
