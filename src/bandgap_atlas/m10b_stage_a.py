"""M10B Stage A engine: design-pool-only comparative model development.

Information boundary: only design-pool rows (original fold-0 train+development) are
loaded with labels. Every fit uses inner ``fit`` rows; hyperparameters, thresholds,
correction strengths use inner ``selection``; conformal quantiles use inner
``calibration``; Stage A ``outer_test`` rows are only predicted and scored.
"""

from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.spatial.distance import cdist
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "results" / "milestone10b" / "local" / "stage_a"
ROLES = ("fit", "selection", "calibration", "outer_test")
WINDOW = (0.8, 2.5)


# --------------------------------------------------------------------------- data
@dataclass
class Data:
    rows: pd.DataFrame
    X: dict[str, np.ndarray]
    folds: list[dict[str, np.ndarray]]
    pairs: pd.DataFrame = field(default_factory=pd.DataFrame)


def load_design(root: Path = ROOT, extra: dict[str, np.ndarray] | None = None) -> Data:
    """Load labels for design-pool rows only, aligned with cached features and frozen folds."""
    manifest = pd.read_csv(root / "results/milestone10b/local/m10b_partitions.csv")
    stage_a = manifest[manifest.stage == "A_design"]
    if not (stage_a.pool == "design").all():
        raise ValueError("Evaluation-pool row present in Stage A manifest")
    design_ids = set(stage_a.sample_id)
    audited = pd.read_csv(root / "data/processed/audited_compositions.csv")
    index = pd.read_csv(root / "results/features/cache/row_index.csv")
    if not (index.sample_id.to_numpy() == audited.sample_id.to_numpy()).all():
        raise ValueError("Feature cache misaligned with audited rows")
    keep = audited.sample_id.isin(design_ids).to_numpy()
    # Evaluation-pool rows (and their targets) are dropped before anything is returned.
    rows = audited.loc[keep].reset_index(drop=True)
    if set(rows.sample_id) != design_ids:
        raise ValueError("Design pool incomplete")
    cache = root / "results/features/cache"
    X = {
        "D0": np.load(cache / "magpie_safe.npy")[keep],
        "D1": np.load(cache / "combined.npy")[keep],
        "FR": np.load(cache / "fractions.npy")[keep],
    }
    for name, matrix in (extra or {}).items():
        X[name] = matrix
    position = pd.Series(np.arange(len(rows)), index=rows.sample_id)
    folds = []
    for fold in sorted(stage_a.fold.unique()):
        block = stage_a[stage_a.fold == fold]
        folds.append({role: np.sort(position.loc[block.sample_id[block.role == role]].to_numpy()) for role in ROLES})
    return Data(rows=rows, X=X, folds=folds)


def design_materials(rows: pd.DataFrame) -> pd.DataFrame:
    cols = ["canonical_id", "original_formula", "chemical_system", "reduced_formula", "families"]
    return rows.drop_duplicates("canonical_id")[cols].reset_index(drop=True)


# ------------------------------------------------------------------ descriptors
def d2_block(rows: pd.DataFrame) -> tuple[np.ndarray, list[str]]:
    """Label-free extra Matminer composition descriptors (amendment §3.4)."""
    import warnings

    from matminer.featurizers.composition import (
        AtomicOrbitals,
        BandCenter,
        IonProperty,
        Stoichiometry,
        TMetalFraction,
        ValenceOrbital,
    )
    from pymatgen.core import Composition

    warnings.filterwarnings("ignore")
    numeric = [Stoichiometry(), ValenceOrbital(), IonProperty(fast=True), BandCenter(), TMetalFraction()]
    orbitals = AtomicOrbitals()
    names = [n for f in numeric for n in f.feature_labels()]
    names += ["HOMO_energy", "LUMO_energy", "gap_AO"]
    names += [f"{side}_character_{c}" for side in ("HOMO", "LUMO") for c in "spdf"]
    cache: dict[str, list[float]] = {}
    out = []
    for identity, fractions in zip(rows.canonical_id, rows.atomic_fractions, strict=True):
        if identity not in cache:
            comp = Composition(json.loads(fractions))
            values: list[float] = []
            for f in numeric:
                try:
                    values += [float(v) for v in f.featurize(comp)]
                except Exception:  # recorded as missing, imputed on inner fit
                    values += [np.nan] * len(f.feature_labels())
            try:
                o = dict(zip(orbitals.feature_labels(), orbitals.featurize(comp), strict=True))
                values += [float(o["HOMO_energy"]), float(o["LUMO_energy"]), float(o["gap_AO"])]
                values += [float(o[f"{side}_character"] == c) for side in ("HOMO", "LUMO") for c in "spdf"]
            except Exception:
                values += [np.nan] * 11
            cache[identity] = values
        out.append(cache[identity])
    return np.asarray(out, dtype=float), names


