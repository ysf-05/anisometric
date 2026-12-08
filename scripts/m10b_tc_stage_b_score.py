"""M10B-Tc Stage B scorer: verify the committed prediction seal, then apply the frozen criteria.

Usage:
  python scripts/m10b_tc_stage_b_score.py

Refuses to run unless results/milestone10b/tc/stage_b/receipt_seal.json is complete, committed at
HEAD with identical bytes, and every sealed checkpoint still matches its hash. Only then are the
confirmation-pool outcomes read. Criteria: configs/m10b_tc.json (stage_b_promotion), unchanged;
execution constants and the pre-outcome serving rule: configs/m10b_tc_stage_b.json.
Writes aggregate-only tables, figures and a report manifest to results/milestone10b/tc/stage_b/.
"""

from __future__ import annotations

import importlib.util
import json
import pickle
import subprocess
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from bandgap_atlas import m10b_stage_b as sb
from bandgap_atlas import m10b_tc as tc

_spec = importlib.util.spec_from_file_location("tc_b_run", tc.ROOT / "scripts" / "m10b_tc_stage_b.py")
run = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run)

OUT, LOCAL, CFG_B = run.OUT, run.LOCAL, run.CFG_B
FIG = OUT / "figures"
CFG = tc.load_config()
PROMO = CFG["stage_b_promotion"]
B, SEED = CFG["inference"]["bootstrap"]["replicates"], CFG["inference"]["bootstrap"]["seed"]
EDGES = CFG["populations"]["Tc_bins_K"]
MIN_N = CFG_B["min_compositions_per_repeat"]
R = 3
REF = CFG_B["point_reference"]
FINALISTS = CFG_B["point_finalists"]
NAMES = [REF, *CFG_B["descriptive_point"], *FINALISTS]
NI_MAP = {"measurement_weighted_all": ("measurement_weighted", "all"), "low_Tc": ("composition_median", "low_Tc_lt10"),
          "high_Tc": ("composition_median", "high_Tc_ge77"), "Cu_and_O": ("composition_median", "family_Cu_and_O"),
          "Fe_and_pnictogen_or_chalcogen": ("composition_median", "family_Fe_and_pnictogen_or_chalcogen"),
          "other": ("composition_median", "family_other"), "farthest_distance_tertile": ("composition_median", "farthest_distance_tertile")}
LABEL = {"O0_Tc": "O0-Tc (Version 1)", "FR_Tc": "FR-Tc", "E1_Tc": "E1-Tc", "T_lgbm_D2": "LightGBM-D2",
         "T_xgb_D2": "XGBoost-D2", "T_lgbm_D3": "LightGBM-D3"}


# ---------------------------------------------------------------- seal
def verify_seal() -> dict:
    path = OUT / "receipt_seal.json"
    seal = json.loads(path.read_text())
    if not seal["complete"]:
        raise SystemExit("Seal is incomplete")
    committed = subprocess.run(["git", "show", "HEAD:results/milestone10b/tc/stage_b/receipt_seal.json"], cwd=tc.ROOT,
                               capture_output=True).stdout
    if committed != path.read_bytes():
        raise SystemExit("Seal receipt is not committed at HEAD with identical bytes")
    for rel, digest in seal["checkpoint_sha256"].items():
        if tc.sha256(LOCAL / rel) != digest:
            raise SystemExit(f"Sealed checkpoint changed: {rel}")
    return seal


def payload(unit: str, step: str) -> dict:
    return pickle.loads((LOCAL / "units" / unit / f"{step}.pkl").read_bytes())["payload"]


