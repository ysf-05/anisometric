"""Critical-temperature study Stage A report: aggregate tables, the frozen Stage A gate, finalists and figures.

Usage:
  python scripts/v2_tc_stage_a_report.py

Design-pool outcomes only (every design composition is scored once, in its Stage A outer fold).
Writes aggregate CSV/JSON/figures to results/study/tc/stage_a/ and hashes every local
checkpoint it reads into checkpoint_receipt.json. No confirmation-pool label is loaded.
"""

from __future__ import annotations

import importlib.util
import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from bandgap_atlas import v2_stage_b as sb
from bandgap_atlas import v2_tc as tc

spec = importlib.util.spec_from_file_location("tc_run", tc.ROOT / "scripts" / "v2_tc_stage_a.py")
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)

OUT = run.OUT
CFG = tc.load_config()
B, SEED = CFG["inference"]["bootstrap"]["replicates"], CFG["inference"]["bootstrap"]["seed"]
EDGES = CFG["populations"]["Tc_bins_K"]
MIN_N = CFG["populations"]["min_n_for_reporting"]
GATE = CFG["stage_a_gate"]
CORE = ["O0_Tc", "FR_Tc"] + [f"T_{f}_{x}" for f in run.FAMILIES for x in run.DESCRIPTORS]


# ------------------------------------------------------------------ assembly
def assemble(ctx: dict):
    data = ctx["data"]
    sel = json.loads((OUT / "selection.json").read_text())
    names = CORE + ["E1_Tc"]
    frames, ivs, abl, costs, trials = [], {}, [], [], []
    for fold in range(5):
        geo = run.load(fold, "geometry")
        t = geo["roles"]["outer_test"]
        d = geo["nearest_fraction_l1"]
        f = pd.DataFrame({"fold": fold, "row": t, "y": data.y[t],
                          "tertile": np.digitize(d, np.quantile(d, [1 / 3, 2 / 3]))})
        for name in names:
            p = run.load(fold, name)
            f[name] = p["preds"]["outer_test"]
            if name in CORE:
                costs.append({"fold": fold, "pipeline": name, "search_seconds": p.get("search_seconds", p.get("fit_seconds")),
                              "fit_seconds_selected": p.get("fit_seconds_selected", p.get("fit_seconds")),
                              "predict_seconds_per_1000": p["predict_seconds_per_1000"], "model_bytes": p["model_bytes"],
                              "selected_params": json.dumps(p["spec"].get("params", "Version 1 fixed"), sort_keys=True),
                              "columns": len(p["spec"]["columns"]) if p["spec"].get("columns") is not None else data.X[p["spec"]["X"]].shape[1]})
                for tr in p.get("trials", []):
                    trials.append({"fold": fold, "pipeline": name, **tr})
        a = run.load(fold, "ablation")
        for variant, v in a["variants"].items():
            f[f"ABL|{variant}"] = v["preds"]["outer_test"]
            abl.append({"fold": fold, "variant": variant, "seconds": v["seconds"]})
        for iv in run.load(fold, "intervals")["intervals"]:
            key = (iv["base"], iv["method"], iv["level"])
            ivs.setdefault(key, []).append(pd.DataFrame({"row": t, "lo": iv["lo"], "hi": iv["hi"]}))
        frames.append(f)
    L = pd.concat(frames, ignore_index=True)
    units = data.units.iloc[L.row.to_numpy()]
    L["system"] = units.chemical_system.to_numpy()
    L["family"] = units.family.to_numpy()
    L["repeated"] = units.measurement_count.to_numpy() > 1
    L["tc_bin"] = tc.tc_bin(L.y.to_numpy(), EDGES)
    ivs = {k: L[["row"]].merge(pd.concat(v), on="row", how="left") for k, v in ivs.items()}
    return L, ivs, pd.DataFrame(abl), pd.DataFrame(costs), pd.DataFrame(trials), sel


