"""M10B-Tc engine: critical-temperature comparative development on the Tc design pool.

Information boundary. The unit is the canonical composition. Labels are attached only for
compositions in the permitted pools (Stage A: design = Version 1 train + development); every
other composition's measurements are dropped before any aggregation. Inside each outer fold,
inner ``fit`` trains, inner ``selection`` chooses hyperparameters, inner ``calibration`` sets
conformal quantiles; ``outer_test`` is only predicted and scored.

Reuses the unchanged band-gap M10B functions for folds, learners, search spaces, the D2 block,
the correlation filter and conformal quantiles. Amendment: research/M10B_TC_PROTOCOL_AMENDMENT.md.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from sklearn.model_selection import GroupKFold

from . import m10b_stage_a as sa
from .m10b_protocol import balanced_group_folds, inner_roles

ROOT = Path(__file__).resolve().parents[2]
SC = ROOT / "results" / "superconductivity"
RAW = ROOT / "data" / "raw" / "superconductivity" / "unique_m.csv"
LOCAL = ROOT / "results" / "milestone10b" / "local" / "tc"
OUT = ROOT / "results" / "milestone10b" / "tc"
CONFIG = ROOT / "configs" / "m10b_tc.json"
ROLES = ("fit", "selection", "calibration", "outer_test")
POOL_OF_ROLE = {"train": "design", "development": "design", "test": "confirmation"}
FAMILIES = ("Cu_and_O", "Fe_and_pnictogen_or_chalcogen", "other")
HIGH_TC = 77.0
LOW_TC = 10.0
SCALE_FLOOR_K = 1.0


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_config() -> dict:
    return json.loads(CONFIG.read_text())


# --------------------------------------------------------------------------- data
def verified_identities(root: Path = ROOT) -> pd.DataFrame:
    """Version 1 identities with role and pool, after verifying every committed hash."""
    sc = root / "results" / "superconductivity"
    manifest = json.loads((sc / "feature_manifest.json").read_text())
    design = json.loads((sc / "design_freeze.json").read_text())["specification"]
    if sha256(sc / "local/identities.csv") != manifest["ordering_canonical_sha256"]:
        raise ValueError("Tc identity table differs from the Version 1 feature manifest")
    if sha256(sc / "local/roles.csv") != design["roles_sha256"]:
        raise ValueError("Tc roles differ from the Version 1 design freeze")
    if sha256(sc / "local/measurement_lineage.csv") != design["lineage_sha256"]:
        raise ValueError("Tc measurement lineage differs from the Version 1 design freeze")
    for name, digest in manifest["cache_sha256"].items():
        if sha256(sc / "local/features" / name) != digest:
            raise ValueError(f"Tc feature cache changed: {name}")
    units = pd.read_csv(sc / "local/identities.csv", keep_default_na=False)
    roles = pd.read_csv(sc / "local/roles.csv")
    units = units.merge(roles[["canonical_id", "role"]], on="canonical_id", how="left", validate="one_to_one")
    if units.role.isna().any():
        raise ValueError("Composition without a Version 1 role")
    units["pool"] = units.role.map(POOL_OF_ROLE)
    if units.groupby("chemical_system").pool.nunique().max() > 1:
        raise ValueError("Chemical system spans Tc pools")
    return units


def base_features(units: pd.DataFrame, root: Path = ROOT) -> dict[str, np.ndarray]:
    cache = root / "results" / "superconductivity" / "local" / "features"
    fr = np.load(cache / "fractions.npy", allow_pickle=False)
    d0 = np.load(cache / "magpie_safe.npy", allow_pickle=False)
    if len(fr) != len(units) or len(d0) != len(units):
        raise ValueError("Feature cache misaligned with identities")
    return {"FR": fr, "D0": d0, "D1": np.hstack([d0, fr])}


def labels(units: pd.DataFrame, pools: tuple[str, ...], root: Path = ROOT) -> pd.DataFrame:
    """Measurement table restricted to permitted pools BEFORE reading/aggregating targets."""
    lineage = pd.read_csv(root / "results" / "superconductivity" / "local" / "measurement_lineage.csv")
    allowed = set(units.canonical_id[units.pool.isin(pools)])
    selected = lineage[lineage.canonical_id.isin(allowed)].copy()
    source = pd.read_csv(root / "data" / "raw" / "superconductivity" / "unique_m.csv", usecols=["critical_temp"])
    selected["Tc_K"] = source.critical_temp.to_numpy()[selected.source_position.to_numpy()]
    if not np.isfinite(selected.Tc_K).all() or (selected.Tc_K < 0).any():
        raise ValueError("Invalid Tc target in permitted population")
    if set(selected.canonical_id) != allowed:
        raise ValueError("Permitted composition without measurements")
    return selected[["sample_id", "source_position", "canonical_id", "Tc_K"]].reset_index(drop=True)


@dataclass
class TcData:
    units: pd.DataFrame          # permitted compositions only, positional index = row id
    X: dict[str, np.ndarray]
    y: np.ndarray                # composition-median Tc (K)
    measurements: pd.DataFrame   # one row per reported measurement, with ``row``


def load_tc(pools: tuple[str, ...] = ("design",), root: Path = ROOT, d2: np.ndarray | None = None) -> TcData:
    units_all = verified_identities(root)
    X_all = base_features(units_all, root)
    if d2 is not None:
        if len(d2) != len(units_all):
            raise ValueError("D2 block misaligned")
        X_all["D2"] = np.hstack([X_all["D1"], d2])
    keep = units_all.pool.isin(pools).to_numpy()
    units = units_all.loc[keep].reset_index(drop=True)
    X = {k: v[keep] for k, v in X_all.items()}
    meas = labels(units_all, pools, root)
    medians = meas.groupby("canonical_id").Tc_K.median()
    y = units.canonical_id.map(medians).to_numpy(float)
    if np.isnan(y).any():
        raise ValueError("Missing composition-median label")
    position = pd.Series(np.arange(len(units)), index=units.canonical_id)
    meas["row"] = position.loc[meas.canonical_id].to_numpy()
    return TcData(units=units, X=X, y=y, measurements=meas)


# ------------------------------------------------------------------- partitions
def partition_manifest(units: pd.DataFrame, config: dict) -> pd.DataFrame:
    """Identity-only nested manifest for Stage A (design) and Stage B (confirmation)."""
    if {"Tc_K", "median_Tc_K", "y"} & set(units):
        raise ValueError("Partitioning received outcome columns")
    geo = config["geometry"]
    parts = []
    for stage, pool, cfg in (("A_design", "design", geo["stage_a"]), ("B_confirmation", "confirmation", geo["stage_b"])):
        pool_units = units[units.pool == pool][["canonical_id", "chemical_system"]].reset_index(drop=True)
        for repeat, seed in enumerate(cfg["repeat_seeds"]):
            folds = balanced_group_folds(pool_units.chemical_system, cfg["folds"], seed)
            outer = pool_units.chemical_system.map(folds)
            for fold in range(cfg["folds"]):
                frame = pool_units.copy()
                held = (outer == fold).to_numpy()
                inner_seed = seed + 1000 * (fold + 1)
                frame.loc[~held, "role"] = inner_roles(frame[~held], geo["inner_fractions"], inner_seed).to_numpy()
                frame.loc[held, "role"] = "outer_test"
                frame["stage"], frame["repeat"], frame["repeat_seed"], frame["fold"], frame["inner_seed"] = stage, repeat, seed, fold, inner_seed
                parts.append(frame)
    manifest = pd.concat(parts, ignore_index=True)
    validate_manifest(manifest)
    return manifest


def validate_manifest(manifest: pd.DataFrame) -> None:
    for _, block in manifest.groupby(["stage", "repeat", "fold"]):
        if block.canonical_id.duplicated().any():
            raise ValueError("Composition appears twice in one unit")
        if block.groupby("chemical_system").role.nunique().max() > 1:
            raise ValueError("Chemical system split across roles")
        if set(block.role) != set(ROLES):
            raise ValueError("Missing role in unit")
    for _, block in manifest.groupby(["stage", "repeat"]):
        tested = block[block.role == "outer_test"]
        if tested.canonical_id.duplicated().any() or set(tested.canonical_id) != set(block.canonical_id):
            raise ValueError("Outer folds do not partition the pool")


def manifest_sha256(manifest: pd.DataFrame) -> str:
    cols = ["stage", "repeat", "fold", "canonical_id", "role"]
    text = manifest[cols].sort_values(cols).to_csv(index=False, lineterminator="\n")
    return hashlib.sha256(text.encode()).hexdigest()


def unit_roles(manifest: pd.DataFrame, data: TcData, stage: str, repeat: int, fold: int) -> dict[str, np.ndarray]:
    block = manifest[(manifest.stage == stage) & (manifest.repeat == repeat) & (manifest.fold == fold)]
    position = pd.Series(np.arange(len(data.units)), index=data.units.canonical_id)
    if not set(block.canonical_id) <= set(position.index) or len(block) != len(data.units):
        raise ValueError("Manifest unit does not match the permitted compositions")
    return {r: np.sort(position.loc[block.canonical_id[block.role == r]].to_numpy()) for r in ROLES}


# ----------------------------------------------------------------------- models
def original_estimator(threads: int = 2):
    """Exact Version 1 Tc estimator (bandgap_superconductivity.experiment.estimator)."""
    from .baselines import make_model

    params = json.loads((ROOT / "configs/superconductivity.json").read_text())["xgboost_parameters"]
    fixed = {k: v for k, v in params.items() if k != "random_state"}
    fixed["n_jobs"] = threads
    return make_model("xgboost", {}, {"seed": params["random_state"], "fixed_parameters": {"xgboost": fixed}})


def fit_spec(spec: dict, data: TcData, idx: np.ndarray):
    kind = spec["kind"]
    if kind == "original":
        model = original_estimator()
        model.fit(data.X[spec["X"]][idx], data.y[idx])
        return model
    if kind == "single":
        x = data.X[spec["X"]]
        if spec.get("columns") is not None:
            x = x[:, spec["columns"]]
        model = sa.make_learner(spec["family"], spec["params"], "reg", spec.get("threads", 4))
        target = data.y[idx]
        if spec["params"].get("target") == "log1p":
            target = np.log1p(target)
        model.fit(x[idx], target)
        return model
    if kind == "mean":
        return [fit_spec(m, data, idx) for m in spec["members"]]
    raise ValueError(kind)


def predict_spec(model, spec: dict, data: TcData, idx: np.ndarray) -> np.ndarray:
    kind = spec["kind"]
    if kind == "original":
        return sa.clip(model.predict(data.X[spec["X"]][idx]))
    if kind == "single":
        x = data.X[spec["X"]]
        if spec.get("columns") is not None:
            x = x[:, spec["columns"]]
        raw = np.asarray(model.predict(x[idx]), dtype=float)
        if spec["params"].get("target") == "log1p":
            raw = np.expm1(raw)
        return sa.clip(raw)
    if kind == "mean":
        return sa.clip(np.mean([predict_spec(m, s, data, idx) for m, s in zip(model, spec["members"], strict=True)], axis=0))
    raise ValueError(kind)


def predict_roles(model, spec: dict, data: TcData, roles: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    return {r: predict_spec(model, spec, data, roles[r]) for r in ("selection", "calibration", "outer_test")}


def mae(y: np.ndarray, p: np.ndarray) -> float:
    return float(np.mean(np.abs(np.asarray(p) - np.asarray(y))))


def search(family: str, xname: str, data: TcData, roles: dict[str, np.ndarray], configs: list[dict],
           columns: np.ndarray | None = None) -> tuple[dict, list[dict], object]:
    """Fit every configuration on inner fit; select on inner-selection composition-median MAE."""
    trials, best = [], None
    for i, params in enumerate(configs):
        spec = {"kind": "single", "family": family, "X": xname, "params": params,
                "columns": None if columns is None else columns.tolist()}
        started = time.perf_counter()
        model = fit_spec(spec, data, roles["fit"])
        score = mae(data.y[roles["selection"]], predict_spec(model, spec, data, roles["selection"]))
        seconds = time.perf_counter() - started
        trials.append({"family": family, "X": xname, "config": i, "params": json.dumps(params, sort_keys=True),
                       "selection_mae_K": score, "seconds": seconds})
        if best is None or score < best[0]:
            best = (score, spec, model)
    return best[1], trials, best[2]


def grouped_oof(spec: dict, data: TcData, idx: np.ndarray, folds: int = 5, seed: int = 20261205) -> np.ndarray:
    rows = data.units.iloc[idx]
    out = np.full(len(idx), np.nan)
    for a, b in GroupKFold(folds, shuffle=True, random_state=seed).split(rows, groups=rows.chemical_system):
        if set(rows.chemical_system.iloc[a]) & set(rows.chemical_system.iloc[b]):
            raise ValueError("OOF system leakage")
        out[b] = predict_spec(fit_spec(spec, data, idx[a]), spec, data, idx[b])
    if np.isnan(out).any():
        raise ValueError("Incomplete OOF")
    return out


def lgbm_fixed(objective: str, alpha: float | None = None) -> dict:
    p = {"num_leaves": 31, "learning_rate": 0.05, "n_estimators": 400, "min_child_samples": 20, "objective": objective}
    if alpha is not None:
        p["alpha"] = alpha
    return p


# ------------------------------------------------------------------ uncertainty
def constant_interval(y_c, p_c, p_t, level):
    q = sa.conformal_quantile(np.abs(y_c - p_c), level)
    return np.maximum(p_t - q, 0.0), p_t + q, q


def scaled_interval(y_c, p_c, p_t, s_c, s_t, level):
    q = sa.conformal_quantile(np.abs(y_c - p_c) / s_c, level)
    return np.maximum(p_t - q * s_t, 0.0), p_t + q * s_t, q


def cqr_interval(y_c, lo_c, hi_c, lo_t, hi_t, level):
    q = sa.conformal_quantile(np.maximum(lo_c - y_c, y_c - hi_c), level)
    return np.maximum(lo_t - q, 0.0), hi_t + q, q


def interval_score(lo, hi, y, level):
    """Winkler / interval score (lower is better)."""
    a = 1 - level
    return (hi - lo) + (2 / a) * (lo - y) * (y < lo) + (2 / a) * (y - hi) * (y > hi)


def nearest_fraction_l1(data: TcData, roles: dict[str, np.ndarray]) -> np.ndarray:
    fr = data.X["FR"]
    out = []
    test = roles["outer_test"]
    for start in range(0, len(test), 512):
        out.append(cdist(fr[test[start:start + 512]], fr[roles["fit"]], metric="cityblock").min(axis=1))
    return np.concatenate(out)


# ----------------------------------------------------------------- populations
def tc_bin(y: np.ndarray, edges: list[float]) -> np.ndarray:
    labels_ = [f"{a:g}-{b:g}" for a, b in zip(edges[:-1], edges[1:], strict=True)] + [f">={edges[-1]:g}"]
    return np.asarray(labels_, dtype=object)[np.digitize(y, edges[1:])]


def point_metrics(y: np.ndarray, p: np.ndarray, rows: np.ndarray, meas: pd.DataFrame) -> dict:
    """Composition-median metrics on (y, p) plus measurement-level metrics for the same rows.

    ``rows`` are the data-row ids of (y, p); ``meas`` carries ``row`` and ``Tc_K``.
    """
    e = p - y
    out = {"compositions": len(y), "MAE_K": float(np.mean(np.abs(e))), "RMSE_K": float(np.sqrt(np.mean(e ** 2))),
           "bias_K": float(np.mean(e)), "R2": float(1 - np.sum(e ** 2) / np.sum((y - y.mean()) ** 2)) if len(y) > 1 else np.nan}
    m = meas[meas.row.isin(rows)]
    pred = pd.Series(p, index=rows)
    med = pd.Series(y, index=rows)
    em = np.abs(pred.loc[m.row].to_numpy() - m.Tc_K.to_numpy())
    floor = np.abs(med.loc[m.row].to_numpy() - m.Tc_K.to_numpy())
    w = 1.0 / m.row.map(m.row.value_counts()).to_numpy()
    out.update(measurements=len(m), measurement_weighted_MAE_K=float(em.mean()),
               composition_balanced_measurement_MAE_K=float(np.sum(w * em) / np.sum(w)),
               noise_floor_measurement_MAE_K=float(floor.mean()))
    return out