# ------------------------------------------------------------- assembly
def assemble(data: tc.TcData):
    frames, ivs, cost, trials = [], {}, [], []
    for u in range(15):
        r, f, unit = run.unit_name(u)
        geo = payload(unit, "geometry")
        t = geo["outer_idx"]
        if not np.array_equal(data.units.canonical_id.to_numpy()[t], geo["outer_canonical_id"]):
            raise ValueError(f"{unit}: outer identities misaligned")
        d = geo["nearest_fraction_l1"]
        frame = pd.DataFrame({"repeat": r, "fold": f, "unit": unit, "row": t,
                              "tertile": np.digitize(d, np.quantile(d, [1 / 3, 2 / 3])), "distance": d})
        for name in NAMES:
            p = payload(unit, name)
            frame[name] = p["preds"]["outer_test"]
            spec = p["spec"]
            cost.append({"unit": unit, "repeat": r, "fold": f, "pipeline": name, "step_seconds": p["seconds"],
                         "search_seconds": p.get("search_seconds", p.get("fit_seconds")),
                         "fit_seconds_selected": p.get("fit_seconds_selected", p.get("fit_seconds")),
                         "predict_seconds_per_1000": p.get("predict_seconds_per_1000"), "model_bytes": p.get("model_bytes"),
                         "columns": (len(spec["columns"]) if spec.get("columns") is not None else data.X[spec["X"]].shape[1])
                         if spec["kind"] != "mean" else None,
                         "selected_params": json.dumps(spec.get("params"), sort_keys=True) if spec["kind"] == "single" else None})
            for tr in p.get("trials", []):
                trials.append({"unit": unit, "pipeline": name, **tr})
        for s in ("oof", "intervals"):
            cost.append({"unit": unit, "repeat": r, "fold": f, "pipeline": s, "step_seconds": payload(unit, s)["seconds"]})
        for iv in payload(unit, "intervals")["intervals"]:
            ivs.setdefault((iv["base"], iv["method"], iv["level"]), []).append(
                pd.DataFrame({"repeat": r, "row": t, "lo": iv["lo"], "hi": iv["hi"]}))
        frames.append(frame)
    L = pd.concat(frames, ignore_index=True)
    if L.groupby("repeat").row.apply(lambda s: s.duplicated().any()).any() or L.groupby("repeat").row.nunique().nunique() != 1:
        raise ValueError("Repeats do not each partition the pool exactly once")
    if L.groupby("repeat").size().iloc[0] != len(data.units):
        raise ValueError("A confirmation composition was not predicted")
    units = data.units.iloc[L.row.to_numpy()]
    L["y"] = data.y[L.row.to_numpy()]
    L["system"] = units.chemical_system.to_numpy()
    L["family"] = units.family.to_numpy()
    L["repeated"] = units.measurement_count.to_numpy() > 1
    L["tc_bin"] = tc.tc_bin(L.y.to_numpy(), EDGES)
    L["w"] = 1.0 / R
    key = L[["repeat", "row"]]
    ivs = {k: key.merge(pd.concat(v), on=["repeat", "row"], how="left", validate="one_to_one") for k, v in ivs.items()}
    return L, ivs, pd.DataFrame(cost), pd.DataFrame(trials)


def populations(L: pd.DataFrame) -> dict[str, np.ndarray]:
    y = L.y.to_numpy()
    pops = {"all": np.ones(len(L), bool), "low_Tc_lt10": y < tc.LOW_TC, "high_Tc_ge77": y >= tc.HIGH_TC}
    for b in sorted(L.tc_bin.unique(), key=lambda s: float(s.split("-")[0].lstrip(">="))):
        pops[f"Tc_{b}"] = (L.tc_bin == b).to_numpy()
    for fam in tc.FAMILIES:
        pops[f"family_{fam}"] = (L.family == fam).to_numpy()
    for k, lab in enumerate(("nearest", "middle", "farthest")):
        pops[f"{lab}_distance_tertile"] = (L.tertile == k).to_numpy()
    pops["single_measurement"] = ~L.repeated.to_numpy()
    pops["repeated_measurements"] = L.repeated.to_numpy()
    return pops


def per_repeat_n(L, m) -> float:
    return float(np.mean([(m & (L.repeat.to_numpy() == r)).sum() for r in range(R)]))


# ---------------------------------------------------------------- point
def point_table(L, meas, pops) -> pd.DataFrame:
    rows = []
    for name in NAMES:
        for pop, m in pops.items():
            n = per_repeat_n(L, m)
            base = {"pipeline": name, "label": LABEL[name], "population": pop, "compositions_per_repeat": n}
            if n < MIN_N:
                rows.append({**base, "suppressed": True})
                continue
            per = []
            for r in range(R):
                k = m & (L.repeat.to_numpy() == r)
                per.append(tc.point_metrics(L.y.to_numpy()[k], L[name].to_numpy()[k], L.row.to_numpy()[k], meas))
            per = pd.DataFrame(per)
            row = {**base, "suppressed": False, "measurements_per_repeat": float(per.measurements.mean())}
            for col in ("MAE_K", "RMSE_K", "bias_K", "R2", "measurement_weighted_MAE_K",
                        "composition_balanced_measurement_MAE_K", "noise_floor_measurement_MAE_K"):
                row[col] = float(per[col].mean())
                row[f"{col}_repeat_min"], row[f"{col}_repeat_max"] = float(per[col].min()), float(per[col].max())
            rows.append(row)
    return pd.DataFrame(rows)


