"""M10B-Tc Stage A runner (design pool only). Amendment: research/M10B_TC_PROTOCOL_AMENDMENT.md.

Usage:
  python scripts/m10b_tc_stage_a.py pilot              # fold-0 timing pilot; fixes n by the frozen rule
  python scripts/m10b_tc_stage_a.py core --folds 0,2,4 # O0-Tc, FR-Tc and 8 tuned pipelines per fold
  python scripts/m10b_tc_stage_a.py select             # adaptive choice of best single / E1 members
  python scripts/m10b_tc_stage_a.py post --folds 0,2,4 # E1, objective x target ablation, U0/U2/U3

Checkpoints (ignored, record-level) are written per fold and step under
results/milestone10b/local/tc/stage_a/, bound to code, configuration, manifest and pilot hashes.
Labels are loaded for design-pool compositions only.
"""

from __future__ import annotations

import argparse
import json
import os
import pickle
import platform
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from bandgap_atlas import m10b_stage_a as sa
from bandgap_atlas import m10b_tc as tc

STAGE = "A_design"
LOCAL = tc.LOCAL / "stage_a"
OUT = tc.OUT / "stage_a"
CODE = ["src/bandgap_atlas/m10b_tc.py", "src/bandgap_atlas/m10b_stage_a.py", "src/bandgap_atlas/m10b_protocol.py",
        "scripts/m10b_tc_stage_a.py"]
FAMILIES = ("xgb", "lgbm")
DESCRIPTORS = ("D0", "D1", "D2", "D3")
LEVELS = (0.8, 0.9, 0.95)
PILOT_SEED = 20261299
N_OPTIONS = (15, 20, 30, 40)


def context() -> dict:
    receipt = json.loads((tc.OUT / "freeze_receipt.json").read_text())
    if tc.sha256(tc.CONFIG) != receipt["config_sha256"]:
        raise ValueError("Tc configuration changed after the freeze")
    if tc.sha256(tc.ROOT / tc.load_config()["protocol"]) != receipt["protocol_sha256"]:
        raise ValueError("Tc protocol changed after the freeze")
    d2_path = tc.LOCAL / "d2_block.npy"
    if tc.sha256(d2_path) != receipt["d2_block_sha256"]:
        raise ValueError("D2 block changed after the freeze")
    manifest = pd.read_csv(tc.LOCAL / "tc_partitions.csv")
    if tc.manifest_sha256(manifest) != receipt["partition_manifest_canonical_sha256"]:
        raise ValueError("Tc partition manifest changed after the freeze")
    data = tc.load_tc(("design",), d2=np.load(d2_path, allow_pickle=False))
    return {"receipt": receipt, "manifest": manifest[manifest.stage == STAGE], "data": data, "config": tc.load_config()}


def binding(step: str, fold: int, extra: dict | None = None) -> str:
    blob = {"code": {c: tc.sha256(tc.ROOT / c) for c in CODE}, "config": tc.sha256(tc.CONFIG),
            "freeze": tc.sha256(tc.OUT / "freeze_receipt.json"), "step": step, "fold": fold, **(extra or {})}
    return tc.hashlib.sha256(json.dumps(blob, sort_keys=True).encode()).hexdigest()


def save(fold: int, step: str, payload: dict, bind: str) -> None:
    path = LOCAL / f"fold{fold}" / f"{step}.pkl"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(pickle.dumps({"binding": bind, "payload": payload}, protocol=5))
    tmp.replace(path)


def load(fold: int, step: str, bind: str | None = None):
    path = LOCAL / f"fold{fold}" / f"{step}.pkl"
    if not path.exists():
        return None
    obj = pickle.loads(path.read_bytes())
    if bind is not None and obj["binding"] != bind:
        raise ValueError(f"fold{fold}/{step} was produced under a different binding")
    return obj["payload"]


def log(message: str) -> None:
    print(f"{datetime.now().strftime('%H:%M:%S')} {message}", flush=True)


def d3_columns(data: tc.TcData, roles: dict) -> np.ndarray:
    return sa.correlation_filter(data.X["D2"][roles["fit"]], 0.98)


def search_seed(fold: int) -> int:
    return 20261208 + fold


