"""M10B-Tc Stage B runner: integrity gate, Stage A reproduction dry run, confirmation and seal.

Usage:
  python scripts/m10b_tc_stage_b.py verify               # integrity gate; reads no Tc value
  python scripts/m10b_tc_stage_b.py dryrun               # Stage A fold 0 through the Stage B unit code
  python scripts/m10b_tc_stage_b.py run --units 0,2,4    # resumable confirmation units (u = 5 r + f)
  python scripts/m10b_tc_stage_b.py seal                 # hash every checkpoint before any scoring

Frozen specification: research/M10B_TC_STAGE_B_FREEZE.md and M10B_TC_STAGE_B_EXECUTION_SPEC.md.
Information boundary: each unit receives a copy of the confirmation-pool data whose outer-test
composition labels are NaN and whose outer-test measurements are removed, so no outer-test value
can reach fitting, selection or calibration. Only point predictions and interval bounds are
stored; nothing is scored here. Scoring (scripts/m10b_tc_stage_b_score.py) verifies the seal first.
"""

from __future__ import annotations

import argparse
import json
import os
import pickle
import platform
import subprocess
import sys
import time
from dataclasses import replace
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from bandgap_atlas import m10b_stage_a as sa
from bandgap_atlas import m10b_tc as tc

STAGE = "B_confirmation"
CFG_B_PATH = tc.ROOT / "configs" / "m10b_tc_stage_b.json"
CFG_B = json.loads(CFG_B_PATH.read_text())
LOCAL = tc.LOCAL / "stage_b"
OUT = tc.OUT / "stage_b"
STAGE_A_OUT = tc.OUT / "stage_a"
CODE = ["src/bandgap_atlas/m10b_tc.py", "src/bandgap_atlas/m10b_stage_a.py", "src/bandgap_atlas/m10b_protocol.py",
        "src/bandgap_atlas/baselines.py", "scripts/m10b_tc_stage_b.py"]
CONFIGS = ["configs/m10b_tc.json", "configs/m10b_tc_stage_b.json", "configs/superconductivity.json"]
LEVELS = tuple(CFG_B["levels"])
ERRATUM_MARKER = "\n## Erratum E1"
# Hashes recorded in research/M10B_TC_STAGE_B_FREEZE.md section 7 (committed in 78204f4).
FROZEN = {
    "src/bandgap_atlas/m10b_tc.py": "76b61adad1bb584d25ce77d33219f6b38fe6a1e167da1cad3ff5e4a0cf83a9d5",
    "src/bandgap_atlas/m10b_stage_a.py": "c29331c11cb13180415272de2bf9b24b011b06b032d41fe7d9f87aa0a820e7db",
    "src/bandgap_atlas/m10b_protocol.py": "0fd242b2483b9ca5a1d3310bb555d21fc6570f338405a485de13deec8554fef0",
    "configs/m10b_tc.json": "352f3f2527a8535599b456b68cbbcceb0f5fdd07aa1f6de23a3e2b82afa69fea",
    "results/milestone10b/tc/freeze_receipt.json": "6a099920dc6b87669d07b130fff73a742af8f87546b3c615f2ac258cc368bd03",
    "results/milestone10b/tc/stage_a/gate_decision.json": "abccd443fa0aea6ec0cc8aa9a791ec60388399eca43666777beef12c0b39843e",
    "results/milestone10b/tc/stage_a/selection.json": "e907529a78415e8df6f9d2c9935b70f5a16d292aea1063b0daf3d0702a490134",
    "results/milestone10b/tc/stage_a/pilot.json": "6748c2d3e5d7cdb6d092f569d35f86e9c649583244cc8032a15bc3dd3afb00b8",
}
FROZEN_PROTOCOL_SHA256 = "7907c1cdc67b798c2a1ad33e6b658c8465d9a4318b6cf8c0a9a9606a336d768d"


def log(message: str) -> None:
    print(f"{datetime.now():%H:%M:%S} {message}", flush=True)


def code_hashes() -> dict:
    return {c: tc.sha256(tc.ROOT / c) for c in CODE}


def config_hashes() -> dict:
    return {c: tc.sha256(tc.ROOT / c) for c in CONFIGS}