def paired(L, M, pops, universe) -> tuple[pd.DataFrame, dict]:
    """Repeat-averaged paired system bootstrap, candidate minus O0-Tc, shared draws."""
    y = L.y.to_numpy()
    ae = {n: np.abs(L[n].to_numpy() - y) for n in NAMES}
    aem = {n: np.abs(M[n].to_numpy() - M.Tc_K.to_numpy()) for n in NAMES}
    rows, boots = [], {}
    for estimand, vals, frame in (("composition_median", ae, L), ("measurement_weighted", aem, M)):
        fpops = pops if estimand == "composition_median" else {k: v[M.lrow.to_numpy()] for k, v in pops.items()}
        for pop, m in fpops.items():
            n = per_repeat_n(L, pops[pop])
            if n < MIN_N:
                rows.append({"candidate": "*", "estimand": estimand, "population": pop, "compositions_per_repeat": n,
                             "evaluable": False})
                continue
            w = frame.w.to_numpy()
            res = sb.paired_bootstrap(vals, REF, m.astype(float), w, frame.system.to_numpy(), universe, B, SEED)
            ref = float(np.sum(vals[REF] * w * m) / np.sum(w * m))
            for name, rr in res.items():
                rep = rr["replicates"]
                boots[(name, estimand, pop)] = rep
                q = np.quantile(rep, [0.025, 0.05, 0.95, 0.975])
                rows.append({"candidate": name, "label": LABEL[name], "estimand": estimand, "population": pop,
                             "compositions_per_repeat": n, "evaluable": True, "O0_MAE_K": ref, "candidate_MAE_K": ref + rr["delta"],
                             "delta_K": rr["delta"], "relative": rr["delta"] / ref, "ci95_low": q[0], "ci90_low": q[1],
                             "ci90_high": q[2], "ci95_high": q[3], "p_one_sided": (1 + int(np.sum(rep >= 0))) / (len(rep) + 1)})
    return pd.DataFrame(rows), boots


def promotion(pr: pd.DataFrame, boots: dict) -> pd.DataFrame:
    prim = pr[(pr.estimand == "composition_median") & (pr.population == "all")].set_index("candidate")
    holm = sb.holm_upper({c: boots[(c, "composition_median", "all")] for c in FINALISTS},
                         prim.delta_K.to_dict(), CFG_B["holm_one_sided_alpha"]).set_index("candidate")
    rows = []
    for c in FINALISTS:
        row = {"candidate": c, "label": LABEL[c], "O0_MAE_K": prim.loc[c, "O0_MAE_K"], "MAE_K": prim.loc[c, "candidate_MAE_K"],
               "delta_K": prim.loc[c, "delta_K"], "relative": prim.loc[c, "relative"],
               "ci95_low": prim.loc[c, "ci95_low"], "ci95_high": prim.loc[c, "ci95_high"],
               **holm.loc[c, ["p_one_sided", "holm_rank", "holm_quantile_level", "holm_adjusted_upper", "holm_pass"]].to_dict()}
        row["meets_min_improvement"] = bool(row["delta_K"] <= -PROMO["point"]["min_improvement_K"])
        ni_ok = True
        for pop, (est, key) in NI_MAP.items():
            hit = pr[(pr.candidate == c) & (pr.estimand == est) & (pr.population == key)]
            if hit.empty or not bool(hit.iloc[0].evaluable):
                row[f"NI_{pop}"] = "not evaluable"
                ni_ok = False
                continue
            h = hit.iloc[0]
            margin = PROMO["point"]["noninferiority_relative_margin"] * h.O0_MAE_K
            row[f"NI_{pop}_delta_K"], row[f"NI_{pop}_upper95_K"], row[f"NI_{pop}_margin_K"] = h.delta_K, h.ci95_high, margin
            row[f"NI_{pop}"] = bool(h.ci95_high < margin)
            ni_ok = ni_ok and row[f"NI_{pop}"]
        row["noninferior_all"] = ni_ok
        row["promoted"] = bool(row["meets_min_improvement"] and row["holm_pass"] and ni_ok)
        mw = pr[(pr.candidate == c) & (pr.estimand == "measurement_weighted") & (pr.population == "all")].iloc[0]
        mat = PROMO["point_materiality"]
        row["measurement_weighted_relative"], row["measurement_weighted_ci95_high"] = mw.relative, mw.ci95_high
        row["material"] = bool(row["relative"] <= mat["composition_median_relative"] and row["ci95_high"] < 0
                               and mw.relative <= mat["measurement_weighted_relative"] and mw.ci95_high < 0)
        rows.append(row)
    return pd.DataFrame(rows).sort_values("holm_rank")


