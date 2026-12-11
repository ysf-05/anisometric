"""Run M10B Stage A phases on the frozen design-pool partitions.

Usage: python scripts/m10b_stage_a.py {pilot|tier1|tier1x|tier1b|uncertainty} [--folds 0,1,...]
Record-level predictions/specs go to ignored results/milestone10b/local/stage_a/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pickle
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from bandgap_atlas import m10b_stage_a as sa
from bandgap_atlas.analogues import match_pairs

ROOT = sa.ROOT
LOCAL = sa.LOCAL
OUT = ROOT / "results" / "milestone10b" / "stage_a"
CFG = json.loads((ROOT / "configs/m10b_stage_a.json").read_text())
FAMILIES = ["xgb", "lgbm", "cat", "et", "rf"]
FAMILY_CODE = {f: i for i, f in enumerate(FAMILIES)}
X_CODE = {"D0": 0, "D1": 1, "D2": 2, "D3": 3, "D1E": 4}
N_SEARCH = 40
LEVELS = (0.8, 0.9, 0.95)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def seed_for(fold: int, family: str, xname: str, task: str = "reg", positive: bool = False) -> int:
    return (CFG["search_seed_base"] + 1000 * fold + 10 * FAMILY_CODE.get(family, 9) + X_CODE[xname]
            + (100 if task == "cls" else 0) + (200 if positive else 0))


def save(obj, name: str) -> None:
    LOCAL.mkdir(parents=True, exist_ok=True)
    with open(LOCAL / f"{name}.pkl", "wb") as fh:
        pickle.dump(obj, fh)


def load(name: str):
    with open(LOCAL / f"{name}.pkl", "rb") as fh:
        return pickle.load(fh)


def exists(name: str) -> bool:
    return (LOCAL / f"{name}.pkl").exists()


def get_data() -> sa.Data:
    data = sa.load_design(ROOT)
    if exists("features_extra"):
        extra = load("features_extra")
    else:
        started = time.perf_counter()
        d2, d2_names = sa.d2_block(data.rows)
        emb_dir = ROOT / "data/external/aviary_embeddings"
        paths = {"megnet16": emb_dir / "megnet16.json", "cgcnn92": emb_dir / "cgcnn92.json"}
        for key, path in paths.items():
            if sha256(path) != CFG["embeddings"][f"{key}_sha256"]:
                raise ValueError(f"Embedding hash mismatch: {key}")
        emb, emb_names, missing = sa.embedding_block(data.rows, paths)
        extra = {"d2": d2, "d2_names": d2_names, "emb": emb, "emb_names": emb_names,
                 "emb_missing_elements": missing, "seconds": time.perf_counter() - started,
                 "d2_missing_values": int(np.isnan(d2).sum())}
        save(extra, "features_extra")
    data.X["D2"] = np.column_stack([data.X["D0"], extra["d2"]])
    data.X["D1E"] = np.column_stack([data.X["D1"], extra["emb"]])
    data.pairs = match_pairs(sa.design_materials(data.rows))
    return data


def predict_roles(model, spec, data, fold) -> list[dict]:
    out = []
    for role in ("selection", "calibration", "outer_test"):
        idx = data.folds[fold][role]
        pred = sa.predict_spec(model, spec, data, idx)
        out.append({"role": role, "idx": idx, **pred})
    return out


def record(store: dict, name: str, fold: int, spec: dict, preds: list[dict], seconds: float) -> None:
    store.setdefault(name, {})[fold] = {"spec": spec, "preds": preds, "fit_seconds": seconds}


def fit_and_record(store, name, fold, spec, data):
    started = time.perf_counter()
    model = sa.fit_spec(spec, data, data.folds[fold]["fit"])
    preds = predict_roles(model, spec, data, fold)
    record(store, name, fold, spec, preds, time.perf_counter() - started)
    return model


def pooled_test_cbmae(store: dict, name: str, data: sa.Data) -> float:
    y = data.rows.gap_eV.to_numpy()
    idx = np.concatenate([store[name][f]["preds"][2]["idx"] for f in sorted(store[name])])
    p = np.concatenate([store[name][f]["preds"][2]["point"] for f in sorted(store[name])])
    return sa.cb_mae(y[idx], p, data.rows.canonical_id.to_numpy()[idx])


def receipt(phase: str, extra: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    code = ["src/bandgap_atlas/m10b_stage_a.py", "scripts/m10b_stage_a.py", "src/bandgap_atlas/m10b_protocol.py"]
    import catboost
    import lightgbm
    import sklearn
    import xgboost

    body = {
        "phase": phase, "finished_utc": datetime.now(timezone.utc).isoformat(),
        "git_head": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
        "code_sha256": {c: sha256(ROOT / c) for c in code},
        "config_sha256": {c: sha256(ROOT / c) for c in ["configs/m10b_stage_a.json", "configs/m10b_protocol.json"]},
        "partition_manifest_sha256": sha256(ROOT / "results/milestone10b/local/m10b_partitions.csv"),
        "environment": {"python": sys.version.split()[0], "platform": platform.platform(),
                        "xgboost": xgboost.__version__, "lightgbm": lightgbm.__version__,
                        "catboost": catboost.__version__, "sklearn": sklearn.__version__,
                        "numpy": np.__version__, "pandas": pd.__version__},
        "information_boundary": "design pool only; evaluation-pool labels never loaded",
        **extra,
    }
    (OUT / f"receipt_{phase}.json").write_text(json.dumps(body, indent=2, default=str) + "\n")


# ------------------------------------------------------------------------ phases
def phase_pilot(data: sa.Data) -> None:
    timings = []
    fold = 0
    f = data.folds[fold]
    started = time.perf_counter()
    sa.fit_spec({"kind": "o0"}, data, f["fit"])
    timings.append({"learner": "O0", "X": "D0", "seconds": time.perf_counter() - started})
    for family in FAMILIES:
        for xname in ("D0", "D1"):
            configs = sa.sample_configs(family, N_SEARCH, seed_for(fold, family, xname))
            for params in configs[:3]:
                spec = {"kind": "single", "family": family, "X": xname, "params": params}
                t = time.perf_counter()
                sa.fit_spec(spec, data, f["fit"])
                timings.append({"learner": family, "X": xname, "seconds": time.perf_counter() - t,
                                "params": json.dumps(params, sort_keys=True)})
    frame = pd.DataFrame(timings)
    per = frame.groupby("learner").seconds.mean()
    n_cfg = {"xgb": 40, "lgbm": 40, "cat": 40, "et": 12, "rf": 12}
    projection_h = sum(per[k] * n_cfg[k] * 2 * 5 for k in n_cfg) / 3600
    OUT.mkdir(parents=True, exist_ok=True)
    frame.to_csv(OUT / "pilot_timings.csv", index=False)
    extra = load("features_extra")
    receipt("pilot", {"pilot_fold": 0, "mean_seconds_per_fit": per.to_dict(),
                      "projected_tier1_search_hours": projection_h,
                      "descriptor_seconds": extra["seconds"], "d2_missing_values": extra["d2_missing_values"],
                      "embedding_missing_elements": extra["emb_missing_elements"],
                      "note": "timing only; pilot fits are not used for any selection"})
    print(per.round(2).to_dict(), "projected Tier-1 search hours:", round(projection_h, 2))


def phase_tier1(data: sa.Data, folds: list[int]) -> None:
    store = load("tier1") if exists("tier1") else {}
    trials = load("tier1_trials") if exists("tier1_trials") else []
    for fold in folds:
        if "O0" not in store or fold not in store["O0"]:
            fit_and_record(store, "O0", fold, {"kind": "o0"}, data)
        for family in FAMILIES:
            for xname in ("D0", "D1"):
                name = f"{family}_{xname}"
                if name in store and fold in store[name]:
                    continue
                t0 = time.perf_counter()
                spec, tr = sa.search(family, xname, data, fold, N_SEARCH, seed_for(fold, family, xname))
                trials += tr
                fit_and_record(store, name, fold, spec, data)
                print(f"fold {fold} {name}: {time.perf_counter() - t0:.0f}s", flush=True)
                save(store, "tier1")
                save(trials, "tier1_trials")
        save(store, "tier1")
    summary = {name: pooled_test_cbmae(store, name, data) for name in store if len(store[name]) == 5}
    receipt("tier1", {"completed_folds": sorted({f for v in store.values() for f in v}),
                      "pooled_stage_a_cb_mae": summary,
                      "search_seconds_total": float(sum(t["seconds"] for t in trials))})
    print(json.dumps(summary, indent=1))


def best_tier1(store: dict, data: sa.Data) -> tuple[str, str]:
    scores = {n: pooled_test_cbmae(store, n, data) for n in store if n != "O0"}
    name = min(sorted(scores), key=lambda k: scores[k])
    family, xname = name.split("_")
    return family, xname


def phase_tier1x(data: sa.Data, folds: list[int]) -> None:
    t1 = load("tier1")
    family, xname = best_tier1(t1, data)
    store = load("tier1x") if exists("tier1x") else {}
    trials = load("tier1x_trials") if exists("tier1x_trials") else []
    y = data.rows.gap_eV.to_numpy()
    canonical = data.rows.canonical_id.to_numpy()
    for fold in folds:
        f = data.folds[fold]
        # F1: D2 and D3 with the best Tier-1 learner
        for xn in ("D2", "D3"):
            name = f"F1_{family}_{xn}"
            if name in store and fold in store[name]:
                continue
            cols = None
            source = "D2"
            if xn == "D3":
                cols = sa.correlation_filter(data.X["D2"][f["fit"]], CFG["d3_correlation_threshold"])
            spec, tr = sa.search(family, source, data, fold, N_SEARCH, seed_for(fold, family, xn), columns=cols)
            trials += tr
            fit_and_record(store, name, fold, spec, data)
            save(store, "tier1x")
        # Z1: hurdle with best family on best descriptor set
        name = f"Z1_{family}_{xname}"
        if name not in store or fold not in store[name]:
            cspec, tr1 = sa.search(family, xname, data, fold, N_SEARCH, seed_for(fold, family, xname, "cls"), task="cls")
            rspec, tr2 = sa.search(family, xname, data, fold, N_SEARCH, seed_for(fold, family, xname, positive=True), positive=True)
            trials += tr1 + tr2
            started = time.perf_counter()
            model = sa.fit_spec({"kind": "hurdle", "classifier": cspec, "regressor": rspec}, data, f["fit"])
            sel = f["selection"]
            p = sa.predict_spec(model[0], cspec, data, sel)["p"]
            mu = sa.predict_spec(model[1], rspec, data, sel)["point"]
            options = [("soft", None, sa.cb_mae(y[sel], p * mu, canonical[sel]))]
            for tau in sorted(CFG["hurdle_tau_grid"], key=lambda t: (abs(t - 0.5), t)):
                options.append(("hard", tau, sa.cb_mae(y[sel], np.where(p >= tau, mu, 0.0), canonical[sel])))
            comb, tau, _ = min(options, key=lambda o: o[2])
            spec = {"kind": "hurdle", "classifier": cspec, "regressor": rspec, "combination": comb,
                    "tau": tau if tau is not None else 0.5, "selection_options": options}
            preds = predict_roles(model, spec, data, fold)
            record(store, name, fold, spec, preds, time.perf_counter() - started)
            save(store, "tier1x")
            save(trials, "tier1x_trials")
        # O0-S: frozen strict correction alpha 0.5 on O0
        if "O0S" not in store or fold not in store["O0S"]:
            started = time.perf_counter()
            base = t1["O0"][fold]
            oof = sa.grouped_oof({"kind": "o0"}, data, f["fit"])
            preds = []
            for entry in base["preds"]:
                res = sa.strict_anchor_residuals(data, {"kind": "o0"}, fold, entry["idx"], oof_points=oof)
                from bandgap_atlas.m4_analogy import correction

                preds.append({"role": entry["role"], "idx": entry["idx"],
                              "point": correction(entry["point"], res, CFG["O0S_alpha"]),
                              "strict_residual": res, "base": entry["point"]})
            record(store, "O0S", fold, {"kind": "o0s", "alpha": CFG["O0S_alpha"], "fit_oof": oof}, preds,
                   time.perf_counter() - started)
            save(store, "tier1x")
        print(f"tier1x fold {fold} done", flush=True)
    save(trials, "tier1x_trials")
    receipt("tier1x", {"best_tier1_family": family, "best_tier1_X": xname,
                       "adaptive_selection_note": "best Tier-1 learner chosen from Stage A pooled outer-test results (exploratory)",
                       "pooled_stage_a_cb_mae": {n: pooled_test_cbmae(store, n, data) for n in store if len(store[n]) == 5}})


def stack_experts(t1: dict, fold: int, xname: str) -> list[dict]:
    experts = [t1[f"{fam}_{xname}"][fold]["spec"] for fam in ("xgb", "lgbm", "cat", "et", "rf")]
    fixed = CFG["stack_experts_fixed"]
    experts.append({"kind": "single", "family": "knn", "X": "D0", "params": fixed["knn"]})
    experts.append({"kind": "single", "family": "krr", "X": "D0",
                    "params": {"kernel": "rbf", "alpha": 1.0, "gamma": 1.0 / 126}})
    mlp = dict(fixed["mlp"])
    mlp["hidden_layer_sizes"] = tuple(mlp["hidden_layer_sizes"])
    experts.append({"kind": "single", "family": "mlp", "X": "D0", "params": mlp})
    return experts


def phase_tier1b(data: sa.Data, folds: list[int]) -> None:
    t1, t1x = load("tier1"), load("tier1x")
    family, xname = best_tier1(t1, data)
    store = load("tier1b") if exists("tier1b") else {}
    trials = load("tier1b_trials") if exists("tier1b_trials") else []
    y = data.rows.gap_eV.to_numpy()
    canonical = data.rows.canonical_id.to_numpy()
    phase_start = time.perf_counter()
    for fold in folds:
        f = data.folds[fold]
        name = f"P1_{family}_D1E"
        if name not in store or fold not in store[name]:
            spec, tr = sa.search(family, "D1E", data, fold, N_SEARCH, seed_for(fold, family, "D1E"))
            trials += tr
            fit_and_record(store, name, fold, spec, data)
            save(store, "tier1b")
        name = "E1b_stack"
        if name not in store or fold not in store[name]:
            started = time.perf_counter()
            experts = stack_experts(t1, fold, xname)
            P = np.column_stack([sa.grouped_oof(e, data, f["fit"]) for e in experts])
            weights = sa.simplex_weights(P, y[f["fit"]], sa.comp_weights(canonical[f["fit"]]))
            spec = {"kind": "stack", "experts": experts, "weights": weights.tolist(),
                    "expert_names": [e["family"] + "_" + e["X"] for e in experts]}
            model = sa.fit_spec(spec, data, f["fit"])
            record(store, name, fold, spec, predict_roles(model, spec, data, fold), time.perf_counter() - started)
            save(store, "tier1b")
        print(f"tier1b fold {fold} done ({time.perf_counter() - phase_start:.0f}s)", flush=True)
    save(trials, "tier1b_trials")
    # E1a: equal-weight mean of the two best Stage A point pipelines (prediction-level, no refit)
    pools = {**t1, **t1x, **store}
    candidates = {n: pooled_test_cbmae(pools, n, data) for n in pools
                  if n not in ("O0", "O0S", "E1b_stack") and len(pools[n]) == 5}
    top = sorted(candidates, key=lambda k: candidates[k])[:2]
    store["E1a_mean"] = {}
    for fold in range(5):
        a, b = pools[top[0]][fold], pools[top[1]][fold]
        preds = [{"role": pa["role"], "idx": pa["idx"], "point": (pa["point"] + pb["point"]) / 2}
                 for pa, pb in zip(a["preds"], b["preds"], strict=True)]
        record(store, "E1a_mean", fold, {"kind": "mean", "members": [a["spec"], b["spec"]], "member_names": top},
               preds, 0.0)
    save(store, "tier1b")
    receipt("tier1b", {"best_tier1_family": family, "best_tier1_X": xname, "E1a_members": top,
                       "tier1b_wall_seconds_this_run": time.perf_counter() - phase_start,
                       "budget_hours": CFG["budgets"]["tier1b_wall_hours"],
                       "pooled_stage_a_cb_mae": {n: pooled_test_cbmae(store, n, data) for n in store if len(store[n]) == 5}})


# ------------------------------------------------------------------ descriptor ablation
ABLATIONS = {
    # protocol decision 8: heuristic gap-like elemental quantities are labelled and ablated
    "noGapHeuristics": ["gap_AO", "HOMO_energy", "LUMO_energy", "band center"],
    # mechanism diagnostic for the most important D2 feature (charge-balance feasibility)
    "noCompoundPossible": ["compound possible"],
}


def phase_ablation(data: sa.Data, folds: list[int]) -> None:
    """Exploratory F1 sensitivity: same search seeds as F1 D2, with named D2 features removed. Not gate-eligible."""
    t1 = load("tier1")
    family, _ = best_tier1(t1, data)
    names = list(load("features_extra")["d2_names"])
    n0 = data.X["D0"].shape[1]
    store = load("ablation") if exists("ablation") else {}
    trials = load("ablation_trials") if exists("ablation_trials") else []
    for fold in folds:
        for tag, drop in ABLATIONS.items():
            name = f"F1abl_{family}_D2_{tag}"
            if name in store and fold in store[name]:
                continue
            missing = [d for d in drop if d not in names]
            if missing:
                raise ValueError(f"Unknown D2 features: {missing}")
            cols = [i for i in range(n0 + len(names)) if i < n0 or names[i - n0] not in drop]
            spec, tr = sa.search(family, "D2", data, fold, N_SEARCH, seed_for(fold, family, "D2"), columns=cols)
            trials += tr
            fit_and_record(store, name, fold, spec, data)
            save(store, "ablation")
        print(f"ablation fold {fold} done", flush=True)
    save(trials, "ablation_trials")
    receipt("ablation", {"best_tier1_family": family, "ablations": ABLATIONS,
                         "note": "exploratory sensitivity; same search seeds as F1 D2; not gate-eligible",
                         "pooled_stage_a_cb_mae": {n: pooled_test_cbmae(store, n, data) for n in store if len(store[n]) == 5}})


# ------------------------------------------------------------------ uncertainty
def lgbm_fixed(objective: str, alpha: float | None = None) -> dict:
    p = {"num_leaves": 31, "learning_rate": 0.05, "n_estimators": 400, "min_child_samples": 20,
         "objective": objective}
    if alpha is not None:
        p["alpha"] = alpha
    return p


def phase_uncertainty(data: sa.Data, folds: list[int]) -> None:
    from bandgap_atlas.m4_analogy import correction

    pools = {**load("tier1"), **load("tier1x"), **load("tier1b")}
    scores = {n: pooled_test_cbmae(pools, n, data) for n in pools if n not in ("O0", "O0S") and len(pools[n]) == 5}
    best = min(sorted(scores), key=lambda k: scores[k])
    hurdle = next(n for n in pools if n.startswith("Z1_"))
    store = load("uncertainty") if exists("uncertainty") else {}
    y = data.rows.gap_eV.to_numpy()
    canonical = data.rows.canonical_id.to_numpy()
    seeds = CFG["bootstrap_member_seeds"]
    floor = CFG["uncertainty_floor_eV"]
    for fold in folds:
        if fold in store:
            continue
        f = data.folds[fold]
        C, T = f["calibration"], f["outer_test"]
        out = {"intervals": [], "a1": None}
        for base_name in ("O0", best):
            entry = pools[base_name][fold]
            spec = entry["spec"] if base_name != "O0" else {"kind": "o0"}
            pc = entry["preds"][1]["point"]
            pt = entry["preds"][2]["point"]
            started = time.perf_counter()
            members_c, members_t = [], []
            for s in seeds:
                idx = sa.system_bootstrap(f["fit"], data, s)
                m = sa.fit_spec(spec, data, idx)
                members_c.append(sa.predict_spec(m, spec, data, C)["point"])
                members_t.append(sa.predict_spec(m, spec, data, T)["point"])
            sd_c = np.std(members_c, axis=0, ddof=1)
            sd_t = np.std(members_t, axis=0, ddof=1)
            oof = sa.grouped_oof(spec, data, f["fit"])
            scale_model = sa.make_learner("lgbm", lgbm_fixed("regression"))
            scale_model.fit(data.X["D1"][f["fit"]], np.abs(y[f["fit"]] - oof))
            s_c = np.maximum(scale_model.predict(data.X["D1"][C]), floor)
            s_t = np.maximum(scale_model.predict(data.X["D1"][T]), floor)
            aux_seconds = time.perf_counter() - started
            for level in LEVELS:
                def add(method, lo, hi, zero=None, _base=base_name, _level=level, _idx=T, _store=out):
                    _store["intervals"].append({"base": _base, "method": method, "level": _level,
                                                "idx": _idx, "lo": np.maximum(lo, 0.0), "hi": hi,
                                                "zero_included": zero})
                # U0 constant
                q = sa.conformal_quantile(sa.composition_max(canonical[C], np.abs(y[C] - pc)).to_numpy(), level)
                add("U0_constant", pt - q, pt + q)
                # U1 ensemble SD
                sc = np.maximum(sd_c, floor)
                q = sa.conformal_quantile(sa.composition_max(canonical[C], np.abs(y[C] - pc) / sc).to_numpy(), level)
                st = np.maximum(sd_t, floor)
                add("U1_ensemble_sd", pt - q * st, pt + q * st)
                # U2 learned residual scale
                q = sa.conformal_quantile(sa.composition_max(canonical[C], np.abs(y[C] - pc) / s_c).to_numpy(), level)
                add("U2_learned_scale", pt - q * s_t, pt + q * s_t)
                # U4 Mondrian by predicted zero
                lo, hi = np.empty_like(pt), np.empty_like(pt)
                for g in (True, False):
                    mc, mt = (pc < 0.1) == g, (pt < 0.1) == g
                    q = sa.conformal_quantile(sa.composition_max(canonical[C][mc], np.abs(y[C][mc] - pc[mc])).to_numpy(), level)
                    lo[mt], hi[mt] = pt[mt] - q, pt[mt] + q
                add("U4_mondrian_zero", lo, hi)
            out.setdefault("aux_seconds", {})[base_name] = aux_seconds
            # A1 / O0-S style correction on the best base (alpha selected on selection)
            if base_name == best:
                res_s = sa.strict_anchor_residuals(data, spec, fold, f["selection"], oof_points=oof)
                res_t = sa.strict_anchor_residuals(data, spec, fold, T, oof_points=oof)
                ps = entry["preds"][0]["point"]
                elig = ~np.isnan(res_s)
                sel = f["selection"]
                choices = []
                for a in CFG["correction_strengths"]:
                    mae = sa.cb_mae(y[sel][elig], correction(ps, res_s, a)[elig], canonical[sel][elig]) if elig.any() else np.inf
                    choices.append((mae, a))
                alpha = min(choices)[1]
                out["a1"] = {"alpha": alpha, "idx": T, "point": correction(pt, res_t, alpha),
                             "strict_residual": res_t, "selection_choices": choices}
        # U3 CQR (model-free of the point pipeline) and U5 zero-inflated sets
        Xf, Xc, Xt = data.X["D1"][f["fit"]], data.X["D1"][C], data.X["D1"][T]
        zero_p = pools[hurdle][fold]["preds"]
        p_c, p_t = zero_p[1]["p"], zero_p[2]["p"]
        pos_f = f["fit"][y[f["fit"]] > 0]
        pos_c = y[C] > 0
        for level in LEVELS:
            a = 1 - level
            lo_m = sa.make_learner("lgbm", lgbm_fixed("quantile", a / 2)).fit(Xf, y[f["fit"]])
            hi_m = sa.make_learner("lgbm", lgbm_fixed("quantile", 1 - a / 2)).fit(Xf, y[f["fit"]])
            lc, hc = lo_m.predict(Xc), hi_m.predict(Xc)
            q = sa.conformal_quantile(sa.composition_max(canonical[C], np.maximum(lc - y[C], y[C] - hc)).to_numpy(), level)
            out["intervals"].append({"base": "model_free", "method": "U3_cqr", "level": level, "idx": T,
                                     "lo": np.maximum(lo_m.predict(Xt) - q, 0.0), "hi": hi_m.predict(Xt) + q,
                                     "zero_included": None})
            # U5: label-conditional parts at level 1 - a/2 each (frozen split)
            part = 1 - a / 2
            zero_c = ~pos_c
            q0 = sa.conformal_quantile(sa.composition_max(canonical[C][zero_c], p_c[zero_c]).to_numpy(), part)
            include_zero = p_t <= q0
            a_pos = 1 - part
            plo = sa.make_learner("lgbm", lgbm_fixed("quantile", a_pos / 2)).fit(data.X["D1"][pos_f], y[pos_f])
            phi = sa.make_learner("lgbm", lgbm_fixed("quantile", 1 - a_pos / 2)).fit(data.X["D1"][pos_f], y[pos_f])
            lc, hc = plo.predict(Xc[pos_c]), phi.predict(Xc[pos_c])
            yc = y[C][pos_c]
            qp = sa.conformal_quantile(sa.composition_max(canonical[C][pos_c], np.maximum(lc - yc, yc - hc)).to_numpy(), part)
            out["intervals"].append({"base": "hurdle", "method": "U5_zero_inflated", "level": level, "idx": T,
                                     "lo": np.maximum(plo.predict(Xt) - qp, 0.0), "hi": phi.predict(Xt) + qp,
                                     "zero_included": include_zero})
        store[fold] = out
        save(store, "uncertainty")
        print(f"uncertainty fold {fold} done", flush=True)
    store["meta"] = {"best_point": best, "hurdle": hurdle,
                     "adaptive_selection_note": "best point pipeline chosen from Stage A pooled outer-test results (exploratory)"}
    save(store, "uncertainty")
    receipt("uncertainty", {"best_point_pipeline": best, "hurdle_for_U5": hurdle})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["pilot", "tier1", "tier1x", "tier1b", "uncertainty", "ablation"])
    parser.add_argument("--folds", default="0,1,2,3,4")
    args = parser.parse_args()
    folds = [int(x) for x in args.folds.split(",")]
    data = get_data()
    {"pilot": lambda: phase_pilot(data), "tier1": lambda: phase_tier1(data, folds),
     "tier1x": lambda: phase_tier1x(data, folds), "tier1b": lambda: phase_tier1b(data, folds),
     "uncertainty": lambda: phase_uncertainty(data, folds), "ablation": lambda: phase_ablation(data, folds)}[args.phase]()


if __name__ == "__main__":
    main()
