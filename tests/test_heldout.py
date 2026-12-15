"""Pre-reveal integrity tests for committed inference, selection and ambiguous screening outcomes."""

import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from bandgap_atlas.heldout_evaluation import block_mean_ci, selected_mask, selective_comparison
from bandgap_atlas.heldout_inference import identities_and_features, predict_queries
from bandgap_atlas.heldout_screening import (
    membership,
    paired_hit_bounds,
    ranking_tables,
    ratio_bounds,
    screening_metrics,
)
from bandgap_atlas.heldout import check_commitment, evaluate, require_heldout_freeze

ROOT = Path(__file__).resolve().parents[1]


def config():
    return json.loads((ROOT / 'configs/heldout.json').read_text())


def quantities(n=60):
    return pd.DataFrame({'sample_id': [f's{i}' for i in range(n)], 'canonical_id': [f'c{i:03}' for i in range(n)],
                         'chemical_system': [f'g{i // 2}' for i in range(n)], 'strict_analogue': np.arange(n) % 2 == 0,
                         'regime': 'chemical_system', 'base_eV': np.linspace(0, 3, n),
                         'pure_strict_eV': np.linspace(0, 3, n), 'strict_selected_eV': np.linspace(0, 3, n),
                         'ensemble_sd': np.linspace(.01, 1, n), 'fraction_distance': np.linspace(0, 2, n),
                         'robust_distance': np.linspace(0, 2, n), 'classifier_primary': np.linspace(0, 1, n),
                         'classifier_narrow': np.linspace(0, 1, n), 'classifier_broad': np.linspace(0, 1, n)})


def test_ratio_bounds_match_every_joint_ambiguous_assignment_and_undefined_case():
    for definite in range(4):
        for ambiguous in range(5):
            for hit in range(definite + 1):
                for selected in range(ambiguous + 1):
                    brute = [(hit + x) / (definite + x + y) for x in range(selected + 1) for y in range(ambiguous - selected + 1) if definite + x + y > 0]
                    low, high = ratio_bounds(definite, ambiguous, hit, selected)
                    if brute:
                        assert low == min(brute) and high == max(brute)
                    else:
                        assert low is None and high is None
    assert ratio_bounds(0, 3, 0, 3) == (1., 1.)
    assert ratio_bounds(0, 0, 0, 0) == (None, None)


def test_paired_ambiguous_hit_bounds_cancel_shared_candidates():
    members = pd.DataFrame({'definite': [True, False, False, False], 'possible': [True, True, True, False]}, index=['a', 'b', 'c', 'd'])
    assert paired_hit_bounds(['a', 'b'], ['a', 'b'], members) == (0, 0)
    assert paired_hit_bounds(['a', 'b'], ['a', 'c'], members) == (-1, 1)
    assert paired_hit_bounds(['a', 'b'], ['c', 'd'], members) == (0, 2)


def test_lambda_zero_constant_radius_and_clipping_geometry():
    frame = quantities()
    settings = config()
    ranks = ranking_tables(frame, settings, {'chemical_system': 0.}, {'chemical_system': 1.})
    for window in settings['windows_eV']:
        selected = ranks[ranks.window == window]
        base = selected[selected.method == 'point'].canonical_id.tolist()
        uncertainty = selected[selected.method == 'ensemble_penalty'].canonical_id.tolist()
        assert base == uncertainty
        radius = np.abs(frame.base_eV - sum(settings['windows_eV'][window]) / 2)
        np.testing.assert_array_equal(np.argsort(radius, kind='stable'), np.argsort(radius + 1., kind='stable'))
    # Clipped widths differ because of nonnegative geometry, despite the same underlying radius.
    point = np.array([0., 1., 3.])
    width = point + 1. - np.maximum(0., point - 1.)
    np.testing.assert_array_equal(width, [1., 2., 2.])
    assert len(set(width)) > 1
    with pytest.raises(ValueError, match='Outcome'):
        ranking_tables(frame.assign(gap_eV=999), settings, {'chemical_system': 1.}, {'chemical_system': 1.})


