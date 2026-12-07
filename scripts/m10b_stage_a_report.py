"""Aggregate M10B Stage A results: metrics, paired system bootstrap, screening, intervals, gates, figures.

Reads ignored local Stage A predictions; writes aggregate-only tables/figures to
results/milestone10b/stage_a/. Subgroup errors with n < 10 compositions are suppressed.
"""

from __future__ import annotations

import hashlib
import json
import pickle

import numpy as np
import pandas as pd

from bandgap_atlas import m10b_stage_a as sa

ROOT = sa.ROOT
LOCAL = sa.LOCAL
OUT = ROOT / "results" / "milestone10b" / "stage_a"
FIG = OUT / "figures"
CFG = json.loads((ROOT / "configs/m10b_stage_a.json").read_text())
LO, HI = sa.WINDOW
MID = (LO + HI) / 2
MIN_N = 10
B, BSEED = CFG["gate"]["bootstrap_replicates"], CFG["gate"]["bootstrap_seed"]
HALOGENS, CHALC, PNIC = {"F", "Cl", "Br", "I"}, {"S", "Se", "Te"}, {"N", "P", "As", "Sb"}
ANIONS = HALOGENS | CHALC | PNIC | {"O", "H", "C", "B", "Si"}
LABELS = {
    "O0": "O0 original XGBoost (refit)", "O0S": "O0-S strict correction α=0.5",
    "xgb_D0": "T1 XGBoost tuned · D0", "xgb_D1": "T1 XGBoost tuned · D1",
    "lgbm_D0": "T2 LightGBM · D0", "lgbm_D1": "T2 LightGBM · D1",
    "cat_D0": "T3 CatBoost · D0", "cat_D1": "T3 CatBoost · D1",
    "et_D0": "T4 ExtraTrees · D0", "et_D1": "T4 ExtraTrees · D1",
    "rf_D0": "T4 RandomForest · D0", "rf_D1": "T4 RandomForest · D1",
    "E1a_mean": "E1a mean of two best", "E1b_stack": "E1b cross-fitted stack",
}


def load(name):
    path = LOCAL / f"{name}.pkl"
    if not path.exists():
        return {}
    with open(path, "rb") as fh:
        return pickle.load(fh)


def label(name: str) -> str:
    if name in LABELS:
        return LABELS[name]
    if name.startswith("F1abl_"):
        return f"F1 {name.split('_')[1]} · D2 − {name.split('_')[3]} (sensitivity)"
    if name.startswith("F1_"):
        return f"F1 {name.split('_')[1]} · {name.split('_')[2]}"
    if name.startswith("Z1_") and name.endswith("_soft"):
        return f"Z1 hurdle {name.split('_')[1]} · {name.split('_')[2]} (soft p·μ, descriptive)"
    if name.startswith("Z1_"):
        return f"Z1 hurdle {name.split('_')[1]} · {name.split('_')[2]}"
    if name.startswith("P1_"):
        return f"P1 {name.split('_')[1]} · D1+embeddings"
    if name.startswith("A1_"):
        return f"A1 strict correction on {name[3:]}"
    return name


def tags(elements: str) -> dict:
    s = set(json.loads(elements))
    return {"oxide": "O" in s, "halide": bool(s & HALOGENS), "chalcogenide": bool(s & CHALC),
            "pnictide": bool(s & PNIC), "no_common_anion": not (s & ANIONS)}


def wmean(values, w):
    return float(np.sum(w * values) / np.sum(w)) if len(values) else np.nan


def point_stats(y, p, w) -> dict:
    n = len(y)
    if n < MIN_N:
        return {"n": n}
    e = p - y
    ss = np.sum(w * (y - wmean(y, w)) ** 2)
    return {"n": n, "mae": wmean(np.abs(e), w), "rmse": float(np.sqrt(wmean(e**2, w))), "bias": wmean(e, w),
            "r2": None if ss == 0 else float(1 - np.sum(w * e**2) / ss), "median_ae": float(np.median(np.abs(e)))}