def populations(L: pd.DataFrame) -> dict[str, np.ndarray]:
    y = L.y.to_numpy()
    pops = {"all": np.ones(len(L), bool), "low_Tc_lt10": y < tc.LOW_TC, "high_Tc_ge77": y >= tc.HIGH_TC}
    for b in sorted(L.tc_bin.unique(), key=lambda s: float(s.split("-")[0].lstrip(">="))):
        pops[f"Tc_{b}"] = (L.tc_bin == b).to_numpy()
    for fam in tc.FAMILIES:
        pops[f"family_{fam}"] = (L.family == fam).to_numpy()
    pops["farthest_distance_tertile"] = (L.tertile == 2).to_numpy()
    pops["nearest_distance_tertile"] = (L.tertile == 0).to_numpy()
    pops["single_measurement"] = ~L.repeated.to_numpy()
    pops["repeated_measurements"] = L.repeated.to_numpy()
    return pops


# ------------------------------------------------------------------- tables
def point_table(L, meas, names, pops):
    rows = []
    for name in names:
        for pop, m in pops.items():
            if m.sum() < MIN_N:
                rows.append({"pipeline": name, "population": pop, "compositions": int(m.sum()), "suppressed": True})
                continue
            out = tc.point_metrics(L.y.to_numpy()[m], L[name].to_numpy()[m], L.row.to_numpy()[m], meas)
            rows.append({"pipeline": name, "population": pop, "suppressed": False, **out})
    return pd.DataFrame(rows)


def measurement_frame(L: pd.DataFrame, meas: pd.DataFrame, names: list[str]) -> pd.DataFrame:
    M = meas.merge(L[["row", "system", "y"] + names], on="row", how="inner", validate="many_to_one")
    return M


def gate(L, M, names, pops, universe):
    """Paired system bootstrap, candidate minus O0_Tc (shared draws for every candidate)."""
    y = L.y.to_numpy()
    ae = {n: np.abs(L[n].to_numpy() - y) for n in names}
    rows = []
    for pop, m in pops.items():
        if m.sum() < MIN_N:
            continue
        res = sb.paired_bootstrap(ae, "O0_Tc", m.astype(float), np.ones(len(L)), L.system.to_numpy(), universe, B, SEED)
        ref = float(ae["O0_Tc"][m].mean())
        for n in names:
            if n == "O0_Tc":
                continue
            r = res[n]["replicates"]
            rows.append({"candidate": n, "population": pop, "estimand": "composition_median", "O0_MAE_K": ref,
                         "delta_K": res[n]["delta"], "relative": res[n]["delta"] / ref,
                         "ci95_low": float(np.quantile(r, 0.025)), "ci95_high": float(np.quantile(r, 0.975)),
                         "upper90": float(np.quantile(r, 0.95)),
                         "within_5pct_margin_upper95": bool(np.quantile(r, 0.975) < 0.05 * ref)})
    # Measurement-weighted (each reported measurement weight 1), all measurements.
    aem = {n: np.abs(M[n].to_numpy() - M.Tc_K.to_numpy()) for n in names}
    res = sb.paired_bootstrap(aem, "O0_Tc", np.ones(len(M)), np.ones(len(M)), M.system.to_numpy(), universe, B, SEED)
    ref = float(aem["O0_Tc"].mean())
    for n in names:
        if n == "O0_Tc":
            continue
        r = res[n]["replicates"]
        rows.append({"candidate": n, "population": "all", "estimand": "measurement_weighted", "O0_MAE_K": ref,
                     "delta_K": res[n]["delta"], "relative": res[n]["delta"] / ref,
                     "ci95_low": float(np.quantile(r, 0.025)), "ci95_high": float(np.quantile(r, 0.975)),
                     "upper90": float(np.quantile(r, 0.95)), "within_5pct_margin_upper95": bool(np.quantile(r, 0.975) < 0.05 * ref)})
    return pd.DataFrame(rows)