def posthoc_pairs(L, universe) -> pd.DataFrame:
    """Pairwise finalist differences (descriptive; the E1 rows also feed the frozen serving rule)."""
    y = L.y.to_numpy()
    pairs = [("E1_Tc", "T_lgbm_D2"), ("E1_Tc", "T_xgb_D2"), ("E1_Tc", "T_lgbm_D3"), ("T_lgbm_D2", "T_xgb_D2"),
             ("T_lgbm_D3", "T_lgbm_D2"), ("T_xgb_D2", "T_lgbm_D3"), ("FR_Tc", "O0_Tc")]
    rows = []
    for cand, ref in pairs:
        res = sb.paired_bootstrap({cand: np.abs(L[cand].to_numpy() - y), ref: np.abs(L[ref].to_numpy() - y)}, ref,
                                  np.ones(len(L)), L.w.to_numpy(), L.system.to_numpy(), universe, B, SEED)[cand]
        q = np.quantile(res["replicates"], [0.025, 0.975])
        rows.append({"candidate": cand, "reference": ref, "delta_K": res["delta"], "ci95_low": q[0], "ci95_high": q[1]})
    return pd.DataFrame(rows)


# ------------------------------------------------------------- intervals
def interval_table(L, M, ivs, pops) -> tuple[pd.DataFrame, dict]:
    y, w = L.y.to_numpy(), L.w.to_numpy()
    rows, vals = [], {}
    lrow = M.lrow.to_numpy()
    for key, f in ivs.items():
        base, method, level = key
        lo, hi = f.lo.to_numpy(), f.hi.to_numpy()
        cover = (y >= lo) & (y <= hi)
        width = hi - lo
        score = tc.interval_score(lo, hi, y, level)
        inside = (L[base].to_numpy() >= lo) & (L[base].to_numpy() <= hi)
        mcover = (M.Tc_K.to_numpy() >= lo[lrow]) & (M.Tc_K.to_numpy() <= hi[lrow])
        vals[key] = (cover.astype(float), width)
        for pop, m in pops.items():
            n = per_repeat_n(L, m)
            if n < MIN_N:
                continue
            per = [cover[m & (L.repeat.to_numpy() == r)].mean() for r in range(R)]
            mm = m[lrow]
            rows.append({"base": base, "method": method, "level": level, "population": pop, "compositions_per_repeat": n,
                         "coverage": float(np.mean(per)), "coverage_repeat_min": float(np.min(per)),
                         "coverage_repeat_max": float(np.max(per)), "mean_width_K": float(np.sum(width * w * m) / np.sum(w * m)),
                         "median_width_K": float(np.median(width[m])), "interval_score_K": float(np.sum(score * w * m) / np.sum(w * m)),
                         "point_inside_fraction": float(inside[m].mean()), "infinite_width_fraction": float(np.mean(~np.isfinite(width[m]))),
                         "coverage_measurement": float(mcover[mm].mean())})
    return pd.DataFrame(rows), vals


