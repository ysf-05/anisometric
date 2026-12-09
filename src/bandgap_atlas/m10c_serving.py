"""M10C.1 Version 2 serving construction (frozen protocol research/M10C1_SERVING_CONSTRUCTION_PROTOCOL.md).

Every scientific step calls the evaluated M10B functions unchanged:

* roles: ``m10b_protocol.inner_roles`` (chemical systems and compositions kept together);
* band gap: ``m10b_stage_a.search`` with ``positive=False`` and ``m10b_stage_b.seed_for(0, ...)``,
  E1a as the mean of individually clipped members, U4 by ``m10b_stage_b.mondrian_interval``
  (composition-maximum scores);
* Tc: ``m10b_tc.search`` with ``sample_configs('lgbm', 40, 20261208, positive=True)``;
* preprocessing: the ``make_learner`` pipeline (median imputer with indicators).

Information boundary: searches and refits receive copies whose calibration labels are NaN;
calibration labels are read only after the served models are fixed.
"""

from __future__ import annotations

import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from sklearn.impute import SimpleImputer

from . import m10b_stage_a as sa
from . import m10b_stage_b as sb
from . import m10b_tc as tc
from .m10b_protocol import inner_roles

ROOT = sa.ROOT
CONFIG = ROOT / "configs" / "m10c_serving_v2.json"
INNER = ("fit", "selection", "calibration")
N_SEARCH = 40


def load_config() -> dict:
    return json.loads(CONFIG.read_text())


# ---------------------------------------------------------------------- roles
def serving_roles(identity: pd.DataFrame, fractions: dict, seed: int) -> dict[str, np.ndarray]:
    """Role -> sorted row positions from identity columns only (no labels)."""
    if {"gap_eV", "Tc_K", "y"} & set(identity):
        raise ValueError("Role assignment received outcome columns")
    role = inner_roles(identity[["canonical_id", "chemical_system"]], fractions, seed).to_numpy()
    roles = {r: np.flatnonzero(role == r) for r in INNER}
    sb.check_roles(roles, identity)
    if sum(len(v) for v in roles.values()) != len(identity):
        raise ValueError("Rows without a serving role")
    return roles


def training_index(roles: dict[str, np.ndarray]) -> np.ndarray:
    """R1(a): the served models are refit on fit + selection."""
    return np.sort(np.concatenate([roles["fit"], roles["selection"]]))


def role_manifest_sha256(identity: pd.DataFrame, roles: dict[str, np.ndarray]) -> str:
    frame = pd.DataFrame({"canonical_id": identity.canonical_id.to_numpy(), "role": ""})
    for r, idx in roles.items():
        frame.loc[idx, "role"] = r
    text = frame.drop_duplicates().sort_values(["canonical_id", "role"]).to_csv(index=False, lineterminator="\n")
    return sb.sha256_bytes(text.encode())


def role_counts(identity: pd.DataFrame, roles: dict[str, np.ndarray]) -> dict:
    out = {}
    for r, idx in roles.items():
        block = identity.iloc[idx]
        out[r] = {"rows": int(len(idx)), "compositions": int(block.canonical_id.nunique()),
                  "systems": int(block.chemical_system.nunique())}
    return out


# ----------------------------------------------------------------------- data
def band_gap_data(stage_b_local: Path | None = None) -> sa.Data:
    """All audited records with D0 and D2 (= magpie_safe + d2_block), labels attached."""
    data = sb.load_full(ROOT)
    path = (stage_b_local or sb.LOCAL) / "d2_full.pkl"
    identity = data.rows[["sample_id", "canonical_id", "atomic_fractions"]].copy()
    key = sb.sha256_bytes(identity.to_csv(index=False).encode())
    d2 = None
    if path.exists():
        obj = pickle.loads(path.read_bytes())  # local Stage B cache written by this project
        if obj["identity_sha256"] == key:
            d2 = obj["d2"]
    if d2 is None:
        d2, _ = sa.d2_block(identity)
    data.X["D2"] = np.column_stack([data.X["D0"], d2])
    return data