def interval_table(L, M, ivs, pops):
    y = L.y.to_numpy()
    rows = []
    for (base, method, level), f in ivs.items():
        lo, hi = f.lo.to_numpy(), f.hi.to_numpy()
        cover = (y >= lo) & (y <= hi)
        score = tc.interval_score(lo, hi, y, level)
        point_in = (L[base].to_numpy() >= lo) & (L[base].to_numpy() <= hi)
        bounds = pd.DataFrame({"row": L.row, "lo": lo, "hi": hi}).set_index("row")
        mlo, mhi = bounds.lo.loc[M.row].to_numpy(), bounds.hi.loc[M.row].to_numpy()
        mcover = (M.Tc_K.to_numpy() >= mlo) & (M.Tc_K.to_numpy() <= mhi)
        mrow = M.row.to_numpy()
        for pop, m in pops.items():
            if m.sum() < MIN_N:
                continue
            keep_rows = set(L.row.to_numpy()[m])
            mm = np.fromiter((r in keep_rows for r in mrow), bool, len(mrow))
            rows.append({"base": base, "method": method, "level": level, "population": pop, "compositions": int(m.sum()),
                         "coverage_median": float(cover[m].mean()), "mean_width_K": float((hi - lo)[m].mean()),
                         "median_width_K": float(np.median((hi - lo)[m])), "interval_score_K": float(score[m].mean()),
                         "point_inside_fraction": float(point_in[m].mean()),
                         "measurements": int(mm.sum()), "coverage_measurement": float(mcover[mm].mean())})
    return pd.DataFrame(rows)


def interval_width_bootstrap(L, ivs, universe, reference=("O0_Tc", "U0_constant", 0.9)):
    """Paired system bootstrap of 90% mean width and coverage differences versus O0-Tc U0 (descriptive)."""
    keys = [k for k in ivs if k[2] == 0.9]
    width = {f"{k[0]}|{k[1]}": (ivs[k].hi - ivs[k].lo).to_numpy() for k in keys}
    y = L.y.to_numpy()
    cover = {f"{k[0]}|{k[1]}": ((y >= ivs[k].lo) & (y <= ivs[k].hi)).to_numpy().astype(float) for k in keys}
    ref = f"{reference[0]}|{reference[1]}"
    rows = []
    for label, values in (("width_K", width), ("coverage", cover)):
        res = sb.paired_bootstrap(values, ref, np.ones(len(L)), np.ones(len(L)), L.system.to_numpy(), universe, B, SEED)
        for n, r in res.items():
            rows.append({"procedure": n, "reference": ref, "quantity": label, "delta": r["delta"],
                         "ci95_low": float(np.quantile(r["replicates"], 0.025)), "ci95_high": float(np.quantile(r["replicates"], 0.975))})
    return pd.DataFrame(rows)


def noise_table(L, meas, pops):
    rows = []
    med = pd.Series(L.y.to_numpy(), index=L.row)
    for pop, m in pops.items():
        keep = meas[meas.row.isin(set(L.row.to_numpy()[m]))]
        dev = np.abs(keep.Tc_K.to_numpy() - med.loc[keep.row].to_numpy())
        counts = keep.row.value_counts()
        rng_ = keep.groupby("row").Tc_K.agg(lambda s: s.max() - s.min())
        rep = rng_[counts.loc[rng_.index] > 1]
        rows.append({"population": pop, "compositions": int(m.sum()), "measurements": len(keep),
                     "repeated_compositions": int((counts > 1).sum()),
                     "noise_floor_measurement_MAE_K": float(dev.mean()) if len(dev) else np.nan,
                     "mean_abs_dev_from_median_repeated_K": float(dev[keep.row.map(counts).to_numpy() > 1].mean()) if (counts > 1).any() else np.nan,
                     "median_range_repeated_K": float(rep.median()) if len(rep) else np.nan,
                     "fraction_repeated_range_gt10K": float((rep > 10).mean()) if len(rep) else np.nan})
    return pd.DataFrame(rows)