def bootstrap_diff(a, b, w, systems, seed=BSEED):
    """Paired chemical-system block bootstrap of weighted mean(a) - mean(b)."""
    codes, uniq = pd.factorize(systems)
    sw = np.bincount(codes, weights=w, minlength=len(uniq))
    sa_ = np.bincount(codes, weights=w * a, minlength=len(uniq))
    sb = np.bincount(codes, weights=w * b, minlength=len(uniq))
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(uniq), size=(B, len(uniq)))
    counts = np.zeros((B, len(uniq)))
    for r in range(B):
        counts[r] = np.bincount(draws[r], minlength=len(uniq))
    diff = (counts @ sa_ - counts @ sb) / (counts @ sw)
    point = (sa_.sum() - sb.sum()) / sw.sum()
    q = np.quantile(diff, [0.025, 0.05, 0.95, 0.975])
    return {"delta": float(point), "ci95_low": q[0], "ci90_low": q[1], "ci90_high": q[2], "ci95_high": q[3],
            "systems": len(uniq)}


def build() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    data = sa.load_design(ROOT)
    rows = data.rows
    y_all = rows.gap_eV.to_numpy()
    t1, t1x, t1b, unc = load("tier1"), load("tier1x"), load("tier1b"), load("uncertainty")
    ablation = load("ablation")
    stores = {**t1, **t1x, **t1b, **ablation}
    complete = {n: v for n, v in stores.items() if len(v) == 5}
    # pooled outer-test predictions per candidate
    preds = {}
    for name, folds in complete.items():
        idx = np.concatenate([folds[f]["preds"][2]["idx"] for f in range(5)])
        p = np.concatenate([folds[f]["preds"][2]["point"] for f in range(5)])
        preds[name] = pd.Series(p, index=idx)
        if name.startswith("Z1_"):  # both hurdle combinations are reported; only the selected one is gate-eligible
            soft = np.concatenate([folds[f]["preds"][2]["soft"] for f in range(5)])
            preds[f"{name}_soft"] = pd.Series(soft, index=idx)
    meta = unc.get("meta", {})
    if meta and all(f in unc for f in range(5)):
        best = meta["best_point"]
        idx = np.concatenate([unc[f]["a1"]["idx"] for f in range(5)])
        p = np.concatenate([unc[f]["a1"]["point"] for f in range(5)])
        preds[f"A1_{best}"] = pd.Series(p, index=idx)
    order = preds["O0"].index.to_numpy()
    if sorted(order) != list(range(len(rows))):
        raise ValueError("Pooled Stage A outer tests must cover the design pool exactly once")
    for k in preds:
        preds[k] = preds[k].loc[order]
    y = y_all[order]
    sub = rows.iloc[order].reset_index(drop=True)
    w = sa.comp_weights(sub.canonical_id)
    systems = sub.chemical_system.to_numpy()
    o0 = preds["O0"].to_numpy()
    o0_window = (o0 >= LO) & (o0 <= HI)
    # label-free distance tertiles (per fold edges)
    dist = np.empty(len(rows))
    fold_of = np.empty(len(rows), dtype=int)
    for f in range(5):
        t = data.folds[f]["outer_test"]
        dist[t] = sa.nearest_fraction_l1(data, f)
        fold_of[t] = f
    tert = np.empty(len(rows), dtype=int)
    for f in range(5):
        m = fold_of == f
        edges = np.quantile(dist[m], [1 / 3, 2 / 3])
        tert[m] = np.digitize(dist[m], edges)
    tert = tert[order]
    tag = pd.DataFrame([tags(e) for e in sub.elements])
    populations = {
        "all": np.ones(len(y), bool), "reported_zero": y == 0, "reported_positive": y > 0,
        "reported_window": (y >= LO) & (y <= HI), "O0_predicted_window_fixed": o0_window,
        "reported_gt3": y > 3, "farthest_distance_tertile": tert == 2,
        "n_elements_2": sub.n_elements.to_numpy() == 2, "n_elements_3": sub.n_elements.to_numpy() == 3,
        "n_elements_4": sub.n_elements.to_numpy() >= 4,
        **{f"tag_{c}": tag[c].to_numpy() for c in tag},
    }
    rows_out, paired = [], []
    o0s = preds["O0S"].to_numpy()
    for name, series in preds.items():
        p = series.to_numpy()
        own = (p >= LO) & (p <= HI)
        for pop, mask in {**populations, "own_predicted_window": own}.items():
            stats = point_stats(y[mask], p[mask], w[mask])
            rows_out.append({"candidate": name, "label": label(name), "population": pop, **stats})
        rows_out[-1]["false_window_zero_fraction"] = float(np.mean(y[own] == 0)) if own.any() else np.nan
        for ref_name, ref in (("O0", o0), ("O0S", o0s)):
            if name == ref_name:
                continue
            for pop in ("all", "reported_positive", "reported_zero", "O0_predicted_window_fixed",
                        "farthest_distance_tertile", "reported_window", "reported_gt3"):
                m = populations[pop]
                r = bootstrap_diff(np.abs(p - y)[m], np.abs(ref - y)[m], w[m], systems[m])
                paired.append({"candidate": name, "label": label(name), "reference": ref_name, "population": pop,
                               "n": int(m.sum()), **r})
    metrics = pd.DataFrame(rows_out)
    paired = pd.DataFrame(paired)
    metrics.to_csv(OUT / "point_metrics.csv", index=False)
    paired.to_csv(OUT / "paired_bootstrap.csv", index=False)
    # screening (pooled unique compositions)
    screen = []
    uniq = ~sub.canonical_id.duplicated().to_numpy()
    hit = (y >= LO) & (y <= HI)
    prevalence = float(hit[uniq].mean())
    for name, series in preds.items():
        p = series.to_numpy()[uniq]
        ranking = np.lexsort((sub.canonical_id.to_numpy()[uniq], np.abs(p - MID)))
        for K in (20, 50, 100):
            top = ranking[:K]
            hits = int(hit[uniq][top].sum())
            screen.append({"candidate": name, "label": label(name), "K": K, "hits": hits, "precision": hits / K,
                           "enrichment": (hits / K) / prevalence, "random_expected_hits": K * prevalence,
                           "distinct_systems": int(pd.Series(systems[uniq][top]).nunique()),
                           "reported_zero_selected": int((y[uniq][top] == 0).sum())})
    pd.DataFrame(screen).to_csv(OUT / "screening.csv", index=False)
    # cost
    trials = pd.concat([pd.DataFrame(load(n)) for n in ("tier1_trials", "tier1x_trials", "tier1b_trials") if load(n)],
                       ignore_index=True)
    cost = []
    for name, folds in complete.items():
        fit_s = sum(folds[f]["fit_seconds"] for f in range(5))
        if name in t1 and name != "O0":
            fam, xn = name.split("_")
            search_s = trials[(trials.family == fam) & (trials.X == xn) & (~trials.positive) & (trials.task == "reg")].seconds.sum()
        else:
            search_s = np.nan
        cost.append({"candidate": name, "label": label(name), "final_fit_seconds_5_folds": fit_s,
                     "search_seconds_5_folds": search_s})
    pd.DataFrame(cost).to_csv(OUT / "cost.csv", index=False)
    trials.groupby(["family", "X", "task", "positive"]).seconds.agg(["count", "sum", "mean"]).to_csv(OUT / "search_cost_by_family.csv")
    # gate (protocol §4)
    allp = paired[(paired.reference == "O0") & (paired.population == "all")].copy()
    allp["gate_eligible"] = ~(allp.candidate.str.endswith("_soft") | allp.candidate.str.startswith("F1abl_"))
    allp["passes_gate"] = allp.gate_eligible & (allp.delta <= -CFG["gate"]["minimum_improvement_eV"]) & (allp.ci90_high < 0)
    allp = allp.sort_values("delta")
    # Stage A preview of the Stage B non-inferiority populations (descriptive; Stage B decides)
    ni = paired[(paired.reference == "O0") & paired.population.isin(
        ["reported_positive", "reported_zero", "O0_predicted_window_fixed", "farthest_distance_tertile"])]
    ni_ok = ni.assign(ok=ni.ci95_high < 0.020).groupby("candidate").ok.all()
    allp["stage_a_noninferiority_preview"] = allp.candidate.map(ni_ok)
    # per-fold stability: candidate minus O0 cb-MAE within each outer fold
    for f in range(5):
        m = fold_of[order] == f
        allp[f"fold{f}_delta"] = [
            sa.cb_mae(y[m], preds[c].to_numpy()[m], sub.canonical_id.to_numpy()[m])
            - sa.cb_mae(y[m], o0[m], sub.canonical_id.to_numpy()[m]) for c in allp.candidate]
    allp.to_csv(OUT / "stage_a_gate.csv", index=False)
    # descriptor ablations (exploratory sensitivity) paired against the full-D2 F1 pipeline
    abl_rows = []
    for name in [n for n in preds if n.startswith("F1abl_")]:
        ref_name = "_".join(name.replace("F1abl_", "F1_").split("_")[:3])
        for pop in ("all", "reported_zero", "reported_positive", "O0_predicted_window_fixed", "reported_gt3"):
            m = populations[pop]
            r = bootstrap_diff(np.abs(preds[name].to_numpy() - y)[m], np.abs(preds[ref_name].to_numpy() - y)[m],
                               w[m], systems[m])
            abl_rows.append({"ablation": name, "reference": ref_name, "population": pop, "n": int(m.sum()), **r})
    if abl_rows:
        pd.DataFrame(abl_rows).to_csv(OUT / "descriptor_ablation.csv", index=False)
    # A1 rule (protocol §6): strict-eligible effect vs its own base, plus full-pool harm check
    if meta and all(f in unc for f in range(5)):
        best = meta["best_point"]
        res = pd.Series(np.concatenate([unc[f]["a1"]["strict_residual"] for f in range(5)]),
                        index=np.concatenate([unc[f]["a1"]["idx"] for f in range(5)])).loc[order].to_numpy()
        elig = ~np.isnan(res)
        a1, base = preds[f"A1_{best}"].to_numpy(), preds[best].to_numpy()
        rows_a1 = []
        for pop, m in (("strict_eligible", elig), ("all", np.ones(len(y), bool)),
                       ("not_strict_eligible", ~elig)):
            r = bootstrap_diff(np.abs(a1 - y)[m], np.abs(base - y)[m], w[m], systems[m])
            rows_a1.append({"comparison": f"A1_{best} - {best}", "population": pop, "n": int(m.sum()), **r})
        alphas = {f: unc[f]["a1"]["alpha"] for f in range(5)}
        a1_table = pd.DataFrame(rows_a1)
        a1_table["selected_alpha_by_fold"] = json.dumps(alphas)
        a1_table.to_csv(OUT / "a1_strict_eligible.csv", index=False)
    # intervals
    interval_rows, interval_paired = [], []
    if meta and all(f in unc for f in range(5)):
        groups = {}
        for f in range(5):
            for iv in unc[f]["intervals"]:
                groups.setdefault((iv["base"], iv["method"], iv["level"]), []).append(iv)
        pos_in_order = pd.Series(np.arange(len(order)), index=order)
        results = {}
        for (base, method, level), parts in groups.items():
            idx = np.concatenate([p["idx"] for p in parts])
            loc = pos_in_order.loc[idx].to_numpy()
            lo = np.empty(len(order))
            hi = np.empty(len(order))
            zero = np.zeros(len(order), bool)
            lo[loc] = np.concatenate([p["lo"] for p in parts])
            hi[loc] = np.concatenate([p["hi"] for p in parts])
            if parts[0]["zero_included"] is not None:
                zero[loc] = np.concatenate([p["zero_included"] for p in parts])
                zs = sa.zero_inflated_sets(zero, lo, hi, y)
                cover, length, zinc = zs["covered"], zs["length"], zs["zero_included"]
            else:
                length, cover = sa.width_and_cover(lo, hi, y)
                zinc = lo <= 0
            alpha = 1 - level
            dist_out = np.where(cover, 0.0, np.where(y < lo, lo - y, y - hi))
            if parts[0]["zero_included"] is not None:
                dist_out = np.where(cover, 0.0, np.where(y == 0, lo, dist_out))
            winkler = length + (2 / alpha) * dist_out
            results[(base, method, level)] = (cover, length, winkler)
            for pop in ("all", "reported_zero", "reported_positive", "O0_predicted_window_fixed",
                        "farthest_distance_tertile", "reported_gt3"):
                m = populations[pop]
                interval_rows.append({"base": base, "method": method, "level": level, "population": pop,
                                      "n": int(m.sum()), "coverage": wmean(cover[m], w[m]),
                                      "mean_length": wmean(length[m], w[m]),
                                      "median_length": float(np.median(length[m])),
                                      "mean_winkler": wmean(winkler[m], w[m]),
                                      "zero_included_fraction": wmean(zinc[m].astype(float), w[m]),
                                      "disconnected_set": parts[0]["zero_included"] is not None})
        ref = results.get(("O0", "U0_constant", 0.9))
        if ref is not None:
            for (base, method, level), (cover, length, _winkler) in results.items():
                if level != 0.9 or (base, method) == ("O0", "U0_constant"):
                    continue
                wd = bootstrap_diff(length, ref[1], w, systems)
                cd = bootstrap_diff(cover.astype(float), ref[0].astype(float), w, systems)
                m = populations["O0_predicted_window_fixed"]
                wc = bootstrap_diff(cover[m].astype(float), ref[0][m].astype(float), w[m], systems[m])
                cov = wmean(cover, w)
                ref_cov = wmean(ref[0], w)
                interval_paired.append({
                    "base": base, "method": method, "coverage": cov, "O0_U0_coverage": ref_cov,
                    "mean_length_delta": wd["delta"], "length_ci95_low": wd["ci95_low"], "length_ci95_high": wd["ci95_high"],
                    "coverage_delta": cd["delta"], "O0_window_coverage_delta": wc["delta"],
                    "passes_interval_rule": bool(cov >= 0.89 and abs(cov - ref_cov) <= 0.015
                                                 and wd["ci95_high"] < 0 and wc["delta"] >= -0.02),
                })
        pd.DataFrame(interval_rows).to_csv(OUT / "intervals.csv", index=False)
        pd.DataFrame(interval_paired).to_csv(OUT / "interval_paired.csv", index=False)
    figures(metrics, paired, pd.DataFrame(interval_rows), pd.DataFrame(screen))
    manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob("*.csv"))}
    (OUT / "report_manifest.json").write_text(json.dumps({"outputs": manifest,
                                                          "suppression": f"errors suppressed for n < {MIN_N}",
                                                          "bootstrap": {"replicates": B, "seed": BSEED}}, indent=2) + "\n")
    print(allp[["label", "delta", "ci90_high", "passes_gate"]].to_string(index=False))


