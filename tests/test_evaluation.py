import numpy as np
import pandas as pd
import pytest

from bandgap_atlas.evaluation import aggregate_predictions, regression_metrics, verify_saved_metrics


def predictions():
    frame = pd.DataFrame({"canonical_id": ["a", "a", "b", "c"], "chemical_system": ["A", "A", "B", "C"],
                          "gap_eV": [0., 2., 1., 4.], "predicted_gap_eV": [1., 1., 1., 2.]})
    for k, v in {"regime": "random_composition", "fold": 0, "model": "dummy",
                 "representation": "fractions", "sensitivity": "primary"}.items():
        frame[k] = v
    frame["seen_system"] = [True, True, False, False]
    frame["unseen_element"] = [False, False, False, True]
    frame["strict_analogue"] = [True, True, False, False]
    return frame


def test_composition_balanced_regression():
    frame = predictions()
    record = regression_metrics(frame)
    composition = regression_metrics(frame, balanced=True)
    assert record["mae_eV"] == 1
    assert composition["mae_eV"] == 1
    assert record["rmse_eV"] == pytest.approx(np.sqrt(1.5))
    assert composition["rmse_eV"] == pytest.approx(np.sqrt(5 / 3))
    assert record["mean_signed_eV"] == -.5
    assert composition["mean_signed_eV"] == pytest.approx(-2 / 3)
    # Duplicating every measurement within one composition leaves balanced metrics invariant.
    expanded = pd.concat([frame, frame[frame.canonical_id == "a"]])
    for key in ("mae_eV", "rmse_eV", "r2", "mean_signed_eV", "median_ae_eV"):
        assert regression_metrics(expanded, True)[key] == pytest.approx(composition[key])


def test_subgroups_conflict_exclusion_and_saved_consistency(tmp_path):
    frame = predictions()
    excluded = frame[frame.canonical_id != "a"].copy()
    excluded["sensitivity"] = "exclude_conflicts"
    frame = pd.concat([frame, excluded], ignore_index=True)
    metrics = aggregate_predictions(frame)
    zero = metrics[(metrics.subgroup == "zero") & (metrics.weighting == "record") & (metrics.sensitivity == "primary")].iloc[0]
    assert zero.records == 1 and zero.mae_eV == 1 and np.isnan(zero.r2)
    positive = metrics[(metrics.subgroup == "positive") & (metrics.weighting == "record") & (metrics.sensitivity == "primary")].iloc[0]
    assert positive.records == 3 and positive.mae_eV == 1
    window = metrics[(metrics.subgroup == "primary_window") & (metrics.weighting == "record") & (metrics.sensitivity == "primary")].iloc[0]
    assert window.records == 2 and window.mae_eV == .5
    assert regression_metrics(excluded)["records"] == 2
    assert regression_metrics(frame.iloc[:0])["mae_eV"] is None
    frame.to_csv(tmp_path / "pred.csv", index=False)
    metrics.to_csv(tmp_path / "metrics.csv", index=False)
    verify_saved_metrics(tmp_path / "pred.csv", tmp_path / "metrics.csv")
    metrics.loc[0, "mae_eV"] = 100
    metrics.to_csv(tmp_path / "metrics.csv", index=False)
    with pytest.raises(AssertionError):
        verify_saved_metrics(tmp_path / "pred.csv", tmp_path / "metrics.csv")
