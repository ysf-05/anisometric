"""Scientific-integrity tests for the M10B Stage B engine (synthetic data only)."""

import numpy as np
import pandas as pd
import pytest

from bandgap_atlas import m10b_stage_a as sa
from bandgap_atlas import m10b_stage_b as sb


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
    folds = {r: np.flatnonzero(role == r) for r in sa.ROLES}
    fr = np.abs(rng.normal(size=(len(frame), 4)))
    data = sa.Data(rows=frame, X={"D0": X, "D1": X, "D2": X, "FR": fr / fr.sum(1, keepdims=True)}, folds=[])
    return data, folds


def test_unit_data_masks_every_label_outside_inner_roles():
    data, roles = synthetic()
    u = sb.unit_data(data, roles)
    y = u.rows.gap_eV.to_numpy()
    assert np.isnan(y[roles["outer_test"]]).all()
    inner = np.concatenate([roles[r] for r in sb.INNER])
    assert np.isfinite(y[inner]).all()
    assert np.isfinite(data.rows.gap_eV).all()  # the base data is not modified


def test_procedures_never_read_outer_labels():
    data, roles = synthetic()
    u = sb.unit_data(data, roles)
    # NaN outer labels would propagate into any fit or selection that touched them
    z = sb.run_z1(u, 0, family="lgbm")
    assert np.isfinite(z["preds"]["outer_test"]["point"]).all()


def test_check_roles_rejects_split_composition_and_system():
    data, roles = synthetic()
    bad = {k: v.copy() for k, v in roles.items()}
    moved = roles["fit"][0]
    bad["selection"] = np.append(bad["selection"], moved)
    bad["fit"] = bad["fit"][1:]
    with pytest.raises(ValueError):
        sb.check_roles(bad, data.rows)


def test_seed_rule_matches_stage_a():
    assert sb.seed_for(0, "lgbm", "D2") == 20261215 + 10 + 2
    assert sb.seed_for(3, "lgbm", "D0", "cls") == 20261215 + 3000 + 10 + 100
    assert sb.seed_for(4, "lgbm", "D0", positive=True) == 20261215 + 4000 + 10 + 200


def test_checkpoint_binding_refuses_other_configuration(tmp_path):
    path = tmp_path / "step.pkl"
    good = sb.binding({"a": "1"}, {"c": "2"}, "m", "B_r0_f0", "o0")
    sb.save_step(path, {"seconds": 1.0}, good)
    assert sb.load_step(path, good) == {"seconds": 1.0}
    other = sb.binding({"a": "changed"}, {"c": "2"}, "m", "B_r0_f0", "o0")
    with pytest.raises(ValueError):
        sb.load_step(path, other)


def test_repeat_averaged_composition_balanced_aggregation():
    # 2 repeats; composition "a" has two records (weight 1/2 each), "b" one record
    canonical = np.array(["a", "a", "b"] * 2)
    systems = np.array(["s1", "s1", "s2"] * 2)
    w = sb.composition_weights(canonical[:3])
    weight = np.tile(w, 2) / 2
    ae_ref = np.array([1.0, 3.0, 2.0, 1.0, 3.0, 4.0])
    ae_new = np.zeros(6)
    res = sb.paired_bootstrap({"ref": ae_ref, "new": ae_new}, "ref", np.ones(6), weight, systems,
                              np.array(["s1", "s2"]), 50, 1)
    # repeat-averaged per composition: a -> 2.0, b -> 3.0; composition-balanced mean = 2.5
    assert res["new"]["delta"] == pytest.approx(-2.5)


def test_window_mask_varying_by_repeat_pools_repeat_record_pairs():
    systems = np.array(["s1", "s2", "s1", "s2"])  # compositions a, b in repeats 1 and 2
    weight = np.full(4, 0.5)
    mask = np.array([1, 0, 1, 1], dtype=float)  # "b" in O0's window in repeat 2 only
    ae = {"ref": np.array([1.0, 9.0, 1.0, 4.0]), "new": np.zeros(4)}
    res = sb.paired_bootstrap(ae, "ref", mask, weight, systems, np.array(["s1", "s2"]), 20, 1)
    # weighted mean over in-window (repeat, record) pairs: (0.5*1 + 0.5*1 + 0.5*4) / 1.5 = 2.0
    assert res["new"]["delta"] == pytest.approx(-2.0)