# ----------------------------------------------------------------------- pilot
def pilot() -> None:
    ctx = context()
    data, manifest = ctx["data"], ctx["manifest"]
    roles = tc.unit_roles(manifest, data, STAGE, 0, 0)
    cols = d3_columns(data, roles)
    rows = []
    for family in FAMILIES:
        configs = sa.sample_configs(family, 3, PILOT_SEED, positive=True)
        for xname in DESCRIPTORS:
            x, columns = ("D2", cols) if xname == "D3" else (xname, None)
            for i, params in enumerate(configs):
                spec = {"kind": "single", "family": family, "X": x, "params": params,
                        "columns": None if columns is None else columns.tolist()}
                started = time.perf_counter()
                model = tc.fit_spec(spec, data, roles["fit"])
                tc.predict_spec(model, spec, data, roles["selection"])
                rows.append({"family": family, "X": xname, "config": i, "seconds": time.perf_counter() - started,
                             "n_estimators": params.get("n_estimators")})
                log(f"pilot {family} {xname} {i} {rows[-1]['seconds']:.1f}s")
    frame = pd.DataFrame(rows)
    mean = float(frame.seconds.mean())
    projected = {n: mean * 40 * n / 2 / 3600 for n in N_OPTIONS}
    chosen = max([n for n in N_OPTIONS if projected[n] <= 3.5], default=N_OPTIONS[0])
    OUT.mkdir(parents=True, exist_ok=True)
    frame.to_csv(OUT / "pilot_timing.csv", index=False)
    body = {"finished_utc": datetime.now(timezone.utc).isoformat(), "rule": ctx["config"]["search_budget"]["n_rule"],
            "mean_seconds_per_fit": mean, "projected_search_hours": projected, "chosen_n": chosen,
            "d3_columns_fold0": len(cols), "statement": "timing only; pilot predictions discarded, never used for selection",
            "machine": platform.platform(), "cpu_count": os.cpu_count()}
    (OUT / "pilot.json").write_text(json.dumps(body, indent=2) + "\n")
    print(json.dumps(body, indent=2))


def chosen_n() -> int:
    return int(json.loads((OUT / "pilot.json").read_text())["chosen_n"])


# ------------------------------------------------------------------------ core
def run_core(fold: int, ctx: dict) -> None:
    data = ctx["data"]
    roles = tc.unit_roles(ctx["manifest"], data, STAGE, 0, fold)
    n = chosen_n()
    extra = {"n": n, "pilot": tc.sha256(OUT / "pilot.json")}
    bind = binding("geometry", fold, extra)
    if load(fold, "geometry", bind) is None:
        cols = d3_columns(data, roles)
        save(fold, "geometry", {"roles": roles, "d3_columns": cols, "nearest_fraction_l1": tc.nearest_fraction_l1(data, roles)}, bind)
    geo = load(fold, "geometry", bind)
    for name, xname in (("O0_Tc", "D0"), ("FR_Tc", "FR")):
        bind = binding(name, fold, extra)
        if load(fold, name, bind) is not None:
            continue
        spec = {"kind": "original", "X": xname}
        started = time.perf_counter()
        model = tc.fit_spec(spec, data, roles["fit"])
        fit_s = time.perf_counter() - started
        started = time.perf_counter()
        preds = tc.predict_roles(model, spec, data, roles)
        save(fold, name, {"spec": spec, "preds": preds, "fit_seconds": fit_s,
                          "predict_seconds_per_1000": 1000 * (time.perf_counter() - started) / sum(len(v) for v in preds.values()),
                          "model_bytes": len(pickle.dumps(model, protocol=5))}, bind)
        log(f"fold {fold} {name} done")
    for family in FAMILIES:
        configs = sa.sample_configs(family, n, search_seed(fold), positive=True)
        for xname in DESCRIPTORS:
            name = f"T_{family}_{xname}"
            bind = binding(name, fold, extra)
            if load(fold, name, bind) is not None:
                continue
            x, columns = ("D2", geo["d3_columns"]) if xname == "D3" else (xname, None)
            started = time.perf_counter()
            spec, trials, model = tc.search(family, x, data, roles, configs, columns)
            search_s = time.perf_counter() - started
            started = time.perf_counter()
            preds = tc.predict_roles(model, spec, data, roles)
            save(fold, name, {"spec": spec, "trials": trials, "preds": preds, "search_seconds": search_s,
                              "fit_seconds_selected": float(trials[configs.index(spec["params"])]["seconds"]),
                              "predict_seconds_per_1000": 1000 * (time.perf_counter() - started) / sum(len(v) for v in preds.values()),
                              "model_bytes": len(pickle.dumps(model, protocol=5))}, bind)
            log(f"fold {fold} {name} done ({search_s / 60:.1f} min)")