def test_ranking_scores_selected_ids_and_random_order_ignore_hidden_outcomes():
    frame = quantities()
    a = ranking_tables(frame, config(), {'chemical_system': .5}, {'chemical_system': 1.})
    permuted = frame.sample(frac=1, random_state=2)
    b = ranking_tables(permuted, config(), {'chemical_system': .5}, {'chemical_system': 1.})
    pd.testing.assert_frame_equal(a, b)
    penalty = a[(a.window == 'primary') & (a.method == 'ensemble_penalty')].set_index('canonical_id').score
    expected = (np.abs(frame.base_eV - 1.65) + .5 * frame.ensemble_sd).set_axis(frame.canonical_id)
    np.testing.assert_allclose(penalty.sort_index(), expected.sort_index())
    for _, block in a.groupby(['window', 'method']):
        assert block.canonical_id.nunique() == len(frame)
        assert block.selected_K20.sum() == 20


def test_screening_metrics_random_expectation_recall_enrichment_and_no_replacement():
    settings = dict(config(), budgets=[2])
    frame = quantities(4)
    ranks = ranking_tables(frame, settings, {'chemical_system': 0.}, {'chemical_system': 1.})
    outcomes = frame[['sample_id', 'canonical_id', 'chemical_system']].assign(gap_eV=[1., 0., 1.5, 4.])
    identities = frame[['canonical_id']].assign(elements='["H", "He"]')
    fractions = {identity: np.array([i / 4, 1 - i / 4]) for i, identity in enumerate(frame.canonical_id)}
    scores = screening_metrics(ranks, outcomes, identities, fractions, settings)
    primary = scores[scores.window == 'primary']
    assert primary.expected_random_hits_low.eq(1.).all()
    assert primary.expected_random_hits_high.eq(1.).all()
    assert primary.pool_ambiguous.eq(0).all()
    np.testing.assert_allclose(primary.enrichment_low, primary.precision_low / .5)
    # Make an already ranked candidate ambiguous: retain its selected identity and compute bounds.
    altered = pd.concat([outcomes, outcomes.iloc[[0]].assign(sample_id='conflict', gap_eV=0.)], ignore_index=True)
    before = ranks.copy()
    uncertain = screening_metrics(ranks, altered, identities, fractions, settings)
    pd.testing.assert_frame_equal(before, ranks)
    assert uncertain[uncertain.window == 'primary'].pool_ambiguous.eq(1).all()
    assert (uncertain.hits_low <= uncertain.hits_high).all()
    none = screening_metrics(ranks, outcomes.assign(gap_eV=0.), identities, fractions, settings)
    assert none.recall_low.isna().all() and none.enrichment_low.isna().all()


def units():
    return pd.DataFrame({'canonical_id': list('abcdefgh'), 'chemical_system': ['A', 'A', 'B', 'B', 'C', 'C', 'D', 'D'],
                         'predicted_bin': [0, 0, 0, 0, 1, 1, 1, 1], 'ensemble_sd': [1., 1., 1., 2., 3., 4., 5., 6.],
                         'predicted_gap_proxy': [1., 1., 1., 2., 3., 4., 5., 6.], 'error': np.arange(8.), 'records': 1})


def test_exact_retention_identity_ties_and_stratified_counts():
    frame = units()
    assert selected_mask(frame, 'ensemble_sd', .25, 'ties').sum() == 3
    exact = selected_mask(frame, 'ensemble_sd', .25, 'exact')
    assert frame.loc[exact, 'canonical_id'].tolist() == ['a', 'b']
    stratified = selected_mask(frame, 'ensemble_sd', .5, 'exact', stratified=True)
    assert frame.loc[stratified].groupby('predicted_bin').size().tolist() == [2, 2]
    weights = np.array([2, 0, 1, 1, 1, 1, 1, 1])
    chosen = selected_mask(frame, 'ensemble_sd', .25, 'exact', weights)
    assert chosen[0] and not chosen[1]


def test_paired_selective_bootstrap_reproducible_whole_systems_and_identity_null():
    frame = units()
    settings = dict(config(), minimum_selective_subgroup_compositions=2)
    result = selective_comparison(frame, settings, 'predicted_gap_proxy')
    assert result['delta_risk_eV'] == 0 and result['ci_low_eV'] == result['ci_high_eV'] == 0
    assert result == selective_comparison(frame, settings, 'predicted_gap_proxy')
    assert block_mean_ci(frame, np.tile([0., 2.], 4), settings) == (None, None)
    supported = pd.concat([frame, frame], ignore_index=True)
    low, high = block_mean_ci(supported, np.tile([0., 2.], 8), settings)
    assert low == pytest.approx(1.) and high == pytest.approx(1.)


def test_query_interface_rejects_labels_before_loading_models():
    query = quantities(4).assign(gap_eV=999.)
    with pytest.raises(ValueError, match='Outcome-bearing'):
        predict_queries(ROOT, 'chemical_system', query, {}, pd.DataFrame(), {}, None, {}, config())