def test_bootstrap_shares_draws_and_resamples_systems():
    rng = np.random.default_rng(3)
    systems = np.repeat([f"s{i}" for i in range(30)], 3)
    values = {"ref": rng.uniform(0, 1, 90), "a": rng.uniform(0, 1, 90)}
    values["b"] = values["a"].copy()
    res = sb.paired_bootstrap(values, "ref", np.ones(90), np.ones(90), systems, np.unique(systems), 200, 5)
    assert np.allclose(res["a"]["replicates"], res["b"]["replicates"])  # common random numbers
    assert res["a"]["replicates"].std() > 0


def test_holm_step_down():
    rng = np.random.default_rng(0)
    reps = {"strong": rng.normal(-0.10, 0.01, 2000), "weak": rng.normal(-0.004, 0.003, 2000),
            "null": rng.normal(0.0, 0.01, 2000)}
    deltas = {k: float(v.mean()) for k, v in reps.items()}
    frame = sb.holm_upper(reps, deltas).set_index("candidate")
    assert frame.loc["strong", "holm_pass"] and frame.loc["strong", "holm_rank"] == 1
    assert frame.loc["strong", "holm_quantile_level"] == pytest.approx(1 - 0.025 / 3)
    assert not frame.loc["null", "holm_pass"]
    # a finalist cannot pass after a better-ranked failure
    order = frame.sort_values("holm_rank").holm_pass.tolist()
    assert order == sorted(order, reverse=True)


def test_interval_helpers_match_stage_a_rules():
    canonical = np.array(["a", "b", "c", "d"])
    y = np.array([0.0, 1.0, 2.0, 3.0])
    pc = np.array([0.0, 1.5, 2.0, 2.0])
    pt = np.array([0.05, 1.0])
    lo, hi, q = sb.constant_interval(canonical, y, pc, pt, 0.5)
    assert q == 0.5 and lo.tolist() == [0.0, 0.5] and hi.tolist() == [0.55, 1.5]
    lo, hi, qs = sb.mondrian_interval(canonical, y, pc, pt, 0.9)
    assert qs["predicted_zero"] == float("inf")  # one zero-group calibration score: k > n


