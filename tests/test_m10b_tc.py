"""Integrity tests for the M10B-Tc engine: label boundary, partitions, intervals, metrics."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from bandgap_atlas import m10b_tc as tc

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
