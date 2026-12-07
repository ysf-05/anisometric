"""M10B Stage B engine: confirmatory evaluation of the frozen Stage A finalists.

The procedures below reuse the Stage A engine (``m10b_stage_a``) unchanged and port the
frozen Stage A runner logic one-to-one (O0, O0-S, F1-D2, F1-D3, E1a, A1-E1a, Z1, E1b and
the U0/U2/U4 interval procedures). Each evaluation unit (stage, repeat, fold) receives a
``Data`` copy in which every label outside the inner fit/selection/calibration roles is
masked to NaN, so held-out outcomes cannot enter fitting, selection or calibration.

Scoring helpers (repeat-averaged composition-balanced aggregation, the paired chemical-
system block bootstrap and the Holm step-down) are defined here so they can be tested on
synthetic data before any Stage B outcome is scored.
"""

from __future__ import annotations

import hashlib
import json
import pickle
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import m10b_stage_a as sa

ROOT = sa.ROOT
LOCAL = ROOT / "results" / "milestone10b" / "local" / "stage_b"
CFG_A = json.loads((ROOT / "configs/m10b_stage_a.json").read_text())
FAMILIES = ["xgb", "lgbm", "cat", "et", "rf"]
FAMILY_CODE = {f: i for i, f in enumerate(FAMILIES)}
X_CODE = {"D0": 0, "D1": 1, "D2": 2, "D3": 3, "D1E": 4}
N_SEARCH = 40
LEVELS = (0.8, 0.9, 0.95)
PRED_ROLES = ("selection", "calibration", "outer_test")
INNER = ("fit", "selection", "calibration")