def embedding_block(rows: pd.DataFrame, paths: dict[str, Path]) -> tuple[np.ndarray, list[str], dict]:
    """Composition-weighted mean and min/max/range of element embeddings (amendment §3.5)."""
    tables = {k: json.loads(p.read_text()) for k, p in paths.items()}
    names, missing = [], {k: set() for k in tables}
    for k, t in tables.items():
        dim = len(next(v for key, v in t.items() if key != "Null"))
        names += [f"{k}_{stat}_{i}" for stat in ("mean", "min", "max", "range") for i in range(dim)]
    out = []
    for fractions in rows.atomic_fractions:
        parts = json.loads(fractions)
        vec = []
        for k, t in tables.items():
            dim = len(next(v for key, v in t.items() if key != "Null"))
            mats, w = [], []
            for element, amount in parts.items():
                if element in t:
                    mats.append(np.asarray(t[element], dtype=float))
                else:
                    missing[k].add(element)
                    mats.append(np.zeros(dim))
                w.append(amount)
            m, w = np.vstack(mats), np.asarray(w) / np.sum(w)
            lo, hi = m.min(axis=0), m.max(axis=0)
            vec += list(w @ m) + list(lo) + list(hi) + list(hi - lo)
        out.append(vec)
    return np.asarray(out, dtype=float), names, {k: sorted(v) for k, v in missing.items()}