@pytest.mark.skipif(not Path('results/baselines/local/active_roles.csv').is_file(), reason='Requires a local research input or original freeze')
def test_real_protected_label_mutation_leaves_all_inference_inputs_identical(monkeypatch):
    from bandgap_atlas import heldout_inference

    first, features, provenance = identities_and_features(ROOT)
    raw_loader = heldout_inference.load_official
    raw, _ = raw_loader(ROOT)
    roles = pd.read_csv(ROOT / 'results/baselines/local/active_roles.csv')
    protected = set(roles.loc[roles.role == 'test', 'sample_id'])
    altered = raw.copy()
    altered.loc[[f'mbeg-{i:05d}' in protected for i in range(len(raw))], 'gap expt'] = 1e99
    monkeypatch.setattr(heldout_inference, 'load_official', lambda root: (altered, provenance))
    second, changed, _ = identities_and_features(ROOT)
    pd.testing.assert_frame_equal(first, second)
    for name in features:
        np.testing.assert_array_equal(features[name], changed[name])
    assert not {'gap_eV', 'target_valid'} & set(first)


def test_outcome_evaluator_cannot_access_labels_without_a_commitment(monkeypatch, tmp_path):
    from bandgap_atlas import heldout

    def never(*args, **kwargs):
        raise AssertionError('Protected labels accessed before commitment')

    monkeypatch.setattr(heldout, 'load_inputs', never)
    with pytest.raises(ValueError, match='commitment required'):
        evaluate(ROOT, tmp_path)
    with pytest.raises(ValueError, match='freeze required'):
        require_heldout_freeze(tmp_path)
    with pytest.raises(ValueError, match='commitment required'):
        check_commitment(ROOT, tmp_path)


def test_joint_gain_bounds_match_all_ambiguous_worlds():
    members = pd.DataFrame({'definite': [True, False, False, False, False], 'possible': [True, True, True, True, False]}, index=list('abcde'))
    for first, second in itertools.product(itertools.combinations('abcde', 2), repeat=2):
        differences = []
        for state in itertools.product([False, True], repeat=3):
            hits = {'a': True, 'b': state[0], 'c': state[1], 'd': state[2], 'e': False}
            differences.append(sum(hits[item] for item in first) - sum(hits[item] for item in second))
        assert paired_hit_bounds(first, second, members) == (min(differences), max(differences))


def test_classifier_membership_ambiguity_is_window_specific_and_inclusive():
    outcomes = pd.DataFrame({'canonical_id': ['a', 'a', 'b', 'c', 'd'], 'gap_eV': [.8, 2.5, .79, 2.51, 1.]})
    primary = membership(outcomes, [.8, 2.5])
    assert primary.loc['a', 'definite'] and primary.loc['a', 'possible']
    assert not primary.loc['b', 'possible'] and not primary.loc['c', 'possible']
    narrow = membership(outcomes, [1., 2.])
    assert not narrow.loc['a', 'possible'] and narrow.loc['d', 'definite']


def test_method_freeze_rejects_stale_pretest_validation(monkeypatch, tmp_path):
    from bandgap_atlas import heldout

    out = tmp_path / 'results/heldout'
    out.mkdir(parents=True)
    (out / 'smoke_verification.json').write_text('{"passed": true}')
    (out / 'pretest_validation.json').write_text('{"passed": true, "specification_sha256": "stale"}')
    monkeypatch.setattr(heldout, 'preflight', lambda root: {})
    monkeypatch.setattr(heldout, 'specification', lambda root, out: {'scientific_state': 'changed'})
    with pytest.raises(ValueError, match='validation is stale'):
        heldout.freeze(tmp_path)


def test_commitment_verifies_individual_member_predictions_before_outcomes(tmp_path):
    from bandgap_atlas.data import sha256

    (tmp_path / 'local').mkdir()
    artifact = tmp_path / 'local/member.npy'
    artifact.write_bytes(b'committed member prediction bytes')
    metadata = {'partition': 'development_smoke', 'artifacts_sha256': {}, 'auxiliary_sha256': {'member.npy': sha256(artifact)}}
    (tmp_path / 'prediction_commitment.json').write_text(json.dumps(metadata))
    check_commitment(ROOT, tmp_path)
    artifact.write_bytes(b'changed')
    with pytest.raises(ValueError, match='member-prediction'):
        check_commitment(ROOT, tmp_path)
