"""Score M10B Stage B: verify the prediction seal, then compute the frozen comparisons.

Reads ignored local Stage B prediction checkpoints only after checking every file against
``results/milestone10b/stage_b/receipt_seal.json``. Writes aggregate-only tables and figures to
``results/milestone10b/stage_b/``. Errors for subgroups with n < 10 compositions are suppressed.
"""

from __future__ import annotations

import hashlib
import json
import pickle

import numpy as np
import pandas as pd

from bandgap_atlas import m10b_stage_a as sa
from bandgap_atlas import m10b_stage_b as sb

ROOT = sa.ROOT
LOCAL = sb.LOCAL
OUT = ROOT / "results" / "milestone10b" / "stage_b"
FIG = OUT / "figures"
CFG = json.loads((ROOT / "configs/m10b_stage_b.json").read_text())
INF = CFG["inference"]
B, BSEED = INF["bootstrap"]["replicates"], INF["bootstrap"]["seed"]
LO, HI = sa.WINDOW
MID = (LO + HI) / 2
MIN_N = CFG["populations"]["min_n_for_error_reporting"]
N_REPEATS = 3
HALOGENS, CHALC, PNIC = {"F", "Cl", "Br", "I"}, {"S", "Se", "Te"}, {"N", "P", "As", "Sb"}
ANIONS = HALOGENS | CHALC | PNIC | {"O", "H", "C", "B", "Si"}
TM_Z = set(range(21, 31)) | set(range(39, 49)) | set(range(72, 81))
F_Z = set(range(57, 72)) | set(range(89, 104))
POINT = ["O0", "O0S", "F1_lgbm_D3", "F1_lgbm_D2", "E1a_mean", "A1_E1a_mean", "Z1_lgbm_D0", "E1b_stack"]
FINALISTS = CFG["point_finalists"]
LABELS = {"O0": "O0 original XGBoost (refit)", "O0S": "O0-S strict correction α=0.5",
          "F1_lgbm_D3": "F1-D3 LightGBM", "F1_lgbm_D2": "F1-D2 LightGBM", "E1a_mean": "E1a mean(F1-D3, F1-D2)",
          "A1_E1a_mean": "A1-E1a strict correction", "Z1_lgbm_D0": "Z1 hurdle (hard τ)",
          "Z1_lgbm_D0_soft": "Z1 soft p·μ (descriptive)", "E1b_stack": "E1b cross-fitted stack"}
NI_POPS = INF["noninferiority"]["populations"]


def verify_seal() -> dict:
    seal = json.loads((OUT / "receipt_seal.json").read_text())
    for rel, digest in seal["prediction_sha256"].items():
        if sb.sha256_file(LOCAL / rel) != digest:
            raise ValueError(f"Sealed prediction file changed: {rel}")
    return seal


def payload(unit: str, step: str):
    path = LOCAL / "units" / unit / f"{step}.pkl"
    if not path.exists():
        return None
    return pickle.loads(path.read_bytes())["payload"]


def element_z(symbol: str) -> int:
    from pymatgen.core import Element

    return Element(symbol).Z


def tags(elements: str, zmap: dict) -> dict:
    s = set(json.loads(elements))
    z = {zmap[e] for e in s}
    return {"oxide": "O" in s, "halide": bool(s & HALOGENS), "chalcogenide": bool(s & CHALC),
            "pnictide": bool(s & PNIC), "no_common_anion": not (s & ANIONS),
            "transition_metal": bool(z & TM_Z), "f_block": bool(z & F_Z)}


def wmean(v, w):
    return float(np.sum(w * v) / np.sum(w)) if np.sum(w) > 0 else np.nan


def point_stats(y, p, w):
    n = len(y)
    if n < MIN_N:
        return {"n": n}
    e = p - y
    ss = np.sum(w * (y - wmean(y, w)) ** 2)
    return {"n": n, "mae": wmean(np.abs(e), w), "rmse": float(np.sqrt(wmean(e ** 2, w))), "bias": wmean(e, w),
            "r2": None if ss == 0 else float(1 - np.sum(w * e ** 2) / ss), "median_ae": float(np.median(np.abs(e))),
            "record_mae": float(np.mean(np.abs(e)))}