def correlation_filter(x_fit: np.ndarray, threshold: float = 0.98) -> np.ndarray:
    """Greedy column-order filter fitted on inner-fit rows only (D3)."""
    x = SimpleImputer(strategy="median", keep_empty_features=True).fit_transform(x_fit)
    sd = x.std(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        corr = np.corrcoef(x, rowvar=False)
    corr[~np.isfinite(corr)] = 0.0
    kept: list[int] = []
    for j in range(x.shape[1]):
        if sd[j] == 0:
            continue
        if all(abs(corr[j, k]) <= threshold for k in kept):
            kept.append(j)
    return np.asarray(kept, dtype=int)


# --------------------------------------------------------------------- metrics
def comp_weights(canonical: pd.Series | np.ndarray) -> np.ndarray:
    s = pd.Series(np.asarray(canonical))
    return (1.0 / s.map(s.value_counts())).to_numpy()


def cb_mae(y: np.ndarray, p: np.ndarray, canonical) -> float:
    w = comp_weights(canonical)
    return float(np.sum(w * np.abs(np.asarray(p) - np.asarray(y))) / np.sum(w))


def clip(values) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("Nonfinite predictions")
    return np.maximum(values, 0.0)


def conformal_quantile(scores: np.ndarray, level: float) -> float:
    scores = np.sort(np.asarray(scores, dtype=float))
    k = math.ceil((len(scores) + 1) * level)
    return float(scores[k - 1]) if k <= len(scores) else float("inf")


def composition_max(canonical, values) -> pd.Series:
    return pd.Series(np.asarray(values, dtype=float)).groupby(np.asarray(canonical)).max()


# -------------------------------------------------------------------- learners
SEED = 20261128


def sample_configs(family: str, n: int, seed: int, task: str = "reg", positive: bool = False) -> list[dict]:
    rng = np.random.default_rng(seed)

    def logu(a, b):
        return float(np.exp(rng.uniform(np.log(a), np.log(b))))

    def ch(options):
        return options[int(rng.integers(len(options)))]

    configs = []
    if family in ("et", "rf"):
        grid = [{"max_features": mf, "min_samples_leaf": leaf}
                for mf in ("sqrt", 0.33, 0.5, 1.0) for leaf in (1, 2, 4)]
        configs = grid
    else:
        for _ in range(n):
            if family == "xgb":
                c = {"max_depth": ch([3, 4, 6, 8, 10]), "learning_rate": logu(0.01, 0.2),
                     "n_estimators": ch([200, 400, 800, 1600]), "subsample": float(rng.uniform(0.6, 1)),
                     "colsample_bytree": float(rng.uniform(0.4, 1)), "min_child_weight": ch([1, 2, 5, 10]),
                     "reg_lambda": logu(0.1, 10), "reg_alpha": ch([0.0, 0.01, 0.1, 1.0]),
                     "objective": ch(["reg:squarederror", "reg:absoluteerror", "reg:pseudohubererror"])}
            elif family == "lgbm":
                c = {"num_leaves": ch([15, 31, 63, 127]), "learning_rate": logu(0.01, 0.2),
                     "n_estimators": ch([200, 400, 800, 1600]), "min_child_samples": ch([5, 10, 20, 40]),
                     "colsample_bytree": float(rng.uniform(0.4, 1)), "subsample": float(rng.uniform(0.6, 1)),
                     "reg_lambda": logu(0.1, 10), "objective": ch(["regression", "regression_l1", "huber"])}
            elif family == "cat":
                c = {"depth": ch([4, 6, 8, 10]), "learning_rate": logu(0.02, 0.2),
                     "iterations": ch([500, 1000, 2000]), "l2_leaf_reg": logu(1, 10),
                     "random_strength": float(rng.uniform(0, 2)), "loss_function": ch(["RMSE", "MAE"])}
            else:
                raise ValueError(family)
            if positive:
                c["target"] = ch(["raw", "log1p"])
            configs.append(c)
    if task == "cls":
        for c in configs:
            c.pop("objective", None)
            c.pop("loss_function", None)
            c.pop("target", None)
    return configs


def make_learner(family: str, params: dict, task: str = "reg", threads: int = 4, seed: int = SEED):
    p = {k: v for k, v in params.items() if k != "target"}
    scale = False
    if family == "xgb":
        from xgboost import XGBClassifier, XGBRegressor

        if task == "reg":
            est = XGBRegressor(tree_method="hist", n_jobs=threads, random_state=seed, **p)
        else:
            est = XGBClassifier(objective="binary:logistic", eval_metric="logloss", tree_method="hist",
                                n_jobs=threads, random_state=seed, **p)
    elif family == "lgbm":
        from lightgbm import LGBMClassifier, LGBMRegressor

        cls = LGBMRegressor if task == "reg" else LGBMClassifier
        est = cls(subsample_freq=1, n_jobs=threads, random_state=seed, verbose=-1, **p)
    elif family == "cat":
        from catboost import CatBoostClassifier, CatBoostRegressor

        common = {"thread_count": threads, "random_seed": seed, "verbose": 0, "allow_writing_files": False}
        est = (CatBoostRegressor(**common, **p) if task == "reg"
               else CatBoostClassifier(loss_function="Logloss", **common, **p))
    elif family in ("et", "rf"):
        from sklearn.ensemble import (
            ExtraTreesClassifier,
            ExtraTreesRegressor,
            RandomForestClassifier,
            RandomForestRegressor,
        )

        table = {("et", "reg"): ExtraTreesRegressor, ("et", "cls"): ExtraTreesClassifier,
                 ("rf", "reg"): RandomForestRegressor, ("rf", "cls"): RandomForestClassifier}
        est = table[(family, task)](n_estimators=600, n_jobs=threads, random_state=seed, **p)
    elif family == "knn":
        from sklearn.neighbors import KNeighborsRegressor

        est, scale = KNeighborsRegressor(algorithm="brute", **p), True
    elif family == "krr":
        from sklearn.kernel_ridge import KernelRidge

        est, scale = KernelRidge(**p), True
    elif family == "mlp":
        from sklearn.neural_network import MLPRegressor

        est, scale = MLPRegressor(**p), True
    else:
        raise ValueError(family)
    steps = [("imputer", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True))]
    if scale:
        steps.append(("scaler", StandardScaler()))
    return Pipeline([*steps, ("model", est)])


def original_o0():
    """Exact Version 1 O0 estimator (baselines.make_model with frozen settings)."""
    from .baselines import make_model

    config = json.loads((ROOT / "configs/baselines.json").read_text())
    return make_model("xgboost", {"max_depth": 6}, config)


