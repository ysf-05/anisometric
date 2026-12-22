"""Secondary-property integrity tests; no protected prediction outcomes used for debugging."""

import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from bandgap_superconductivity.data import (
    assign_roles,
    exact_parts,
    identity,
    labels,
    load_identities,
    retrieve,
)
from bandgap_superconductivity.experiment import (
    check_commitment,
    evaluate,
    fit_models,
    predict_queries,
    ranking_table,
    require_frozen,
    strict_pairs,
)
from bandgap_superconductivity.statistics import (
    fit_error_scale,
    metric,
    orders,
    predict_scale,
    read_predictions,
    retained_weights,
    selective_effect,
)

from bandgap_atlas.analogy_matching import grouped_folds
from bandgap_atlas.data import sha256
from bandgap_atlas.features import featurize_formulas
from bandgap_atlas.heldout import require_heldout_freeze

ROOT = Path(__file__).resolve().parents[1]


def config():
    return json.loads((ROOT / 'configs/superconductivity.json').read_text())


def test_exact_fractional_doped_grouped_and_scaled_formulas():
    assert identity('La1.85Sr0.15CuO4')['canonical_id'] == identity('La3.7Sr0.3Cu2O8')['canonical_id']
    assert exact_parts('Ca(Fe0.95Co0.05)2As2') == exact_parts('Ca1Fe1.9Co0.1As2')
    assert exact_parts('Mg[B2]') == exact_parts('MgB2')
    assert identity('FeSe0.500000000001Te0.5')['canonical_id'] != identity('FeSe0.5Te0.5')['canonical_id']
    for value in ['Fe1-x', 'Qq2O', 'Ca(Fe2', 'Fe0', '', 'Fe-1', '(Fe]']:
        with pytest.raises((ValueError, KeyError)):
            exact_parts(value)


@pytest.mark.skipif(not Path('data/raw/superconductivity/unique_m.csv').is_file(), reason='Requires a local research input or original freeze')
def test_official_superconductivity_schema_and_amount_alignment_audited():
    report = json.loads((ROOT / 'results/superconductivity/audit.json').read_text())
    assert report['records'] == report['valid_records'] == 21263
    assert report['formula_amount_mismatches'] == 0 and report['precomputed_target_alignment_exact']
    assert report['old_approximate_id_groups_containing_distinct_exact_ids'] == 0
    assert report['conflicting_compositions'] > 0 and report['zero_targets'] == 0
    for name, digest in config()['raw_sha256'].items():
        assert sha256(ROOT / 'data/raw/superconductivity' / name) == digest


def test_secondary_source_hash_corruption_is_rejected(tmp_path):
    directory = tmp_path / 'data/raw/superconductivity'
    directory.mkdir(parents=True)
    with zipfile.ZipFile(directory / 'superconductivity.zip', 'w') as source:
        source.writestr('unique_m.csv', 'corrupt')
        source.writestr('train.csv', 'corrupt')
    with pytest.raises(ValueError, match='checksum changed'):
        retrieve(tmp_path, config())


@pytest.mark.skipif(not Path('results/superconductivity/local/measurement_lineage.csv').is_file(), reason='Requires a local research input or original freeze')
def test_exact_system_roles_deterministic_label_independent_and_complete():
    units, _, saved = load_identities(ROOT)
    actual = assign_roles(units, config())
    pd.testing.assert_frame_equal(actual, saved)
    pd.testing.assert_frame_equal(actual, assign_roles(units, config()))
    assert actual.groupby('chemical_system').role.nunique().max() == 1
    assert actual.canonical_id.is_unique
    assert set(actual.role) == {'train', 'development', 'test'}
    with pytest.raises(ValueError, match='outcome'):
        assign_roles(units.assign(Tc_K=999), config())


@pytest.mark.skipif(not Path('results/superconductivity/local/measurement_lineage.csv').is_file(), reason='Requires a local research input or original freeze')
def test_measurements_preserved_and_fitting_medians_differ_from_measurement_errors():
    measurements = labels(ROOT)
    units, _, roles = load_identities(ROOT)
    assert set(measurements.canonical_id) == set(roles.loc[roles.role != 'test', 'canonical_id'])
    assert measurements.sample_id.is_unique
    counts = measurements.groupby('canonical_id').size()
    expected = units.set_index('canonical_id').loc[counts.index, 'measurement_count']
    np.testing.assert_array_equal(counts, expected)
    assert metric([0, 10, 20], [10, 10, 10])['MAE_K'] == pytest.approx(20 / 3)
    assert metric([10], [10])['MAE_K'] == 0
    assert metric([1, 3], [0, 0])['median_AE_K'] == 2