# ---------------------------------------------------------------------- select
def pooled_outer(ctx: dict) -> pd.DataFrame:
    data, rows = ctx["data"], []
    names = ["O0_Tc", "FR_Tc"] + [f"T_{f}_{x}" for f in FAMILIES for x in DESCRIPTORS]
    for name in names:
        err, n = [], 0
        for fold in range(5):
            geo = load(fold, "geometry")
            p = load(fold, name)
            if geo is None or p is None:
                raise ValueError(f"Core step missing: fold{fold}/{name}")
            t = geo["roles"]["outer_test"]
            err.append(np.abs(p["preds"]["outer_test"] - data.y[t]))
            n += len(t)
        rows.append({"pipeline": name, "pooled_outer_MAE_K": float(np.concatenate(err).mean()), "compositions": n})
    return pd.DataFrame(rows)


def select() -> None:
    ctx = context()
    table = pooled_outer(ctx)
    tuned = table[table.pipeline.str.startswith("T_")].sort_values(["pooled_outer_MAE_K", "pipeline"])
    best = tuned.iloc[0].pipeline
    best_xgb = tuned[tuned.pipeline.str.startswith("T_xgb_")].iloc[0].pipeline
    best_lgbm = tuned[tuned.pipeline.str.startswith("T_lgbm_")].iloc[0].pipeline
    body = {"finished_utc": datetime.now(timezone.utc).isoformat(), "best_single": best,
            "E1_members": [best_xgb, best_lgbm], "pooled_outer": table.to_dict(orient="records"),
            "statement": "adaptive choice from Stage A pooled outer composition-median MAE (exploratory, as frozen); Stage B confirms"}
    (OUT / "selection.json").write_text(json.dumps(body, indent=2) + "\n")
    print(json.dumps({k: v for k, v in body.items() if k != "pooled_outer"}, indent=2))
    print(table.sort_values("pooled_outer_MAE_K").to_string(index=False))


# ------------------------------------------------------------------------ post
def interval_set(name: str, data: tc.TcData, roles: dict, pc: np.ndarray, pt: np.ndarray, s_c, s_t, cqr: dict) -> list[dict]:
    yc = data.y[roles["calibration"]]
    out = []
    for level in LEVELS:
        lo, hi, q = tc.constant_interval(yc, pc, pt, level)
        out.append({"base": name, "method": "U0_constant", "level": level, "lo": lo, "hi": hi, "q": q})
        lo, hi, q = tc.scaled_interval(yc, pc, pt, s_c, s_t, level)
        out.append({"base": name, "method": "U2_learned_scale", "level": level, "lo": lo, "hi": hi, "q": q})
        c = cqr[level]
        lo, hi, q = tc.cqr_interval(yc, c["lo_c"], c["hi_c"], c["lo_t"], c["hi_t"], level)
        out.append({"base": name, "method": "U3_cqr", "level": level, "lo": lo, "hi": hi, "q": q})
    return out


def descriptor_matrix(data: tc.TcData, spec: dict) -> np.ndarray:
    x = data.X[spec["X"]]
    return x if spec.get("columns") is None else x[:, spec["columns"]]