# ----------------------------------------------------------------------- specs
def fit_spec(spec: dict, data: Data, idx: np.ndarray, columns: np.ndarray | None = None):
    """Fit a pipeline specification on rows ``idx`` (always a permitted inner role)."""
    kind = spec["kind"]
    y = data.rows.gap_eV.to_numpy()
    if kind == "o0":
        model = original_o0()
        model.fit(data.X["D0"][idx], y[idx])
        return model
    if kind == "single":
        x = data.X[spec["X"]]
        cols = spec.get("columns")
        if cols is not None:
            x = x[:, cols]
        model = make_learner(spec["family"], spec["params"], "reg", spec.get("threads", 4))
        target = y[idx]
        if spec["params"].get("target") == "log1p":
            target = np.log1p(target)
        model.fit(x[idx], target)
        return model
    if kind == "hurdle":
        cls_model = fit_spec(spec["classifier"], data, idx)
        positive = idx[y[idx] > 0]
        reg_model = fit_spec(spec["regressor"], data, positive)
        return (cls_model, reg_model)
    if kind == "classifier":
        x = data.X[spec["X"]]
        model = make_learner(spec["family"], spec["params"], "cls", spec.get("threads", 4))
        model.fit(x[idx], (y[idx] > 0).astype(int))
        return model
    if kind == "stack":
        return [fit_spec(e, data, idx) for e in spec["experts"]]
    if kind == "mean":
        return [fit_spec(e, data, idx) for e in spec["members"]]
    raise ValueError(kind)


def predict_spec(model, spec: dict, data: Data, idx: np.ndarray) -> dict[str, np.ndarray]:
    kind = spec["kind"]
    if kind == "o0":
        raw = model.predict(data.X["D0"][idx])
        return {"point": clip(raw), "raw": np.asarray(raw, float)}
    if kind == "single":
        x = data.X[spec["X"]]
        if spec.get("columns") is not None:
            x = x[:, spec["columns"]]
        raw = np.asarray(model.predict(x[idx]), dtype=float)
        if spec["params"].get("target") == "log1p":
            raw = np.expm1(raw)
        return {"point": clip(raw), "raw": raw}
    if kind == "classifier":
        return {"p": model.predict_proba(data.X[spec["X"]][idx])[:, 1]}
    if kind == "hurdle":
        p = predict_spec(model[0], spec["classifier"], data, idx)["p"]
        mu = predict_spec(model[1], spec["regressor"], data, idx)["point"]
        hard = np.where(p >= spec["tau"], mu, 0.0)
        soft = p * mu
        point = hard if spec["combination"] == "hard" else soft
        return {"point": clip(point), "raw": point, "p": p, "mu": mu, "hard": hard, "soft": soft}
    if kind == "stack":
        preds = np.column_stack([predict_spec(m, e, data, idx)["point"] for m, e in zip(model, spec["experts"], strict=True)])
        point = preds @ np.asarray(spec["weights"])
        return {"point": clip(point), "raw": point}
    if kind == "mean":
        preds = np.column_stack([predict_spec(m, e, data, idx)["point"] for m, e in zip(model, spec["members"], strict=True)])
        point = preds.mean(axis=1)
        return {"point": clip(point), "raw": point}
    raise ValueError(kind)


def grouped_oof(spec: dict, data: Data, idx: np.ndarray, folds: int = 5, seed: int = 20261205) -> np.ndarray:
    """Chemical-system-grouped OOF predictions within ``idx`` (inner fit only)."""
    rows = data.rows.iloc[idx]
    splitter = GroupKFold(folds, shuffle=True, random_state=seed)
    out = np.full(len(idx), np.nan)
    for a, b in splitter.split(rows, groups=rows.chemical_system):
        if set(rows.chemical_system.iloc[a]) & set(rows.chemical_system.iloc[b]):
            raise ValueError("OOF system leakage")
        model = fit_spec(spec, data, idx[a])
        out[b] = predict_spec(model, spec, data, idx[b])["point"]
    if np.isnan(out).any():
        raise ValueError("Incomplete OOF")
    return out


def system_bootstrap(idx: np.ndarray, data: Data, seed: int) -> np.ndarray:
    systems = data.rows.chemical_system.to_numpy()[idx]
    unique = np.unique(systems)
    draw = np.random.default_rng(seed).choice(unique, size=len(unique), replace=True)
    by_system = pd.Series(np.arange(len(idx))).groupby(systems).apply(list).to_dict()
    return idx[np.concatenate([by_system[s] for s in draw])]