def load_rows() -> pd.DataFrame:
    return pd.read_csv(ROOT / "data/processed/audited_compositions.csv")


def build() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    seal = verify_seal()  # labels are read only after every sealed prediction file is verified
    rows = load_rows()
    y_all = rows.gap_eV.to_numpy(float)
    units = [f"B_r{r}_f{f}" for r in range(3) for f in range(5)]
    e1b_complete = all(payload(u, "e1b_stack") is not None for u in units)
    candidates = [c for c in POINT if c != "E1b_stack" or e1b_complete]
    finalists = [c for c in FINALISTS if c in candidates]
    long_parts, interval_parts, unit_meta = [], {}, []
    for u in units:
        r, f = int(u[3]), int(u[6])
        geo, o0, f3, f2, e1a, z1 = (payload(u, s) for s in ("geometry", "o0", "f1_D3", "f1_D2", "e1a", "z1"))
        idx = geo["outer_idx"]
        cols = {"O0": o0["O0"]["preds"]["outer_test"], "O0S": o0["O0S"]["preds"]["outer_test"],
                "F1_lgbm_D3": f3["preds"]["outer_test"], "F1_lgbm_D2": f2["preds"]["outer_test"],
                "E1a_mean": e1a["E1a_mean"]["preds"]["outer_test"], "A1_E1a_mean": e1a["A1_E1a_mean"]["preds"]["outer_test"],
                "Z1_lgbm_D0": z1["preds"]["outer_test"]}
        if e1b_complete:
            cols["E1b_stack"] = payload(u, "e1b_stack")["preds"]["outer_test"]
        frame = pd.DataFrame({"repeat": r, "fold": f, "row": idx})
        for name, entry in cols.items():
            if not np.array_equal(entry["idx"], idx):
                raise ValueError(f"{u} {name} misaligned")
            frame[name] = entry["point"]
        frame["Z1_lgbm_D0_soft"] = np.maximum(z1["preds"]["outer_test"]["soft"], 0.0)
        frame["strict_available"] = ~np.isnan(o0["O0S"]["preds"]["outer_test"]["strict_residual"])
        d = geo["nearest_fraction_l1"]
        edges = np.quantile(d, [1 / 3, 2 / 3])
        frame["distance_tertile"] = np.digitize(d, edges)
        long_parts.append(frame)
        for key, iv in {**o0["intervals"], **e1a["intervals"]}.items():
            interval_parts.setdefault(key, []).append(pd.DataFrame({"repeat": r, "row": idx, "lo": iv["lo"], "hi": iv["hi"]}))
        unit_meta.append({"unit": u, "A1_alpha": e1a["A1_E1a_mean"]["spec"]["alpha"],
                          "Z1_combination": z1["spec"]["combination"], "Z1_tau": z1["spec"]["tau"],
                          "F1_D3_columns": len(f3["spec"]["columns"]),
                          "E1b_weights": json.dumps(dict(zip(payload(u, "e1b_stack")["spec"]["expert_names"],
                                                             np.round(payload(u, "e1b_stack")["spec"]["weights"], 3).tolist(), strict=True)))
                          if e1b_complete else None,
                          **{f"seconds_{s}": (payload(u, s) or {}).get("seconds", np.nan)
                             for s in ("o0", "f1_D3", "f1_D2", "e1a", "z1", "e1b_xgb", "e1b_lgbm", "e1b_cat",
                                       "e1b_et", "e1b_rf", "e1b_stack")}})
    L = pd.concat(long_parts, ignore_index=True)
    if L.groupby("repeat").row.apply(lambda s: s.duplicated().any()).any():
        raise ValueError("A record predicted twice within one repeat")
    if L.groupby("repeat").row.nunique().nunique() != 1:
        raise ValueError("Repeats cover different records")
    L["y"] = y_all[L.row]
    L["canonical"] = rows.canonical_id.to_numpy()[L.row]
    L["system"] = rows.chemical_system.to_numpy()[L.row]
    L["n_elements"] = rows.n_elements.to_numpy()[L.row]
    zmap = {e: element_z(e) for s in rows.elements for e in json.loads(s)}
    tag = pd.DataFrame([tags(e, zmap) for e in rows.elements.to_numpy()[L.row]])
    eval_rows = L[L.repeat == 0]
    comp_w = pd.Series(1.0 / eval_rows.canonical.map(eval_rows.canonical.value_counts()).to_numpy(), index=eval_rows.row)
    L["w_rep"] = comp_w.loc[L.row].to_numpy()          # composition weight within one repeat
    L["w"] = L.w_rep / N_REPEATS                         # long-format weight (repeat-averaged)
    y, w, systems = L.y.to_numpy(), L.w.to_numpy(), L.system.to_numpy()
    universe = np.unique(rows.chemical_system.to_numpy()[np.unique(L.row)])
    o0 = L.O0.to_numpy()
    pops = {
        "all": np.ones(len(L), bool), "reported_zero": y == 0, "reported_positive": y > 0,
        "reported_window": (y >= LO) & (y <= HI), "O0_predicted_window_fixed": (o0 >= LO) & (o0 <= HI),
        "reported_gt3": y > 3, "farthest_distance_tertile": L.distance_tertile.to_numpy() == 2,
        "nearest_distance_tertile": L.distance_tertile.to_numpy() == 0,
        "strict_available": L.strict_available.to_numpy(), "strict_unavailable": ~L.strict_available.to_numpy(),
        "n_elements_2": L.n_elements.to_numpy() == 2, "n_elements_3": L.n_elements.to_numpy() == 3,
        "n_elements_4plus": L.n_elements.to_numpy() >= 4, **{f"tag_{c}": tag[c].to_numpy() for c in tag},
    }
    names = candidates + ["Z1_lgbm_D0_soft"]
    # ---------------- per-repeat point metrics (mean and range over repeats)
    metric_rows = []
    for name in names:
        p = L[name].to_numpy()
        own = (p >= LO) & (p <= HI)
        for pop, mask in {**pops, "own_predicted_window": own}.items():
            per = []
            for r in range(N_REPEATS):
                m = mask & (L.repeat.to_numpy() == r)
                stats = point_stats(y[m], p[m], L.w_rep.to_numpy()[m])
                stats["compositions"] = int(L.canonical[m].nunique())
                if pop == "own_predicted_window":
                    stats["false_window_zero_fraction"] = wmean((y[m] == 0).astype(float), L.w_rep.to_numpy()[m])
                per.append(stats)
            frame = pd.DataFrame(per)
            row = {"candidate": name, "label": LABELS.get(name, name), "population": pop,
                   "n_records_per_repeat": float(frame.n.mean()), "compositions_per_repeat": float(frame.compositions.mean())}
            for col in ("mae", "rmse", "bias", "r2", "median_ae", "record_mae", "false_window_zero_fraction"):
                if col in frame and frame[col].notna().any():
                    vals = frame[col].astype(float)
                    row[f"{col}_mean"], row[f"{col}_min"], row[f"{col}_max"] = vals.mean(), vals.min(), vals.max()
            metric_rows.append(row)
    metrics = pd.DataFrame(metric_rows)
    metrics.to_csv(OUT / "point_metrics.csv", index=False)
    # ---------------- paired bootstrap (repeat-averaged, system blocks, shared draws)
    ae = {n: np.abs(L[n].to_numpy() - y) for n in names}
    paired, boots = [], {}
    for ref in ("O0", "O0S"):
        for pop, mask in pops.items():
            if (mask & (L.repeat.to_numpy() == 0)).sum() < MIN_N:
                continue
            res = sb.paired_bootstrap(ae, ref, mask.astype(float), w, systems, universe, B, BSEED)
            ref_mae = wmean(ae[ref][mask], w[mask])
            for name, rr in res.items():
                rep = rr["replicates"]
                boots[(name, ref, pop)] = rep
                q = np.quantile(rep, [0.025, 0.05, 0.95, 0.975])
                paired.append({"candidate": name, "label": LABELS.get(name, name), "reference": ref, "population": pop,
                               "records_per_repeat": int((mask & (L.repeat.to_numpy() == 0)).sum()),
                               "reference_mae": ref_mae, "delta": rr["delta"], "relative": rr["delta"] / ref_mae,
                               "ci95_low": q[0], "ci90_low": q[1], "ci90_high": q[2], "ci95_high": q[3]})
    paired = pd.DataFrame(paired)
    paired.to_csv(OUT / "paired_bootstrap.csv", index=False)
    # ---------------- promotion (protocol §5) with Holm on the primary endpoint
    prim = paired[(paired.reference == "O0") & (paired.population == "all") & paired.candidate.isin(finalists)].set_index("candidate")
    holm = sb.holm_upper({c: boots[(c, "O0", "all")] for c in finalists}, prim.delta.to_dict(),
                         INF["holm"]["one_sided_alpha"]).set_index("candidate")
    promo = []
    for c in finalists:
        row = {"candidate": c, "label": LABELS[c], "delta_all": prim.loc[c, "delta"], "relative_all": prim.loc[c, "relative"],
               "ci95_low": prim.loc[c, "ci95_low"], "ci95_high": prim.loc[c, "ci95_high"],
               **holm.loc[c, ["p_one_sided", "p_holm_adjusted", "holm_rank", "holm_quantile_level", "holm_adjusted_upper", "holm_pass"]].to_dict()}
        ni_ok = True
        for pop in NI_POPS:
            rr = paired[(paired.candidate == c) & (paired.reference == "O0") & (paired.population == pop)].iloc[0]
            row[f"NI_{pop}_delta"], row[f"NI_{pop}_upper95"] = rr.delta, rr.ci95_high
            ni_ok = ni_ok and rr.ci95_high < INF["noninferiority"]["margin_eV"]
        row["noninferior"] = ni_ok
        row["meets_min_improvement"] = row["delta_all"] <= -CFG_MIN
        row["promoted"] = bool(row["meets_min_improvement"] and row["holm_pass"] and ni_ok)
        win = paired[(paired.candidate == c) & (paired.reference == "O0") & (paired.population == "O0_predicted_window_fixed")].iloc[0]
        row["relative_window"], row["window_ci95_high"] = win.relative, win.ci95_high
        row["material"] = bool(row["relative_all"] <= INF["materiality_point"]["overall_relative"]
                               and row["relative_window"] <= INF["materiality_point"]["fixed_window_relative"]
                               and row["ci95_high"] < 0 and row["window_ci95_high"] < 0)
        promo.append(row)
    promo = pd.DataFrame(promo).sort_values("holm_rank")
    promo.to_csv(OUT / "promotion_point.csv", index=False)
    # ---------------- stability: per unit and per repeat
    stab = []
    for (r, f), g in L.groupby(["repeat", "fold"]):
        base = sa.cb_mae(g.y, g.O0, g.canonical)
        stab.append({"repeat": r, "fold": f, "O0_cb_mae": base,
                     **{f"delta_{n}": sa.cb_mae(g.y, g[n], g.canonical) - base for n in names if n != "O0"}})
    stab = pd.DataFrame(stab)
    stab.to_csv(OUT / "stability_by_unit.csv", index=False)
    rep_stab = []
    for r, g in L.groupby("repeat"):
        base = sa.cb_mae(g.y, g.O0, g.canonical)
        rep_stab.append({"repeat": r, "O0_cb_mae": base, **{f"delta_{n}": sa.cb_mae(g.y, g[n], g.canonical) - base
                                                            for n in names if n != "O0"}})
    pd.DataFrame(rep_stab).to_csv(OUT / "stability_by_repeat.csv", index=False)
    pd.DataFrame(unit_meta).to_csv(OUT / "unit_selections_and_cost.csv", index=False)
    # ---------------- screening (unique compositions, per repeat)
    screen = []
    for wname, (wlo, whi) in CFG["screening"]["windows"].items():
        mid = (wlo + whi) / 2
        for name in names:
            for r in range(N_REPEATS):
                g = L[L.repeat == r].drop_duplicates("canonical")
                hit = ((g.y >= wlo) & (g.y <= whi)).to_numpy()
                prevalence, total = hit.mean(), hit.sum()
                order = np.lexsort((g.canonical.to_numpy(), np.abs(g[name].to_numpy() - mid)))
                for K in CFG["screening"]["K"]:
                    top = order[:K]
                    hits = int(hit[top].sum())
                    screen.append({"window": wname, "candidate": name, "label": LABELS.get(name, name), "repeat": r, "K": K,
                                   "hits": hits, "precision": hits / K, "recall": hits / total, "enrichment": hits / K / prevalence,
                                   "random_expected_hits": K * prevalence, "distinct_systems": int(g.system.to_numpy()[top].size and pd.Series(g.system.to_numpy()[top]).nunique()),
                                   "reported_zero_selected": int((g.y.to_numpy()[top] == 0).sum())})
    screen = pd.DataFrame(screen)
    screen.to_csv(OUT / "screening_by_repeat.csv", index=False)
    screen.groupby(["window", "candidate", "label", "K"]).agg(
        precision_mean=("precision", "mean"), precision_min=("precision", "min"), precision_max=("precision", "max"),
        recall_mean=("recall", "mean"), enrichment_mean=("enrichment", "mean"), hits_mean=("hits", "mean"),
        random_expected_hits=("random_expected_hits", "mean"), distinct_systems_mean=("distinct_systems", "mean"),
        reported_zero_selected_mean=("reported_zero_selected", "mean")).reset_index().to_csv(OUT / "screening.csv", index=False)
    # ---------------- intervals
    interval_rows, interval_vals = [], {}
    key_rows = L[["repeat", "row"]]
    for key, parts in interval_parts.items():
        frame = key_rows.merge(pd.concat(parts), on=["repeat", "row"], how="left")
        lo, hi = frame.lo.to_numpy(), frame.hi.to_numpy()
        cover = (y >= lo) & (y <= hi)
        width = hi - lo
        level = key[2]
        a = 1 - level
        winkler = width + (2 / a) * np.where(cover, 0.0, np.where(y < lo, lo - y, y - hi))
        interval_vals[key] = (cover.astype(float), width)
        centre = L[key[0]].to_numpy()
        own = (centre >= LO) & (centre <= HI)
        for pop, mask in {**{k: pops[k] for k in ("all", "reported_zero", "reported_positive", "O0_predicted_window_fixed",
                                                   "farthest_distance_tertile", "reported_gt3", "reported_window")},
                          "own_predicted_window": own}.items():
            per = [(wmean(cover[mask & (L.repeat == r)], L.w_rep[mask & (L.repeat == r)]),
                    wmean(width[mask & (L.repeat == r)], L.w_rep[mask & (L.repeat == r)])) for r in range(N_REPEATS)]
            interval_rows.append({"base": key[0], "method": key[1], "level": level, "population": pop,
                                  "records_per_repeat": int((mask & (L.repeat == 0)).sum()),
                                  "coverage_mean": float(np.mean([c for c, _ in per])),
                                  "coverage_min": float(np.min([c for c, _ in per])), "coverage_max": float(np.max([c for c, _ in per])),
                                  "mean_width": wmean(width[mask], w[mask]), "median_width": float(np.median(width[mask])),
                                  "mean_winkler": wmean(winkler[mask], w[mask]),
                                  "infinite_width_fraction": float(np.mean(~np.isfinite(width[mask])))})
    intervals = pd.DataFrame(interval_rows)
    intervals.to_csv(OUT / "intervals.csv", index=False)
    rule_rows = []
    ref_key = ("O0", "U0_constant", 0.9)
    win = pops["O0_predicted_window_fixed"].astype(float)
    for base, method in [tuple(x) for x in CFG["interval_finalists"]]:
        key = (base, method, 0.9)
        cov, width = interval_vals[key]
        rcov, rwidth = interval_vals[ref_key]
        wd = sb.paired_bootstrap({"ref": rwidth, "new": width}, "ref", np.ones(len(L)), w, systems, universe, B, BSEED)["new"]
        cd_win = sb.paired_bootstrap({"ref": rcov, "new": cov}, "ref", win, w, systems, universe, B, BSEED)["new"]
        wwin = sb.paired_bootstrap({"ref": rwidth, "new": width}, "ref", win, w, systems, universe, B, BSEED)["new"]
        c, rc = wmean(cov, w), wmean(rcov, w)
        rule = INF["interval_rule_90"]
        wq = np.quantile(wd["replicates"], [0.025, 0.975])
        cq = np.quantile(cd_win["replicates"], [0.025, 0.975])
        ref_width = wmean(rwidth, w)
        row = {"base": base, "method": method, "coverage": c, "O0_U0_coverage": rc, "coverage_gap_points": (c - rc) * 100,
               "mean_width": wmean(width, w), "O0_U0_mean_width": ref_width, "width_delta": wd["delta"],
               "width_relative": wd["delta"] / ref_width, "width_ci95_low": wq[0], "width_ci95_high": wq[1],
               "window_coverage_delta": cd_win["delta"], "window_coverage_ci95_low": cq[0], "window_coverage_ci95_high": cq[1],
               "window_width_delta": wwin["delta"]}
        row["passes_interval_rule"] = bool(c >= rule["coverage_min"] and abs(c - rc) <= rule["coverage_within_points_of_O0"]
                                           and wq[1] < 0 and cd_win["delta"] >= -rule["fixed_window_coverage_max_drop"])
        mat = INF["materiality_interval"]
        row["material"] = bool((row["width_relative"] <= mat["width_relative"] and wq[1] < 0)
                               or (cd_win["delta"] >= mat["or_window_coverage_gain"] and cq[0] > 0 and wwin["delta"] <= 0))
        rule_rows.append(row)
    pd.DataFrame(rule_rows).to_csv(OUT / "promotion_interval.csv", index=False)
    figures(paired, promo, intervals, stab, screen, candidates)
    manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob("*.csv"))}
    (OUT / "report_manifest.json").write_text(json.dumps({
        "outputs": manifest, "seal_receipt_sha256": sb.sha256_file(OUT / "receipt_seal.json"),
        "sealed_files_verified": len(seal["prediction_sha256"]), "e1b_complete": e1b_complete,
        "suppression": f"errors suppressed for n < {MIN_N}", "bootstrap": INF["bootstrap"]}, indent=2) + "\n")
    print(promo[["candidate", "delta_all", "ci95_high", "holm_adjusted_upper", "holm_pass", "noninferior", "promoted", "material"]].to_string(index=False))
    print(pd.DataFrame(rule_rows)[["base", "method", "coverage", "width_delta", "width_ci95_high", "passes_interval_rule", "material"]].to_string(index=False))