def tc_data() -> tc.TcData:
    receipt = json.loads((tc.OUT / "freeze_receipt.json").read_text())
    path = tc.LOCAL / "d2_block.npy"
    if tc.sha256(path) != receipt["d2_block_sha256"]:
        raise ValueError("Tc D2 block differs from the frozen receipt")
    return tc.load_tc(("design", "confirmation"), d2=np.load(path, allow_pickle=False))


def mask_band_gap(data: sa.Data, roles: dict[str, np.ndarray]) -> sa.Data:
    rows = data.rows.copy()
    y = rows.gap_eV.to_numpy(float).copy()
    y[roles["calibration"]] = np.nan
    rows["gap_eV"] = y
    return sa.Data(rows=rows, X=data.X, folds=[roles])


def mask_tc(data: tc.TcData, roles: dict[str, np.ndarray]) -> tc.TcData:
    y = data.y.copy()
    y[roles["calibration"]] = np.nan
    meas = data.measurements[~data.measurements.row.isin(roles["calibration"])].copy()
    return tc.TcData(units=data.units, X=data.X, y=y, measurements=meas)


# ------------------------------------------------------------------- band gap
def band_gap_search(masked: sa.Data, cfg: dict) -> dict:
    """The two E1a members exactly as m10b_stage_b.run_f1, then the R1(a) refit."""
    roles = masked.folds[0]
    y = masked.rows.gap_eV.to_numpy()
    if np.isfinite(y[roles["calibration"]]).any():
        raise ValueError("Band-gap search received calibration labels")
    threshold = json.loads((ROOT / "configs/m10b_stage_a.json").read_text())["d3_correlation_threshold"]
    d3 = sa.correlation_filter(masked.X["D2"][roles["fit"]], threshold)
    out = {"d3_columns": d3, "members": {}}
    train = training_index(roles)
    for member in cfg["band_gap"]["members"]:
        xname = "D3" if member["columns"] == "D3" else "D2"
        cols = d3 if xname == "D3" else None
        seed = sb.seed_for(0, member["family"], xname)
        spec, trials = sa.search(member["family"], "D2", masked, 0, N_SEARCH, seed, columns=cols)
        if spec["params"].get("target") is not None:
            raise ValueError("Band-gap search sampled a target transform (positive search)")
        model = sa.fit_spec(spec, masked, train)
        out["members"][member["name"]] = {"spec": spec, "trials": trials, "seed": seed, "model": model,
                                          "fit_rows": int(len(train)), "zero_rows_in_fit": int((y[train] == 0).sum())}
    return out


def e1a_point(member_points: list[np.ndarray]) -> np.ndarray:
    """Evaluated order: each member is clipped (predict_spec) and the clipped values averaged."""
    return np.mean(np.column_stack([sa.clip(p) for p in member_points]), axis=1)


def band_gap_predict(built: dict, data: sa.Data, idx: np.ndarray) -> dict[str, np.ndarray]:
    members = {name: sa.predict_spec(m["model"], m["spec"], data, idx)["point"] for name, m in built["members"].items()}
    return {"members": members, "point": e1a_point(list(members.values()))}


def u4_calibrate(canonical_c: np.ndarray, y_c: np.ndarray, p_c: np.ndarray, levels, threshold: float = 0.1) -> dict:
    """U4 quantiles via the evaluated mondrian_interval; counts in unique compositions."""
    out = {"levels": {}, "groups": {}}
    for g, name in ((True, "predicted_zero"), (False, "predicted_positive")):
        m = (p_c < threshold) == g
        scores = sa.composition_max(canonical_c[m], np.abs(y_c[m] - p_c[m]))
        out["groups"][name] = {"records": int(m.sum()), "unique_compositions": int(len(scores)),
                               "compositions_with_conflicting_records": int(
                                   pd.Series(y_c[m]).groupby(canonical_c[m]).nunique().gt(1).sum())}
    for level in levels:
        _, _, qs = sb.mondrian_interval(canonical_c, y_c, p_c, p_c, level)
        out["levels"][str(level)] = {k: float(v) for k, v in qs.items()}
    return out


