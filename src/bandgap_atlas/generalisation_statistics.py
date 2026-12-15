"""Evaluation-population block resampling; conditional on already fitted models."""

import numpy as np
import pandas as pd

from .evaluation import regression_metrics
from .generalisation_design import assert_pair_population

ERROR_METRICS = ["mae_eV", "rmse_eV", "r2", "median_ae_eV", "mean_signed_eV",
                 "overprediction_fraction", "underprediction_fraction", "p90_ae_eV", "p95_ae_eV",
                 "p99_ae_eV", "max_ae_eV", "top_1pct_absolute_error_share", "mae_without_top_1pct_eV"]


def metrics(predictions: pd.DataFrame) -> pd.DataFrame:
    output = []
    for experiment, block in predictions.groupby("experiment", sort=True):
        masks = {"all": np.ones(len(block), dtype=bool), "zero": block.gap_eV == 0,
                 "positive": block.gap_eV > 0, "primary_window": block.gap_eV.between(.8, 2.5),
                 "seen_system": block.seen_system, "unseen_system": ~block.seen_system,
                 "strict_analogue": block.strict_analogue, "no_strict_analogue": ~block.strict_analogue}
        for subgroup, mask in masks.items():
            part = block.loc[mask]
            for balanced in (False, True):
                values = regression_metrics(part, balanced)
                if len(part):
                    # Tail diagnostics are record-level, repeated only in record-weighted rows.
                    e = np.sort(np.abs(part.predicted_gap_eV - part.gap_eV))
                    n_tail = max(1, int(np.ceil(.01 * len(e))))
                    if not balanced:
                        values.update({"p90_ae_eV": float(np.quantile(e, .9)),
                                       "p95_ae_eV": float(np.quantile(e, .95)),
                                       "p99_ae_eV": float(np.quantile(e, .99)), "max_ae_eV": float(e[-1]),
                                       "top_1pct_absolute_error_share": float(e[-n_tail:].sum() / e.sum()) if e.sum() else 0.,
                                       "mae_without_top_1pct_eV": float(e[:-n_tail].mean()) if len(e) > n_tail else None})
                output.append({"experiment": experiment, "family": block.family.iloc[0],
                               "regime": block.regime.iloc[0], "variant": block.variant.iloc[0],
                               "representation": block.representation.iloc[0], "subgroup": subgroup,
                               "weighting": "composition" if balanced else "record", **values})
    return pd.DataFrame(output)


def paired_bootstrap(a: pd.DataFrame, b: pd.DataFrame, seed: int, replicates: int,
                     balanced: bool = False) -> dict:
    """Return B-A MAE change; sample complete systems with equal block probability."""
    assert_pair_population(a, b)
    a = a.sort_values("sample_id").reset_index(drop=True)
    b = b.sort_values("sample_id").reset_index(drop=True)
    ea = np.abs(a.predicted_gap_eV.to_numpy() - a.gap_eV.to_numpy())
    eb = np.abs(b.predicted_gap_eV.to_numpy() - b.gap_eV.to_numpy())
    weights = (1 / a.groupby("canonical_id").canonical_id.transform("size").to_numpy()
               if balanced else np.ones(len(a)))
    units = pd.DataFrame({"system": a.chemical_system, "a": ea * weights,
                          "b": eb * weights, "weight": weights}).groupby("system", sort=True).sum()
    n = len(units)
    result = {"records": len(a), "compositions": a.canonical_id.nunique(), "systems": n,
              "seed": seed, "replicates": replicates, "weighting": "composition" if balanced else "record"}
    if len(a) < 10 or n < 2:
        return {**result, **dict.fromkeys(["delta_mae_eV", "relative_delta_pct", "ci_low_eV", "ci_high_eV",
                                          "relative_ci_low_pct", "relative_ci_high_pct"])}
    mean_a, mean_b = np.average(ea, weights=weights), np.average(eb, weights=weights)
    rng = np.random.default_rng(seed)
    sums = units[["a", "b", "weight"]].to_numpy()
    # Batches limit memory while preserving the exact predetermined RNG stream.
    delta, relative = [], []
    for start in range(0, replicates, 100):
        draw = rng.integers(n, size=(min(100, replicates - start), n))
        totals = sums[draw].sum(axis=1)
        delta.extend((totals[:, 1] - totals[:, 0]) / totals[:, 2])
        relative.extend(np.divide(100 * (totals[:, 1] - totals[:, 0]), totals[:, 0],
                                  out=np.full(len(totals), np.nan), where=totals[:, 0] > 0))
    lo, hi = np.quantile(delta, [.025, .975])
    finite = np.asarray(relative)[np.isfinite(relative)]
    rlo, rhi = np.quantile(finite, [.025, .975]) if len(finite) else (None, None)
    return {**result, "delta_mae_eV": float(mean_b - mean_a),
            "relative_delta_pct": float(100 * (mean_b / mean_a - 1)) if mean_a else None,
            "ci_low_eV": float(lo), "ci_high_eV": float(hi),
            "relative_ci_low_pct": float(rlo) if rlo is not None else None,
            "relative_ci_high_pct": float(rhi) if rhi is not None else None}


def shareable(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.copy()
    if "records" in frame:
        small = frame.records < 10
        for column in ERROR_METRICS + ["spearman", "distance_mean", "distance_median", "distance_min", "distance_max", "record_mae_eV", "random_mean_eV", "random_low_eV", "random_high_eV", "threshold"]:
            if column in frame:
                frame.loc[small, column] = np.nan
    return frame