def finalists(g: pd.DataFrame, costs: pd.DataFrame, it: pd.DataFrame, names: list[str]):
    overall = g[(g.population == "all") & (g.estimand == "composition_median")].set_index("candidate")
    gate_ok = overall[(overall.delta_K <= -GATE["point"]["min_improvement_K"]) & (overall.upper90 < 0)]
    models = {n: (2 if n == "E1_Tc" else 1) for n in names}
    cols = costs.groupby("pipeline").columns.mean().to_dict()
    cols["E1_Tc"] = np.nan
    ranked = gate_ok.assign(models=[models[n] for n in gate_ok.index], cols=[cols.get(n, np.nan) for n in gate_ok.index])
    ranked = ranked.sort_values("delta_K")
    cap, tie = GATE["point_cap"], GATE["point_tie_K"]
    chosen = ranked.index[:cap].tolist()
    # Tie rule at the cap boundary only (band-gap freeze precedent: ties among pipelines inside the
    # cap exclude nothing). The last slot goes to the simplest of the cap-th pipeline and every
    # excluded pipeline within 0.10 K of it: fewer fitted models, then fewer descriptor columns,
    # then the larger improvement.
    if len(ranked) > cap:
        last = ranked.iloc[cap - 1]
        contenders = ranked.iloc[cap - 1:]
        contenders = contenders[(contenders.delta_K - last.delta_K).abs() <= tie]
        chosen = chosen[:cap - 1] + [contenders.sort_values(["models", "cols", "delta_K"]).index[0]]
    ranked = ranked.assign(finalist=[n in chosen for n in ranked.index])
    i90 = it[(it.level == 0.9)]
    rows = []
    for (base, method), grp in i90.groupby(["base", "method"]):
        allp = grp[grp.population == "all"].iloc[0]
        bins = grp[grp.population.str.startswith("Tc_")]
        ok = (base in chosen) and allp.coverage_median >= 0.89 and (bins.coverage_median >= 0.80).all()
        rows.append({"base": base, "method": method, "coverage": allp.coverage_median, "mean_width_K": allp.mean_width_K,
                     "min_Tc_bin_coverage": float(bins.coverage_median.min()), "attached_to_point_finalist": base in chosen,
                     "passes": bool(ok)})
    ivt = pd.DataFrame(rows).sort_values(["passes", "mean_width_K"], ascending=[False, True])
    interval_finalists = ivt[ivt.passes].head(GATE["interval_cap"])[["base", "method"]].values.tolist()
    return chosen, ranked, ivt, interval_finalists


