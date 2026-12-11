"""M10C.1 Version 2 serving construction runner.

Phases (in order):
  freeze  identity-only roles, input/code/config/protocol hashes, Version 1 baseline -> freeze_receipt.json
          (commit it before build)
  build   verify the committed freeze, run the prescribed searches and refits, export the bundle, calibrate U4
  check   pre-specified stop checks: integrity, reproducibility, plausibility, parity, preservation

A failed check raises and stops; nothing is re-tuned.
"""

from __future__ import annotations

import json
import pickle
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

from bandgap_atlas import m10b_stage_a as sa
from bandgap_atlas import m10b_stage_b as sb
from bandgap_atlas import m10b_tc as tc
from bandgap_atlas import m10c_serving as sv
from bandgap_atlas import v2_runtime as rt

ROOT = sv.ROOT
CFG = sv.load_config()
OUT = ROOT / CFG["paths"]["aggregate"]
LOCAL = ROOT / CFG["paths"]["local"]
BUNDLE = ROOT / CFG["paths"]["bundle"]
FREEZE = OUT / "freeze_receipt.json"
CODE = ["src/bandgap_atlas/m10c_serving.py", "src/bandgap_atlas/v2_runtime.py", "scripts/m10c_build_serving.py",
        "src/bandgap_atlas/m10b_stage_a.py", "src/bandgap_atlas/m10b_stage_b.py", "src/bandgap_atlas/m10b_tc.py",
        "src/bandgap_atlas/m10b_protocol.py", "src/bandgap_atlas/features.py", "src/bandgap_atlas/domains.py"]
DOCS = ["research/M10C1_SERVING_CONSTRUCTION_PROTOCOL.md", "configs/m10c_serving_v2.json"]
V1_RECEIPT = ROOT / "results/milestone7/bundle_receipt.json"
V1_BUNDLES = sorted(Path("/Users/yusufsami/Pythonprojects").glob("*/artifacts/local/m7-reference-v1/manifest.json"))
RUNTIME = ["lightgbm", "numpy", "scikit-learn", "matminer", "pymatgen-core", "scipy", "pandas"]


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def environment() -> dict:
    return {"python": sys.version.split()[0], "platform": platform.platform(), **{p: version(p) for p in RUNTIME}}


def hashes(paths) -> dict:
    return {p: sb.sha256_file(ROOT / p) for p in paths}


def write(name: str, body: dict) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    path.write_text(json.dumps(body, indent=2, default=str, allow_nan=False) + "\n")
    return path


def inputs() -> dict:
    bg_receipt = json.loads((ROOT / "results/milestone10b/freeze_receipt.json").read_text())
    if sb.sha256_file(ROOT / "data/processed/audited_compositions.csv") != bg_receipt["input_sha256"]["audited_compositions"]:
        raise ValueError("Audited band-gap compositions differ from the M10B freeze")
    tc.verified_identities()  # raises on any Tc identity/role/lineage/feature-cache change
    files = ["data/processed/audited_compositions.csv", "results/features/cache/row_index.csv",
             "results/features/cache/magpie_safe.npy", "results/features/cache/fractions.npy",
             "results/features/cache/combined.npy", "results/milestone10b/local/stage_b/d2_full.pkl",
             "results/milestone10b/local/tc/d2_block.npy", "results/superconductivity/local/identities.csv",
             "results/superconductivity/local/measurement_lineage.csv", "data/raw/superconductivity/unique_m.csv"]
    return hashes(files)


def check_versions() -> None:
    for package, pin in CFG["runtime_pins"].items():
        if version(package) != pin:
            raise ValueError(f"{package} {version(package)} differs from the pinned {pin}")


def v1_state() -> dict:
    expected = json.loads(V1_RECEIPT.read_text())["manifest_sha256"]
    return {"receipt_manifest_sha256": expected,
            "copies": {str(p.parent): sb.sha256_file(p) for p in V1_BUNDLES}}


# --------------------------------------------------------------------- freeze
def identities():
    bg = sb.load_full(ROOT).rows[["sample_id", "canonical_id", "chemical_system"]]
    units = tc.verified_identities()
    units = units[units.pool.isin(["design", "confirmation"])].reset_index(drop=True)[["canonical_id", "chemical_system"]]
    return bg, units