# ----------------------------------------------------------------------- search
def search(family: str, X: str, data: Data, fold: int, n: int, seed: int, columns=None,
           task: str = "reg", positive: bool = False, timer: list | None = None) -> tuple[dict, list[dict]]:
    """Seeded random search: fit on inner fit, select on inner selection. No outer-test access."""
    f = data.folds[fold]
    y = data.rows.gap_eV.to_numpy()
    canonical = data.rows.canonical_id.to_numpy()
    configs = sample_configs(family, n, seed, task=task, positive=positive)
    trials, best = [], None
    fit_idx = f["fit"]
    sel_idx = f["selection"]
    if positive:
        fit_idx = fit_idx[y[fit_idx] > 0]
        sel_idx = sel_idx[y[sel_idx] > 0]
    for i, params in enumerate(configs):
        kind = "classifier" if task == "cls" else "single"
        spec = {"kind": kind, "family": family, "X": X, "params": params, "columns": columns}
        started = time.perf_counter()
        model = fit_spec(spec, data, fit_idx)
        out = predict_spec(model, spec, data, sel_idx)
        seconds = time.perf_counter() - started
        if task == "cls":
            p = np.clip(out["p"], 1e-6, 1 - 1e-6)
            t = (y[sel_idx] > 0).astype(float)
            w = comp_weights(canonical[sel_idx])
            score = float(-np.sum(w * (t * np.log(p) + (1 - t) * np.log(1 - p))) / np.sum(w))
        else:
            score = cb_mae(y[sel_idx], out["point"], canonical[sel_idx])
        trials.append({"family": family, "X": X, "fold": fold, "config": i, "task": task, "positive": positive,
                       "params": json.dumps(params, sort_keys=True), "selection_score": score, "seconds": seconds})
        if timer is not None:
            timer.append(seconds)
        if best is None or score < best[0]:
            best = (score, spec)
    return best[1], trials


# --------------------------------------------------------------------- analogue
def strict_anchor_residuals(data: Data, base_spec: dict, fold: int, query_idx: np.ndarray,
                            oof_points: np.ndarray | None = None) -> np.ndarray:
    """Strict-anchor OOF residual (NaN if no strict anchor) for queries; anchors from inner fit only."""
    from .m4_analogy import anchor_values, select_anchors

    f = data.folds[fold]
    fit_idx = f["fit"]
    train = data.rows.iloc[fit_idx].reset_index(drop=True)
    query = data.rows.iloc[query_idx].reset_index(drop=True)
    if oof_points is None:
        oof_points = grouped_oof(base_spec, data, fit_idx)
    oof = train[["sample_id", "canonical_id", "gap_eV"]].copy()
    oof["oof_prediction_eV"] = oof_points
    oof["residual_eV"] = oof.gap_eV - oof.oof_prediction_eV
    oof["prediction_origin"], oof["fold"] = "system_grouped_OOF", 0
    values = anchor_values(train, oof)
    anchors, _, _ = select_anchors(train, query, data.X["D0"][fit_idx], data.X["D0"][query_idx],
                                   data.X["FR"][fit_idx], data.X["FR"][query_idx], data.pairs)
    strict = anchors[anchors.kind == "strict"].set_index("query_id").anchor_id
    residual = query.canonical_id.map(strict).map(values.anchor_residual_eV)
    return residual.to_numpy(dtype=float)


# ------------------------------------------------------------------ uncertainty
def width_and_cover(lo: np.ndarray, hi: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    return hi - lo, (y >= lo) & (y <= hi)


def zero_inflated_sets(include_zero: np.ndarray, lo: np.ndarray, hi: np.ndarray, y: np.ndarray) -> dict:
    """{0} ∪ [lo, hi] sets. Length is Lebesgue measure; zero atom has zero length."""
    lo = np.maximum(lo, 0.0)
    pos_len = np.maximum(hi - lo, 0.0)
    contains_zero = include_zero | (lo <= 0.0)
    cover = np.where(y == 0, contains_zero, (y >= lo) & (y <= hi))
    return {"length": pos_len, "zero_included": contains_zero, "positive_length": pos_len,
            "covered": cover, "lo": lo, "hi": hi}


def simplex_weights(P: np.ndarray, y: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Simplex weights minimising weighted MAE (SLSQP from equal weights)."""
    k = P.shape[1]

    def loss(a):
        return float(np.sum(w * np.abs(P @ a - y)) / np.sum(w))

    res = minimize(loss, np.full(k, 1 / k), method="SLSQP", bounds=[(0, 1)] * k,
                   constraints=[{"type": "eq", "fun": lambda a: np.sum(a) - 1}])
    a = np.clip(res.x, 0, None)
    return a / a.sum()


def nearest_fraction_l1(data: Data, fold: int) -> np.ndarray:
    f = data.folds[fold]
    return cdist(data.X["FR"][f["outer_test"]], data.X["FR"][f["fit"]], metric="cityblock").min(axis=1)
