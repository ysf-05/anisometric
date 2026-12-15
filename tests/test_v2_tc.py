"""Integrity tests for the Critical-temperature study engine: label boundary, partitions, intervals, metrics."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from bandgap_atlas import v2_tc as tc

LOCAL_READY = (tc.SC / "local/roles.csv").exists() and (tc.SC / "local/features/fractions.npy").exists() and tc.RAW.exists()
needs_local = pytest.mark.skipif(not LOCAL_READY, reason="ignored local Tc inputs absent")


def _toy_units(n_systems: int = 60) -> pd.DataFrame:
    rng = np.random.default_rng(0)
    rows = []
    for s in range(n_systems):
        for c in range(int(rng.integers(1, 6))):
            rows.append({"canonical_id": f"s{s}c{c}", "chemical_system": f"S{s}", "pool": "design" if s % 4 else "confirmation"})
    return pd.DataFrame(rows)


def test_partition_refuses_outcome_columns():
    units = _toy_units().assign(Tc_K=1.0)
    with pytest.raises(ValueError, match="outcome"):
        tc.partition_manifest(units, tc.load_config())


def test_partitions_keep_systems_whole_and_pools_separate():
    units = _toy_units()
    manifest = tc.partition_manifest(units, tc.load_config())
    pool = units.set_index("canonical_id").pool
    assert (manifest[manifest.stage == "A_design"].canonical_id.map(pool) == "design").all()
    assert (manifest[manifest.stage == "B_confirmation"].canonical_id.map(pool) == "confirmation").all()
    for _, block in manifest.groupby(["stage", "repeat", "fold"]):
        assert block.groupby("chemical_system").role.nunique().max() == 1
    assert manifest.groupby(["stage", "repeat"]).ngroups == 1 + 3


def test_interval_helpers():
    y_c = np.arange(1.0, 20.0)
    lo, hi, q = tc.constant_interval(y_c, y_c + 1.0, np.array([0.5, 50.0]), 0.9)
    assert q == 1.0 and lo[0] == 0.0 and hi[1] == 51.0
    score = tc.interval_score(np.array([0.0]), np.array([1.0]), np.array([2.0]), 0.9)
    assert np.isclose(score[0], 1.0 + 20.0 * 1.0)
    lo, hi, q = tc.cqr_interval(y_c, y_c - 1, y_c + 1, np.array([3.0]), np.array([5.0]), 0.9)
    assert q == -1.0 and lo[0] == 4.0 and hi[0] == 4.0  # over-wide quantile models are shrunk


def test_point_metrics_measurement_and_noise_floor():
    meas = pd.DataFrame({"row": [0, 0, 1], "Tc_K": [10.0, 14.0, 5.0]})
    out = tc.point_metrics(np.array([12.0, 5.0]), np.array([12.0, 6.0]), np.array([0, 1]), meas)
    assert out["MAE_K"] == 0.5
    assert np.isclose(out["measurement_weighted_MAE_K"], (2 + 2 + 1) / 3)
    assert np.isclose(out["composition_balanced_measurement_MAE_K"], (0.5 * 2 + 0.5 * 2 + 1) / 2)
    assert np.isclose(out["noise_floor_measurement_MAE_K"], (2 + 2 + 0) / 3)


@needs_local
def test_design_loader_never_returns_confirmation_labels():
    data = tc.load_tc(("design",))
    assert (data.units.pool == "design").all()
    units = tc.verified_identities()
    confirmation = set(units.canonical_id[units.pool == "confirmation"])
    assert not confirmation & set(data.measurements.canonical_id)
    assert len(data.units) == 12131 and len(data.measurements) == 16868
    med = data.measurements.groupby("row").Tc_K.median()
    assert np.allclose(data.y[med.index], med.to_numpy())


@needs_local
def test_frozen_partitions_reproduce_from_identities():
    receipt = json.loads((tc.OUT / "freeze_receipt.json").read_text())
    manifest = tc.partition_manifest(tc.verified_identities(), tc.load_config())
    assert tc.manifest_sha256(manifest) == receipt["partition_manifest_canonical_sha256"]


def _load_report():
    import importlib.util

    spec = importlib.util.spec_from_file_location("tc_report", tc.ROOT / "scripts" / "v2_tc_stage_a_report.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@needs_local
def test_gate_tie_rule_applies_only_to_the_boundary_slot():
    rep = _load_report()
    names = ["O0_Tc", "A", "B", "C", "D", "E", "F"]
    deltas = {"A": -1.10, "B": -1.00, "C": -0.99, "D": -0.96, "E": -0.93, "F": -0.20}
    g = pd.DataFrame([{"candidate": n, "population": "all", "estimand": "composition_median", "delta_K": d,
                       "upper90": d + 0.1} for n, d in deltas.items()])
    costs = pd.DataFrame([{"pipeline": n, "columns": c} for n, c in
                          {"A": 274, "B": 274, "C": 274, "D": 244, "E": 210, "F": 118}.items()])
    it = pd.DataFrame([{"base": "A", "method": "U0", "level": 0.9, "population": "all", "coverage_median": 0.9, "mean_width_K": 1.0}])
    chosen, ranked, _, _ = rep.finalists(g, costs, it, names)
    # F fails the 0.25 K gate; A-C are inside the cap and stay despite being within 0.10 K of D;
    # the 4th slot goes to the simpler E (210 columns), which is within 0.10 K of D.
    assert chosen == ["A", "B", "C", "E"]
    assert "F" not in ranked.index
