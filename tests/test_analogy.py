"""analogy scientific boundaries: anchors, OOF residuals, uncertainty and calibration units."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from bandgap_atlas.analogy import load_inputs, run_permitted
from bandgap_atlas.analogy_calibration import calibration_quantiles, require_frozen
from bandgap_atlas.analogy_matching import (
    anchor_values,
    correction,
    crossfit,
    select_anchors,
    system_bootstrap_indices,
)
from bandgap_atlas.analogy_statistics import dependence_blocks, paired_effect
from bandgap_atlas.screening import hit_bounds, rank_candidates
from bandgap_atlas.uncertainty import (
    PredictedGapScale,
    composition_scores,
    conformal_quantile,
    interval_metrics,
    intervals,
    pseudo_calibration,
    summarise_intervals,
)

ROOT = Path(__file__).resolve().parents[1]


def training():
    return pd.DataFrame({'sample_id': ['a1', 'a2', 'b1', 'c1'], 'canonical_id': ['a', 'a', 'b', 'c'],
                         'chemical_system': ['A', 'A', 'B', 'C'], 'gap_eV': [1., 3., 4., 0.]})


def test_anchor_choice_training_only_same_metric_ties_and_conflicting_median():
    t = training()
    q = pd.DataFrame({'sample_id': ['q1'], 'canonical_id': ['q'], 'chemical_system': ['Q'], 'gap_eV': [999.]})
    tm = np.array([[0., 0.], [0., 0.], [2., 2.], [1., 1.]])
    qm = np.array([[1., 1.]])
    tf = np.array([[1., 0.], [1., 0.], [0., 1.], [.5, .5]])
    qf = np.array([[.5, .5]])
    p = pd.DataFrame({'id_a': ['q', 'q'], 'id_b': ['a', 'b'], 'substitution': ['A-B', 'A-C']})
    selected, candidates, _ = select_anchors(t, q, tm, qm, tf, qf, p)
    assert selected.set_index('kind').loc['strict', 'anchor_id'] == 'a'  # Tie -> canonical ID.
    assert selected.set_index('kind').loc['generic', 'anchor_id'] == 'c'
    assert len(candidates) == 2
    changed, _, _ = select_anchors(t.assign(gap_eV=-999), q.assign(gap_eV=0), tm, qm, tf, qf, p)
    pd.testing.assert_frame_equal(selected, changed)
    with pytest.raises(ValueError, match='Equivalent'):
        select_anchors(t, t, tm, tm, tf, tf, p)
    oof = t.assign(oof_prediction_eV=[.5, .5, 3., .1], fold=[0, 0, 1, 2], prediction_origin='system_grouped_OOF')
    oof['residual_eV'] = oof.gap_eV - oof.oof_prediction_eV
    values = anchor_values(t, oof)
    assert values.loc['a', 'anchor_gap_eV'] == 2
    assert values.loc['a', 'anchor_residual_eV'] == 1.5
    assert values.loc['a', 'anchor_min_eV'] == 1 and values.loc['a', 'anchor_max_eV'] == 3
    assert values.loc['a', 'anchor_source_ids'] == 'a1;a2'
    with pytest.raises(ValueError, match='Fitted residuals'):
        anchor_values(t, oof.assign(prediction_origin='fitted'))


def test_zero_strength_equivalence_nonnegative_and_hybrid_fallback():
    base = np.array([.1, 2., 4.])
    residual = np.array([-3., 1., np.nan])
    np.testing.assert_array_equal(correction(base, residual, 0), base)
    np.testing.assert_array_equal(correction(base, residual, 1), [0., 3., 4.])


def test_crossfit_complete_system_lineage_and_query_label_independence():
    n = 40
    train = pd.DataFrame({'sample_id': [f's{i}' for i in range(n)], 'canonical_id': [f'c{i}' for i in range(n)],
                          'chemical_system': [f'g{i // 2}' for i in range(n)], 'gap_eV': np.arange(n) % 5.})
    x = np.column_stack([np.arange(n) / n, np.sin(np.arange(n))])
    baseline = json.loads((ROOT / 'configs/baselines.json').read_text())
    baseline['fixed_parameters']['xgboost']['n_estimators'] = 3
    config = json.loads((ROOT / 'configs/analogy.json').read_text())
    first, lineage, _ = crossfit(train, x, baseline, config)
    assert len(first) == n and first.sample_id.nunique() == n
    for fold, block in lineage.groupby('fold'):
        assert not set(block.loc[block.role == 'fit', 'chemical_system']) & set(block.loc[block.role == 'oof', 'chemical_system'])
        assert first[first.fold == fold].sample_id.isin(block.loc[block.role == 'oof', 'sample_id']).all()
    fold = first.fold.iloc[0]
    ids = set(first.loc[first.fold == fold, 'sample_id'])
    altered = train.copy()
    altered.loc[altered.sample_id.isin(ids), 'gap_eV'] = 10000
    second, _, _ = crossfit(altered, x, baseline, config)
    a = first[first.fold == fold].sort_values('sample_id')
    b = second[second.fold == fold].sort_values('sample_id')
    np.testing.assert_array_equal(a.oof_prediction_eV, b.oof_prediction_eV)
    assert not np.array_equal(a.residual_eV, b.residual_eV)
    with pytest.raises(ValueError, match='Protected'):
        crossfit(train, x, baseline, config, forbidden={'s0'})


def test_system_ensemble_sampling_reproducible_and_complete():
    t = training()
    a, draw = system_bootstrap_indices(t, 42)
    b, repeated = system_bootstrap_indices(t, 42)
    np.testing.assert_array_equal(a, b)
    np.testing.assert_array_equal(draw, repeated)
    for system in set(draw):
        count = np.count_nonzero(draw == system)
        selected = t.iloc[a]
        for identity in t.loc[t.chemical_system == system, 'sample_id']:
            assert np.count_nonzero(selected.sample_id == identity) == count


def test_error_scale_requires_oof_and_prediction_time_only_inputs():
    t = training().assign(oof_prediction_eV=[.1, .1, 2., .01], prediction_origin='system_grouped_OOF')
    t['residual_eV'] = t.gap_eV - t.oof_prediction_eV
    model = PredictedGapScale(minimum=1).fit(t)
    a = model.predict(np.array([0., .2, 1., 3.]))
    assert (a >= .05).all()
    # Query targets are not an argument; a labelled 2D frame cannot be substituted.
    with pytest.raises(ValueError, match='vectors'):
        model.predict(np.array([[.1, 999.]]))
    with pytest.raises(ValueError, match='OOF'):
        PredictedGapScale().fit(t.assign(prediction_origin='fitted'))
    fallback = PredictedGapScale(minimum=100).fit(t)
    np.testing.assert_array_equal(fallback.predict([0., 4.]), [fallback.global_scale_, fallback.global_scale_])


def test_conformal_finite_sample_quantile_infinity_and_nonnegative_bounds():
    q, k = conformal_quantile(np.arange(1., 10.), .8)
    assert k == 8 and q == 8
    q, k = conformal_quantile([1.], .95)
    assert k == 2 and np.isinf(q)
    lower, upper = intervals([.2, 2.], [1., 2.], 1.)
    np.testing.assert_array_equal(lower, [0., 0.])
    np.testing.assert_array_equal(upper, [1.2, 4.])
    lo, hi = intervals([1.], [1.], float('inf'))
    assert lo[0] == 0 and np.isinf(hi[0])
    with pytest.raises(ValueError, match='positive'):
        intervals([1.], [0.], 1.)
    with pytest.raises(ValueError, match='Finite'):
        conformal_quantile([np.nan], .9)


def test_conservative_composition_calibration_unit_and_independent_evaluation():
    frame = pd.DataFrame({'canonical_id': ['a', 'a', 'b'], 'chemical_system': ['A', 'A', 'B'],
                          'gap_eV': [0., 3., 2.], 'point_eV': [1., 1., 2.], 'scale_eV': [1., 1., 1.]})
    scores = composition_scores(frame)
    assert len(scores) == 2 and scores.loc['a'] == 2 and scores.loc['b'] == 0
    summary, _ = calibration_quantiles(frame, [.5])
    assert summary[0]['calibration_compositions'] == 2 and summary[0]['calibration_records'] == 3
    test = frame.assign(lower_eV=[0., 0., 1.], upper_eV=[2., 2., 3.])
    metrics = interval_metrics(test)
    assert metrics['composition_coverage'] == .5
    assert metrics['record_coverage'] == pytest.approx(2 / 3)
    assert metrics['composition_balanced_record_coverage'] == .75
    with pytest.raises(ValueError, match='inconsistent'):
        composition_scores(frame.assign(scale_eV=[1., 2., 1.]))


def test_pseudo_calibration_roles_separate_and_saved_interval_metrics(tmp_path):
    n = 60
    frame = pd.DataFrame({'sample_id': [str(i) for i in range(n)], 'canonical_id': [str(i) for i in range(n)],
                          'chemical_system': [f'g{i // 2}' for i in range(n)], 'gap_eV': np.arange(n) % 3,
                          'predicted_gap_eV': np.ones(n), 'constant_scale': np.ones(n),
                          'strict_analogue': [False] * n, 'seen_system': [False] * n})
    config = json.loads((ROOT / 'configs/analogy.json').read_text())
    records, summary, roles = pseudo_calibration(frame, config, ['constant_scale'])
    for _, block in roles.groupby('seed'):
        assert not set(block.loc[block.role == 'pseudo_calibration', 'chemical_system']) & set(block.loc[block.role == 'interval_evaluation', 'chemical_system'])
    records['regime'] = 'test'
    path = tmp_path / 'intervals.csv'
    records.to_csv(path, index=False)
    recalculated = summarise_intervals(pd.read_csv(path))
    for row in recalculated.itertuples():
        old = summary[(summary.seed == row.seed) & (summary.measure == row.measure) & (summary.level == row.level) & (summary.subgroup == row.subgroup)].iloc[0]
        if row.records:
            assert row.composition_coverage == old.composition_coverage


def test_graph_dependence_and_low_block_suppression():
    train = pd.DataFrame({'canonical_id': ['anchor'], 'chemical_system': ['A']})
    query = pd.DataFrame({'sample_id': [f'q{i}' for i in range(20)], 'canonical_id': [f'q{i}' for i in range(20)],
                          'chemical_system': [f'Q{i}' for i in range(20)], 'gap_eV': np.zeros(20), 'predicted_gap_eV': np.ones(20)})
    links = pd.DataFrame({'query_id': query.canonical_id, 'anchor_id': 'anchor'})
    pairs = pd.DataFrame(columns=['id_a', 'id_b'])
    blocks = dependence_blocks(train, query, pairs, links, True)
    assert len(set(blocks.values())) == 1
    config = json.loads((ROOT / 'configs/analogy.json').read_text())
    effect = paired_effect(query, query.assign(predicted_gap_eV=2.), config, blocks)[1]
    assert effect['interval_suppressed'] and effect['ci_low_eV'] is None
    assert effect['delta_mae_eV'] == 1 and effect['harmed_fraction'] == 1


@pytest.mark.skipif(not Path('data/processed/audited_compositions.csv').is_file(), reason='Requires a local research input or original freeze')
def test_protected_label_mutations_leave_development_inputs_identical(monkeypatch):
    from bandgap_atlas import analogy

    first, features, roles, _, provenance, _ = load_inputs(ROOT)
    original = analogy.load_official
    for role in ['test', 'calibration']:
        raw, _ = original(ROOT)
        ids = set(roles.loc[roles.role == role, 'sample_id'])
        raw.loc[[f'mbeg-{i:05d}' in ids for i in range(len(raw))], 'gap expt'] = 1e99
        monkeypatch.setattr(analogy, 'load_official', lambda root, raw=raw: (raw, provenance))
        second, changed, _, _, _, _ = load_inputs(ROOT)
        pd.testing.assert_frame_equal(first, second)
        for name in features:
            np.testing.assert_array_equal(features[name], changed[name])
    with pytest.raises(ValueError, match='Protected'):
        run_permitted(pd.DataFrame({'sample_id': [next(iter(ids))]}), {}, roles, None, {}, {}, ROOT / '.cache/never_created')
    with pytest.raises(ValueError, match='freeze required'):
        require_frozen(ROOT, ROOT / '.cache/no_method_freeze')


def test_frozen_screening_rankings_use_prediction_information_and_never_replace_ambiguity():
    ranking = rank_candidates(['a', 'b', 'c'], mode='regression', window=[.8, 2.5], point=[1.6, 1., 3.])
    outcomes = pd.DataFrame({'canonical_id': ['a', 'a', 'b', 'c'], 'gap_eV': [1., 0., 1., 1.]})
    before = ranking.copy()
    bounds = hit_bounds(ranking, outcomes, [.8, 2.5], 2)
    assert bounds == {'selected': 2, 'pessimistic_hits': 1, 'optimistic_hits': 2, 'ambiguous_candidates': 1}
    pd.testing.assert_frame_equal(before, ranking)
    a = rank_candidates(['a', 'b', 'c'], mode='random', window=[.8, 2.5], seed=42)
    b = rank_candidates(['c', 'a', 'b'], mode='random', window=[.8, 2.5], seed=42)
    pd.testing.assert_frame_equal(a, b)
    with pytest.raises(ValueError, match='Unique'):
        rank_candidates(['a', 'a'], mode='regression', window=[.8, 2.5], point=[1., 1.])


def test_reserved_calibration_gate_runs_before_any_label_loading(monkeypatch, tmp_path):
    from bandgap_atlas import analogy_calibration

    def no_labels(*args, **kwargs):
        raise AssertionError('Reserved labels were accessed before freeze')

    monkeypatch.setattr(analogy_calibration, 'load_inputs', no_labels)
    with pytest.raises(ValueError, match='freeze required'):
        analogy_calibration.calibrate(ROOT, tmp_path)
    with pytest.raises(ValueError, match='Invalid'):
        rank_candidates(['a'], mode='uncertainty', window=[.8, 2.5], point=[1.], lower=[2.], upper=[1.])


@pytest.mark.skipif(not Path('data/processed/audited_compositions.csv').is_file(), reason='Requires a local research input or original freeze')
def test_existing_input_reconstruction_roundtrip_preserves_empty_family_tags():
    from bandgap_atlas.analogy import historical_hashes
    from bandgap_atlas.reconstruction import reconstruct

    before = historical_hashes(ROOT)
    receipt = reconstruct(ROOT)
    assert receipt['copied_ignored_paths'] == []
    assert not receipt['baseline_refit_checked']
    assert historical_hashes(ROOT) == before