# ------------------------------------------------------------------- figures
def figures(g, pt, it, sel):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    ink, muted, accent, other = "#1f2328", "#8c959f", "#0b6bcb", "#c2410c"
    # Fig 1: delta vs O0-Tc with 95% CI (composition-median, all).
    o = g[(g.population == "all") & (g.estimand == "composition_median")].sort_values("delta_K")
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    yy = np.arange(len(o))
    colors = [accent if c == sel["best_single"] else (other if c == "E1_Tc" else muted) for c in o.candidate]
    ax.errorbar(o.delta_K, yy, xerr=[o.delta_K - o.ci95_low, o.ci95_high - o.delta_K], fmt="none", ecolor=colors, elinewidth=2)
    ax.scatter(o.delta_K, yy, c=colors, s=28, zorder=3)
    ax.axvline(0, color=ink, lw=0.8)
    ax.axvline(-GATE["point"]["min_improvement_K"], color=muted, lw=0.8, ls="--")
    ax.set_yticks(yy, o.candidate)
    ax.set_xlabel("Composition-median MAE minus O0-Tc (K), 95% system-bootstrap CI")
    ax.set_title("Stage A (design pool): change in error against the Version 1 Tc model", loc="left")
    ax.text(-GATE["point"]["min_improvement_K"], -0.6, " gate −0.25 K", color=muted, fontsize=8, va="center")
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"fig1_delta_vs_O0.{ext}", dpi=200)
    plt.close(fig)
    # Fig 2: MAE by Tc bin.
    show = ["O0_Tc", sel["best_single"], "E1_Tc"]
    sub = pt[pt.population.str.startswith("Tc_") & pt.pipeline.isin(show) & ~pt.suppressed]
    bins = list(dict.fromkeys(sub.population))
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    width = 0.26
    for i, (name, col) in enumerate(zip(show, [muted, accent, other], strict=True)):
        v = sub[sub.pipeline == name].set_index("population").reindex(bins)
        ax.bar(np.arange(len(bins)) + (i - 1) * width, v.MAE_K, width - 0.02, color=col, label=name)
    ax.set_xticks(np.arange(len(bins)), [b.replace("Tc_", "") + " K" for b in bins])
    ax.set_ylabel("Composition-median MAE (K)")
    ax.set_xlabel("Reported (median) Tc range")
    ax.legend(frameon=False)
    ax.set_title("Error by Tc range (design pool, Stage A outer tests)", loc="left")
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"fig2_mae_by_tc_range.{ext}", dpi=200)
    plt.close(fig)
    # Fig 3: 90% coverage and width by Tc bin for each procedure on the best single pipeline and O0.
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.4))
    procs = [("O0_Tc", "U0_constant"), (sel["best_single"], "U0_constant"), (sel["best_single"], "U2_learned_scale"), (sel["best_single"], "U3_cqr")]
    pal = [muted, "#6e7781", accent, other]
    for (base, method), col in zip(procs, pal, strict=True):
        s = it[(it.base == base) & (it.method == method) & (it.level == 0.9) & it.population.str.startswith("Tc_")]
        s = s.set_index("population").reindex(bins)
        lab = f"{base} {method.split('_')[0]}"
        axes[0].plot(np.arange(len(bins)), s.coverage_median, marker="o", color=col, lw=2, ms=5, label=lab)
        axes[1].plot(np.arange(len(bins)), s.mean_width_K, marker="o", color=col, lw=2, ms=5, label=lab)
    axes[0].axhline(0.9, color=ink, lw=0.8)
    axes[0].axhline(0.8, color=muted, lw=0.8, ls="--")
    axes[0].set_ylabel("Coverage of composition-median Tc")
    axes[1].set_ylabel("Mean width (K)")
    for ax in axes:
        ax.set_xticks(np.arange(len(bins)), [b.replace("Tc_", "") for b in bins], rotation=0)
        ax.set_xlabel("Median Tc range (K)")
    axes[1].legend(frameon=False, fontsize=7)
    fig.suptitle("Nominal 90% intervals by Tc range (empirical; no conditional guarantee)", x=0.01, ha="left", fontsize=9)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"fig3_intervals_by_tc_range.{ext}", dpi=200)
    plt.close(fig)


POSTHOC = [("T_xgb_D0", "O0_Tc", "tuning alone (same D0 descriptors)"),
           ("T_xgb_D1", "T_xgb_D0", "adding fractions (XGBoost)"), ("T_lgbm_D1", "T_lgbm_D0", "adding fractions (LightGBM)"),
           ("T_xgb_D2", "T_xgb_D1", "adding the Matminer block (XGBoost)"), ("T_lgbm_D2", "T_lgbm_D1", "adding the Matminer block (LightGBM)"),
           ("T_lgbm_D3", "T_lgbm_D2", "correlation filter (LightGBM)"), ("E1_Tc", "T_lgbm_D2", "ensemble over best single"),
           ("ABL|raw|absolute", "ABL|raw|squared", "absolute vs squared objective, raw target"),
           ("ABL|log1p|absolute", "ABL|raw|absolute", "log1p vs raw target, absolute objective")]