@pytest.mark.skipif(not Path('results/superconductivity/local/measurement_lineage.csv').is_file(), reason='Requires a local research input or original freeze')
def test_protected_label_mutation_does_not_change_training_development_targets(monkeypatch):
    from bandgap_superconductivity import data

    baseline = labels(ROOT)
    loader = data.pd.read_csv
    lineage = pd.read_csv(ROOT / 'results/superconductivity/local/measurement_lineage.csv')
    positions = lineage.loc[lineage.role == 'test', 'source_position']

    def altered(path, *args, **kwargs):
        frame = loader(path, *args, **kwargs)
        if Path(path).name == 'unique_m.csv':
            frame.loc[positions, 'critical_temp'] = 1e99
        return frame

    monkeypatch.setattr(data.pd, 'read_csv', altered)
    pd.testing.assert_frame_equal(baseline, labels(ROOT))


def test_existing_feature_engine_handles_target_free_user_formulas():
    values, definitions = featurize_formulas(['MgB2', 'La1.85Sr0.15CuO4', 'La3.7Sr0.3Cu2O8'])
    assert values['magpie_safe'].shape == (3, 126) and values['fractions'].shape == (3, 118)
    np.testing.assert_allclose(values['magpie_safe'][1], values['magpie_safe'][2], rtol=1e-12, atol=1e-12)
    assert not any(entry['property'] == 'GSbandgap' and 'magpie_safe' in entry['active_in'] for entry in definitions)


def test_kelvin_oof_error_scale_quantiles_support_fallback_and_no_ev_floor():
    settings = dict(config(), minimum_error_bin_compositions=3)
    predicted = np.arange(20.)
    actual = predicted + np.linspace(0, 3, 20)
    model = fit_error_scale(predicted, actual, settings)
    assert model['edges_K'] == list(np.quantile(predicted, [.2, .4, .6, .8]))
    values, groups = predict_scale(np.array([0., 10., 100.]), model)
    assert (values >= 1.).all() and list(groups) == [0, 2, 4]
    constant = fit_error_scale(np.zeros(5), np.zeros(5), config())
    assert constant['floor_K'] == 1. and all(row['fallback_to_global'] for row in constant['bins'])
    np.testing.assert_array_equal(predict_scale([999, -1], constant)[0], [1., 1.])


def units():
    return pd.DataFrame({'canonical_id': list('abcdefgh'), 'chemical_system': ['A', 'A', 'B', 'B', 'C', 'C', 'D', 'D'],
        'predicted_bin': [0, 0, 0, 0, 1, 1, 1, 1], 'ensemble_sd': [1., 1., 1., 2., 3., 4., 5., 6.],
        'error_scale': [1., 1., 1., 2., 3., 4., 5., 6.], 'error_K': np.arange(8.)})


def test_exact_count_retention_preserves_integer_copies_and_strata():
    frame = units()
    weights = np.array([3, 0, 1, 1, 0, 1, 2, 1])
    for fraction in [.2, .5, 1.]:
        selected = retained_weights(orders(frame, 'ensemble_sd'), fraction, weights)
        assert selected.sum() == int(np.ceil(fraction * weights.sum()))
        assert (selected <= weights).all() and (selected >= 0).all()
        stratified = retained_weights(orders(frame, 'ensemble_sd', True), fraction, weights)
        for group in [0, 1]:
            mask = frame.predicted_bin == group
            assert stratified[mask].sum() == int(np.ceil(fraction * weights[mask].sum()))
    np.testing.assert_array_equal(retained_weights(orders(frame, 'ensemble_sd'), .25, np.ones(8, int)), [1, 1, 0, 0, 0, 0, 0, 0])