def environment() -> dict:
    import lightgbm
    import sklearn
    import xgboost

    return {"python": sys.version.split()[0], "platform": platform.platform(), "cpu_count": os.cpu_count(),
            "xgboost": xgboost.__version__, "lightgbm": lightgbm.__version__, "sklearn": sklearn.__version__,
            "numpy": np.__version__, "pandas": pd.__version__}


def receipt(name: str, body: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    full = {"phase": name, "finished_utc": datetime.now(timezone.utc).isoformat(),
            "git_head": subprocess.run(["git", "rev-parse", "HEAD"], cwd=tc.ROOT, capture_output=True, text=True).stdout.strip(),
            "code_sha256": code_hashes(), "config_sha256": config_hashes(), "environment": environment(), **body}
    (OUT / f"receipt_{name}.json").write_text(json.dumps(full, indent=2, default=str) + "\n")


def protocol_prefix_sha256() -> str:
    """SHA-256 of the protocol text before the appended Stage B erratum (the frozen bytes)."""
    text = (tc.ROOT / tc.load_config()["protocol"]).read_bytes()
    cut = text.find(ERRATUM_MARKER.encode())
    return tc.hashlib.sha256(text if cut < 0 else text[:cut]).hexdigest()


def frozen_inputs() -> tuple[dict, pd.DataFrame, np.ndarray]:
    receipt_ = json.loads((tc.OUT / "freeze_receipt.json").read_text())
    if tc.sha256(tc.CONFIG) != receipt_["config_sha256"]:
        raise ValueError("Tc configuration changed after the freeze")
    if protocol_prefix_sha256() != receipt_["protocol_sha256"]:
        raise ValueError("Frozen Tc protocol text changed (outside the appended erratum)")
    d2_path = tc.LOCAL / "d2_block.npy"
    if tc.sha256(d2_path) != receipt_["d2_block_sha256"]:
        raise ValueError("D2 block changed after the freeze")
    manifest = pd.read_csv(tc.LOCAL / "tc_partitions.csv")
    if tc.manifest_sha256(manifest) != receipt_["partition_manifest_canonical_sha256"]:
        raise ValueError("Tc partition manifest changed after the freeze")
    return receipt_, manifest, np.load(d2_path, allow_pickle=False)


# ------------------------------------------------------------------ verify
def phase_verify() -> None:
    """Integrity gate. Reads identities, roles, lineage (no Tc column), features and receipts only."""
    checks: dict = {}
    receipt_, manifest, d2 = frozen_inputs()
    checks["config_protocol_d2_manifest_match_freeze"] = True
    checks["protocol_frozen_prefix_sha256"] = protocol_prefix_sha256() == FROZEN_PROTOCOL_SHA256
    for rel, digest in FROZEN.items():
        checks[f"frozen_sha256::{rel}"] = tc.sha256(tc.ROOT / rel) == digest
    gate = json.loads((STAGE_A_OUT / "gate_decision.json").read_text())
    checks["finalists_unchanged"] = gate["point_finalists"] == CFG_B["point_finalists"]
    checks["interval_finalists_unchanged"] = gate["interval_finalists"] == CFG_B["interval_finalists"]
    checks["E1_members_unchanged"] = gate["E1_members"] == CFG_B["E1_members"]
    checks["search_n_matches_stage_a_pilot"] = json.loads((STAGE_A_OUT / "pilot.json").read_text())["chosen_n"] == CFG_B["search_n"]
    # Identities, roles, lineage and feature caches against the Version 1 manifests (hash-checked inside).
    units = tc.verified_identities()
    checks["identities_roles_lineage_caches_verified"] = True
    checks["canonical_ids_unique"] = bool(not units.canonical_id.duplicated().any())
    regenerated = tc.partition_manifest(units[["canonical_id", "chemical_system", "pool"]], tc.load_config())
    checks["manifest_regenerates_from_identities"] = tc.manifest_sha256(regenerated) == tc.manifest_sha256(manifest)
    tc.validate_manifest(manifest)
    B = manifest[manifest.stage == STAGE]
    conf = units[units.pool == "confirmation"]
    checks["stage_b_ids_are_confirmation_pool_exactly"] = set(B.canonical_id) == set(conf.canonical_id)
    checks["stage_b_contains_no_design_composition"] = not (set(B.canonical_id) & set(units.canonical_id[units.pool == "design"]))
    sizes = []
    for (r, f), block in B.groupby(["repeat", "fold"]):
        if block.groupby("chemical_system").role.nunique().max() != 1:
            raise ValueError("System split across roles")
        counts = block.role.value_counts()
        sizes.append({"repeat": r, "fold": f, **{k: int(counts.get(k, 0)) for k in tc.ROLES},
                      "outer_test_systems": int(block[block.role == "outer_test"].chemical_system.nunique())})
    checks["stage_b_units"] = len(sizes)
    checks["stage_b_role_sizes"] = sizes
    for r, block in B.groupby("repeat"):
        tested = block[block.role == "outer_test"]
        checks[f"repeat{r}_outer_folds_partition_pool"] = bool(len(tested) == len(conf) and set(tested.canonical_id) == set(conf.canonical_id))
    checks["seeds"] = sorted(B.repeat_seed.unique().tolist())
    checks["inner_seeds_follow_rule"] = bool((B.inner_seed == B.repeat_seed + 1000 * (B.fold + 1)).all())
    # Measurement lineage of the confirmation pool (identity columns only; the Tc column is not read).
    lineage = pd.read_csv(tc.SC / "local/measurement_lineage.csv")
    cl = lineage[lineage.canonical_id.isin(set(conf.canonical_id))]
    checks["confirmation_compositions"] = int(conf.canonical_id.nunique())
    checks["confirmation_systems"] = int(conf.chemical_system.nunique())
    checks["confirmation_measurements"] = int(len(cl))
    checks["every_confirmation_composition_has_measurements"] = set(cl.canonical_id) == set(conf.canonical_id)
    checks["lineage_counts_match_identity_measurement_count"] = bool(
        (cl.canonical_id.value_counts().reindex(conf.canonical_id).to_numpy() == conf.measurement_count.to_numpy()).all())
    checks["source_positions_unique"] = bool(not lineage.source_position.duplicated().any())
    # Label-free features.
    checks["d2_rows_match_identities"] = len(d2) == len(units)
    checks["d2_columns"] = int(d2.shape[1])
    checks["d2_nan_values"] = int(np.isnan(d2).sum())
    names = json.loads((tc.LOCAL / "d2_block_names.json").read_text())
    checks["d2_names"] = len(names)
    checks["families_label_free_counts_confirmation"] = conf.family.value_counts().to_dict()
    failed = [k for k, v in checks.items() if v is False]
    receipt("verify", {"checks": checks, "failed": failed, "tc_values_read": False})
    print(json.dumps({k: v for k, v in checks.items() if k != "stage_b_role_sizes"}, indent=1, default=str))
    if failed:
        raise SystemExit(f"Integrity gate failed: {failed}")


# ------------------------------------------------------------- unit procedure
def masked(data: tc.TcData, roles: dict) -> tc.TcData:
    """Unit-local copy: outer-test labels NaN, outer-test measurements removed."""
    y = data.y.copy()
    y[roles["outer_test"]] = np.nan
    inner = np.concatenate([roles[r] for r in ("fit", "selection", "calibration")])
    if not np.isfinite(y[inner]).all():
        raise ValueError("Missing inner-role label")
    meas = data.measurements[~data.measurements.row.isin(set(roles["outer_test"].tolist()))].reset_index(drop=True)
    return replace(data, y=y, measurements=meas)


def step(path, bind: str, fn):
    if path.exists():
        obj = pickle.loads(path.read_bytes())
        if obj["binding"] != bind:
            raise ValueError(f"{path} was produced under a different binding")
        return obj["payload"]
    started = time.perf_counter()
    payload = fn()
    payload["seconds"] = time.perf_counter() - started
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(pickle.dumps({"binding": bind, "payload": payload}, protocol=5))
    tmp.replace(path)
    return payload


def preds_for(model, spec, data, roles) -> dict:
    return tc.predict_roles(model, spec, data, roles)


def original_step(data, roles, xname) -> dict:
    spec = {"kind": "original", "X": xname}
    t0 = time.perf_counter()
    model = tc.fit_spec(spec, data, roles["fit"])
    fit_s = time.perf_counter() - t0
    t0 = time.perf_counter()
    preds = preds_for(model, spec, data, roles)
    return {"spec": spec, "preds": preds, "fit_seconds": fit_s,
            "predict_seconds_per_1000": 1000 * (time.perf_counter() - t0) / sum(len(v) for v in preds.values()),
            "model_bytes": len(pickle.dumps(model, protocol=5))}


def search_step(data, roles, family, xname, configs, columns) -> dict:
    t0 = time.perf_counter()
    spec, trials, model = tc.search(family, xname, data, roles, configs, columns)
    search_s = time.perf_counter() - t0
    t0 = time.perf_counter()
    preds = preds_for(model, spec, data, roles)
    return {"spec": spec, "trials": trials, "preds": preds, "search_seconds": search_s,
            "fit_seconds_selected": float(trials[configs.index(spec["params"])]["seconds"]),
            "predict_seconds_per_1000": 1000 * (time.perf_counter() - t0) / sum(len(v) for v in preds.values()),
            "model_bytes": len(pickle.dumps(model, protocol=5))}


def interval_set(name, y_cal, pc, pt, s_c, s_t, cqr) -> list[dict]:
    out = []
    for level in LEVELS:
        lo, hi, q = tc.constant_interval(y_cal, pc, pt, level)
        out.append({"base": name, "method": "U0_constant", "level": level, "lo": lo, "hi": hi, "q": q})
        lo, hi, q = tc.scaled_interval(y_cal, pc, pt, s_c, s_t, level)
        out.append({"base": name, "method": "U2_learned_scale", "level": level, "lo": lo, "hi": hi, "q": q})
        c = cqr[level]
        lo, hi, q = tc.cqr_interval(y_cal, c["lo_c"], c["hi_c"], c["lo_t"], c["hi_t"], level)
        out.append({"base": name, "method": "U3_cqr", "level": level, "lo": lo, "hi": hi, "q": q,
                    "cqr_lo_raw": c["lo_t"], "cqr_hi_raw": c["hi_t"]})
    return out


def descriptor_matrix(data, spec) -> np.ndarray:
    x = data.X[spec["X"]]
    return x if spec.get("columns") is None else x[:, spec["columns"]]


def run_unit(data: tc.TcData, roles: dict, fold: int, d, bind) -> dict:
    """Every Stage B step for one unit. ``data`` must already be masked (outer labels NaN)."""
    if np.isfinite(data.y[roles["outer_test"]]).any():
        raise ValueError("Unit data carries outer-test labels")
    fit, cal, test = roles["fit"], roles["calibration"], roles["outer_test"]
    steps = {}
    geo = step(d / "geometry.pkl", bind("geometry"), lambda: {
        "roles": roles, "outer_idx": test, "outer_canonical_id": data.units.canonical_id.to_numpy()[test],
        "d3_columns": sa.correlation_filter(data.X["D2"][fit], 0.98),
        "nearest_fraction_l1": tc.nearest_fraction_l1(data, roles)})
    steps["O0_Tc"] = step(d / "O0_Tc.pkl", bind("O0_Tc"), lambda: original_step(data, roles, "D0"))
    steps["FR_Tc"] = step(d / "FR_Tc.pkl", bind("FR_Tc"), lambda: original_step(data, roles, "FR"))
    n = CFG_B["search_n"]
    for family, xname in (("xgb", "D2"), ("lgbm", "D2"), ("lgbm", "D3")):
        name = f"T_{family}_{xname}"
        configs = sa.sample_configs(family, n, 20261208 + fold, positive=True)
        x, columns = ("D2", geo["d3_columns"]) if xname == "D3" else (xname, None)
        steps[name] = step(d / f"{name}.pkl", bind(name),
                           lambda f=family, x=x, c=columns, k=configs: search_step(data, roles, f, x, k, c))
        log(f"{d.name} {name} ready")
    a, b = (steps[m] for m in CFG_B["E1_members"])
    steps["E1_Tc"] = step(d / "E1_Tc.pkl", bind("E1_Tc"), lambda: {
        "spec": {"kind": "mean", "members": [a["spec"], b["spec"]]},
        "preds": {r: sa.clip((a["preds"][r] + b["preds"][r]) / 2) for r in a["preds"]}})

    # Grouped OOF within inner fit, computed once per fitted pipeline. E1's OOF is the clipped mean
    # of its members' OOF predictions (identical folds and fits), as fit_spec/predict_spec define it.
    def oof_all():
        out = {}
        for name in ("O0_Tc", *CFG_B["E1_members"]):
            out[name] = tc.grouped_oof(steps[name]["spec"], data, fit)
        out["E1_Tc"] = sa.clip((out[CFG_B["E1_members"][0]] + out[CFG_B["E1_members"][1]]) / 2)
        return {"oof": out}

    oof = step(d / "oof.pkl", bind("oof"), oof_all)["oof"]
    log(f"{d.name} oof ready")

    def intervals():
        best = steps["T_lgbm_D2"]["spec"]  # the Stage A best single pipeline; E1's scale descriptor source
        cqr_cache, ivs = {}, []
        for name in CFG_B["interval_bases"]:
            spec = steps[name]["spec"]
            scale_spec = best if spec["kind"] == "mean" else spec
            X = descriptor_matrix(data, scale_spec)
            scale = sa.make_learner("lgbm", tc.lgbm_fixed("regression"))
            scale.fit(X[fit], np.abs(data.y[fit] - oof[name]))
            s_c = np.maximum(scale.predict(X[cal]), tc.SCALE_FLOOR_K)
            s_t = np.maximum(scale.predict(X[test]), tc.SCALE_FLOOR_K)
            key = (scale_spec["X"], json.dumps(scale_spec.get("columns")))
            if key not in cqr_cache:
                cq = {}
                for level in LEVELS:
                    al = 1 - level
                    lo_m = sa.make_learner("lgbm", tc.lgbm_fixed("quantile", al / 2)).fit(X[fit], data.y[fit])
                    hi_m = sa.make_learner("lgbm", tc.lgbm_fixed("quantile", 1 - al / 2)).fit(X[fit], data.y[fit])
                    cq[level] = {"lo_c": lo_m.predict(X[cal]), "hi_c": hi_m.predict(X[cal]),
                                 "lo_t": lo_m.predict(X[test]), "hi_t": hi_m.predict(X[test])}
                cqr_cache[key] = cq
            ivs += interval_set(name, data.y[cal], steps[name]["preds"]["calibration"], steps[name]["preds"]["outer_test"],
                                s_c, s_t, cqr_cache[key])
            for iv in ivs[-3 * len(LEVELS):]:
                iv["scale_outer"] = s_t
        return {"intervals": ivs}

    step(d / "intervals.pkl", bind("intervals"), intervals)
    log(f"{d.name} intervals ready")
    return steps


def unit_name(u: int) -> tuple[int, int, str]:
    repeat, fold = divmod(u, 5)
    return repeat, fold, f"B_r{repeat}_f{fold}"


def binder_for(unit: str, extra: dict | None = None):
    base = {"code": code_hashes(), "config": config_hashes(), "freeze": tc.sha256(tc.OUT / "freeze_receipt.json"),
            "protocol_prefix": protocol_prefix_sha256(), **(extra or {})}

    def bind(s: str) -> str:
        blob = json.dumps({**base, "unit": unit, "step": s}, sort_keys=True).encode()
        return tc.hashlib.sha256(blob).hexdigest()

    return bind


# ------------------------------------------------------------------ dry run
def compare(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.max(np.abs(a - b))) if a.shape == b.shape and len(a) else (0.0 if a.shape == b.shape else float("inf"))


def phase_dryrun() -> None:
    """Stage A outer fold 0 (design pool, outer labels masked) through run_unit; compare to Stage A."""
    _, manifest, d2 = frozen_inputs()
    data = tc.load_tc(("design",), d2=d2)
    roles = tc.unit_roles(manifest, data, "A_design", 0, 0)
    unit = masked(data, roles)
    d = LOCAL / "dryrun_A_f0"
    t0 = time.perf_counter()
    run_unit(unit, roles, 0, d, binder_for("dryrun_A_f0"))
    seconds = time.perf_counter() - t0

    def a_step(name):
        return pickle.loads((tc.LOCAL / "stage_a" / "fold0" / f"{name}.pkl").read_bytes())["payload"]

    def b_step(name):
        return pickle.loads((d / f"{name}.pkl").read_bytes())["payload"]

    out = {}
    for name in ("O0_Tc", "FR_Tc", "T_xgb_D2", "T_lgbm_D2", "T_lgbm_D3", "E1_Tc"):
        A, Bp = a_step(name), b_step(name)
        out[f"{name}_max_abs_diff_K"] = max(compare(A["preds"][r], Bp["preds"][r]) for r in A["preds"])
        if "params" in A["spec"]:
            out[f"{name}_same_selected_params"] = A["spec"]["params"] == Bp["spec"]["params"]
    a_iv = {(i["base"], i["method"], i["level"]): i for i in a_step("intervals")["intervals"]}
    b_iv = {(i["base"], i["method"], i["level"]): i for i in b_step("intervals")["intervals"]}
    out["interval_keys_identical"] = set(a_iv) == set(b_iv)
    out["interval_bounds_max_abs_diff_K"] = max(max(compare(a_iv[k]["lo"], b_iv[k]["lo"]), compare(a_iv[k]["hi"], b_iv[k]["hi"]))
                                                for k in a_iv)
    out["d3_columns_identical"] = bool(np.array_equal(a_step("geometry")["d3_columns"], b_step("geometry")["d3_columns"]))
    out["seconds"] = seconds
    ok = all(v is True or (isinstance(v, float) and k.endswith("_K") and v <= 1e-6) for k, v in out.items() if k != "seconds")
    receipt("dryrun", {"geometry": "Stage A outer fold 0, design pool only; outer-test labels masked to NaN",
                       "comparison": out, "identical_within_1e-6_K": ok})
    print(json.dumps(out, indent=1))
    if not ok:
        raise SystemExit("Dry run does not reproduce Stage A fold 0")


# ------------------------------------------------------------------ run
def worker_seconds(names: list[str]) -> float:
    total = 0.0
    for path in (LOCAL / "units").glob("*/*.pkl"):
        if path.parent.name in names:
            total += float(pickle.loads(path.read_bytes())["payload"].get("seconds", 0.0))
    return total


def phase_run(units: list[int]) -> None:
    _, manifest, d2 = frozen_inputs()
    if not (OUT / "receipt_verify.json").exists() or json.loads((OUT / "receipt_verify.json").read_text())["failed"]:
        raise SystemExit("Run the integrity gate first")
    if not json.loads((OUT / "receipt_dryrun.json").read_text())["identical_within_1e-6_K"]:
        raise SystemExit("Dry run did not reproduce Stage A")
    data = tc.load_tc(("confirmation",), d2=d2)  # labels: confirmation pool only; masked per unit below
    budget = CFG_B["budget"]["wall_hours"] * 3600
    mine = [unit_name(u)[2] for u in units]
    for u in units:
        if worker_seconds(mine) > budget:
            log("Stage B wall-time budget exhausted for this worker; stopping")
            break
        repeat, fold, name = unit_name(u)
        roles = tc.unit_roles(manifest, data, STAGE, repeat, fold)
        run_unit(masked(data, roles), roles, fold, LOCAL / "units" / name, binder_for(name))
        log(f"{name} done; worker time {worker_seconds(mine) / 3600:.2f} h")


def phase_seal() -> None:
    files = sorted((LOCAL / "units").glob("*/*.pkl"))
    units = sorted({p.parent.name for p in files})
    expected = {unit_name(u)[2] for u in range(15)}
    steps = {u: sorted(p.stem for p in files if p.parent.name == u) for u in units}
    complete = set(units) == expected and all(len(s) == 9 for s in steps.values())
    seconds = sum(float(pickle.loads(p.read_bytes())["payload"].get("seconds", 0.0)) for p in files)
    receipt("seal", {"statement": "every Stage B checkpoint (point predictions and interval bounds) hashed before any outcome was scored",
                     "complete": complete, "files": len(files), "units": units, "steps_per_unit": steps,
                     "checkpoint_sha256": {str(p.relative_to(LOCAL)): tc.sha256(p) for p in files},
                     "local_bytes": int(sum(p.stat().st_size for p in LOCAL.rglob("*") if p.is_file())),
                     "compute_hours": seconds / 3600})
    print(len(files), "files sealed; complete:", complete, "; compute hours", round(seconds / 3600, 2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["verify", "dryrun", "run", "seal"])
    parser.add_argument("--units", default=",".join(str(i) for i in range(15)))
    args = parser.parse_args()
    if args.phase == "verify":
        phase_verify()
    elif args.phase == "dryrun":
        phase_dryrun()
    elif args.phase == "run":
        phase_run([int(x) for x in args.units.split(",")])
    else:
        phase_seal()


if __name__ == "__main__":
    main()