def interval_rules(L, it, vals, pops, universe) -> pd.DataFrame:
    w, systems = L.w.to_numpy(), L.system.to_numpy()
    rule, mat = PROMO["interval_90"], PROMO["interval_materiality"]
    ref_key = (*CFG_B["interval_reference"], 0.9)
    rcov, rwidth = vals[ref_key]
    hi_mask = pops["high_Tc_ge77"].astype(float)
    rows = []
    for base, method in [tuple(k[:2]) for k in vals if k[2] == 0.9]:
        key = (base, method, 0.9)
        cov, width = vals[key]
        g = it[(it.base == base) & (it.method == method) & (it.level == 0.9)].set_index("population")
        bins = g[g.index.str.startswith("Tc_")]
        accepted = bool(g.loc["all", "coverage"] >= rule["coverage_min"] and (bins.coverage >= rule["tc_bin_coverage_floor"]).all())
        row = {"base": base, "method": method, "finalist": [base, method] in CFG_B["interval_finalists"],
               "coverage": g.loc["all", "coverage"], "min_Tc_bin_coverage": float(bins.coverage.min()),
               "min_Tc_bin": bins.coverage.idxmin(), "mean_width_K": g.loc["all", "mean_width_K"],
               "interval_score_K": g.loc["all", "interval_score_K"], "accepted": accepted}
        if key != ref_key:
            wd = sb.paired_bootstrap({"ref": rwidth, "new": width}, "ref", np.ones(len(L)), w, systems, universe, B, SEED)["new"]
            hc = sb.paired_bootstrap({"ref": rcov, "new": cov}, "ref", hi_mask, w, systems, universe, B, SEED)["new"]
            hw = sb.paired_bootstrap({"ref": rwidth, "new": width}, "ref", hi_mask, w, systems, universe, B, SEED)["new"]
            wq, cq = np.quantile(wd["replicates"], [0.025, 0.975]), np.quantile(hc["replicates"], [0.025, 0.975])
            ref_cov, ref_width = float(np.sum(rcov * w) / np.sum(w)), float(np.sum(rwidth * w) / np.sum(w))
            row.update(reference=f"{ref_key[0]}|{ref_key[1]}", reference_coverage=ref_cov, reference_mean_width_K=ref_width,
                       coverage_gap_points=100 * (row["coverage"] - ref_cov), width_delta_K=wd["delta"],
                       width_relative=wd["delta"] / ref_width, width_ci95_low=wq[0], width_ci95_high=wq[1],
                       high_Tc_coverage_delta=hc["delta"], high_Tc_coverage_ci95_low=cq[0], high_Tc_coverage_ci95_high=cq[1],
                       high_Tc_width_delta_K=hw["delta"])
            row["beats_reference"] = bool(accepted and abs(row["coverage"] - ref_cov) <= rule["coverage_within_points_of_reference"]
                                          and wq[1] < 0)
            row["material"] = bool(row["beats_reference"] and (
                (row["width_relative"] <= mat["width_relative"] and wq[1] < 0)
                or (hc["delta"] >= mat["or_high_Tc_coverage_gain"] and cq[0] > 0 and hw["delta"] <= 0)))
        rows.append(row)
    return pd.DataFrame(rows).sort_values(["finalist", "accepted", "mean_width_K"], ascending=[False, False, True])


# ---------------------------------------------------------------- serving
def serving(promo: pd.DataFrame, rules: pd.DataFrame, L, universe) -> dict:
    """Frozen pre-outcome serving rule (configs/m10b_tc_stage_b.json serving_rule)."""
    promoted = promo[promo.promoted].set_index("candidate")
    if promoted.empty:
        return {"recommended_point": REF, "recommended_interval": None, "reason": "no finalist promoted; retain the Version 1 Tc model"}
    accepted = {r.base for r in rules.itertuples() if r.finalist and r.accepted}
    models = {c: (2 if c == "E1_Tc" else 1) for c in promoted.index}
    with_iv = [c for c in promoted.index if c in accepted]
    pool = with_iv or list(promoted.index)
    singles = sorted([c for c in pool if models[c] == 1], key=lambda c: promoted.loc[c, "delta_K"])
    choice, note = (singles[0], "simplest eligible promoted pipeline") if singles else (pool[0], "only eligible promoted pipeline")
    detail = {}
    if "E1_Tc" in pool and singles:
        y = L.y.to_numpy()
        res = sb.paired_bootstrap({"E1_Tc": np.abs(L.E1_Tc.to_numpy() - y), singles[0]: np.abs(L[singles[0]].to_numpy() - y)},
                                  singles[0], np.ones(len(L)), L.w.to_numpy(), L.system.to_numpy(), universe, B, SEED)["E1_Tc"]
        up = float(np.quantile(res["replicates"], 0.975))
        detail = {"E1_minus_simpler_K": res["delta"], "E1_minus_simpler_upper95_K": up, "simpler": singles[0]}
        if res["delta"] <= -CFG_B["serving_rule"]["complex_must_beat_simpler_by_K"] and up < 0:
            choice, note = "E1_Tc", "E1-Tc beats the simplest eligible promoted pipeline by at least 0.25 K"
        else:
            note = "E1-Tc does not beat the simpler eligible pipeline by the frozen 0.25 K margin"
    interval = [b for b, m in CFG_B["interval_finalists"] if b == choice and b in accepted]
    return {"recommended_point": choice, "recommended_interval": [choice, "U2_learned_scale"] if interval else None,
            "eligible_with_accepted_interval": with_iv, "promoted": list(promoted.index), "reason": note, **detail}