def run_post(fold: int, ctx: dict) -> None:
    data = ctx["data"]
    sel = json.loads((OUT / "selection.json").read_text())
    extra = {"n": chosen_n(), "pilot": tc.sha256(OUT / "pilot.json"), "selection": tc.sha256(OUT / "selection.json")}
    geo = load(fold, "geometry")
    roles = geo["roles"]
    steps = {name: load(fold, name) for name in ["O0_Tc", sel["best_single"], *sel["E1_members"]]}
    # E1: equal-weight mean of the two members (fitted on inner fit in core; no refit).
    bind = binding("E1_Tc", fold, extra)
    if load(fold, "E1_Tc", bind) is None:
        a, b = (steps[m] for m in sel["E1_members"])
        preds = {r: sa.clip((a["preds"][r] + b["preds"][r]) / 2) for r in a["preds"]}
        save(fold, "E1_Tc", {"spec": {"kind": "mean", "members": [a["spec"], b["spec"]]}, "preds": preds}, bind)
        log(f"fold {fold} E1_Tc done")
    steps["E1_Tc"] = load(fold, "E1_Tc", bind)
    # Objective x target ablation on the best single pipeline (descriptive).
    bind = binding("ablation", fold, extra)
    if load(fold, "ablation", bind) is None:
        base = steps[sel["best_single"]]["spec"]
        objectives = {"xgb": {"squared": "reg:squarederror", "absolute": "reg:absoluteerror"},
                      "lgbm": {"squared": "regression", "absolute": "regression_l1"}}[base["family"]]
        variants = {}
        for target in ("raw", "log1p"):
            for obj_name, obj in objectives.items():
                spec = dict(base, params={**base["params"], "objective": obj, "target": target})
                started = time.perf_counter()
                model = tc.fit_spec(spec, data, roles["fit"])
                variants[f"{target}|{obj_name}"] = {"preds": tc.predict_roles(model, spec, data, roles),
                                                    "seconds": time.perf_counter() - started}
        save(fold, "ablation", {"base": sel["best_single"], "variants": variants}, bind)
        log(f"fold {fold} ablation done")
    # Uncertainty: U0, U2, U3 on O0_Tc, the best single pipeline and E1_Tc.
    bind = binding("intervals", fold, extra)
    if load(fold, "intervals", bind) is not None:
        return
    fit, cal, test = roles["fit"], roles["calibration"], roles["outer_test"]
    cqr_cache, intervals, timing = {}, [], {}
    for name in ["O0_Tc", sel["best_single"], "E1_Tc"]:
        step = steps[name]
        spec = step["spec"]
        started = time.perf_counter()
        oof = tc.grouped_oof(spec, data, fit)
        # E1's best member is the overall best tuned pipeline (it is the best of its own family).
        scale_spec = steps[sel["best_single"]]["spec"] if spec["kind"] == "mean" else spec
        X = descriptor_matrix(data, scale_spec)
        scale = sa.make_learner("lgbm", tc.lgbm_fixed("regression"))
        scale.fit(X[fit], np.abs(data.y[fit] - oof))
        s_c = np.maximum(scale.predict(X[cal]), tc.SCALE_FLOOR_K)
        s_t = np.maximum(scale.predict(X[test]), tc.SCALE_FLOOR_K)
        key = (scale_spec["X"], json.dumps(scale_spec.get("columns")))
        if key not in cqr_cache:
            cq = {}
            for level in LEVELS:
                a = 1 - level
                lo_m = sa.make_learner("lgbm", tc.lgbm_fixed("quantile", a / 2)).fit(X[fit], data.y[fit])
                hi_m = sa.make_learner("lgbm", tc.lgbm_fixed("quantile", 1 - a / 2)).fit(X[fit], data.y[fit])
                cq[level] = {"lo_c": lo_m.predict(X[cal]), "hi_c": hi_m.predict(X[cal]),
                             "lo_t": lo_m.predict(X[test]), "hi_t": hi_m.predict(X[test])}
            cqr_cache[key] = cq
        intervals += interval_set(name, data, roles, step["preds"]["calibration"], step["preds"]["outer_test"], s_c, s_t, cqr_cache[key])
        timing[name] = time.perf_counter() - started
        log(f"fold {fold} intervals {name} done")
    save(fold, "intervals", {"intervals": intervals, "seconds": timing}, bind)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["pilot", "core", "select", "post"])
    parser.add_argument("--folds", default="0,1,2,3,4")
    args = parser.parse_args()
    if args.command == "pilot":
        return pilot()
    if args.command == "select":
        return select()
    ctx = context()
    for fold in [int(f) for f in args.folds.split(",")]:
        started = time.perf_counter()
        (run_core if args.command == "core" else run_post)(fold, ctx)
        log(f"fold {fold} {args.command} finished in {(time.perf_counter() - started) / 60:.1f} min")


if __name__ == "__main__":
    main()