def phase_freeze() -> None:
    check_versions()
    bg, units = identities()
    fr = CFG["roles"]["fractions"]
    roles = {"band_gap": sv.serving_roles(bg, fr, CFG["roles"]["seeds"]["band_gap"]),
             "tc": sv.serving_roles(units, fr, CFG["roles"]["seeds"]["tc"])}
    frames = {"band_gap": bg, "tc": units}
    LOCAL.mkdir(parents=True, exist_ok=True)
    body = {"phase": "freeze", "finished_utc": now(), "git_head": git("rev-parse", "HEAD"),
            "statement": "Identity-only: no label was read to assign roles. Frozen before any fit.",
            "environment": environment(), "protocol_and_config_sha256": hashes(DOCS), "code_sha256": hashes(CODE),
            "input_sha256": inputs(), "version1": v1_state(), "roles": {}}
    for prop, r in roles.items():
        body["roles"][prop] = {"counts": sv.role_counts(frames[prop], r),
                               "role_manifest_sha256": sv.role_manifest_sha256(frames[prop], r)}
        pd.DataFrame({"canonical_id": frames[prop].canonical_id, "role": ""}).assign(
            role=lambda f: _labels(len(f), r)).drop_duplicates().to_csv(LOCAL / f"roles_{prop}.csv", index=False)
    write("freeze_receipt.json", body)
    print(json.dumps(body["roles"], indent=1))


def _labels(n: int, roles: dict) -> np.ndarray:
    out = np.empty(n, dtype=object)
    for r, idx in roles.items():
        out[idx] = r
    return out


def verify_freeze() -> tuple[dict, dict]:
    if git("status", "--porcelain", "--", *DOCS, *CODE, str(FREEZE.relative_to(ROOT))):
        raise ValueError("Protocol, config, code or freeze receipt has uncommitted changes")
    committed = git("show", f"HEAD:{FREEZE.relative_to(ROOT)}")
    if committed != FREEZE.read_text().strip():
        raise ValueError("Freeze receipt is not committed at HEAD")
    frozen = json.loads(FREEZE.read_text())
    if frozen["protocol_and_config_sha256"] != hashes(DOCS) or frozen["code_sha256"] != hashes(CODE):
        raise ValueError("Protocol, config or code changed after the freeze")
    if frozen["input_sha256"] != inputs():
        raise ValueError("Inputs changed after the freeze")
    check_versions()
    bg, units = identities()
    fr = CFG["roles"]["fractions"]
    roles = {"band_gap": sv.serving_roles(bg, fr, CFG["roles"]["seeds"]["band_gap"]),
             "tc": sv.serving_roles(units, fr, CFG["roles"]["seeds"]["tc"])}
    for prop, frame in (("band_gap", bg), ("tc", units)):
        if sv.role_manifest_sha256(frame, roles[prop]) != frozen["roles"][prop]["role_manifest_sha256"]:
            raise ValueError(f"{prop} roles differ from the freeze")
    return frozen, roles


