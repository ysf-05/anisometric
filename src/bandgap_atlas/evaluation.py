"""Metrics are computed solely from persisted, traceable development predictions."""

import numpy as np
import pandas as pd
from sklearn.metrics import median_absolute_error


def regression_metrics(frame: pd.DataFrame, balanced: bool = False) -> dict:
    n = len(frame)
    result = {"records": n, "compositions": int(frame.canonical_id.nunique()),
              "systems": int(frame.chemical_system.nunique())}
    if not n:
        return {**result, **dict.fromkeys(["mae_eV", "rmse_eV", "r2", "median_ae_eV",
                                         "mean_signed_eV", "overprediction_fraction", "underprediction_fraction"])}
    y = frame.gap_eV.to_numpy(float)
    p = frame.predicted_gap_eV.to_numpy(float)
    if not np.isfinite(y).all() or not np.isfinite(p).all():
        raise ValueError("Nonfinite targets or predictions")
    weights = (1 / frame.groupby("canonical_id").canonical_id.transform("size").to_numpy()
               if balanced else np.ones(n))
    error = p - y
    avg = lambda x: float(np.average(x, weights=weights))  # noqa: E731
    denominator = avg((y - avg(y)) ** 2)
    return {**result, "mae_eV": avg(np.abs(error)), "rmse_eV": avg(error**2) ** 0.5,
            "r2": 1 - avg(error**2) / denominator if n >= 2 and denominator > 0 else None,
            "median_ae_eV": float(median_absolute_error(y, p, sample_weight=weights if balanced else None)),
            "mean_signed_eV": avg(error), "overprediction_fraction": avg(error > 0),
            "underprediction_fraction": avg(error < 0)}


KEYS = ["regime", "fold", "model", "representation", "sensitivity"]


def aggregate_predictions(predictions: pd.DataFrame) -> pd.DataFrame:
    results = []
    for keys, block in predictions.groupby(KEYS, sort=True):
        subgroups = {"all": np.ones(len(block), dtype=bool), "zero": block.gap_eV == 0,
                    "positive": block.gap_eV > 0, "primary_window": block.gap_eV.between(0.8, 2.5),
                    "seen_system": block.seen_system.astype(bool),
                    "unseen_system_familiar_elements": ~block.seen_system.astype(bool) & ~block.unseen_element.astype(bool),
                    "unseen_element": block.unseen_element.astype(bool),
                    "strict_analogue": block.strict_analogue.astype(bool),
                    "no_strict_analogue": ~block.strict_analogue.astype(bool)}
        for subgroup, mask in subgroups.items():
            for balanced in (False, True):
                results.append({**dict(zip(KEYS, keys, strict=True)), "partition": "development",
                                "subgroup": subgroup, "weighting": "composition" if balanced else "record",
                                **regression_metrics(block.loc[mask], balanced)})
    return pd.DataFrame(results)


def validate_predictions(predictions: pd.DataFrame, roles: pd.DataFrame) -> None:
    if set(predictions.partition) != {"development"}:
        raise ValueError("Only development predictions are authorised in Milestone 2")
    if predictions.duplicated([*KEYS, "sample_id"]).any():
        raise ValueError("Duplicate prediction lineage")
    expected = roles.rename(columns={"role": "expected_role"})
    joined = predictions.merge(expected[["sample_id", "regime", "fold", "expected_role"]],
                               on=["sample_id", "regime", "fold"], how="left", validate="many_to_one")
    if not joined.expected_role.eq("development").all():
        raise ValueError("Prediction for a forbidden or unknown partition")
    if (predictions.predicted_gap_eV < 0).any():
        raise ValueError("Nonnegative prediction policy violated")
    np.testing.assert_allclose(predictions.signed_error_eV,
                               predictions.predicted_gap_eV - predictions.gap_eV, rtol=0, atol=1e-12)
    np.testing.assert_allclose(predictions.absolute_error_eV, predictions.signed_error_eV.abs(), rtol=0, atol=1e-12)


def verify_saved_metrics(predictions_path, metrics_path) -> None:
    recomputed = aggregate_predictions(pd.read_csv(predictions_path))
    saved = pd.read_csv(metrics_path)
    pd.testing.assert_frame_equal(recomputed, saved, check_exact=False, rtol=1e-12, atol=1e-12)
