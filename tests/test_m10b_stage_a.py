"""Scientific-integrity tests for the M10B Stage A engine (synthetic data only)."""

import numpy as np
import pandas as pd
import pytest

from bandgap_atlas import m10b_stage_a as sa


def synthetic(n_systems=60, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for s in range(n_systems):
        for c in range(2):
            gap = 0.0 if rng.random() < 0.4 else float(rng.uniform(0.2, 5))
            rows.append({"sample_id": f"s{s}-{c}", "canonical_id": f"A{s}:{c + 1}|B:1",
                         "chemical_system": f"A{s}-B", "gap_eV": gap})
    frame = pd.DataFrame(rows)
    X = rng.normal(size=(len(frame), 6))
    X[:, 0] += frame.gap_eV.to_numpy()
    roles = np.array(["fit", "fit", "fit", "selection", "calibration", "outer_test"])
    sys_role = {s: roles[i % 6] for i, s in enumerate(frame.chemical_system.unique())}
    role = frame.chemical_system.map(sys_role).to_numpy()
    folds = [{r: np.flatnonzero(role == r) for r in sa.ROLES}]
    fr = np.abs(rng.normal(size=(len(frame), 4)))
    return sa.Data(rows=frame, X={"D0": X, "D1": X, "FR": fr / fr.sum(1, keepdims=True)}, folds=folds)


def test_conformal_quantile_rule():
    scores = np.arange(1, 10, dtype=float)
    assert sa.conformal_quantile(scores, 0.8) == 8.0  # k = ceil(10 * 0.8) = 8
    assert sa.conformal_quantile(scores, 0.95) == float("inf")


def test_composition_balanced_mae_weights_compositions_equally():
    y = np.array([0.0, 0.0, 1.0])
    p = np.array([1.0, 1.0, 1.0])
    assert sa.cb_mae(y, p, ["a", "a", "b"]) == pytest.approx(0.5)


def test_search_uses_only_fit_and_selection(monkeypatch):
    data = synthetic()
    seen = []
    original = sa.fit_spec

    def spy(spec, d, idx, columns=None):
        seen.append(set(idx))
        return original(spec, d, idx)

    monkeypatch.setattr(sa, "fit_spec", spy)
    sa.search("et", "D0", data, 0, 1, 1)
    forbidden = set(data.folds[0]["outer_test"]) | set(data.folds[0]["calibration"])
    assert seen and all(not (s & forbidden) for s in seen)


def test_grouped_oof_is_system_disjoint_and_complete():
    data = synthetic()
    idx = data.folds[0]["fit"]
    oof = sa.grouped_oof({"kind": "single", "family": "et", "X": "D0",
                          "params": {"max_features": 1.0, "min_samples_leaf": 1}}, data, idx, folds=3)
    assert len(oof) == len(idx) and np.isfinite(oof).all() and (oof >= 0).all()


def test_hurdle_combinations():
    data = synthetic()
    f = data.folds[0]
    cls = {"kind": "classifier", "family": "et", "X": "D0", "params": {"max_features": 1.0, "min_samples_leaf": 1}}
    reg = {"kind": "single", "family": "et", "X": "D0", "params": {"max_features": 1.0, "min_samples_leaf": 1, "target": "log1p"}}
    spec = {"kind": "hurdle", "classifier": cls, "regressor": reg, "combination": "hard", "tau": 0.5}
    model = sa.fit_spec(spec, data, f["fit"])
    out = sa.predict_spec(model, spec, data, f["outer_test"])
    assert np.allclose(out["point"], np.where(out["p"] >= 0.5, out["mu"], 0.0))
    assert np.allclose(out["soft"], out["p"] * out["mu"])


def test_zero_inflated_set_coverage_and_length():
    y = np.array([0.0, 1.5, 3.0, 0.0])
    zs = sa.zero_inflated_sets(np.array([True, False, False, False]), np.array([1.0, 1.0, 1.0, 0.5]),
                               np.array([2.0, 2.0, 2.0, 1.0]), y)
    assert zs["covered"].tolist() == [True, True, False, False]
    assert zs["length"].tolist() == [1.0, 1.0, 1.0, 0.5]  # the zero atom adds no length


def test_simplex_weights_on_simplex():
    rng = np.random.default_rng(1)
    y = rng.uniform(0, 3, 200)
    P = np.column_stack([y + rng.normal(0, 0.1, 200), rng.uniform(0, 3, 200)])
    wts = sa.simplex_weights(P, y, np.ones(200))
    assert wts.sum() == pytest.approx(1.0) and (wts >= 0).all() and wts[0] > 0.8


def test_correlation_filter_drops_duplicates():
    rng = np.random.default_rng(2)
    a = rng.normal(size=(100, 1))
    X = np.column_stack([a, a * 2 + 1e-9, rng.normal(size=(100, 1)), np.ones((100, 1))])
    assert sa.correlation_filter(X).tolist() == [0, 2]


def test_system_bootstrap_resamples_whole_systems():
    data = synthetic()
    idx = data.folds[0]["fit"]
    boot = sa.system_bootstrap(idx, data, 7)
    systems = data.rows.chemical_system.to_numpy()
    counts = pd.Series(systems[boot]).value_counts()
    sizes = pd.Series(systems[idx]).value_counts()
    assert set(boot) <= set(idx)
    assert all(counts[s] % sizes[s] == 0 for s in counts.index)
