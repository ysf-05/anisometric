"""Held-out evaluation of the calculated-property models and of stability built on them.

    python -m anisometric_atlas.evaluate calculated
    python -m anisometric_atlas.evaluate stability

Everything written to ``results/atlas`` is an aggregate. Per-composition values stay in ``local``.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor

import lightgbm as lgb
import numpy as np
import pandas as pd

from .data import LOCAL, ROOT
from .folds import out_of_fold
from .hull import Hull
from .train_calculated import TARGETS, load, target

OUT = ROOT / "results/atlas"
LEVELS = (0.8, 0.9, 0.95)
SCALE_PARAMS = {"objective": "l1", "num_leaves": 31, "learning_rate": 0.05, "min_child_samples": 40, "feature_fraction": 0.3,
                "bagging_fraction": 0.7, "bagging_freq": 1, "verbosity": -1, "num_threads": 2, "seed": 11}
SCALE_ROUNDS = 200
FLOOR = {"e_form": 0.01, "pbe_gap": 0.02, "log_bulk_modulus": 0.01, "log_shear_modulus": 0.01}
UNITS = {"e_form": "eV/atom", "pbe_gap": "eV", "log_bulk_modulus": "log10 GPa", "log_shear_modulus": "log10 GPa"}


def clip(name: str, value: np.ndarray) -> np.ndarray:
    return np.maximum(value, 0.0) if name == "pbe_gap" else value


def point_models(name: str, folds: np.ndarray) -> dict[str, np.ndarray]:
    out = {}
    for family in ("lgbm", "net"):
        path = LOCAL / f"{family}_{name}_members.npy"
        if path.exists():
            out[family] = clip(name, out_of_fold(np.load(path).astype(float), folds))
    if len(out) == 2:
        out["mean"] = (out["lgbm"] + out["net"]) / 2
    return out


def baselines(name: str, y: np.ndarray, x: np.ndarray, folds: np.ndarray) -> dict[str, np.ndarray]:
    """Median guess, elements-only ridge regression and the nearest known composition."""
    from sklearn.linear_model import Ridge
    from sklearn.neighbors import NearestNeighbors

    fractions, known = x[:, -118:], np.isfinite(y)
    out = {k: np.full(len(y), np.nan) for k in ("median", "elements", "nearest")}
    for k in range(5):
        fit, test = known & (folds != k), known & (folds == k)
        out["median"][test] = np.median(y[fit])
        out["elements"][test] = Ridge(alpha=1.0).fit(fractions[fit], y[fit]).predict(fractions[test])
        nearest = NearestNeighbors(n_neighbors=1, metric="manhattan", n_jobs=2).fit(fractions[fit].astype(np.float32))
        out["nearest"][test] = y[fit][nearest.kneighbors(fractions[test].astype(np.float32), return_distance=False)[:, 0]]
    return {k: clip(name, v) for k, v in out.items()}


def conformal(scores: np.ndarray, level: float) -> float:
    scores = np.sort(scores)
    return float(scores[min(len(scores), int(np.ceil((len(scores) + 1) * level))) - 1])


def error_scale(name: str, x: np.ndarray, residual: np.ndarray, folds: np.ndarray) -> np.ndarray:
    """Cross-fitted typical error: each row's scale comes from a model that never saw its system."""
    known, scale = np.isfinite(residual), np.full(len(residual), np.nan)
    for k in range(5):
        fit = known & (folds != k)
        model = lgb.train(SCALE_PARAMS, lgb.Dataset(x[fit], residual[fit]), SCALE_ROUNDS)
        test = known & (folds == k)
        scale[test] = model.predict(x[test])
    return np.maximum(scale, FLOOR[name])


def calculated() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    mp, x, _, folds = load()
    points, intervals, sizes = [], [], []
    for name in TARGETS:
        if not (LOCAL / f"lgbm_{name}_members.npy").exists():
            continue
        y = target(mp, name)
        known = np.isfinite(y)
        predictions = baselines(name, y, x, folds) | point_models(name, folds)
        for model, p in predictions.items():
            e = p[known] - y[known]
            row = {"property": name, "model": model, "compositions": int(known.sum()), "mae": np.abs(e).mean(), "rmse": np.sqrt((e**2).mean()),
                   "bias": e.mean(), "r2": 1 - (e**2).sum() / ((y[known] - y[known].mean()) ** 2).sum(), "units": UNITS[name]}
            per_fold = [np.abs((p - y)[known & (folds == k)]).mean() for k in range(5)]
            row |= {"fold_mae_min": min(per_fold), "fold_mae_max": max(per_fold)}
            if name.startswith("log_"):
                row["median_relative_error"] = np.median(np.abs(10 ** p[known] / 10 ** y[known] - 1))
            points.append(row)
        best = "mean" if "mean" in predictions else "lgbm"
        residual = np.abs(predictions[best] - y)
        scale = error_scale(name, x, residual, folds)
        np.savez(LOCAL / f"oof_{name}.npz", y=y, point=predictions[best], scale=scale)
        for level in LEVELS:
            for kind, s in (("constant", np.ones(len(y))), ("adaptive", scale)):
                half = np.full(len(y), np.nan)
                for k in range(5):
                    half[folds == k] = conformal((residual / s)[known & (folds != k)], level) * s[folds == k]
                inside = residual[known] <= half[known]
                intervals.append({"property": name, "level": level, "kind": kind, "coverage": inside.mean(), "mean_width": 2 * half[known].mean(),
                                  "median_width": 2 * np.median(half[known])})
                if level == 0.9:
                    order = np.argsort(scale[known])
                    parts = np.array_split(order, 5)
                    intervals[-1] |= {f"coverage_difficulty_{i + 1}": inside[p].mean() for i, p in enumerate(parts)}
        # How does error change with how much is known about the neighbourhood?
        count = mp.chemical_system.str.split("-").map(len).to_numpy()
        for c in range(1, 7):
            m = known & (count == c)
            if m.sum() >= 50:
                sizes.append({"property": name, "elements": c, "compositions": int(m.sum()), "mae": residual[m].mean()})
        print(name, "done", flush=True)
    pd.DataFrame(points).to_csv(OUT / "calculated_point_metrics.csv", index=False, float_format="%.5g")
    pd.DataFrame(intervals).to_csv(OUT / "calculated_intervals.csv", index=False, float_format="%.5g")
    pd.DataFrame(sizes).to_csv(OUT / "calculated_by_size.csv", index=False, float_format="%.5g")


