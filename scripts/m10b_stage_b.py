"""Run M10B Stage B: integrity gate, Stage A reproduction dry run, confirmation and sealing.

Usage:
  python scripts/m10b_stage_b.py verify            # pre-execution integrity gate (no Stage B outcomes)
  python scripts/m10b_stage_b.py dryrun            # reproduce Stage A fold 0 through the Stage B code path
  python scripts/m10b_stage_b.py run --phase core --units 0,1,...   # resumable confirmation units
  python scripts/m10b_stage_b.py run --phase e1b  --units ...
  python scripts/m10b_stage_b.py seal              # hash every prediction checkpoint before scoring
  python scripts/m10b_stage_b.py anchor  --candidates ...   # secondary, promoted candidates only
  python scripts/m10b_stage_b.py holdout --candidates ...

Units are numbered u = 5 * repeat + fold (repeats 0-2, folds 0-4). Checkpoints are bound to the
code, configuration and manifest hashes and refuse to resume under any other binding. No metric
is computed on outer-test outcomes here; scoring is a separate script that verifies the seal.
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
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from bandgap_atlas import m10b_protocol as mp
from bandgap_atlas import m10b_stage_a as sa
from bandgap_atlas import m10b_stage_b as sb
from bandgap_atlas.analogues import match_pairs

ROOT = sa.ROOT
LOCAL = sb.LOCAL
OUT = ROOT / "results" / "milestone10b" / "stage_b"
MANIFEST = ROOT / "results/milestone10b/local/m10b_partitions.csv"
CFG_B = json.loads((ROOT / "configs/m10b_stage_b.json").read_text())
CODE = ["src/bandgap_atlas/m10b_stage_a.py", "src/bandgap_atlas/m10b_stage_b.py", "src/bandgap_atlas/m10b_protocol.py",
        "src/bandgap_atlas/m4_analogy.py", "src/bandgap_atlas/analogues.py", "src/bandgap_atlas/baselines.py",
        "scripts/m10b_stage_b.py"]
CONFIGS = ["configs/m10b_protocol.json", "configs/m10b_stage_a.json", "configs/m10b_stage_b.json",
           "configs/baselines.json"]


def code_hashes() -> dict:
    return {c: sb.sha256_file(ROOT / c) for c in CODE}


def config_hashes() -> dict:
    return {c: sb.sha256_file(ROOT / c) for c in CONFIGS}


def environment() -> dict:
    import catboost
    import lightgbm
    import matminer
    import sklearn
    import xgboost

    return {"python": sys.version.split()[0], "platform": platform.platform(), "xgboost": xgboost.__version__,
            "lightgbm": lightgbm.__version__, "catboost": catboost.__version__, "sklearn": sklearn.__version__,
            "matminer": matminer.__version__, "numpy": np.__version__, "pandas": pd.__version__}


def receipt(name: str, body: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    full = {"phase": name, "finished_utc": datetime.now(timezone.utc).isoformat(),
            "git_head": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
            "code_sha256": code_hashes(), "config_sha256": config_hashes(),
            "partition_manifest_sha256": sb.sha256_file(MANIFEST), "environment": environment(), **body}
    (OUT / f"receipt_{name}.json").write_text(json.dumps(full, indent=2, default=str) + "\n")


def d2_full(rows: pd.DataFrame) -> tuple[np.ndarray, list[str]]:
    """Label-free D2 extras for every record; the target column is removed before featurisation."""
    path = LOCAL / "d2_full.pkl"
    identity = rows[["sample_id", "canonical_id", "atomic_fractions"]].copy()
    key = sb.sha256_bytes(identity.to_csv(index=False).encode())
    if path.exists():
        obj = pickle.loads(path.read_bytes())
        if obj["identity_sha256"] == key:
            return obj["d2"], obj["names"]
    d2, names = sa.d2_block(identity)
    LOCAL.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pickle.dumps({"identity_sha256": key, "d2": d2, "names": names}))
    return d2, names


def full_data() -> sa.Data:
    data = sb.load_full(ROOT)
    d2, _ = d2_full(data.rows)
    data.X["D2"] = np.column_stack([data.X["D0"], d2])
    data.pairs = match_pairs(sa.design_materials(data.rows))
    return data


# ------------------------------------------------------------------ verify
def phase_verify() -> None:
    checks = {}
    freeze = json.loads((ROOT / "results/milestone10b/freeze_receipt.json").read_text())
    manifest = pd.read_csv(MANIFEST)
    checks["manifest_file_sha256_matches_freeze"] = sb.sha256_file(MANIFEST) == freeze["partition_manifest_file_sha256"]
    checks["manifest_canonical_sha256_matches_freeze"] = mp.manifest_sha256(manifest) == freeze["partition_manifest_canonical_sha256"]
    checks["protocol_config_sha256_matches_freeze"] = sb.sha256_file(ROOT / "configs/m10b_protocol.json") == freeze["config_sha256"]
    checks["raw_sha256"] = sb.sha256_file(ROOT / "data/raw/matbench_expt_gap.json.gz") == freeze["input_sha256"]["raw"] \
        if (ROOT / "data/raw/matbench_expt_gap.json.gz").exists() else "raw file not present locally (audited table verified below)"
    checks["audited_compositions_sha256"] = sb.sha256_file(ROOT / "data/processed/audited_compositions.csv") == freeze["input_sha256"]["audited_compositions"]
    # regenerate the manifest from the label-free original roles and compare
    roles = pd.read_csv(ROOT / "results/baselines/local/active_roles.csv")
    checks["active_roles_sha256"] = sb.sha256_file(ROOT / "results/baselines/local/active_roles.csv") == freeze["input_sha256"]["active_roles"]
    cfg = json.loads((ROOT / "configs/m10b_protocol.json").read_text())
    pool = mp.pools(roles)
    regenerated = pd.concat([mp.nested_manifest(pool, cfg), mp.historical_anchor(pool)], ignore_index=True)
    checks["manifest_regenerates_identically"] = mp.manifest_sha256(regenerated) == mp.manifest_sha256(manifest)
    mp.validate_nested(manifest[manifest.stage != "H_historical_anchor"], pool)
    checks["validate_nested_A_and_B"] = True
    # Stage A receipts: same manifest and configuration as the frozen evidence
    stage_a = ROOT / "results/milestone10b/stage_a"
    for name in ("tier1", "tier1x", "tier1b", "uncertainty", "ablation"):
        r = json.loads((stage_a / f"receipt_{name}.json").read_text())
        checks[f"stage_a_{name}_manifest"] = r["partition_manifest_sha256"] == freeze["partition_manifest_file_sha256"]
        checks[f"stage_a_{name}_config"] = r["config_sha256"]["configs/m10b_stage_a.json"] == sb.sha256_file(ROOT / "configs/m10b_stage_a.json")
        checks[f"stage_a_{name}_engine"] = r["code_sha256"]["src/bandgap_atlas/m10b_stage_a.py"] == sb.sha256_file(ROOT / "src/bandgap_atlas/m10b_stage_a.py")
    # every Stage B and H unit: role separation (rows, compositions, systems) and pool rules
    audited = pd.read_csv(ROOT / "data/processed/audited_compositions.csv", usecols=["sample_id", "canonical_id", "chemical_system", "elements"])
    unseen = 0
    for (stage, repeat, fold), _ in manifest.groupby(["stage", "repeat", "fold"]):
        r = sb.unit_roles(manifest, audited, stage, repeat, fold)
        if stage == "B_evaluation":
            design = set(manifest.sample_id[manifest.pool == "design"])
            test_ids = set(audited.sample_id.to_numpy()[r["outer_test"]])
            if test_ids & design:
                raise ValueError("Design row in Stage B outer test")
            fit_elements = set().union(*audited.elements.iloc[r["fit"]].map(lambda s: set(json.loads(s))))
            unseen += int(sum(bool(set(json.loads(e)) - fit_elements) for e in audited.elements.iloc[r["outer_test"]]))
    checks["all_units_role_separation"] = True
    checks["stage_b_outer_test_compositions_with_element_unseen_in_fit"] = unseen
    # D2 provenance: label-free featurisation, identical to the Stage A cache on design rows
    data = sb.load_full(ROOT)
    d2, names = d2_full(data.rows)
    extra = pickle.loads((ROOT / "results/milestone10b/local/stage_a/features_extra.pkl").read_bytes())
    design = data.rows.sample_id.isin(set(manifest.sample_id[manifest.pool == "design"])).to_numpy()
    checks["d2_names_match_stage_a"] = list(names) == list(extra["d2_names"])
    checks["d2_design_rows_identical_to_stage_a_cache"] = bool(np.array_equal(d2[design], extra["d2"], equal_nan=True))
    frame = pd.DataFrame(d2).assign(c=data.rows.canonical_id.to_numpy())
    checks["d2_constant_within_composition"] = bool((frame.groupby("c").nunique(dropna=False).max() <= 1).all())
    checks["d2_inputs"] = "sample_id, canonical_id, atomic_fractions only (target column dropped before featurisation)"
    checks["d2_missing_values_full"] = int(np.isnan(d2).sum())
    checks["d2_sha256"] = sb.sha256_bytes(np.ascontiguousarray(d2).tobytes())
    # Stage A source-hash caveat: the runner file as committed in ac36acc
    committed = subprocess.run(["git", "show", "ac36acc:scripts/m10b_stage_a.py"], cwd=ROOT, capture_output=True).stdout
    checks["stage_a_runner_committed_sha256"] = sb.sha256_bytes(committed)
    failed = [k for k, v in checks.items() if v is False]
    receipt("verify", {"checks": checks, "failed": failed})
    print(json.dumps(checks, indent=1, default=str))
    if failed:
        raise SystemExit(f"Integrity gate failed: {failed}")


# ------------------------------------------------------------------ dry run
def compare(a: np.ndarray, b: np.ndarray) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    if a.shape != b.shape:
        return float("inf")
    both = np.isnan(a) & np.isnan(b)
    return float(np.max(np.abs(np.where(both, 0, a - b)))) if len(a) else 0.0


def phase_dryrun() -> None:
    """Stage A fold 0 through the Stage B procedures (design pool only, outer labels masked)."""
    stage_a_local = ROOT / "results/milestone10b/local/stage_a"

    def load(name):
        return pickle.loads((stage_a_local / f"{name}.pkl").read_bytes())

    data = sa.load_design(ROOT)
    extra = load("features_extra")
    data.X["D2"] = np.column_stack([data.X["D0"], extra["d2"]])
    data.pairs = match_pairs(sa.design_materials(data.rows))
    roles = data.folds[0]
    u = sb.unit_data(data, roles)
    t1, t1x, t1b, unc = load("tier1"), load("tier1x"), load("tier1b"), load("uncertainty")
    out, timing = {}, {}

    def role_list(entry):
        return {p["role"]: p for p in entry["preds"]}

    t = time.perf_counter()
    o0 = sb.run_o0(u)
    timing["o0"] = time.perf_counter() - t
    ref = role_list(t1["O0"][0])
    out["O0_point"] = max(compare(o0["O0"]["preds"][r]["point"], ref[r]["point"]) for r in sb.PRED_ROLES)
    ref = role_list(t1x["O0S"][0])
    out["O0S_point"] = max(compare(o0["O0S"]["preds"][r]["point"], ref[r]["point"]) for r in sb.PRED_ROLES)
    f1 = {}
    for xn in ("D3", "D2"):
        t = time.perf_counter()
        f1[xn] = sb.run_f1(u, 0, xn)
        timing[f"f1_{xn}"] = time.perf_counter() - t
        stored = t1x[f"F1_lgbm_{xn}"][0]
        out[f"F1_{xn}_same_params"] = f1[xn]["spec"]["params"] == stored["spec"]["params"]
        out[f"F1_{xn}_same_columns"] = (np.array_equal(f1[xn]["spec"]["columns"], stored["spec"]["columns"])
                                        if xn == "D3" else stored["spec"].get("columns") is None)
        ref = role_list(stored)
        out[f"F1_{xn}_point"] = max(compare(f1[xn]["preds"][r]["point"], ref[r]["point"]) for r in sb.PRED_ROLES)
    t = time.perf_counter()
    e1a = sb.run_e1a(u, f1["D3"], f1["D2"])
    timing["e1a_a1_intervals"] = time.perf_counter() - t
    ref = role_list(t1b["E1a_mean"][0])
    out["E1a_point"] = max(compare(e1a["E1a_mean"]["preds"][r]["point"], ref[r]["point"]) for r in sb.PRED_ROLES)
    out["A1_alpha_same"] = e1a["A1_E1a_mean"]["spec"]["alpha"] == unc[0]["a1"]["alpha"]
    out["A1_point"] = compare(e1a["A1_E1a_mean"]["preds"]["outer_test"]["point"], unc[0]["a1"]["point"])
    worst = 0.0
    for iv in unc[0]["intervals"]:
        key = (iv["base"], iv["method"], iv["level"])
        mine = {**o0["intervals"], **e1a["intervals"]}.get(key)
        if mine is not None:
            worst = max(worst, compare(mine["lo"], iv["lo"]), compare(mine["hi"], iv["hi"]))
    out["intervals_O0U0_E1aU0U2U4_bounds"] = worst
    t = time.perf_counter()
    z1 = sb.run_z1(u, 0)
    timing["z1"] = time.perf_counter() - t
    stored = t1x["Z1_lgbm_D0"][0]
    out["Z1_same_combination"] = (z1["spec"]["combination"], z1["spec"]["tau"]) == (stored["spec"]["combination"], stored["spec"]["tau"])
    out["Z1_same_params"] = (z1["spec"]["classifier"]["params"] == stored["spec"]["classifier"]["params"]
                             and z1["spec"]["regressor"]["params"] == stored["spec"]["regressor"]["params"])
    ref = role_list(stored)
    out["Z1_point"] = max(compare(z1["preds"][r]["point"], ref[r]["point"]) for r in sb.PRED_ROLES)
    for fam in ("xgb", "lgbm", "et", "rf"):  # CatBoost search omitted from the dry run for time; its stored spec is reused below
        t = time.perf_counter()
        s = sb.run_e1b_search(u, 0, fam)
        timing[f"e1b_search_{fam}"] = time.perf_counter() - t
        out[f"E1b_search_{fam}_same_spec"] = s["spec"]["params"] == t1[f"{fam}_D0"][0]["spec"]["params"]
    selected = {fam: t1[f"{fam}_D0"][0]["spec"] for fam in sb.FAMILIES}
    t = time.perf_counter()
    stack = sb.run_e1b_stack(u, selected)
    timing["e1b_stack"] = time.perf_counter() - t
    stored = t1b["E1b_stack"][0]
    out["E1b_weights"] = compare(stack["spec"]["weights"], stored["spec"]["weights"])
    ref = role_list(stored)
    out["E1b_point"] = max(compare(stack["preds"][r]["point"], ref[r]["point"]) for r in sb.PRED_ROLES)
    receipt("dryrun", {"geometry": "Stage A outer fold 0 (design pool only); outer-test labels masked to NaN",
                       "max_abs_difference_or_equality": out, "seconds": timing,
                       "catboost_search": "not re-run in dry run (≈12 min); stored Stage A spec used for the stack check"})
    print(json.dumps(out, indent=1), json.dumps({k: round(v) for k, v in timing.items()}))


# ------------------------------------------------------------------ run
def unit_id(u: int) -> tuple[int, int, str]:
    repeat, fold = divmod(u, 5)
    return repeat, fold, f"B_r{repeat}_f{fold}"


def step(path: Path, bind: str, fn):
    payload = sb.load_step(path, bind)
    if payload is not None:
        return payload, False
    payload = fn()
    sb.save_step(path, payload, bind)
    return payload, True


def run_unit(phase: str, u: int, base: sa.Data, manifest: pd.DataFrame, binder) -> None:
    repeat, fold, name = unit_id(u)
    roles = sb.unit_roles(manifest, base.rows, "B_evaluation", repeat, fold)
    data = sb.unit_data(base, roles)
    d = LOCAL / "units" / name

    def b(s):
        return binder(name, s)

    if phase == "core":
        step(d / "geometry.pkl", b("geometry"), lambda: {
            "outer_idx": roles["outer_test"], "nearest_fraction_l1": sa.nearest_fraction_l1(data, 0),
            "roles_sizes": {k: len(v) for k, v in roles.items()}})
        step(d / "o0.pkl", b("o0"), lambda: sb.run_o0(data))
        f1d3, _ = step(d / "f1_D3.pkl", b("f1_D3"), lambda: sb.run_f1(data, fold, "D3"))
        f1d2, _ = step(d / "f1_D2.pkl", b("f1_D2"), lambda: sb.run_f1(data, fold, "D2"))
        step(d / "e1a.pkl", b("e1a"), lambda: sb.run_e1a(data, f1d3, f1d2))
        step(d / "z1.pkl", b("z1"), lambda: sb.run_z1(data, fold))
    else:
        selected = {}
        for fam in sb.FAMILIES:
            res, _ = step(d / f"e1b_{fam}.pkl", b(f"e1b_{fam}"),
                          lambda fam=fam: sb.run_e1b_search(data, fold, fam))
            selected[fam] = res["spec"]
        step(d / "e1b_stack.pkl", b("e1b_stack"), lambda: sb.run_e1b_stack(data, selected))


def phase_run(phase: str, units: list[int]) -> None:
    manifest = pd.read_csv(MANIFEST)
    mhash = sb.sha256_file(MANIFEST)
    chash, cfg = code_hashes(), config_hashes()
    base = full_data()
    budget = CFG_B["budget"]["stage_b_wall_hours"] * 3600
    mine = [unit_id(u)[2] for u in units]

    def binder(name, s):
        return sb.binding(chash, cfg, mhash, name, s)

    for u in units:
        # wall-time cap (protocol §9) metered per worker: its units run sequentially, so the summed
        # awake step time of its own units is its wall time; sleep is excluded by the process clock
        used = compute_seconds(mine)
        if used > budget:
            print("Stage B wall-time budget exhausted for this worker; stopping", flush=True)
            break
        run_unit(phase, u, base, manifest, binder)
        print(f"{datetime.now():%H:%M:%S} {phase} {unit_id(u)[2]} done; worker time {compute_seconds(mine) / 3600:.2f} h", flush=True)


STEP_NEEDS = {"F1_lgbm_D3": ["f1_D3"], "F1_lgbm_D2": ["f1_D2"], "E1a_mean": ["f1_D3", "f1_D2", "e1a"],
              "A1_E1a_mean": ["f1_D3", "f1_D2", "e1a"], "Z1_lgbm_D0": ["z1"], "E1b_stack": ["e1b"]}


def run_secondary_unit(data: sa.Data, fold: int, d: Path, b, candidates: list[str], roles: dict) -> None:
    """O0 (+O0-S, O0-U0) and the steps the promoted candidates need, with the frozen procedures."""
    needs = {s for c in candidates for s in STEP_NEEDS[c]}
    step(d / "geometry.pkl", b("geometry"), lambda: {
        "outer_idx": roles["outer_test"], "nearest_fraction_l1": sa.nearest_fraction_l1(data, 0),
        "roles_sizes": {k: len(v) for k, v in roles.items()}})
    step(d / "o0.pkl", b("o0"), lambda: sb.run_o0(data))
    f1 = {}
    for xn in ("D3", "D2"):
        if f"f1_{xn}" in needs:
            f1[xn], _ = step(d / f"f1_{xn}.pkl", b(f"f1_{xn}"), lambda xn=xn: sb.run_f1(data, fold, xn))
    if "e1a" in needs:
        step(d / "e1a.pkl", b("e1a"), lambda: sb.run_e1a(data, f1["D3"], f1["D2"]))
    if "z1" in needs:
        step(d / "z1.pkl", b("z1"), lambda: sb.run_z1(data, fold))
    if "e1b" in needs:
        selected = {}
        for fam in sb.FAMILIES:
            res, _ = step(d / f"e1b_{fam}.pkl", b(f"e1b_{fam}"), lambda fam=fam: sb.run_e1b_search(data, fold, fam))
            selected[fam] = res["spec"]
        step(d / "e1b_stack.pkl", b("e1b_stack"), lambda: sb.run_e1b_stack(data, selected))


def phase_secondary(kind: str, candidates: list[str]) -> None:
    """Historical anchor (H) or element holdouts (repeat 0); run only after Stage B scoring."""
    unknown = set(candidates) - set(STEP_NEEDS)
    if unknown:
        raise ValueError(f"Unknown candidates {unknown}")
    manifest = pd.read_csv(MANIFEST)
    mhash = sb.sha256_file(MANIFEST)
    chash, cfg = code_hashes(), config_hashes()
    base = full_data()
    tag = ",".join(sorted(candidates))

    def binder(name, s):
        return sb.binding(chash, cfg, mhash, f"{name}|{tag}", s)

    if kind == "anchor":
        roles = sb.unit_roles(manifest, base.rows, "H_historical_anchor", 0, 0)
        data = sb.unit_data(base, roles)
        run_secondary_unit(data, 0, LOCAL / "secondary" / "H_anchor", lambda s: binder("H_anchor", s), candidates, roles)
        print("historical anchor done", flush=True)
        return
    elements = base.rows.elements.map(lambda e: set(json.loads(e)))
    for element in CFG_B["secondary"]["element_holdouts"]["elements"]:
        has = elements.map(lambda s, el=element: el in s).to_numpy()
        for fold in range(5):
            roles = sb.unit_roles(manifest, base.rows, "B_evaluation", 0, fold, exclude=has)
            roles["outer_test"] = roles["outer_test"][has[roles["outer_test"]]]
            if len(roles["outer_test"]) == 0:
                continue
            data = sb.unit_data(base, roles)
            name = f"EH_{element}_f{fold}"
            run_secondary_unit(data, fold, LOCAL / "secondary" / name, lambda s, n=name: binder(n, s), candidates, roles)
            print(f"{datetime.now():%H:%M:%S} element holdout {name} done", flush=True)


def compute_seconds(unit_names: list[str] | None = None) -> float:
    total = 0.0
    for path in (LOCAL / "units").glob("*/*.pkl"):
        if unit_names is not None and path.parent.name not in unit_names:
            continue
        payload = pickle.loads(path.read_bytes())["payload"]
        total += float(payload.get("seconds", 0.0))
    return total


def phase_seal() -> None:
    files = sorted((LOCAL / "units").glob("*/*.pkl"))
    ledger = {str(p.relative_to(LOCAL)): sb.sha256_file(p) for p in files}
    units = sorted({p.parent.name for p in files})
    per_unit_steps = {u: sorted(p.stem for p in files if p.parent.name == u) for u in units}
    receipt("seal", {"statement": "prediction checkpoints hashed before any Stage B outcome was scored",
                     "files": len(files), "units": units, "steps_per_unit": per_unit_steps,
                     "prediction_sha256": ledger, "compute_hours": compute_seconds() / 3600})
    print(len(files), "files sealed;", round(compute_seconds() / 3600, 2), "compute hours")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["verify", "dryrun", "run", "seal", "anchor", "holdout"])
    parser.add_argument("--phase", dest="run_phase", choices=["core", "e1b"], default="core")
    parser.add_argument("--units", default=",".join(str(i) for i in range(15)))
    parser.add_argument("--candidates", default="", help="promoted candidates for the secondary phases")
    args = parser.parse_args()
    os.environ.setdefault("PYTHONHASHSEED", "0")
    if args.phase == "verify":
        phase_verify()
    elif args.phase == "dryrun":
        phase_dryrun()
    elif args.phase == "run":
        phase_run(args.run_phase, [int(x) for x in args.units.split(",")])
    elif args.phase == "seal":
        phase_seal()
    else:
        phase_secondary(args.phase, [c for c in args.candidates.split(",") if c])


if __name__ == "__main__":
    main()