# ------------------------------------------------------------- end-to-end scoring on synthetic units
def _report_module():
    import importlib.util

    spec = importlib.util.spec_from_file_location("m10b_stage_b_report", sa.ROOT / "scripts/m10b_stage_b_report.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _synthetic_stage_b(tmp_path, rng):
    import json

    n_sys = 60
    rows = []
    for s in range(n_sys):
        for c in range(2):
            gap = 0.0 if rng.random() < 0.4 else float(rng.uniform(0.2, 5))
            els = ["O", "Cu"] if s % 3 == 0 else (["S", "Ga"] if s % 3 == 1 else ["Cl", "Na", "K"])
            rows.append({"sample_id": f"e{s}-{c}", "canonical_id": f"X{s}:{c + 1}", "chemical_system": f"X{s}",
                         "gap_eV": gap, "n_elements": len(els), "elements": json.dumps(els)})
    rows = pd.DataFrame(rows)
    y = rows.gap_eV.to_numpy()
    local, out = tmp_path / "local", tmp_path / "out"
    ledger = {}
    for r in range(3):
        for f in range(5):
            idx = np.flatnonzero(np.arange(len(rows)) // 2 % 5 == (f + r) % 5)
            yt = y[idx]

            def pr(noise, _idx=idx, _yt=yt):
                return {"idx": _idx, "point": np.maximum(_yt + rng.normal(0, noise, len(_idx)), 0)}

            ivs = {}
            for base, method, width in (("O0", "U0_constant", 1.0), ("E1a_mean", "U0_constant", 0.8),
                                        ("E1a_mean", "U2_learned_scale", 0.7), ("E1a_mean", "U4_mondrian_zero", 0.75)):
                for level in sb.LEVELS:
                    ivs[(base, method, level)] = {"lo": np.maximum(yt - width * level, 0), "hi": yt + width * level}
            o0s = pr(0.55)
            o0s["strict_residual"] = np.where(rng.random(len(idx)) < 0.3, 0.1, np.nan)
            z = pr(0.5)
            z["soft"] = z["point"]
            steps = {
                "geometry": {"outer_idx": idx, "nearest_fraction_l1": rng.uniform(0, 1, len(idx))},
                "o0": {"O0": {"preds": {"outer_test": pr(0.6)}}, "O0S": {"preds": {"outer_test": o0s}},
                       "intervals": {k: v for k, v in ivs.items() if k[0] == "O0"}, "seconds": 1.0},
                "f1_D3": {"spec": {"columns": np.arange(5)}, "preds": {"outer_test": pr(0.3)}, "seconds": 1.0},
                "f1_D2": {"spec": {"columns": None}, "preds": {"outer_test": pr(0.3)}, "seconds": 1.0},
                "e1a": {"E1a_mean": {"preds": {"outer_test": pr(0.25)}},
                        "A1_E1a_mean": {"spec": {"alpha": 0.25}, "preds": {"outer_test": pr(0.25)}},
                        "intervals": {k: v for k, v in ivs.items() if k[0] == "E1a_mean"}, "seconds": 1.0},
                "z1": {"spec": {"combination": "hard", "tau": 0.5}, "preds": {"outer_test": z}, "seconds": 1.0},
                "e1b_stack": {"spec": {"expert_names": ["a", "b"], "weights": [0.5, 0.5]},
                              "preds": {"outer_test": pr(0.58)}, "seconds": 1.0},
            }
            for name, body in steps.items():
                path = local / "units" / f"B_r{r}_f{f}" / f"{name}.pkl"
                ledger[str(path.relative_to(local))] = sb.save_step(path, body, "test")
    out.mkdir(parents=True)
    (out / "receipt_seal.json").write_text(json.dumps({"prediction_sha256": ledger}))
    return rows, local, out


def test_scoring_pipeline_end_to_end_on_synthetic_units(tmp_path, monkeypatch):
    rng = np.random.default_rng(7)
    rows, local, out = _synthetic_stage_b(tmp_path, rng)
    report = _report_module()
    monkeypatch.setattr(report, "LOCAL", local)
    monkeypatch.setattr(report, "OUT", out)
    monkeypatch.setattr(report, "FIG", out / "figures")
    monkeypatch.setattr(report, "load_rows", lambda: rows)
    monkeypatch.setattr(report, "B", 200)
    report.build()
    promo = pd.read_csv(out / "promotion_point.csv").set_index("candidate")
    assert set(promo.index) == set(report.FINALISTS)
    assert promo.loc["E1a_mean", "delta_all"] < 0 and promo.loc["E1a_mean", "promoted"]
    assert not promo.loc["E1b_stack", "promoted"]  # 0.58 vs 0.60 noise: below the 0.010 eV threshold or not significant
    intervals = pd.read_csv(out / "promotion_interval.csv")
    assert len(intervals) == 3
    metrics = pd.read_csv(out / "point_metrics.csv")
    window = metrics[(metrics.candidate == "O0") & (metrics.population == "O0_predicted_window_fixed")]
    assert window.n_records_per_repeat.iloc[0] > 0


def test_scoring_refuses_tampered_predictions(tmp_path, monkeypatch):
    rng = np.random.default_rng(8)
    rows, local, out = _synthetic_stage_b(tmp_path, rng)
    target = local / "units" / "B_r0_f0" / "o0.pkl"
    target.write_bytes(target.read_bytes() + b"x")
    report = _report_module()
    monkeypatch.setattr(report, "LOCAL", local)
    monkeypatch.setattr(report, "OUT", out)
    monkeypatch.setattr(report, "load_rows", lambda: rows)
    with pytest.raises(ValueError, match="Sealed prediction file changed"):
        report.build()


def _load_script(name):
    import importlib.util

    spec = importlib.util.spec_from_file_location(name, sa.ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_secondary_scoring_refuses_tampered_checkpoint(tmp_path, monkeypatch):
    sec = _load_script("m10b_stage_b_secondary")
    local, out = tmp_path / "secondary", tmp_path / "out"
    (local / "H_anchor").mkdir(parents=True)
    out.mkdir()
    (local / "H_anchor" / "o0.pkl").write_bytes(b"sealed")
    monkeypatch.setattr(sec, "LOCAL", local)
    monkeypatch.setattr(sec, "OUT", out)
    sec.seal()
    (local / "H_anchor" / "o0.pkl").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Sealed secondary file changed"):
        sec.score()


def test_clipped_interval_zero_inclusion_equals_zero_label_coverage():
    rng = np.random.default_rng(3)
    centre = rng.uniform(0, 3, 400)
    y = np.where(rng.random(400) < 0.5, 0.0, rng.uniform(0.1, 4, 400))
    lo, hi, _ = sb.constant_interval(np.array([f"c{i}" for i in range(400)]), y, centre, centre, 0.9)
    zero_in = lo <= 0.0
    covered = (y >= lo) & (y <= hi)
    assert np.array_equal(zero_in[y == 0], covered[y == 0])
    assert np.all(lo >= 0.0)