# ------------------------------------------------------------------------- Tc
def tc_search(masked: tc.TcData, roles: dict[str, np.ndarray]) -> dict:
    if np.isfinite(masked.y[roles["calibration"]]).any():
        raise ValueError("Tc search received calibration labels")
    d3 = sa.correlation_filter(masked.X["D2"][roles["fit"]], 0.98)
    configs = sa.sample_configs("lgbm", N_SEARCH, 20261208, positive=True)
    spec, trials, _ = tc.search("lgbm", "D2", masked, roles, configs, d3)
    train = training_index(roles)
    model = tc.fit_spec(spec, masked, train)
    return {"d3_columns": d3, "spec": spec, "trials": trials, "model": model, "fit_rows": int(len(train))}


# -------------------------------------------------------------------- export
def export_pipeline(pipeline, columns: np.ndarray | None, n_all: int, target: str, directory: Path, filename: str) -> dict:
    """Native LightGBM text model + the exact fitted SimpleImputer state."""
    imputer = pipeline.named_steps["imputer"]
    model = pipeline.named_steps["model"]
    if not (isinstance(imputer, SimpleImputer) and imputer.strategy == "median" and imputer.keep_empty_features
            and imputer.add_indicator):
        raise ValueError("Unexpected preprocessing in the evaluated pipeline")
    stats = np.asarray(imputer.statistics_, float)
    if not np.isfinite(stats).all():
        raise ValueError("Nonfinite imputer statistics")
    (directory / filename).write_text(model.booster_.model_to_string())
    cols = np.arange(n_all) if columns is None else np.asarray(columns, int)
    return {"file": filename, "family": "lightgbm", "lightgbm_params": model.get_params(),
            "columns": cols.tolist(), "target": target,
            "imputer": {"strategy": "median", "add_indicator": True, "keep_empty_features": True,
                        "statistics": stats.tolist(), "indicator_features": imputer.indicator_.features_.tolist()},
            "clip_lower": 0.0}


def projection_state(scaled: np.ndarray):
    mean = scaled.mean(axis=0)
    _, singular, vt = np.linalg.svd(scaled - mean, full_matrices=False)
    components = vt[:2].copy()
    for component in components:
        if component[np.abs(component).argmax()] < 0:
            component *= -1
    return mean, components, singular[:2] ** 2 / (singular ** 2).sum()


def support_arrays(magpie: np.ndarray, fractions: np.ndarray) -> dict[str, np.ndarray]:
    """Label-free chemical-support reference on the Version 2 training compositions."""
    from .domains import SupportScaler

    imputer = SimpleImputer(strategy="median", keep_empty_features=True).fit(magpie)
    filled = imputer.transform(magpie)
    scaler = SupportScaler(robust=True, floor_fraction=0.01).fit(filled)
    scaled = scaler.transform(filled)
    mean, components, explained = projection_state(scaled)
    return {"fractions": fractions, "scaled_training": scaled, "imputer": imputer.statistics_, "centre": scaler.center_,
            "scale": scaler.scale_, "minimum": filled.min(axis=0), "maximum": filled.max(axis=0),
            "pca_mean": mean, "pca_components": components, "pca_variance_ratio": explained}


def nearest_fraction_l1(query: np.ndarray, reference: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    d, j = [], []
    for start in range(0, len(query), 512):
        block = cdist(query[start:start + 512], reference, metric="cityblock")
        d.append(block.min(axis=1))
        j.append(block.argmin(axis=1))
    return np.concatenate(d), np.concatenate(j)
