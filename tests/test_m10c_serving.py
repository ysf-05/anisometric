"""M10C.1 serving construction: the four protocol corrections, role integrity and the native runtime.

All tests use synthetic data; no restricted record or label is read.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from bandgap_atlas import m10b_stage_a as sa
from bandgap_atlas import m10b_stage_b as sb
from bandgap_atlas import m10c_serving as sv
from bandgap_atlas import v2_runtime as rt

CFG = sv.load_config()


def _toy_band_gap(n_comp: int = 60, seed: int = 0) -> sa.Data:
    rng = np.random.default_rng(seed)
    comp = np.repeat(np.arange(n_comp), 2)[: int(n_comp * 1.5)]
    rows = pd.DataFrame({"canonical_id": [f"c{c}" for c in comp], "chemical_system": [f"S{c // 3}" for c in comp]})
    x = rng.normal(size=(n_comp, 6))[comp]
    x[rng.random(x.shape) < 0.05] = np.nan
    y = np.maximum(np.nan_to_num(x[:, 0]) + rng.normal(0, 0.3, len(comp)), 0)
    y[comp % 4 == 0] = 0.0
    rows["gap_eV"] = y
    return sa.Data(rows=rows, X={"D2": np.nan_to_num(x, nan=0.0) + 0 * x}, folds=[])


# ------------------------------------------------ correction 1: band-gap search
def test_band_gap_members_use_ordinary_regression_search_and_seed():
    for member in CFG["band_gap"]["members"]:
        assert member["positive"] is False
    for xname in ("D2", "D3"):
        configs = sa.sample_configs("lgbm", 40, sb.seed_for(0, "lgbm", xname))
        assert all("target" not in c for c in configs)  # raw target as evaluated
        positive = sa.sample_configs("lgbm", 40, sb.seed_for(0, "lgbm", xname, positive=True), positive=True)
        assert any("target" in c for c in positive)  # what the draft would have done


def test_band_gap_search_keeps_zero_labels(monkeypatch):
    data = _toy_band_gap()
    roles = sv.serving_roles(data.rows[["canonical_id", "chemical_system"]], {"fit": 0.65, "selection": 0.15, "calibration": 0.2}, 1)
    masked = sv.mask_band_gap(data, roles)
    seen = {}

    def fake_search(family, X, d, fold, n, seed, columns=None, task="reg", positive=False, timer=None):
        seen.setdefault("positive", []).append(positive)
        seen.setdefault("seed", []).append(seed)
        return {"kind": "single", "family": family, "X": X, "params": {"n_estimators": 5, "num_leaves": 4,
                                                                         "min_child_samples": 2}, "columns": columns}, []

    monkeypatch.setattr(sa, "search", fake_search)
    built = sv.band_gap_search(masked, CFG)
    assert seen["positive"] == [False, False]
    assert seen["seed"] == [sb.seed_for(0, "lgbm", "D3"), sb.seed_for(0, "lgbm", "D2")]
    for m in built["members"].values():
        assert m["zero_rows_in_fit"] > 0
        assert m["fit_rows"] == len(roles["fit"]) + len(roles["selection"])  # R1(a)


def test_band_gap_search_refuses_calibration_labels():
    data = _toy_band_gap()
    roles = sv.serving_roles(data.rows[["canonical_id", "chemical_system"]], {"fit": 0.65, "selection": 0.15, "calibration": 0.2}, 1)
    leaky = sa.Data(rows=data.rows, X=data.X, folds=[roles])
    with pytest.raises(ValueError, match="calibration labels"):
        sv.band_gap_search(leaky, CFG)


# ------------------------------------------------ correction 2: preprocessing
def test_native_export_reproduces_evaluated_pipeline(tmp_path):
    rng = np.random.default_rng(3)
    x = rng.normal(size=(300, 8))
    x[rng.random(x.shape) < 0.1] = np.nan
    x[:, 5] = np.nan  # an empty column: keep_empty_features
    y = np.nan_to_num(x[:, 0]) * 2 + rng.normal(0, 0.1, 300)
    cols = np.array([0, 2, 3, 5, 7])
    for target in ("raw", "log1p"):
        params = {"n_estimators": 30, "num_leaves": 7, "min_child_samples": 5, "objective": "huber"}
        if target == "log1p":
            params["target"] = "log1p"
        pipe = sa.make_learner("lgbm", params)
        assert [s for s, _ in pipe.steps] == ["imputer", "model"]
        pipe.fit(x[:, cols], np.log1p(np.abs(y)) if target == "log1p" else y)
        spec = sv.export_pipeline(pipe, cols, 8, target, tmp_path, f"m_{target}.txt")
        assert spec["imputer"]["add_indicator"] and len(spec["imputer"]["indicator_features"]) > 0
        native = rt.NativeLGBM(tmp_path, spec)
        expected = np.asarray(pipe.predict(x[:, cols]), float)
        expected = np.maximum(np.expm1(expected) if target == "log1p" else expected, 0)
        np.testing.assert_allclose(native.predict(x), expected, atol=1e-9)
        np.testing.assert_allclose(native.transform(x), pipe.named_steps["imputer"].transform(x[:, cols]), atol=0)


def test_native_model_rejects_unsupported_preprocessing(tmp_path):
    spec = {"file": "m.txt", "columns": [0], "target": "raw",
            "imputer": {"strategy": "mean", "add_indicator": True, "keep_empty_features": True,
                        "statistics": [0.0], "indicator_features": []}}
    with pytest.raises(rt.BundleError, match="preprocessing"):
        rt.NativeLGBM(tmp_path, spec)


# ------------------------------------------------ correction 3: E1a clipping order
def test_e1a_averages_individually_clipped_members():
    a, b = np.array([-0.4, 1.0]), np.array([0.2, 3.0])
    point = sv.e1a_point([a, b])
    np.testing.assert_allclose(point, [0.1, 2.0])           # (0 + 0.2) / 2
    assert not np.isclose(point[0], max((a[0] + b[0]) / 2, 0))  # clip-after-mean would give 0


# ------------------------------------------------ correction 4: U4 composition maximum
def test_u4_uses_composition_maximum_and_unique_counts():
    canon = np.array(["a", "a", "a", "b", "c", "d", "e", "f"])
    y = np.array([0.0, 0.0, 2.0, 0.0, 1.0, 1.5, 2.0, 3.0])        # 'a' has conflicting duplicates
    p = np.array([0.05, 0.05, 0.05, 0.05, 1.0, 1.4, 2.2, 2.9])
    out = sv.u4_calibrate(canon, y, p, [0.5])
    g = out["groups"]
    assert g["predicted_zero"] == {"records": 4, "unique_compositions": 2, "compositions_with_conflicting_records": 1}
    assert g["predicted_positive"]["unique_compositions"] == 4
    # zero group scores: a -> max(.05,.05,1.95)=1.95, b -> .05; k = ceil(3 * .5) = 2 -> 1.95
    assert out["levels"]["0.5"]["predicted_zero"] == pytest.approx(1.95)
    # treating records as independent would give the 2nd of [.05,.05,.05,1.95] at k=ceil(5*.5)=3 -> .05
    records = np.sort(np.abs(y[:4] - p[:4]))
    assert records[int(np.ceil(5 * 0.5)) - 1] == pytest.approx(0.05)


def test_runtime_mondrian_bounds_follow_served_point():
    lo, hi = rt.mondrian_bounds(np.array([0.05, 1.0]), {"predicted_zero": 0.06, "predicted_positive": 1.2}, 0.1)
    np.testing.assert_allclose(lo, [0.0, 0.0])
    np.testing.assert_allclose(hi, [0.11, 2.2])


# ------------------------------------------------ roles and bundle integrity
def test_serving_roles_keep_systems_together_and_refuse_labels():
    data = _toy_band_gap()
    roles = sv.serving_roles(data.rows[["canonical_id", "chemical_system"]], {"fit": 0.65, "selection": 0.15, "calibration": 0.2}, 7)
    for r1 in roles:
        for r2 in roles:
            if r1 < r2:
                s1 = set(data.rows.chemical_system.to_numpy()[roles[r1]])
                assert not s1 & set(data.rows.chemical_system.to_numpy()[roles[r2]])
    with pytest.raises(ValueError, match="outcome"):
        sv.serving_roles(data.rows, {"fit": 0.65, "selection": 0.15, "calibration": 0.2}, 7)


def test_bundle_refuses_untrusted_manifest_and_tampered_files(tmp_path):
    (tmp_path / "x.json").write_text("{}")
    manifest = {"schema_version": rt.SCHEMA_VERSION, "runtime_versions": {}, "properties": {},
                "files_sha256": {"x.json": rt.sha256(tmp_path / "x.json")}}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    good = rt.sha256(tmp_path / "manifest.json")
    rt.BundleV2(tmp_path, good)
    with pytest.raises(rt.BundleError, match="trusted"):
        rt.BundleV2(tmp_path, "0" * 64)
    (tmp_path / "x.json").write_text("{ }")
    with pytest.raises(rt.BundleError, match="verification"):
        rt.BundleV2(tmp_path, good)
    (tmp_path / "evil.pkl").write_bytes(b"x")
    manifest["files_sha256"] = {"evil.pkl": rt.sha256(tmp_path / "evil.pkl")}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(rt.BundleError, match="verification"):
        rt.BundleV2(tmp_path, rt.sha256(tmp_path / "manifest.json"))


def test_config_records_decisions_and_no_tc_interval():
    assert CFG["tc"]["interval"] is None
    assert CFG["roles"]["fractions"]["calibration"] == 0.2
    assert CFG["band_gap"]["interval"]["min_unique_compositions_per_group"] == 30