def sha256_bytes(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def seed_for(fold: int, family: str, xname: str, task: str = "reg", positive: bool = False) -> int:
    """Frozen Stage A search-seed rule; Stage B passes its outer-fold index (0-4)."""
    return (CFG_A["search_seed_base"] + 1000 * fold + 10 * FAMILY_CODE.get(family, 9) + X_CODE[xname]
            + (100 if task == "cls" else 0) + (200 if positive else 0))


# --------------------------------------------------------------------------- data
def load_full(root: Path = ROOT) -> sa.Data:
    """All 4,604 audited records with cached label-free features (Stage B only)."""
    audited = pd.read_csv(root / "data/processed/audited_compositions.csv")
    index = pd.read_csv(root / "results/features/cache/row_index.csv")
    if not (index.sample_id.to_numpy() == audited.sample_id.to_numpy()).all():
        raise ValueError("Feature cache misaligned with audited rows")
    cache = root / "results/features/cache"
    X = {"D0": np.load(cache / "magpie_safe.npy"), "D1": np.load(cache / "combined.npy"),
         "FR": np.load(cache / "fractions.npy")}
    return sa.Data(rows=audited, X=X, folds=[])


def unit_roles(manifest: pd.DataFrame, rows: pd.DataFrame, stage: str, repeat: int, fold: int,
               exclude: np.ndarray | None = None) -> dict[str, np.ndarray]:
    """Role -> sorted row positions for one unit. ``exclude`` removes rows from inner roles."""
    block = manifest[(manifest.stage == stage) & (manifest.repeat == repeat) & (manifest.fold == fold)]
    if block.empty:
        raise ValueError(f"No manifest block {stage}/{repeat}/{fold}")
    position = pd.Series(np.arange(len(rows)), index=rows.sample_id)
    missing = set(block.sample_id) - set(position.index)
    if missing:
        raise ValueError(f"{len(missing)} manifest rows absent from loaded rows")
    roles = {r: np.sort(position.loc[block.sample_id[block.role == r]].to_numpy()) for r in (*INNER, "outer_test")}
    if exclude is not None:
        drop = set(np.flatnonzero(exclude))
        for r in INNER:
            roles[r] = np.array([i for i in roles[r] if i not in drop], dtype=int)
    check_roles(roles, rows)
    return roles


def check_roles(roles: dict[str, np.ndarray], rows: pd.DataFrame) -> None:
    """Roles are disjoint and keep compositions and chemical systems together."""
    seen: dict[str, str] = {}
    for key in ("canonical_id", "chemical_system"):
        owner: dict[str, str] = {}
        for role, idx in roles.items():
            for value in rows[key].to_numpy()[idx]:
                if owner.setdefault(value, role) != role:
                    raise ValueError(f"{key} {value} spans roles {owner[value]} and {role}")
    for role, idx in roles.items():
        for i in idx:
            if seen.setdefault(int(i), role) != role:
                raise ValueError(f"Row {i} in two roles")


def unit_data(base: sa.Data, roles: dict[str, np.ndarray]) -> sa.Data:
    """Copy of ``base`` whose labels are NaN everywhere except the inner roles."""
    rows = base.rows.copy()
    y = rows.gap_eV.to_numpy(dtype=float).copy()
    inner = np.zeros(len(rows), bool)
    for r in INNER:
        inner[roles[r]] = True
    if not np.isfinite(y[inner]).all():
        raise ValueError("Missing inner-role labels")
    y[~inner] = np.nan
    rows["gap_eV"] = y
    return sa.Data(rows=rows, X=base.X, folds=[roles], pairs=base.pairs)


# ------------------------------------------------------------------- procedures
def predict_roles(model, spec: dict, data: sa.Data) -> dict[str, dict]:
    out = {}
    for role in PRED_ROLES:
        idx = data.folds[0][role]
        out[role] = {"idx": idx, **sa.predict_spec(model, spec, data, idx)}
    return out


def lgbm_fixed(objective: str, alpha: float | None = None) -> dict:
    p = {"num_leaves": 31, "learning_rate": 0.05, "n_estimators": 400, "min_child_samples": 20,
         "objective": objective}
    if alpha is not None:
        p["alpha"] = alpha
    return p


def constant_interval(canonical_c, y_c, pc, pt, level):
    q = sa.conformal_quantile(sa.composition_max(canonical_c, np.abs(y_c - pc)).to_numpy(), level)
    return np.maximum(pt - q, 0.0), pt + q, q


def scaled_interval(canonical_c, y_c, pc, pt, s_c, s_t, level):
    q = sa.conformal_quantile(sa.composition_max(canonical_c, np.abs(y_c - pc) / s_c).to_numpy(), level)
    return np.maximum(pt - q * s_t, 0.0), pt + q * s_t, q


def mondrian_interval(canonical_c, y_c, pc, pt, level):
    lo, hi = np.empty_like(pt), np.empty_like(pt)
    qs = {}
    for g in (True, False):
        mc, mt = (pc < 0.1) == g, (pt < 0.1) == g
        q = sa.conformal_quantile(sa.composition_max(canonical_c[mc], np.abs(y_c[mc] - pc[mc])).to_numpy(), level)
        lo[mt], hi[mt] = pt[mt] - q, pt[mt] + q
        qs["predicted_zero" if g else "predicted_positive"] = q
    return np.maximum(lo, 0.0), hi, qs


def run_o0(data: sa.Data) -> dict:
    from .m4_analogy import correction

    f = data.folds[0]
    y = data.rows.gap_eV.to_numpy()
    canonical = data.rows.canonical_id.to_numpy()
    t0 = time.perf_counter()
    spec = {"kind": "o0"}
    model = sa.fit_spec(spec, data, f["fit"])
    preds = predict_roles(model, spec, data)
    t_fit = time.perf_counter() - t0
    oof = sa.grouped_oof(spec, data, f["fit"])
    o0s = {}
    for role, entry in preds.items():
        res = sa.strict_anchor_residuals(data, spec, 0, entry["idx"], oof_points=oof)
        o0s[role] = {"idx": entry["idx"], "point": correction(entry["point"], res, CFG_A["O0S_alpha"]),
                     "strict_residual": res}
    C = f["calibration"]
    pc, pt = preds["calibration"]["point"], preds["outer_test"]["point"]
    intervals = {}
    for level in LEVELS:
        lo, hi, q = constant_interval(canonical[C], y[C], pc, pt, level)
        intervals[("O0", "U0_constant", level)] = {"lo": lo, "hi": hi, "q": q}
    return {"O0": {"spec": spec, "preds": preds, "fit_seconds": t_fit},
            "O0S": {"spec": {"kind": "o0s", "alpha": CFG_A["O0S_alpha"]}, "preds": o0s},
            "intervals": intervals, "seconds": time.perf_counter() - t0}


def run_f1(data: sa.Data, fold_index: int, xname: str, family: str = "lgbm") -> dict:
    f = data.folds[0]
    t0 = time.perf_counter()
    cols = None
    if xname == "D3":
        cols = sa.correlation_filter(data.X["D2"][f["fit"]], CFG_A["d3_correlation_threshold"])
    spec, trials = sa.search(family, "D2", data, 0, N_SEARCH, seed_for(fold_index, family, xname), columns=cols)
    t1 = time.perf_counter()
    model = sa.fit_spec(spec, data, f["fit"])
    preds = predict_roles(model, spec, data)
    return {"spec": spec, "preds": preds, "trials": trials, "search_seconds": t1 - t0,
            "fit_seconds": time.perf_counter() - t1, "seconds": time.perf_counter() - t0}


def run_e1a(data: sa.Data, f1d3: dict, f1d2: dict) -> dict:
    """E1a prediction-level mean, A1 strict correction and the U0/U2/U4 interval finalists."""
    from .m4_analogy import correction

    f = data.folds[0]
    y = data.rows.gap_eV.to_numpy()
    canonical = data.rows.canonical_id.to_numpy()
    t0 = time.perf_counter()
    spec = {"kind": "mean", "members": [f1d3["spec"], f1d2["spec"]], "member_names": ["F1_lgbm_D3", "F1_lgbm_D2"]}
    preds = {}
    for role in PRED_ROLES:
        a, b = f1d3["preds"][role], f1d2["preds"][role]
        if not np.array_equal(a["idx"], b["idx"]):
            raise ValueError("E1a members misaligned")
        preds[role] = {"idx": a["idx"], "point": (a["point"] + b["point"]) / 2}
    # one grouped OOF of E1a within inner fit, shared by A1 and U2 (as in Stage A)
    oof = sa.grouped_oof(spec, data, f["fit"])
    t_oof = time.perf_counter() - t0
    sel, T, C = f["selection"], f["outer_test"], f["calibration"]
    res_s = sa.strict_anchor_residuals(data, spec, 0, sel, oof_points=oof)
    res_t = sa.strict_anchor_residuals(data, spec, 0, T, oof_points=oof)
    ps, pt, pc = preds["selection"]["point"], preds["outer_test"]["point"], preds["calibration"]["point"]
    elig = ~np.isnan(res_s)
    choices = []
    for a in CFG_A["correction_strengths"]:
        mae = sa.cb_mae(y[sel][elig], correction(ps, res_s, a)[elig], canonical[sel][elig]) if elig.any() else np.inf
        choices.append((mae, a))
    alpha = min(choices)[1]
    a1 = {"spec": {"kind": "a1", "base": "E1a_mean", "alpha": alpha, "selection_choices": choices},
          "preds": {"outer_test": {"idx": T, "point": correction(pt, res_t, alpha), "strict_residual": res_t}}}
    floor = CFG_A["uncertainty_floor_eV"]
    scale_model = sa.make_learner("lgbm", lgbm_fixed("regression"))
    scale_model.fit(data.X["D1"][f["fit"]], np.abs(y[f["fit"]] - oof))
    s_c = np.maximum(scale_model.predict(data.X["D1"][C]), floor)
    s_t = np.maximum(scale_model.predict(data.X["D1"][T]), floor)
    intervals = {}
    for level in LEVELS:
        lo, hi, q = constant_interval(canonical[C], y[C], pc, pt, level)
        intervals[("E1a_mean", "U0_constant", level)] = {"lo": lo, "hi": hi, "q": q}
        lo, hi, q = scaled_interval(canonical[C], y[C], pc, pt, s_c, s_t, level)
        intervals[("E1a_mean", "U2_learned_scale", level)] = {"lo": lo, "hi": hi, "q": q}
        lo, hi, q = mondrian_interval(canonical[C], y[C], pc, pt, level)
        intervals[("E1a_mean", "U4_mondrian_zero", level)] = {"lo": lo, "hi": hi, "q": q}
    return {"E1a_mean": {"spec": spec, "preds": preds}, "A1_E1a_mean": a1, "intervals": intervals,
            "oof_seconds": t_oof, "seconds": time.perf_counter() - t0}


def run_z1(data: sa.Data, fold_index: int, family: str = "lgbm", xname: str = "D0") -> dict:
    f = data.folds[0]
    y = data.rows.gap_eV.to_numpy()
    canonical = data.rows.canonical_id.to_numpy()
    t0 = time.perf_counter()
    cspec, tr1 = sa.search(family, xname, data, 0, N_SEARCH, seed_for(fold_index, family, xname, "cls"), task="cls")
    rspec, tr2 = sa.search(family, xname, data, 0, N_SEARCH, seed_for(fold_index, family, xname, positive=True),
                           positive=True)
    model = sa.fit_spec({"kind": "hurdle", "classifier": cspec, "regressor": rspec}, data, f["fit"])
    sel = f["selection"]
    p = sa.predict_spec(model[0], cspec, data, sel)["p"]
    mu = sa.predict_spec(model[1], rspec, data, sel)["point"]
    options = [("soft", None, sa.cb_mae(y[sel], p * mu, canonical[sel]))]
    for tau in sorted(CFG_A["hurdle_tau_grid"], key=lambda t: (abs(t - 0.5), t)):
        options.append(("hard", tau, sa.cb_mae(y[sel], np.where(p >= tau, mu, 0.0), canonical[sel])))
    comb, tau, _ = min(options, key=lambda o: o[2])
    spec = {"kind": "hurdle", "classifier": cspec, "regressor": rspec, "combination": comb,
            "tau": tau if tau is not None else 0.5, "selection_options": options}
    preds = predict_roles(model, spec, data)
    return {"spec": spec, "preds": preds, "trials": tr1 + tr2, "seconds": time.perf_counter() - t0}


def run_e1b_search(data: sa.Data, fold_index: int, family: str) -> dict:
    t0 = time.perf_counter()
    spec, trials = sa.search(family, "D0", data, 0, N_SEARCH, seed_for(fold_index, family, "D0"))
    return {"spec": spec, "trials": trials, "seconds": time.perf_counter() - t0}


def stack_experts(selected: dict[str, dict]) -> list[dict]:
    experts = [selected[fam] for fam in FAMILIES]
    fixed = CFG_A["stack_experts_fixed"]
    experts.append({"kind": "single", "family": "knn", "X": "D0", "params": fixed["knn"]})
    experts.append({"kind": "single", "family": "krr", "X": "D0",
                    "params": {"kernel": "rbf", "alpha": 1.0, "gamma": 1.0 / 126}})
    mlp = dict(fixed["mlp"])
    mlp["hidden_layer_sizes"] = tuple(mlp["hidden_layer_sizes"])
    experts.append({"kind": "single", "family": "mlp", "X": "D0", "params": mlp})
    return experts


def run_e1b_stack(data: sa.Data, selected: dict[str, dict]) -> dict:
    f = data.folds[0]
    y = data.rows.gap_eV.to_numpy()
    canonical = data.rows.canonical_id.to_numpy()
    t0 = time.perf_counter()
    experts = stack_experts(selected)
    P = np.column_stack([sa.grouped_oof(e, data, f["fit"]) for e in experts])
    weights = sa.simplex_weights(P, y[f["fit"]], sa.comp_weights(canonical[f["fit"]]))
    spec = {"kind": "stack", "experts": experts, "weights": weights.tolist(),
            "expert_names": [e["family"] + "_" + e["X"] for e in experts]}
    model = sa.fit_spec(spec, data, f["fit"])
    t_fit = time.perf_counter()
    preds = predict_roles(model, spec, data)
    return {"spec": spec, "preds": preds, "seconds": time.perf_counter() - t0,
            "predict_seconds": time.perf_counter() - t_fit}


# ------------------------------------------------------------------ checkpoints
def binding(code_hashes: dict, config_hashes: dict, manifest_hash: str, unit: str, step: str) -> str:
    blob = json.dumps({"code": code_hashes, "config": config_hashes, "manifest": manifest_hash,
                       "unit": unit, "step": step}, sort_keys=True).encode()
    return sha256_bytes(blob)


def save_step(path: Path, payload: dict, bind: str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    blob = pickle.dumps({"binding": bind, "payload": payload})
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(blob)
    tmp.replace(path)
    return sha256_bytes(blob)


def load_step(path: Path, bind: str) -> dict | None:
    """Return a completed step only if it was produced under the identical binding."""
    if not path.exists():
        return None
    obj = pickle.loads(path.read_bytes())
    if obj["binding"] != bind:
        raise ValueError(f"Checkpoint {path.name} was produced under a different code/config binding")
    return obj["payload"]


# ---------------------------------------------------------------- scoring maths
def composition_weights(canonical: np.ndarray) -> np.ndarray:
    return sa.comp_weights(canonical)


def paired_bootstrap(values: dict[str, np.ndarray], reference: str, mask: np.ndarray, weight: np.ndarray,
                     systems: np.ndarray, system_universe: np.ndarray, replicates: int, seed: int) -> dict:
    """Paired chemical-system block bootstrap on long-format (repeat x record) rows.

    Each row carries ``weight`` = composition weight / n_repeats, so summing over repeats gives
    repeat-averaged composition-balanced quantities: repeats are never independent observations.
    ``mask`` selects the population (it may vary by repeat, e.g. O0's predicted window).
    All candidates share the same system draws (common random numbers). Returns, per candidate,
    the point difference (candidate - reference) and the bootstrap replicate differences.
    """
    codes = pd.Index(system_universe).get_indexer(systems)
    if (codes < 0).any():
        raise ValueError("System outside bootstrap universe")
    k = len(system_universe)
    w = weight * mask
    sw = np.bincount(codes, weights=w, minlength=k)
    ref = np.bincount(codes, weights=w * values[reference], minlength=k)
    rng = np.random.default_rng(seed)
    counts = np.stack([np.bincount(rng.integers(0, k, size=k), minlength=k) for _ in range(replicates)])
    denom = counts @ sw
    out = {}
    for name, v in values.items():
        if name == reference:
            continue
        s = np.bincount(codes, weights=w * v, minlength=k)
        out[name] = {"delta": float((s.sum() - ref.sum()) / sw.sum()),
                     "replicates": (counts @ s - counts @ ref) / denom}
    return out


def holm_upper(replicates: dict[str, np.ndarray], deltas: dict[str, float], alpha: float = 0.025) -> pd.DataFrame:
    """Holm step-down on one-sided bootstrap p-values (H0: delta >= 0).

    p_i = (1 + #{replicate_i >= 0}) / (B + 1). Ranked by p (ties: delta, then name), the
    finalist at rank r has adjusted upper bound = quantile(replicates, 1 - alpha / (m - r + 1)).
    A finalist passes only if its own and every better-ranked bound is below zero.
    """
    m = len(replicates)
    rows = []
    for name, rep in replicates.items():
        p = (1 + int(np.sum(rep >= 0))) / (len(rep) + 1)
        rows.append({"candidate": name, "delta": deltas[name], "p_one_sided": p})
    frame = pd.DataFrame(rows).sort_values(["p_one_sided", "delta", "candidate"]).reset_index(drop=True)
    still = True
    bounds, passes, levels = [], [], []
    for r, row in frame.iterrows():
        level = 1 - alpha / (m - r)
        bound = float(np.quantile(replicates[row.candidate], level))
        still = still and bound < 0
        bounds.append(bound)
        passes.append(still)
        levels.append(level)
    frame["holm_rank"] = np.arange(1, m + 1)
    frame["holm_quantile_level"] = levels
    frame["holm_adjusted_upper"] = bounds
    frame["holm_pass"] = passes
    frame["p_holm_adjusted"] = np.minimum(1, np.maximum.accumulate(frame.p_one_sided * (m - np.arange(m))))
    return frame
