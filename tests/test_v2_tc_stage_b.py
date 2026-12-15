"""Integrity tests for the Critical-temperature Stage B runner and scorer (no confirmation outcome is read)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from bandgap_atlas import v2_tc as tc


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, tc.ROOT / "scripts" / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


run = _load("tc_b_run", "v2_tc_stage_b.py")
score = _load("tc_b_score", "v2_tc_stage_b_score.py")


def _toy() -> tuple[tc.TcData, dict]:
    units = pd.DataFrame({"canonical_id": [f"c{i}" for i in range(8)], "chemical_system": [f"S{i // 2}" for i in range(8)]})
    meas = pd.DataFrame({"row": [0, 0, 1, 2, 3, 4, 5, 6, 7, 7], "Tc_K": np.arange(10.0)})
    data = tc.TcData(units=units, X={"FR": np.zeros((8, 2))}, y=np.arange(8.0) + 1, measurements=meas)
    roles = {"fit": np.array([0, 1, 2, 3]), "selection": np.array([4]), "calibration": np.array([5]), "outer_test": np.array([6, 7])}
    return data, roles


def test_unit_mask_removes_outer_labels_and_measurements():
    data, roles = _toy()
    m = run.masked(data, roles)
    assert np.isnan(m.y[roles["outer_test"]]).all() and np.isfinite(m.y[:6]).all()
    assert not set(m.measurements.row) & {6, 7}
    assert np.isfinite(data.y).all()  # the source object is not modified


def test_run_unit_refuses_unmasked_data(tmp_path):
    data, roles = _toy()
    with pytest.raises(ValueError, match="outer-test labels"):
        run.run_unit(data, roles, 0, tmp_path, lambda s: s)


@pytest.mark.skipif(not Path('results/study/tc/freeze_receipt.json').is_file(), reason='Requires a local research input or original freeze')
def test_protocol_erratum_preserves_frozen_prefix():
    assert run.protocol_prefix_sha256() == run.FROZEN_PROTOCOL_SHA256
    assert run.ERRATUM_MARKER.strip() in (tc.ROOT / tc.load_config()["protocol"]).read_text()


def test_serving_rule_prefers_simpler_unless_e1_clearly_better():
    promo = pd.DataFrame({"candidate": ["E1_Tc", "T_lgbm_D2", "T_xgb_D2", "T_lgbm_D3"], "promoted": True,
                          "delta_K": [-1.2, -1.1, -1.0, -0.9]})
    rules = pd.DataFrame({"base": ["E1_Tc", "T_lgbm_D2"], "method": "U2_learned_scale", "finalist": True, "accepted": True})
    rng = np.random.default_rng(0)
    n = 600
    y = rng.uniform(0, 100, n)
    L = pd.DataFrame({"y": y, "system": [f"S{i % 150}" for i in range(n)], "w": 1 / 3,
                      "T_lgbm_D2": y + rng.normal(0, 5, n)})
    L["E1_Tc"] = L.T_lgbm_D2  # identical errors: no advantage, so the simpler pipeline is kept
    out = score.serving(promo, rules, L, np.unique(L.system))
    assert out["recommended_point"] == "T_lgbm_D2" and out["recommended_interval"] == ["T_lgbm_D2", "U2_learned_scale"]
    L["E1_Tc"] = y + rng.normal(0, 1, n)  # clearly better
    assert score.serving(promo, rules, L, np.unique(L.system))["recommended_point"] == "E1_Tc"
    none = score.serving(promo.assign(promoted=False), rules, L, np.unique(L.system))
    assert none["recommended_point"] == "O0_Tc" and none["recommended_interval"] is None


def test_scorer_refuses_without_committed_seal(monkeypatch, tmp_path):
    monkeypatch.setattr(score, "OUT", tmp_path)
    (tmp_path / "receipt_seal.json").write_text('{"complete": true, "checkpoint_sha256": {}}')
    with pytest.raises(SystemExit, match="not committed"):
        score.verify_seal()