# ----------------------------------------------------------------- tables
def noise_table(L, meas, pops) -> pd.DataFrame:
    rows = []
    first = L[L.repeat == 0]
    med = pd.Series(first.y.to_numpy(), index=first.row)
    for pop, m in pops.items():
        keep_rows = set(L.row.to_numpy()[m & (L.repeat.to_numpy() == 0)])
        keep = meas[meas.row.isin(keep_rows)]
        dev = np.abs(keep.Tc_K.to_numpy() - med.loc[keep.row].to_numpy())
        counts = keep.row.value_counts()
        rep = keep.groupby("row").Tc_K.agg(lambda s: s.max() - s.min())
        rep = rep[counts.loc[rep.index] > 1]
        many = keep.row.map(counts).to_numpy() > 1
        rows.append({"population": pop, "compositions": len(keep_rows), "measurements": len(keep),
                     "repeated_compositions": int((counts > 1).sum()), "noise_floor_measurement_MAE_K": float(dev.mean()) if len(dev) else np.nan,
                     "mean_abs_dev_from_median_repeated_K": float(dev[many].mean()) if many.any() else np.nan,
                     "median_range_repeated_K": float(rep.median()) if len(rep) else np.nan,
                     "fraction_repeated_range_gt10K": float((rep > 10).mean()) if len(rep) else np.nan})
    return pd.DataFrame(rows)


def stability(L) -> tuple[pd.DataFrame, pd.DataFrame]:
    out = {}
    for keys, label in ((["repeat", "fold"], "unit"), (["repeat"], "repeat")):
        rows = []
        for k, g in L.groupby(keys):
            k = k if isinstance(k, tuple) else (k,)
            base = float(np.abs(g[REF] - g.y).mean())
            rows.append({**dict(zip(keys, k, strict=True)), "compositions": len(g), "O0_MAE_K": base,
                         **{f"delta_{n}_K": float(np.abs(g[n] - g.y).mean()) - base for n in NAMES if n != REF}})
        out[label] = pd.DataFrame(rows)
    return out["unit"], out["repeat"]


def high_tc(L) -> pd.DataFrame:
    rows = []
    for lab, m in (("high_Tc_ge77", L.y >= 77), ("Tc_ge100", L.y >= 100)):
        g = L[m]
        for n in NAMES:
            e = g[n] - g.y
            rows.append({"population": lab, "pipeline": n, "label": LABEL[n], "compositions_per_repeat": len(g) / R,
                         "bias_K": float(e.mean()), "median_error_K": float(e.median()), "MAE_K": float(e.abs().mean()),
                         "fraction_underpredicted": float((e < 0).mean()), "fraction_underpredicted_by_gt20K": float((e < -20).mean())})
    return pd.DataFrame(rows)


def selected_params(cost: pd.DataFrame) -> pd.DataFrame:
    s = cost[cost.selected_params.notna()].copy()
    p = s.selected_params.map(json.loads)
    s["target"], s["objective"] = p.map(lambda d: d.get("target", "raw")), p.map(lambda d: d.get("objective"))
    s["n_estimators"] = p.map(lambda d: d.get("n_estimators"))
    return s.groupby(["pipeline", "target", "objective"]).size().rename("units").reset_index()