CFG_MIN = 0.010


def figures(paired, promo, intervals, stab, screen, candidates) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    blue, orange, grey, ink = "#257de0", "#f47230", "#8a8a8a", "#222222"
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#bdbdbd", "axes.labelcolor": ink, "xtick.color": ink,
                         "ytick.color": ink, "axes.spines.top": False, "axes.spines.right": False})
    order = [c for c in ["A1_E1a_mean", "E1a_mean", "F1_lgbm_D3", "F1_lgbm_D2", "Z1_lgbm_D0", "E1b_stack", "O0S"] if c in candidates]
    pops = [("all", "All E (primary)"), ("reported_positive", "Reported positive"), ("reported_zero", "Reported zero"),
            ("O0_predicted_window_fixed", "O0 predicted window (fixed)"), ("farthest_distance_tertile", "Farthest distance tertile"),
            ("reported_gt3", "Reported > 3 eV")]
    sub = paired[paired.reference == "O0"]
    fig, axes = plt.subplots(1, len(pops), figsize=(16, 0.45 * len(order) + 1.6), sharey=True)
    for ax, (pop, title) in zip(axes, pops, strict=True):
        d = sub[sub.population == pop].set_index("candidate").loc[order]
        ypos = np.arange(len(order))
        ax.axvline(0, color=grey, lw=1)
        if pop == "all":
            ax.axvline(-0.010, color=grey, lw=0.8, ls=":")
        elif pop in NI_POPS:
            ax.axvline(0.020, color=grey, lw=0.8, ls=":")
        colours = [orange if c == "O0S" else blue for c in order]
        ax.hlines(ypos, d.ci95_low, d.ci95_high, color=colours, lw=2)
        ax.scatter(d.delta, ypos, color=colours, s=22, zorder=3)
        ax.set_title(title, fontsize=9)
        ax.set_xlabel("MAE difference vs O0 (eV)")
        ax.grid(axis="x", color="#eeeeee")
    axes[0].set_yticks(np.arange(len(order)), [LABELS[c] for c in order])
    axes[0].invert_yaxis()
    fig.suptitle("Stage B confirmation (evaluation pool, 5 folds × 3 repeats): paired composition-balanced MAE difference vs O0, "
                 "95% system-bootstrap intervals on repeat-averaged errors. Dotted: −0.010 eV gate (all) / +0.020 eV non-inferiority margin",
                 fontsize=9)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(FIG / f"fig1_paired_mae_vs_O0.{ext}", dpi=300)
    plt.close(fig)
    d = intervals[intervals.level == 0.9].copy()
    d["row"] = d.method.str.split("_").str[0] + " · " + d.base
    rank = d[d.population == "all"].sort_values("mean_width").row.tolist()
    panels = [("all", "coverage_mean", "Coverage, all E"), ("all", "mean_width", "Mean width (eV), all E"),
              ("O0_predicted_window_fixed", "coverage_mean", "Coverage, O0 window (fixed)"),
              ("reported_positive", "coverage_mean", "Coverage, reported positive"),
              ("reported_gt3", "coverage_mean", "Coverage, reported > 3 eV")]
    fig, axes = plt.subplots(1, len(panels), figsize=(15, 0.42 * len(rank) + 1.5), sharey=True)
    for ax, (pop, col, title) in zip(axes, panels, strict=True):
        e = d[d.population == pop].set_index("row").loc[rank]
        if col == "coverage_mean":
            ax.axvline(0.9, color=grey, lw=1, ls=":")
            ax.hlines(np.arange(len(rank)), e.coverage_min, e.coverage_max, color=[orange if b == "O0" else blue for b in e.base], lw=2)
        ax.scatter(e[col], np.arange(len(rank)), color=[orange if b == "O0" else blue for b in e.base], s=24, zorder=3)
        ax.set_title(title, fontsize=9)
        ax.grid(axis="x", color="#eeeeee")
    axes[0].set_yticks(np.arange(len(rank)), rank)
    axes[0].invert_yaxis()
    fig.suptitle("Stage B nominal-90% intervals: orange = O0 reference (U0), blue = E1a interval finalists; bars = range over repeats",
                 fontsize=9)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(FIG / f"fig2_interval_coverage_width.{ext}", dpi=300)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 0.45 * len(order) + 1.2))
    for i, c in enumerate(order):
        vals = stab[f"delta_{c}"].to_numpy()
        ax.scatter(vals, np.full(len(vals), i) + np.linspace(-0.15, 0.15, len(vals)),
                   color=orange if c == "O0S" else blue, s=12, alpha=0.8)
    ax.axvline(0, color=grey, lw=1)
    ax.set_yticks(np.arange(len(order)), [LABELS[c] for c in order])
    ax.invert_yaxis()
    ax.set_xlabel("Per-unit cb-MAE difference vs O0 (eV); 15 units = 5 folds × 3 repeats")
    ax.grid(axis="x", color="#eeeeee")
    ax.set_axisbelow(True)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(FIG / f"fig3_unit_stability.{ext}", dpi=300)
    plt.close(fig)
    s = screen[(screen.window == "primary") & (screen.K == 50)].groupby("candidate").precision.agg(["mean", "min", "max"])
    s = s.loc[[c for c in ["O0", *order, "Z1_lgbm_D0_soft"] if c in s.index]].sort_values("mean")
    fig, ax = plt.subplots(figsize=(7, 0.4 * len(s) + 1.2))
    ypos = np.arange(len(s))
    colours = [orange if c in ("O0", "O0S") else blue for c in s.index]
    ax.hlines(ypos, s["min"], s["max"], color=colours, lw=2)
    ax.scatter(s["mean"], ypos, color=colours, s=26, zorder=3)
    ax.set_yticks(ypos, [LABELS.get(c, c) for c in s.index])
    ax.set_xlabel("Primary-window precision@50 (mean, range over 3 repeats; descriptive)")
    ax.grid(axis="x", color="#eeeeee")
    ax.set_axisbelow(True)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(FIG / f"fig4_screening_precision50.{ext}", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    build()