def posthoc(L, universe):
    """Descriptive post hoc paired differences (not pre-specified; no multiplicity control)."""
    y = L.y.to_numpy()
    rows = []
    for cand, ref, meaning in POSTHOC:
        ae = {cand: np.abs(L[cand].to_numpy() - y), ref: np.abs(L[ref].to_numpy() - y)}
        r = sb.paired_bootstrap(ae, ref, np.ones(len(L)), np.ones(len(L)), L.system.to_numpy(), universe, B, SEED)[cand]
        rows.append({"candidate": cand, "reference": ref, "question": meaning, "delta_K": r["delta"],
                     "ci95_low": float(np.quantile(r["replicates"], 0.025)), "ci95_high": float(np.quantile(r["replicates"], 0.975)),
                     "status": "post hoc, descriptive, no multiplicity control"})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------- main
def main() -> None:
    ctx = run.context()
    data = ctx["data"]
    L, ivs, abl, costs, trials, sel = assemble(ctx)
    names = CORE + ["E1_Tc"]
    abl_names = [c for c in L.columns if c.startswith("ABL|")]
    meas = data.measurements
    pops = populations(L)
    universe = np.unique(L.system)
    pt = point_table(L, meas, names + abl_names, pops)
    M = measurement_frame(L, meas, names)
    g = gate(L, M, names, pops, universe)
    it = interval_table(L, M, ivs, pops)
    wb = interval_width_bootstrap(L, ivs, universe)
    nt = noise_table(L, meas, pops)
    chosen, ranked, ivt, interval_finalists = finalists(g, costs, it, names)
    by_fold = []
    for fold, grp in L.groupby("fold"):
        for n in names + abl_names:
            by_fold.append({"fold": fold, "pipeline": n, "MAE_K": float(np.abs(grp[n] - grp.y).mean()),
                            "delta_vs_O0_K": float(np.abs(grp[n] - grp.y).mean() - np.abs(grp.O0_Tc - grp.y).mean())})
    OUT.mkdir(parents=True, exist_ok=True)
    tables = {"point_metrics.csv": pt, "paired_vs_O0.csv": g, "intervals.csv": it, "interval_width_coverage_vs_O0U0.csv": wb,
              "noise_floor.csv": nt, "by_fold.csv": pd.DataFrame(by_fold), "cost.csv": costs,
              "search_trials.csv": trials, "ablation_seconds.csv": abl, "interval_gate.csv": ivt,
              "gate_ranking.csv": ranked.reset_index(), "posthoc_pairs.csv": posthoc(L, universe)}
    for name, frame in tables.items():
        frame.to_csv(OUT / name, index=False)
    figures(g, pt, it, sel)
    decision = {"finished_utc": datetime.now(timezone.utc).isoformat(), "point_finalists": chosen,
                "interval_finalists": interval_finalists, "best_single": sel["best_single"], "E1_members": sel["E1_members"],
                "gate": GATE, "credible_improvement": bool(chosen)}
    (OUT / "gate_decision.json").write_text(json.dumps(decision, indent=2) + "\n")
    receipt = {"finished_utc": decision["finished_utc"], "statement": "every Stage A checkpoint read by the report, hashed",
               "checkpoint_sha256": {str(p.relative_to(run.LOCAL)): tc.sha256(p) for p in sorted(run.LOCAL.glob("fold*/*.pkl"))},
               "code_sha256": {c: tc.sha256(tc.ROOT / c) for c in run.CODE + ["scripts/v2_tc_stage_a_report.py"]},
               "outputs_sha256": {p.name: tc.sha256(p) for p in sorted(OUT.glob("*")) if p.suffix in (".csv", ".json", ".png", ".svg") and p.name != "checkpoint_receipt.json"},
               "confirmation_labels_loaded": False}
    (OUT / "checkpoint_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(decision, indent=2))
    o = g[(g.population == "all")].sort_values(["estimand", "delta_K"])
    print(o[["candidate", "estimand", "O0_MAE_K", "delta_K", "relative", "ci95_low", "ci95_high", "upper90"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