# ---------------------------------------------------------------- figures
def figures(pr, promo, it, stab_u, stageA) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    FIG.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    ink, muted, blue, orange, green, purple = "#1f2328", "#8c959f", "#0b6bcb", "#c2410c", "#1a7f37", "#8250df"
    colour = {"E1_Tc": orange, "T_lgbm_D2": blue, "T_xgb_D2": green, "T_lgbm_D3": purple, "FR_Tc": muted}
    # Fig 1: Stage B delta vs O0-Tc (composition median, measurement weighted), Stage A beside.
    cands = [c for c in ["FR_Tc", *FINALISTS]]
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.3), sharey=True)
    for ax, est, title in zip(axes, ("composition_median", "measurement_weighted"),
                              ("Composition-median MAE", "Measurement-weighted MAE"), strict=True):
        o = pr[(pr.estimand == est) & (pr.population == "all") & pr.candidate.isin(cands)].set_index("candidate").reindex(cands)
        yy = np.arange(len(cands))
        for i, c in enumerate(cands):
            ax.plot([o.loc[c, "ci95_low"], o.loc[c, "ci95_high"]], [i, i], color=colour[c], lw=2)
            ax.scatter(o.loc[c, "delta_K"], i, color=colour[c], s=30, zorder=3)
            if est == "composition_median" and c in stageA:
                ax.scatter(stageA[c], i + 0.25, marker="|", color=ink, s=60, zorder=3)
        ax.axvline(0, color=ink, lw=0.8)
        ax.axvline(-0.25, color=muted, lw=0.8, ls="--")
        ax.set_yticks(yy, [LABEL[c] for c in cands])
        ax.set_xlabel("Candidate minus O0-Tc (K), 95% CI")
        ax.set_title(title, loc="left")
        ax.xaxis.set_major_locator(plt.MaxNLocator(5))
    fig.suptitle("Stage B (confirmation pool, 5 folds × 3 repeats): change in error against Version 1", x=0.01, ha="left", fontsize=9)
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.22)
    fig.text(0.01, 0.01, "Black tick: Stage A estimate (design pool).  Dashed: −0.25 K promotion minimum.", color=muted, fontsize=7)
    for ext in ("png", "svg"):
        fig.savefig(FIG / f"fig1_stage_b_delta_vs_O0.{ext}", dpi=200)
    plt.close(fig)
    # Fig 2: MAE and bias by Tc range.
    pt = pd.read_csv(OUT / "point_metrics.csv")
    show = [REF, "T_lgbm_D2", "E1_Tc"]
    sub = pt[pt.population.str.startswith("Tc_") & pt.pipeline.isin(show) & ~pt.suppressed]
    bins = list(dict.fromkeys(sub.population))
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.2))
    for i, (n, col) in enumerate(zip(show, [muted, blue, orange], strict=True)):
        v = sub[sub.pipeline == n].set_index("population").reindex(bins)
        x = np.arange(len(bins)) + (i - 1) * 0.26
        axes[0].bar(x, v.MAE_K, 0.24, color=col, label=LABEL[n])
        axes[1].bar(x, v.bias_K, 0.24, color=col, label=LABEL[n])
    for ax, lab in zip(axes, ("Composition-median MAE (K)", "Bias, prediction − median (K)"), strict=True):
        ax.set_xticks(np.arange(len(bins)), [b.replace("Tc_", "") for b in bins])
        ax.set_xlabel("Median reported Tc (K)")
        ax.set_ylabel(lab)
    axes[1].axhline(0, color=ink, lw=0.8)
    axes[0].legend(frameon=False, fontsize=7)
    fig.suptitle("Stage B error and bias by Tc range", x=0.01, ha="left", fontsize=9)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(FIG / f"fig2_stage_b_by_tc_range.{ext}", dpi=200)
    plt.close(fig)
    # Fig 3: 90% coverage and width by Tc range.
    procs = [(REF, "U0_constant", muted, "O0-Tc U0 (reference)"), ("T_lgbm_D2", "U2_learned_scale", blue, "LightGBM-D2 U2"),
             ("E1_Tc", "U2_learned_scale", orange, "E1-Tc U2"), ("E1_Tc", "U3_cqr", purple, "E1-Tc U3 (descriptive)")]
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.3))
    for base, method, col, lab in procs:
        s = it[(it.base == base) & (it.method == method) & (it.level == 0.9) & it.population.str.startswith("Tc_")]
        s = s.set_index("population").reindex(bins)
        axes[0].plot(np.arange(len(bins)), s.coverage, marker="o", color=col, lw=2, ms=5, label=lab)
        axes[1].plot(np.arange(len(bins)), s.mean_width_K, marker="o", color=col, lw=2, ms=5, label=lab)
    axes[0].axhline(0.9, color=ink, lw=0.8)
    axes[0].axhline(0.8, color=muted, lw=0.8, ls="--")
    axes[0].set_ylabel("Coverage of composition-median Tc")
    axes[1].set_ylabel("Mean width (K)")
    for ax in axes:
        ax.set_xticks(np.arange(len(bins)), [b.replace("Tc_", "") for b in bins])
        ax.set_xlabel("Median Tc range (K)")
    axes[1].legend(frameon=False, fontsize=7)
    fig.suptitle("Stage B nominal 90% intervals by Tc range (empirical; no conditional guarantee)", x=0.01, ha="left", fontsize=9)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(FIG / f"fig3_stage_b_intervals_by_tc_range.{ext}", dpi=200)
    plt.close(fig)
    # Fig 4: per-unit stability of the finalists' deltas.
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    for i, c in enumerate(FINALISTS):
        v = stab_u[f"delta_{c}_K"].to_numpy()
        ax.scatter(np.full(len(v), i) + np.linspace(-0.15, 0.15, len(v)), v, color=colour[c], s=14)
        ax.plot([i - 0.25, i + 0.25], [v.mean()] * 2, color=ink, lw=1.2)
    ax.axhline(0, color=ink, lw=0.8)
    ax.set_xticks(range(len(FINALISTS)), [LABEL[c] for c in FINALISTS])
    ax.set_ylabel("Unit MAE minus O0-Tc (K)")
    ax.set_title("Stage B stability: each dot is one repeat × fold unit (15)", loc="left")
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(FIG / f"fig4_stage_b_unit_stability.{ext}", dpi=200)
    plt.close(fig)