def figures(metrics, paired, intervals, screen) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    blue, orange, grey, ink = "#257de0", "#f47230", "#8a8a8a", "#222222"
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#bdbdbd", "axes.labelcolor": ink,
                         "xtick.color": ink, "ytick.color": ink, "axes.spines.top": False,
                         "axes.spines.right": False})
    # Figure 1: paired MAE difference vs O0 by population
    pops = [("all", "All design compositions"), ("reported_positive", "Reported positive"),
            ("reported_zero", "Reported zero"), ("O0_predicted_window_fixed", "O0 predicted window (fixed)")]
    sub = paired[paired.reference == "O0"]
    order = sub[sub.population == "all"].sort_values("delta").label.tolist()
    fig, axes = plt.subplots(1, 4, figsize=(13, 0.32 * len(order) + 1.4), sharey=True)
    for ax, (pop, title) in zip(axes, pops, strict=True):
        d = sub[sub.population == pop].set_index("label").loc[order]
        ypos = np.arange(len(order))
        ax.axvline(0, color=grey, lw=1)
        ax.axvline(-0.010, color=grey, lw=0.8, ls=":")
        ax.hlines(ypos, d.ci95_low, d.ci95_high, color=blue, lw=2)
        ax.plot(d.delta, ypos, "o", color=blue, ms=5)
        ax.set_title(title, fontsize=9)
        ax.set_xlabel("MAE difference vs O0 (eV)")
        ax.grid(axis="x", color="#eeeeee")
    axes[0].set_yticks(np.arange(len(order)), order)
    axes[0].invert_yaxis()
    fig.suptitle("Stage A (design pool, development): paired composition-balanced MAE difference vs O0, "
                 "95% system-bootstrap intervals; dotted line = −0.010 eV gate", fontsize=9)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(FIG / f"fig1_paired_mae_vs_O0.{ext}", dpi=300)
    plt.close(fig)
    # Figure 2: intervals at 90%, aligned dot rows (no free-floating labels)
    if len(intervals):
        d = intervals[intervals.level == 0.9].copy()
        d["row"] = d.method.str.split("_").str[0] + " · " + d.base.replace({"model_free": "model-free CQR",
                                                                               "hurdle": "hurdle {0}∪[a,b]"})
        rank = d[d.population == "all"].sort_values("mean_length").row.tolist()
        panels = [("all", "coverage", "Coverage, all compositions"),
                  ("all", "mean_length", "Mean set length (eV), all"),
                  ("O0_predicted_window_fixed", "coverage", "Coverage, O0 predicted window (fixed)"),
                  ("reported_positive", "coverage", "Coverage, reported positive"),
                  ("reported_gt3", "coverage", "Coverage, reported > 3 eV")]
        fig, axes = plt.subplots(1, len(panels), figsize=(15, 0.34 * len(rank) + 1.6), sharey=True)
        for ax, (pop, col, title) in zip(axes, panels, strict=True):
            e = d[d.population == pop].set_index("row").loc[rank]
            ypos = np.arange(len(rank))
            if col == "coverage":
                ax.axvline(0.9, color=grey, lw=1, ls=":")
            for yy, (_, r) in zip(ypos, e.iterrows(), strict=True):
                colour = orange if r.base == "O0" else blue
                ax.plot(r[col], yy, "D" if r.disconnected_set else "o", color=colour, ms=6, mec="white", mew=1.2)
            ax.set_title(title, fontsize=9)
            ax.grid(axis="x", color="#eeeeee")
        axes[0].set_yticks(np.arange(len(rank)), rank)
        axes[0].invert_yaxis()
        fig.suptitle("Stage A nominal-90% uncertainty (design pool, development). Orange = O0 base; blue = E1a best "
                     "point base, model-free CQR or hurdle. ◆ = disconnected {0}∪[a,b] set (length = positive part)",
                     fontsize=9)
        fig.tight_layout()
        for ext in ("png", "svg"):
            fig.savefig(FIG / f"fig2_interval_coverage_length.{ext}", dpi=300)
        plt.close(fig)
    # Figure 3: screening precision@50
    s = screen[screen.K == 50].sort_values("precision")
    fig, ax = plt.subplots(figsize=(7, 0.3 * len(s) + 1.2))
    ax.barh(s.label, s.precision, color=[orange if lab.startswith("O0") else blue for lab in s.label], height=0.6)
    ax.set_axisbelow(True)
    ax.set_xlabel("Primary-window precision@50 (pooled Stage A outer tests; descriptive, no paired interval)")
    ax.grid(axis="x", color="#eeeeee")
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(FIG / f"fig3_screening_precision50.{ext}", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    build()
