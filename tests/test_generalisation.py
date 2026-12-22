"""Scientific integrity tests for controlled development experiments and numerical domains."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline

from bandgap_atlas.domains import SupportScaler, distances, risk_coverage, summarise_distances
from bandgap_atlas.generalisation import (
    history_hashes,
    permitted_inputs,
    run_output_hashes,
    run_permitted,
)
from bandgap_atlas.generalisation_design import (
    assert_pair_population,
    descriptor_variants,
    matched_control,
)
from bandgap_atlas.generalisation_statistics import metrics, paired_bootstrap, shareable

ROOT = Path(__file__).resolve().parents[1]


def test_descriptor_groups_complete_ordered_and_disjoint():
    definitions = json.loads((ROOT / 'results/features/feature_manifest.json').read_text())['features']
    variants = descriptor_variants(definitions)
    expected = {'electronic': 66, 'electronegativity': 6, 'atomic_size': 12, 'periodic': 24, 'other': 18}
    safe = variants['magpie_safe']['retained']
    removed = []
    for category, n in expected.items():
        spec = variants['without_' + category]
        assert len(spec['removed']) == n
        assert len(spec['indices']) + n == 126
        assert spec['retained'] == [safe[i] for i in spec['indices']]
        assert set(spec['retained']).isdisjoint(spec['removed'])
        for prop in spec['removed_properties']:
            assert sum(x.endswith(' ' + prop) for x in spec['removed']) == 6
        removed += spec['removed']
    assert sorted(removed) == sorted(safe) and len(set(removed)) == 126
    assert not any('GSbandgap' in x for x in safe)
    assert set(variants['without_valence']['removed']) | set(variants['without_magnetic_moment']['removed']) == set(variants['without_electronic']['removed'])


def train_frame():
    return pd.DataFrame({'sample_id': list('abcdefghij'), 'canonical_id': list('aabcdefgh i'.replace(' ', '')),
                         'chemical_system': ['A', 'A', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H'],
                         'gap_eV': np.arange(10.)})


def test_control_group_integrity_size_and_label_independence():
    train = train_frame()
    excluded = train[train.chemical_system != 'A']
    a = matched_control(train, excluded, 42, preserve_systems={'A'})
    altered = train.assign(gap_eV=999)
    b = matched_control(altered, excluded.assign(gap_eV=-999), 42, preserve_systems={'A'})
    assert set(a.sample_id) == set(b.sample_id)
    assert a.canonical_id.nunique() == excluded.canonical_id.nunique()
    assert set(train.loc[train.chemical_system == 'A', 'sample_id']) <= set(a.sample_id)
    assert (a.canonical_id.value_counts().loc['a']) == 2
    held_ids = {'h', 'i'}
    c = matched_control(train, excluded, 41, held_ids=held_ids)
    assert set(c.canonical_id) & held_ids


def test_training_support_floor_keeps_novel_constant_and_near_constant_values():
    x = np.array([[0., 0., 10.], [0., .000001, 20.], [0., 0., 30.], [0., 0., 40.]])
    query = np.array([[1., 1., 100.]])
    for robust in (False, True):
        scaler = SupportScaler(robust=robust).fit(x)
        before = scaler.scale_.copy()
        transformed = scaler.transform(query)
        assert np.isfinite(transformed).all()
        assert transformed[0, 0] == 100
        assert transformed[0, 1] > 99
        assert scaler.scale_[1] == .01
        assert scaler.floored_[0] and scaler.floored_[1]
        scaler.transform(query * 10)
        np.testing.assert_array_equal(before, scaler.scale_)
    pipeline = Pipeline([('impute', SimpleImputer(strategy='median', keep_empty_features=True)),
                         ('scale', SupportScaler())]).fit(x)
    assert pipeline.named_steps['impute'].statistics_[2] == 25
    pipeline.transform(query)
    assert pipeline.named_steps['scale'].center_[2] == 25
    with pytest.raises(ValueError, match='alignment'):
        scaler.transform(np.ones((1, 2)))


def test_applicability_distances_and_neighbour_counts():
    f = np.array([[1., 0.], [0., 1.], [.5, .5]])
    q = np.array([[.75, .25]])
    m = np.array([[0., 0.], [2., 0.], [1., 0.]])
    d, diag = distances(f, q, m, np.array([[1.5, 1.]]), ks=(1, 2))
    assert d['fraction_l1_k1'][0] == .5
    assert d['fraction_l1_k2'][0] == .5
    assert d['magpie_standard_k1'][0] > 70  # Constant training dimension is retained.
    assert diag['magpie_standard']['constant_features'] == 1
    assert diag['magpie_standard']['queries_outside_training_support'] == 1
    with pytest.raises(ValueError, match='Insufficient'):
        distances(f, q, m, m[:1], ks=(5,))


def prediction_frame(n=20):
    p = pd.DataFrame({'sample_id': [f's{i}' for i in range(n)], 'canonical_id': [f'c{i}' for i in range(n)],
                      'chemical_system': [f'system{i // 2}' for i in range(n)], 'gap_eV': np.zeros(n),
                      'predicted_gap_eV': np.linspace(0, 2, n), 'seen_system': [False] * n,
                      'strict_analogue': [True] * n, 'distance': np.arange(n, dtype=float),
                      'measure': 'test', 'experiment': 'reference', 'family': 'ablation',
                      'regime': 'random_composition', 'variant': 'reference', 'representation': 'magpie_safe'})
    p['absolute_error_eV'] = p.predicted_gap_eV
    return p


def test_paired_bootstrap_identity_reproducibility_and_population_rejection():
    a = prediction_frame()
    b = a.assign(predicted_gap_eV=a.predicted_gap_eV + 1).sample(frac=1, random_state=2)
    result = paired_bootstrap(a, b, 43, 2000)
    assert result['delta_mae_eV'] == pytest.approx(1)
    assert result['ci_low_eV'] == pytest.approx(1) and result['ci_high_eV'] == pytest.approx(1)
    assert result == paired_bootstrap(a, b, 43, 2000)
    zero = paired_bootstrap(a, a, 43, 2000)
    assert zero['delta_mae_eV'] == 0 and zero['ci_high_eV'] == 0
    with pytest.raises(ValueError, match='populations'):
        assert_pair_population(a, b.iloc[1:])
    with pytest.raises(AssertionError):
        paired_bootstrap(a, b.assign(gap_eV=2), 43, 2000)
    # Complete system resampling is not a row bootstrap: each system has fixed mean difference.
    b = a.assign(predicted_gap_eV=a.predicted_gap_eV + np.tile([0., 2.], 10))
    ci = paired_bootstrap(a, b, 43, 2000)
    assert ci['ci_low_eV'] == pytest.approx(1) and ci['ci_high_eV'] == pytest.approx(1)


def test_risk_coverage_ties_grouped_conflicts_random_and_label_independent_ranking():
    p = prediction_frame()
    p.loc[:9, 'distance'] = 0
    p.loc[:9, 'canonical_id'] = 'duplicate'
    p.loc[:9, 'chemical_system'] = 'shared'
    curves = risk_coverage(p, [.1, .5, 1], 42, 100)
    assert curves.iloc[-1].coverage == 1
    assert curves.iloc[-1].mae_eV == pytest.approx(p.groupby('canonical_id').absolute_error_eV.mean().mean())
    assert curves.iloc[-1].record_mae_eV == pytest.approx(p.absolute_error_eV.mean())
    assert curves.iloc[-1].random_low_eV == pytest.approx(curves.iloc[-1].mae_eV)
    pd.testing.assert_frame_equal(curves, risk_coverage(p, [.1, .5, 1], 42, 100))
    altered = risk_coverage(p.assign(absolute_error_eV=p.absolute_error_eV + 100), [.1, .5, 1], 42, 100)
    np.testing.assert_array_equal(curves.threshold, altered.threshold)
    tie = prediction_frame().assign(distance=0.)
    assert risk_coverage(tie, [.2], 42, 10).coverage.iloc[0] == 1


def test_metrics_consistency_distance_summary_and_small_group_suppression():
    p = prediction_frame()
    m = metrics(p)
    a = m[(m.subgroup == 'all') & (m.weighting == 'record')].iloc[0]
    assert a.mae_eV == pytest.approx(p.absolute_error_eV.mean())
    assert a.max_ae_eV == 2
    cor, quantiles = summarise_distances(p)
    assert cor.loc[cor.subgroup == 'all', 'spearman'].iloc[0] == pytest.approx(1)
    assert quantiles.compositions.sum() == 20
    small = shareable(metrics(p.head(5)))
    assert small.mae_eV.isna().all() and small['records'].max() == 5
    risk = shareable(risk_coverage(p.head(5), [.5, 1], 42, 10))
    for key in ['mae_eV', 'record_mae_eV', 'random_mean_eV', 'random_low_eV', 'random_high_eV', 'threshold']:
        assert risk[key].isna().all()


@pytest.mark.skipif(not Path('data/processed/audited_compositions.csv').is_file(), reason='Requires a local research input or original freeze')
def test_protected_label_mutation_cannot_change_inputs_predictions_or_distances(tmp_path):
    """Run the actual experiment engine at smoke budget on the real unlocked population."""
    from bandgap_atlas.features import load_features

    rows = pd.read_csv(ROOT / 'data/processed/audited_compositions.csv')
    roles = pd.read_csv(ROOT / 'results/baselines/local/active_roles.csv')
    features = load_features(ROOT, rows)
    original = pd.read_csv(ROOT / 'results/baselines/local/development_predictions.csv')
    definitions = json.loads((ROOT / 'results/features/feature_manifest.json').read_text())['features']
    pairs = pd.read_csv(ROOT / 'results/audits/substitution_pairs.csv')[['id_a', 'id_b', 'system_a', 'system_b', 'substitution']]
    config = json.loads((ROOT / 'configs/generalisation.json').read_text())
    config.update(bootstrap_replicates=2, random_rejection_replicates=2, control_seeds=[20261129])
    baseline = json.loads((ROOT / 'configs/baselines.json').read_text())
    baseline['fixed_parameters']['xgboost']['n_estimators'] = 1
    history = history_hashes(ROOT)
    a, fa = permitted_inputs(rows, features, roles)
    for role in ('test', 'calibration'):
        mutated = rows.copy()
        mutated.loc[mutated.sample_id.isin(roles.loc[roles.role == role, 'sample_id']), 'gap_eV'] = 1e99
        b, fb = permitted_inputs(mutated, features, roles)
        pd.testing.assert_frame_equal(a, b)
        for key in fa:
            np.testing.assert_array_equal(fa[key], fb[key])
    with pytest.raises(ValueError, match='Protected labels'):
        run_permitted(rows, features, roles, pairs, definitions, config, baseline, original, tmp_path / 'bad', True)
    first = run_permitted(a, fa, roles, pairs, definitions, config, baseline, original, tmp_path / 'a', True)
    second = run_permitted(b, fb, roles, pairs, definitions, config, baseline, original, tmp_path / 'b', True)
    for name in ('metrics', 'paired', 'distance_correlations', 'distance_quantiles', 'risk_coverage', 'support', 'analogue_support'):
        pd.testing.assert_frame_equal(first[name], second[name])
    pd.testing.assert_frame_equal(pd.read_csv(tmp_path / 'a/predictions.csv'), pd.read_csv(tmp_path / 'b/predictions.csv'))
    pd.testing.assert_frame_equal(pd.read_csv(tmp_path / 'a/distances.csv'), pd.read_csv(tmp_path / 'b/distances.csv'))
    assert history_hashes(ROOT) == history


def test_run_manifest_owns_only_fit_outputs(tmp_path):
    names = ['metrics.csv', 'paired.csv', 'support.csv', 'distance_correlations.csv',
             'distance_quantiles.csv', 'risk_coverage.csv', 'analogue_support.csv',
             'descriptor_variants.json', 'fits.json', 'freeze.json']
    for name in names:
        (tmp_path / name).write_text('fit output')
    before = run_output_hashes(tmp_path)
    (tmp_path / 'reproducibility.json').write_text('later run evidence')
    (tmp_path / 'validation.json').write_text('later validation')
    assert run_output_hashes(tmp_path) == before