# ------------------------------------------------------------------- main
def main() -> None:
    seal = verify_seal()  # outcomes are read only after the committed seal is verified
    _, _, d2 = run.frozen_inputs()
    data = tc.load_tc(("confirmation",), d2=d2)
    L, ivs, cost, trials = assemble(data)
    meas = data.measurements
    L["lrow"] = np.arange(len(L))
    M = meas[["row", "Tc_K"]].merge(L, on="row", how="inner", validate="many_to_many")
    if len(M) != R * len(meas):
        raise ValueError("Measurement frame incomplete")
    universe = np.unique(L.system)
    pops = populations(L)
    pt = point_table(L, meas, pops)
    OUT.mkdir(parents=True, exist_ok=True)
    pt.to_csv(OUT / "point_metrics.csv", index=False)
    pr, boots = paired(L, M, pops, universe)
    promo = promotion(pr, boots)
    it, vals = interval_table(L, M, ivs, pops)
    rules = interval_rules(L, it, vals, pops, universe)
    serve = serving(promo, rules, L, universe)
    stab_u, stab_r = stability(L)
    stageA = pd.read_csv(tc.OUT / "stage_a" / "paired_vs_O0.csv")
    stageA = stageA[(stageA.population == "all") & (stageA.estimand == "composition_median")].set_index("candidate").delta_K.to_dict()
    tables = {"paired_vs_O0.csv": pr, "promotion_point.csv": promo, "intervals.csv": it, "promotion_interval.csv": rules,
              "posthoc_pairs.csv": posthoc_pairs(L, universe), "noise_floor.csv": noise_table(L, meas, pops),
              "stability_by_unit.csv": stab_u, "stability_by_repeat.csv": stab_r, "high_tc_underprediction.csv": high_tc(L),
              "cost.csv": cost, "search_trials.csv": trials, "selected_params.csv": selected_params(cost)}
    for name, frame in tables.items():
        frame.to_csv(OUT / name, index=False)
    figures(pr, promo, it, stab_u, stageA)
    decision = {"finished_utc": datetime.now(timezone.utc).isoformat(), "promoted": promo[promo.promoted].candidate.tolist(),
                "material": promo[promo.material].candidate.tolist(),
                "intervals_accepted": rules[rules.accepted][["base", "method"]].values.tolist(),
                "intervals_beating_reference": rules[rules.get("beats_reference", False) == True][["base", "method"]].values.tolist(),  # noqa: E712
                "serving": serve}
    (OUT / "decision.json").write_text(json.dumps(decision, indent=2, default=str) + "\n")
    manifest = {"finished_utc": decision["finished_utc"], "seal_receipt_sha256": tc.sha256(OUT / "receipt_seal.json"),
                "sealed_checkpoints_verified": len(seal["checkpoint_sha256"]),
                "scorer_sha256": tc.sha256(tc.ROOT / "scripts/m10b_tc_stage_b_score.py"),
                "outputs_sha256": {str(p.relative_to(OUT)): tc.sha256(p) for p in sorted(OUT.rglob("*"))
                                   if p.suffix in (".csv", ".png", ".svg") or p.name == "decision.json"},
                "suppression": f"populations with fewer than {MIN_N} compositions per repeat are not scored",
                "bootstrap": CFG["inference"]["bootstrap"], "weights": "1/3 per repeat; measurement rows 1/3 each"}
    (OUT / "report_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(decision, indent=2, default=str))
    print(promo[["candidate", "delta_K", "relative", "ci95_high", "holm_adjusted_upper", "holm_pass", "noninferior_all",
                 "promoted", "material"]].round(3).to_string(index=False))
    print(rules.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