# ----------------------------------------------------------------- stability
_STATE: dict = {}


def _compete(chunk: list[tuple[int, str, int]]) -> list[tuple[int, float]]:
    out = []
    for row, fractions, self_index in chunk:
        c = _STATE["hull"].compete(json.loads(fractions), exclude=self_index if self_index >= 0 else None)
        out.append((row, np.nan if c is None else c.energy))
    return out


def competing_energy(mp: pd.DataFrame, workers: int = 2) -> np.ndarray:
    """Energy of the best mixture of *other* known phases, for every compound."""
    path = LOCAL / "competing_energy.npy"
    if path.exists():
        return np.load(path)
    hull, stable = Hull.from_compositions(mp)
    _STATE["hull"] = hull
    own = {c: i for i, c in enumerate(stable.canonical_id)}
    work = [(i, f, own.get(c, -1)) for i, (f, c) in enumerate(zip(mp.atomic_fractions, mp.canonical_id, strict=True))]
    out = np.full(len(mp), np.nan)
    with ProcessPoolExecutor(workers) as pool:
        for part in pool.map(_compete, [work[i:i + 500] for i in range(0, len(work), 500)]):
            for i, value in part:
                out[i] = value
    np.save(path, out)
    return out


def ranking_quality(truth: np.ndarray, score: np.ndarray) -> float:
    from sklearn.metrics import roc_auc_score

    return float(roc_auc_score(truth, score))


def stability() -> None:
    mp, _, _, folds = load()
    others = competing_energy(mp)
    oof = np.load(LOCAL / "oof_e_form.npz")
    use = np.isfinite(others) & (mp.n_elements.to_numpy() > 1)
    true, predicted = (mp.e_form.to_numpy() - others), (oof["point"] - others)
    rows = []
    for label, limit in (("on the hull", 0.0), ("within 50 meV", 0.05)):
        truth = true[use] <= limit + 1e-6
        for method, score in (("energy against competing phases", predicted[use]), ("formation energy alone", oof["point"][use])):
            order = np.argsort(score)
            row = {"target": label, "method": method, "compositions": int(use.sum()), "share_true": truth.mean(), "ranking_quality": ranking_quality(truth, -score)}
            for n in (100, 1000, 5000):
                row[f"precision_top_{n}"] = truth[order[:n]].mean()
            if method.startswith("energy"):
                called = score <= limit
                row |= {"precision": truth[called].mean(), "recall": called[truth].mean(), "false_positive_rate": called[~truth].mean()}
            rows.append(row)
    pd.DataFrame(rows).to_csv(OUT / "stability_metrics.csv", index=False, float_format="%.5g")
    error = pd.Series(np.abs(predicted - true)[use])
    # Calibration: of compounds predicted at a given distance, how many are really stable?
    bins = np.array([-np.inf, -0.3, -0.2, -0.1, -0.05, 0, 0.05, 0.1, 0.2, 0.3, np.inf])
    group = np.digitize(predicted[use], bins) - 1
    table = [{"predicted_from": bins[g], "predicted_to": bins[g + 1], "compositions": int((group == g).sum()),
              "share_on_hull": (true[use][group == g] <= 1e-6).mean(), "share_within_50_meV": (true[use][group == g] <= 0.05).mean()}
             for g in range(len(bins) - 1)]
    pd.DataFrame(table).to_csv(OUT / "stability_calibration.csv", index=False, float_format="%.5g")
    # A smooth, monotone version of the same table for the site to interpolate.
    from sklearn.isotonic import IsotonicRegression

    near = true[use] <= 0.05
    fitted = IsotonicRegression(increasing=False, out_of_bounds="clip").fit(predicted[use], near)
    grid = np.round(np.arange(-0.6, 0.61, 0.02), 2)
    centre = [near[np.abs(predicted[use] - g) <= 0.02].sum() for g in grid]
    pd.DataFrame({"predicted": grid, "share_within_50_meV": fitted.predict(grid), "stable_nearby": centre}).to_csv(
        OUT / "stability_curve.csv", index=False, float_format="%.5g")
    # The prior matters: most compounds in the database are real, and arbitrary formulas are not.
    np.savez(LOCAL / "stability.npz", use=use, true=true, predicted=predicted, others=others)
    print(pd.DataFrame(rows).T.to_string())
    print(pd.DataFrame(table).to_string())
    print("mean |error| in relative energy", error.mean(), "spread of true relative energy", np.std(true[use]), "median |true|", np.median(np.abs(true[use])))


if __name__ == "__main__":
    {"calculated": calculated, "stability": stability}[sys.argv[1]]()