def test_selective_bootstrap_identical_scores_null_and_system_suppression():
    settings = dict(config(), minimum_system_blocks=2, maximum_system_fraction=1., bootstrap_replicates=30)
    result = selective_effect(units(), 'error_scale', settings)
    assert result['delta_MAE_K'] == result['ci_low_K'] == result['ci_high_K'] == 0
    assert result == selective_effect(units(), 'error_scale', settings)
    suppressed = selective_effect(units(), 'error_scale', config())
    assert suppressed['interval_suppressed'] and suppressed['ci_low_K'] is None


@pytest.fixture(scope='module')
def small_fit(tmp_path_factory):
    local = tmp_path_factory.mktemp('sc_fitting')
    n = 60
    train = pd.DataFrame({'canonical_id': [f'c{i:03}' for i in range(n)], 'chemical_system': [f'g{i // 3}' for i in range(n)],
                          'median_Tc_K': np.linspace(1, 100, n), 'role': 'train'})
    matrix = np.random.default_rng(42).uniform(size=(n, 4))
    features = {'magpie_safe': matrix, 'fractions': matrix / matrix.sum(axis=1, keepdims=True)}
    settings = dict(config(), xgboost_parameters=dict(config()['xgboost_parameters'], n_estimators=3), oof_folds=3, ensemble_seeds=config()['ensemble_seeds'][:2])
    manifest, _, _ = fit_models(train, features, settings, local)
    return local, train, features, settings, manifest


def test_grouped_oof_lineage_and_heldfold_target_mutation(small_fit, tmp_path):
    local, train, features, settings, _ = small_fit
    lineage = pd.read_csv(local / 'oof_lineage.csv')
    for _, block in lineage.groupby('fold'):
        assert not set(block.loc[block.role == 'held', 'chemical_system']) & set(block.loc[block.role == 'fit', 'chemical_system'])
    changed = train.copy()
    _, held = grouped_folds(train, settings['oof_folds'], settings['oof_seed'])[0]
    changed.loc[held, 'median_Tc_K'] = 999.
    fit_models(changed, features, settings, tmp_path)
    a, b = pd.read_csv(local / 'oof_predictions.csv'), pd.read_csv(tmp_path / 'oof_predictions.csv')
    np.testing.assert_array_equal(a.loc[a.fold == 0, 'oof_prediction_K'], b.loc[b.fold == 0, 'oof_prediction_K'])


def test_bootstrap_refits_reproduce_model_bytes_and_whole_system_draws(small_fit, tmp_path):
    _, train, features, settings, expected = small_fit
    actual, _, _ = fit_models(train, features, settings, tmp_path)
    assert {k: v['sha256'] for k, v in actual.items()} == {k: v['sha256'] for k, v in expected.items()}
    draws = pd.read_csv(tmp_path / 'ensemble_draws.csv')
    for seed, block in draws.groupby('seed'):
        expected_count = sum((train.chemical_system == system).sum() for system in block.chemical_system)
        assert actual[f'ensemble_{seed}']['fit_composition_occurrences'] == expected_count
    with pytest.raises(ValueError, match='approved training'):
        fit_models(train.assign(role='test'), features, settings, tmp_path / 'forbidden')


def test_secondary_query_rejects_labels_and_analogue_fallback(small_fit):
    local, train, features, settings, manifest = small_fit
    query = pd.DataFrame({'unit_id': ['q0', 'q1'], 'canonical_id': ['q0', 'q1'], 'chemical_system': ['Q', 'R'],
        'family': 'other', 'original_formula': 'MgB2', 'measurement_count': 1})
    values = {k: v[:2] for k, v in features.items()}
    pairs = pd.DataFrame(columns=['id_a', 'id_b', 'substitution'])
    with pytest.raises(ValueError, match='outcome-bearing'):
        predict_queries(query.assign(Tc_K=10.), values, local, manifest, settings, pairs, False, {})
    prediction, _, _ = predict_queries(query, values, local, manifest, settings, pairs, True, {'strict': 1., 'generic': 0.})
    np.testing.assert_array_equal(prediction.base_K, prediction.strict_corrected_K)
    np.testing.assert_array_equal(prediction.base_K, prediction.generic_corrected_K)
    np.testing.assert_array_equal(prediction.pure_strict_K, np.repeat(train.median_Tc_K.median(), 2))