# ---------------------------------------------------------------------- build
def phase_build() -> None:
    frozen, roles = verify_freeze()
    started = time.perf_counter()
    BUNDLE.mkdir(parents=True, exist_ok=True)
    timing, report = {}, {"phase": "build", "git_head": git("rev-parse", "HEAD"), "environment": environment()}

    # ---- band gap: search and refit on masked data, then calibration
    t = time.perf_counter()
    bg_full = sv.band_gap_data()
    r = roles["band_gap"]
    if not np.array_equal(bg_full.rows.sample_id.to_numpy(), sb.load_full(ROOT).rows.sample_id.to_numpy()):
        raise ValueError("Band-gap row order changed")
    bg_masked = sv.mask_band_gap(bg_full, r)
    built = sv.band_gap_search(bg_masked, CFG)
    timing["band_gap_search_and_refit_s"] = time.perf_counter() - t
    files, bg_models = {}, {}
    for name, m in built["members"].items():
        cols = built["d3_columns"] if name == "F1_lgbm_D3" else None
        target = m["spec"]["params"].get("target", "raw")
        bg_models[name] = sv.export_pipeline(m["model"], cols, bg_full.X["D2"].shape[1], target, BUNDLE, f"band_gap_{name}.txt")
        bg_models[name]["selected_config_index"] = int(np.argmin([tr["selection_score"] for tr in m["trials"]]))
        bg_models[name]["search_seed"] = m["seed"]
    C = r["calibration"]
    pred_c = sv.band_gap_predict(built, bg_masked, C)
    y_c = bg_full.rows.gap_eV.to_numpy()[C]  # calibration labels read only now
    canon_c = bg_full.rows.canonical_id.to_numpy()[C]
    u4 = sv.u4_calibrate(canon_c, y_c, pred_c["point"], CFG["band_gap"]["interval"]["levels"])
    bg_cal_mae = sa.cb_mae(y_c, pred_c["point"], canon_c)

    # ---- Tc
    t = time.perf_counter()
    tcd = sv.tc_data()
    rt_ = roles["tc"]
    if not np.array_equal(tcd.units.canonical_id.to_numpy(), identities()[1].canonical_id.to_numpy()):
        raise ValueError("Tc unit order changed")
    tc_masked = sv.mask_tc(tcd, rt_)
    tcb = sv.tc_search(tc_masked, rt_)
    timing["tc_search_and_refit_s"] = time.perf_counter() - t
    tc_target = tcb["spec"]["params"].get("target", "raw")
    tc_models = {"T_lgbm_D3": sv.export_pipeline(tcb["model"], tcb["d3_columns"], tcd.X["D2"].shape[1], tc_target,
                                                  BUNDLE, "tc_T_lgbm_D3.txt")}
    tc_models["T_lgbm_D3"]["selected_config_index"] = int(np.argmin([tr["selection_mae_K"] for tr in tcb["trials"]]))
    tc_models["T_lgbm_D3"]["search_seed"] = 20261208
    Ct = rt_["calibration"]
    tc_pc = tc.predict_spec(tcb["model"], tcb["spec"], tc_masked, Ct)
    tc_cal_mae = tc.mae(tcd.y[Ct], tc_pc)

    # ---- support references (label-free, Version 2 training compositions)
    support_files, support_meta = {}, {}
    bg_train = sv.training_index(r)
    bg_units = bg_full.rows.iloc[bg_train].drop_duplicates("canonical_id")
    pos = bg_units.index.to_numpy()
    tc_train = sv.training_index(rt_)
    for prop, magpie, fractions, ident in (
            ("band_gap", bg_full.X["D0"][pos], bg_full.X["FR"][pos], bg_units),
            ("tc", tcd.X["D0"][tc_train], tcd.X["FR"][tc_train], tcd.units.iloc[tc_train])):
        arrays = sv.support_arrays(magpie, fractions)
        name = f"{prop}_support.npz"
        np.savez(BUNDLE / name, **arrays)
        training = [{"canonical_id": row.canonical_id, "formula": row.original_formula, "chemical_system": row.chemical_system}
                    for row in ident.itertuples()]
        tname = f"{prop}_training.json"
        (BUNDLE / tname).write_text(json.dumps(training, sort_keys=True) + "\n")
        support_files[prop] = {"arrays": name, "training": tname}
        support_meta[prop] = {"training_compositions": len(training), "pca_variance_ratio": arrays["pca_variance_ratio"].tolist()}

    # ---- manifest
    magpie_sig = _magpie_signature()
    d2_names = json.loads((tc.LOCAL / "d2_block_names.json").read_text())
    properties = {
        "band_gap": {"model_version": CFG["model_versions"]["band_gap"], "descriptor": "band_gap",
                     "feature_names": [n for n, _ in magpie_sig] + d2_names, "models": bg_models,
                     "point": {"rule": "mean of individually clipped members", "members": ["F1_lgbm_D3", "F1_lgbm_D2"]},
                     "interval": {"method": "U4_mondrian_split_conformal", "group_threshold": 0.1,
                                  "quantiles": u4["levels"], "lower_clip": 0.0,
                                  "calibration_unit": "unique canonical composition, composition-maximum absolute residual"},
                     "support": support_files["band_gap"], "units": "eV"},
        "tc": {"model_version": CFG["model_versions"]["tc"], "descriptor": "tc",
               "feature_names": [n for n, _ in magpie_sig] + [f"fraction_Z{z}" for z in range(1, 119)] + d2_names,
               "models": tc_models, "point": {"rule": "single model", "members": ["T_lgbm_D3"]}, "interval": None,
               "support": support_files["tc"], "units": "K"}}
    listed = {p.name: sb.sha256_file(p) for p in sorted(BUNDLE.iterdir()) if p.name != "manifest.json"}
    manifest = {"schema_version": rt.SCHEMA_VERSION, "created_utc": now(), "git_head": report["git_head"],
                "freeze_receipt_sha256": sb.sha256_file(FREEZE), "runtime_versions": {p: version(p) for p in RUNTIME},
                "magpie_feature_signature": magpie_sig, "d2_block_names": d2_names,
                "properties": properties, "files_sha256": listed}
    (BUNDLE / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n")
    manifest_sha = sb.sha256_file(BUNDLE / "manifest.json")

    # local-only research state (pickles never enter the bundle)
    (LOCAL / "build_state.pkl").write_bytes(pickle.dumps({
        "band_gap": {"d3_columns": built["d3_columns"], "members": {k: {"spec": v["spec"], "model": v["model"]}
                                                                     for k, v in built["members"].items()}},
        "tc": {"d3_columns": tcb["d3_columns"], "spec": tcb["spec"], "model": tcb["model"]}}))
    trials = [dict(t, property="band_gap", member=n) for n, m in built["members"].items() for t in m["trials"]]
    trials += [dict(t, property="tc", member="T_lgbm_D3") for t in tcb["trials"]]
    pd.DataFrame(trials).to_csv(OUT / "search_trials.csv", index=False)

    timing["total_s"] = time.perf_counter() - started
    report.update({
        "finished_utc": now(), "freeze_receipt_sha256": sb.sha256_file(FREEZE), "bundle_manifest_sha256": manifest_sha,
        "statement": "Searches and refits received copies with calibration labels set to NaN; calibration labels were read only after the models were fixed.",
        "band_gap": {"d3_columns": int(len(built["d3_columns"])), "D2_columns": int(bg_full.X["D2"].shape[1]),
                     "members": {n: {"selected_params": m["spec"]["params"], "selected_config_index": bg_models[n]["selected_config_index"],
                                     "search_seed": m["seed"], "fit_rows": m["fit_rows"], "zero_rows_in_fit": m["zero_rows_in_fit"],
                                     "indicator_columns": len(bg_models[n]["imputer"]["indicator_features"])}
                                 for n, m in built["members"].items()},
                     "calibration": {"records": int(len(C)), "unique_compositions": int(len(set(canon_c))),
                                     "composition_balanced_MAE_eV": bg_cal_mae, "u4": u4}},
        "tc": {"d3_columns": int(len(tcb["d3_columns"])), "D2_columns": int(tcd.X["D2"].shape[1]),
               "selected_params": tcb["spec"]["params"], "selected_config_index": tc_models["T_lgbm_D3"]["selected_config_index"],
               "fit_rows": tcb["fit_rows"], "indicator_columns": len(tc_models["T_lgbm_D3"]["imputer"]["indicator_features"]),
               "calibration": {"compositions": int(len(Ct)), "MAE_K": tc_cal_mae}},
        "support": support_meta, "timing_seconds": timing,
        "bundle_bytes": {name: (BUNDLE / name).stat().st_size for name in [*listed, "manifest.json"]}})
    write("receipt_build.json", report)
    print(json.dumps({k: report[k] for k in ("band_gap", "tc", "timing_seconds")}, indent=1, default=str))


def _magpie_signature() -> list:
    from matminer.featurizers.composition import ElementProperty

    from bandgap_atlas.features import feature_definitions

    defs = feature_definitions(ElementProperty.from_preset("magpie", impute_nan=False))
    return [[d["name"], d["source_table_sha256"]] for d in defs if "magpie_safe" in d["active_in"]]


# ---------------------------------------------------------------------- check
def _in_range(value: float, bounds) -> bool:
    lo, hi = bounds
    return 0.5 * lo <= value <= 1.5 * hi


def phase_check() -> None:
    frozen, roles = verify_freeze()
    build = json.loads((OUT / "receipt_build.json").read_text())
    bundle = rt.BundleV2(BUNDLE, build["bundle_manifest_sha256"])
    state = pickle.loads((LOCAL / "build_state.pkl").read_bytes())  # local research state written by build
    checks, detail = {}, {}

    # 1 integrity
    bg = sv.band_gap_data()
    tcd = sv.tc_data()
    for prop, frame, r in (("band_gap", bg.rows, roles["band_gap"]), ("tc", tcd.units, roles["tc"])):
        train_ids = set(frame.canonical_id.to_numpy()[sv.training_index(r)])
        cal_ids = set(frame.canonical_id.to_numpy()[r["calibration"]])
        train_sys = set(frame.chemical_system.to_numpy()[sv.training_index(r)])
        cal_sys = set(frame.chemical_system.to_numpy()[r["calibration"]])
        checks[f"{prop}_calibration_disjoint_compositions"] = not (train_ids & cal_ids)
        checks[f"{prop}_calibration_disjoint_systems"] = not (train_sys & cal_sys)
    checks["band_gap_zero_labels_in_training"] = all(m["zero_rows_in_fit"] > 0 for m in build["band_gap"]["members"].values())
    checks["band_gap_no_target_transform_sampled"] = all("target" not in m["selected_params"] for m in build["band_gap"]["members"].values())
    u4 = build["band_gap"]["calibration"]["u4"]
    checks["band_gap_u4_groups_min_unique_compositions"] = all(
        g["unique_compositions"] >= CFG["band_gap"]["interval"]["min_unique_compositions_per_group"] for g in u4["groups"].values())

    # 2 reproducibility: refit the selected specifications and compare native model text
    t = time.perf_counter()
    masked = sv.mask_band_gap(bg, roles["band_gap"])
    train = sv.training_index(roles["band_gap"])
    same = []
    for name, m in state["band_gap"]["members"].items():
        again = sa.fit_spec(m["spec"], masked, train)
        same.append(again.named_steps["model"].booster_.model_to_string()
                    == (BUNDLE / f"band_gap_{name}.txt").read_text())
    checks["band_gap_refit_byte_identical"] = all(same)
    checks["band_gap_d3_reproduced"] = np.array_equal(
        sa.correlation_filter(masked.X["D2"][roles["band_gap"]["fit"]], 0.98), state["band_gap"]["d3_columns"])
    detail["reproducibility_seconds"] = time.perf_counter() - t

    # 3 plausibility (stop-only)
    pl = CFG["checks"]
    for level, qs in u4["levels"].items():
        for group, q in qs.items():
            checks[f"plausible_u4_{level}_{group}"] = _in_range(q, pl["band_gap_u4_q"][level][group])
    checks["plausible_band_gap_calibration_mae"] = _in_range(build["band_gap"]["calibration"]["composition_balanced_MAE_eV"],
                                                            pl["band_gap_calibration_cb_mae_eV"])
    checks["plausible_tc_calibration_mae"] = _in_range(build["tc"]["calibration"]["MAE_K"], pl["tc_calibration_mae_K"])

    # 4 parity: native bundle vs evaluated sklearn pipelines; runtime featuriser vs training cache
    rng = np.random.default_rng(pl["parity_sample"]["seed"])
    tol = pl["parity_tolerance"]
    rows = []
    bg_train_rows = bg.rows.iloc[train]
    zero = bg_train_rows[bg_train_rows.gap_eV == 0].drop_duplicates("canonical_id")
    other = bg_train_rows.drop_duplicates("canonical_id")
    pick_bg = np.concatenate([rng.choice(other.index.to_numpy(), pl["parity_sample"]["training_random"], replace=False),
                              rng.choice(zero.index.to_numpy(), pl["parity_sample"]["training_zero_gap"], replace=False)])
    pick_tc = rng.choice(sv.training_index(roles["tc"]), pl["parity_sample"]["training_random"], replace=False)
    for prop, frame, X, picks, fractions_col in (("band_gap", bg.rows, bg.X["D2"], pick_bg, "atomic_fractions"),
                                                 ("tc", tcd.units, tcd.X["D2"], pick_tc, "atomic_fractions")):
        for i in picks:
            row = frame.iloc[i]
            x_rt = rt.featurise(row.original_formula, json.loads(row[fractions_col]), row.canonical_id, prop)
            rows.append({"property": prop, "kind": "training_zero_gap" if prop == "band_gap" and i in set(zero.index) else "training",
                         "feature_max_abs_diff": float(np.nanmax(np.abs(x_rt - X[i]))) if np.isfinite(x_rt).any() else 0.0,
                         "nan_pattern_equal": bool(np.array_equal(np.isnan(x_rt), np.isnan(X[i]))),
                         **_prediction_parity(bundle, state, prop, X[i][None, :])})
    from bandgap_engine.formulas import validate_formula
    from bandgap_engine.schemas import BANDGAP, TC, RequestError

    for kind, formulas in pl["parity_formulas"].items():
        for formula in formulas:
            for prop, pid in (("band_gap", BANDGAP), ("tc", TC)):
                entry = {"property": prop, "kind": kind, "formula": formula}
                try:
                    meta = validate_formula(formula, pid)
                    x = rt.featurise(formula, meta["parts"], meta["canonical_id"], prop)
                    if np.isinf(x).any():
                        entry["status"] = "unfeaturisable (infinite descriptor)"
                    else:
                        entry.update(status="predicted", imputed_features=int(np.isnan(x).sum()),
                                     **_prediction_parity(bundle, state, prop, x[None, :]))
                except RequestError as exc:
                    entry["status"] = f"refused: {exc.code}"
                rows.append(entry)
    parity = pd.DataFrame(rows)
    parity.to_csv(OUT / "parity.csv", index=False)
    trained = parity[parity.kind.str.startswith("training")]
    checks["feature_parity_training_cache"] = bool((trained.feature_max_abs_diff <= tol["features_abs"]).all()
                                                   and trained.nan_pattern_equal.all())
    predicted = parity[parity.get("max_abs_diff").notna()] if "max_abs_diff" in parity else parity.iloc[:0]
    checks["native_vs_pipeline_parity"] = bool(len(predicted) and (predicted.max_abs_diff <= tol["native_vs_pipeline_abs"]).all())
    checks["e1a_clip_then_mean"] = bool(len(predicted) and (predicted.e1a_order_diff.fillna(0) <= tol["native_vs_pipeline_abs"]).all())
    detail["parity_rows"] = int(len(parity))
    detail["parity_max_abs_diff"] = float(predicted.max_abs_diff.max()) if len(predicted) else None
    detail["parity_status_counts"] = parity.assign(status=parity.get("status", pd.Series(dtype=str)).fillna("training")) \
        .groupby(["property", "kind", "status"]).size().reset_index(name="n").to_dict("records")

    # 5 preservation: Version 1 bundles and every committed historical result
    checks["version1_bundles_unchanged"] = v1_state() == frozen["version1"]
    detail["version1_copies_matching_m7_receipt"] = sum(v == frozen["version1"]["receipt_manifest_sha256"]
                                                        for v in frozen["version1"]["copies"].values())
    detail["version1_copies"] = len(frozen["version1"]["copies"])
    changed = git("diff", "--name-only", frozen["git_head"], "--", "results", "research", "apps", "inference", "configs")
    allowed = {"results/milestone10c/", "research/M10C1_", "research/MILESTONE_10C1_", "research/DECISIONS.md",
               "research/RESEARCH_LOG.md", "configs/m10c_serving_v2.json"}
    unexpected = [p for p in changed.splitlines() if p and not any(p.startswith(a) for a in allowed)]
    checks["historical_results_and_app_unchanged"] = not unexpected
    detail["unexpected_changes"] = unexpected

    body = {"phase": "check", "finished_utc": now(), "git_head": git("rev-parse", "HEAD"),
            "bundle_manifest_sha256": build["bundle_manifest_sha256"], "checks": checks, "detail": detail,
            "all_passed": all(checks.values())}
    write("receipt_check.json", body)
    print(json.dumps(checks, indent=1))
    if not body["all_passed"]:
        raise SystemExit("A construction check failed: stop and report (no re-tuning).")


def _prediction_parity(bundle: rt.BundleV2, state: dict, prop: str, x: np.ndarray) -> dict:
    """Native bundle vs the evaluated sklearn pipeline on identical feature rows."""
    out = bundle.predict(prop, x)
    if prop == "band_gap":
        ref, raw_members = [], []
        for name, m in state["band_gap"]["members"].items():
            xs = x if m["spec"].get("columns") is None else x[:, m["spec"]["columns"]]
            raw = np.asarray(m["model"].predict(xs), float)
            raw_members.append(raw)
            ref.append(sa.clip(raw))
        ref_point = np.mean(np.column_stack(ref), axis=1)
        clip_after = np.maximum(np.mean(np.column_stack(raw_members), axis=1), 0)
        native_members = np.column_stack(list(out["members"].values()))
        return {"native": float(out["point"][0]), "pipeline": float(ref_point[0]),
                "max_abs_diff": float(max(abs(out["point"][0] - ref_point[0]),
                                          np.abs(native_members - np.column_stack(ref)).max())),
                "e1a_order_diff": float(abs(out["point"][0] - ref_point[0])),
                "clip_after_mean_would_differ": bool(abs(clip_after[0] - ref_point[0]) > 1e-12),
                "u4_90_lower": float(out["intervals"]["0.9"][0][0]), "u4_90_upper": float(out["intervals"]["0.9"][1][0])}
    spec = state["tc"]["spec"]
    raw = np.asarray(state["tc"]["model"].predict(x[:, spec["columns"]]), float)
    if spec["params"].get("target") == "log1p":
        raw = np.expm1(raw)
    ref = sa.clip(raw)
    return {"native": float(out["point"][0]), "pipeline": float(ref[0]), "max_abs_diff": float(abs(out["point"][0] - ref[0])),
            "e1a_order_diff": np.nan}


if __name__ == "__main__":
    {"freeze": phase_freeze, "build": phase_build, "check": phase_check}[sys.argv[1]]()