def test_strict_sc_pairs_label_free_and_preserve_exact_fraction_rule():
    frame = pd.DataFrame([identity(f) for f in ['MgB2', 'CaB2', 'CaB1.99', 'LaB2']])
    pairs = strict_pairs(frame)
    assert len(pairs) == 1 and pairs.substitution.iloc[0] == 'Ca-Mg'
    with pytest.raises(ValueError, match='label-free'):
        strict_pairs(frame.assign(Tc_K=999))


def test_frozen_reliability_orderings_and_exact_flags_independent_of_outcomes():
    frame = units().drop(columns='error_K')
    for name in ['fraction_L1', 'robust_RMS', 'predicted_Tc', 'random']:
        frame[name] = np.arange(len(frame))
    settings = config()
    ranks = ranking_table(frame, settings)
    for _, block in ranks.groupby('measure'):
        assert block['selected_0.5'].sum() == 4
        assert block['stratified_selected_0.5'].sum() == 4
    with pytest.raises(ValueError, match='outcome columns'):
        ranking_table(frame.assign(median_Tc_K=1e99), settings)


def test_secondary_evaluator_fails_closed_before_protected_labels(monkeypatch, tmp_path):
    from bandgap_superconductivity import experiment

    monkeypatch.setattr(experiment, 'require_frozen', lambda root: config())
    monkeypatch.setattr(experiment, 'labels', lambda *a, **k: pytest.fail('Protected labels accessed before commitment'))
    with pytest.raises(ValueError, match='commitment required'):
        evaluate(tmp_path, tmp_path)
    monkeypatch.undo()
    with pytest.raises(ValueError, match='method freeze required'):
        require_frozen(tmp_path)


def test_secondary_commitment_tampering_is_rejected(monkeypatch, tmp_path):
    from bandgap_superconductivity import experiment

    monkeypatch.setattr(experiment, 'require_frozen', lambda root: config())
    local = tmp_path / 'local'
    local.mkdir()
    main = tmp_path / 'results/superconductivity'
    main.mkdir(parents=True)
    (main / 'method_freeze.json').write_text('{}')
    artifact = local / 'predictions.csv'
    artifact.write_text('original')
    (tmp_path / 'prediction_commitment.json').write_text(json.dumps({'method_freeze_sha256': sha256(main / 'method_freeze.json'), 'files_sha256': {'predictions.csv': sha256(artifact)}}))
    check_commitment(tmp_path, tmp_path)
    artifact.write_text('changed')
    with pytest.raises(ValueError, match='artifact changed'):
        check_commitment(tmp_path, tmp_path)


@pytest.mark.skipif(not Path('results/heldout/method_freeze.json').is_file(), reason='Requires a local research input or original freeze')
def test_secondary_namespace_preserves_original_bandgap_freeze():
    require_heldout_freeze(ROOT)
    assert not (ROOT / 'src/bandgap_atlas/superconductivity').exists()


def test_secondary_freeze_rejects_stale_preparation_verification(monkeypatch, tmp_path):
    from bandgap_superconductivity import experiment

    out = tmp_path / 'results/superconductivity'
    out.mkdir(parents=True)
    (out / 'preparation_verification.json').write_text('{"passed": true, "model_manifest_sha256": "stale"}')
    monkeypatch.setattr(experiment, 'method_specification', lambda root: {'model_manifest_sha256': 'changed', 'selection_sha256': 'new'})
    with pytest.raises(ValueError, match='verification is stale'):
        experiment.freeze(tmp_path)


def test_saved_score_roundtrip_preserves_near_tie_rankings(tmp_path):
    frame = pd.DataFrame({'canonical_id': ['z', 'a', 'x'], 'predicted_bin': [0, 0, 1],
        'fraction_L1': [.1, np.nextafter(.1, np.inf), np.nextafter(.1, -np.inf)]})
    path = tmp_path / 'predictions.csv'
    frame.to_csv(path, index=False)
    saved = read_predictions(path)
    np.testing.assert_array_equal(saved.fraction_L1, frame.fraction_L1)
    np.testing.assert_array_equal(orders(saved, 'fraction_L1')[0], orders(frame, 'fraction_L1')[0])
