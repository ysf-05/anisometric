"""Aggregate tables and the pre-registered decision for the transfer study.

    python -m anisometric_atlas.report
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .data import LOCAL
from .evaluate import OUT
from .transfer import paired_bootstrap

GAP_ARMS = ("version2", "taught", "looked_up", "filtered", "refined")
FAMILIAR_ARMS = {"current": "looked_up", "new_measurements": "new_measurements", "polymorph_rule": "refined", "estimates_only": "estimates_only", "blend": "blend"}


def average_repeats(frame: pd.DataFrame, arms: tuple[str, ...], truth: str = "y") -> pd.DataFrame:
    """Mean absolute error per composition, averaged over its records and then over repeats."""
    loss = frame[["canonical_id", "chemical_system", "repeat"]].copy()
    for arm in arms:
        loss[arm] = (frame[arm] - frame[truth]).abs()
    per = loss.groupby(["canonical_id", "chemical_system", "repeat"], as_index=False)[list(arms)].mean()
    return per.groupby(["canonical_id", "chemical_system"], as_index=False)[list(arms)].mean()


FILTER_MARGIN = {"band_gap": 0.003, "enthalpy": 0.001}


def with_filter(what: str) -> pd.DataFrame:
    """The transfer predictions plus the filtered lookup of Amendment 4, matched record by record."""
    d = pd.read_pickle(LOCAL / f"transfer_{what}.pkl")
    f = pd.read_pickle(LOCAL / f"transfer_filtered_{what}.pkl")
    if what == "enthalpy":
        d = d[d.n == -1]
    d = d.reset_index(drop=True)
    if not (len(d) == len(f) and (d.canonical_id == f.canonical_id).all() and np.array_equal(d.y, f.y)):
        raise ValueError("The filtered run used different test records")
    return d.assign(**{c: f[c] for c in f.columns if c.startswith("filtered")})


def plausibility_filter() -> dict:
    """Amendment 4: serve the filter if it costs almost nothing."""
    out, rows = {}, []
    for what, margin in FILTER_MARGIN.items():
        loss = average_repeats(with_filter(what), ("looked_up", "filtered"))
        change = loss.filtered.mean() - loss.looked_up.mean()
        rows.append({"measured": what, "unfiltered_mae": loss.looked_up.mean(), "filtered_mae": loss.filtered.mean(), "allowed_increase": margin,
                     **paired_bootstrap(loss, "filtered", "looked_up")})
        out[what] = bool(change <= margin)
    pd.DataFrame(rows).to_csv(OUT / "filter_paired.csv", index=False, float_format="%.5g")
    return out | {"use_filter": all(out.values())}


def with_measurements() -> pd.DataFrame:
    """Every arm on the original splits, plus Amendment 5's model and its intervals, matched record by record."""
    from .measured import choose_interval, with_intervals

    d = with_filter("band_gap")
    checked = pd.read_pickle(LOCAL / "measured_check.pkl")
    _, best = choose_interval(checked)
    test = with_intervals(checked, "outer_test", *best).sort_values(["repeat", "fold"], kind="stable").reset_index(drop=True)
    if not (len(d) == len(test) and (d.canonical_id == test.canonical_id).all() and np.array_equal(d.y, test.y)):
        raise ValueError("The new run used different test records")
    return d.assign(refined=test.point, refined_lo=test.lo, refined_hi=test.hi, corrected=test.corrected)


def measured() -> dict:
    """Amendment 5: the familiar materials the training set had left out."""
    from .measured import CANDIDATES, choose_interval, coverage, with_intervals

    f = pd.read_pickle(LOCAL / "measured_choose.pkl").rename(columns=FAMILIAR_ARMS).assign(repeat=0)
    arms = (*FAMILIAR_ARMS.values(), "pbe")
    points, deltas = [], []
    for name, mask in (("all", np.ones(len(f), bool)), ("measured_up_to_3_eV", f.y <= 3), ("measured_above_3_eV", f.y > 3), ("disputed_calculation", f.dropped)):
        loss = average_repeats(f[mask], arms)
        points += [{"population": name, "arm": a, "compositions": len(loss), "mae": loss[a].mean(), "bias": (f[mask][a] - f[mask].y).mean()} for a in arms]
        deltas += [{"population": name, "arm": a, "against": "looked_up", "relative": loss[a].mean() / loss.looked_up.mean() - 1, **paired_bootstrap(loss, a, "looked_up")}
                   for a in arms if a not in ("looked_up", "pbe")]
    # The website publishes no average over fewer than 50 materials, so the 15 disputed ones get their own file.
    small = [(name, [r for r in rows if (r["population"] == "disputed_calculation") == only]) for only in (False, True)
             for name, rows in ((("points", points), ("paired", deltas)))]
    for (name, rows), prefix in zip(small, ("familiar", "familiar", "disputed", "disputed"), strict=True):
        pd.DataFrame(rows).to_csv(OUT / f"{prefix}_{name}.csv", index=False, float_format="%.5g")
    p = pd.DataFrame(points).set_index(["population", "arm"]).mae["all"]
    if min(FAMILIAR_ARMS.values(), key=lambda a: p[a]) != "refined":
        raise ValueError("Amendment 5 chose a different arm")

    d, rows = with_measurements(), []
    for label in ("y", "corrected"):
        loss = average_repeats(d, ("looked_up", "refined"), truth=label)
        rows.append({"labels": "original" if label == "y" else "corrected", "compositions": len(loss), "looked_up_mae": loss.looked_up.mean(), "refined_mae": loss.refined.mean(),
                     **paired_bootstrap(loss, "refined", "looked_up")})
    pd.DataFrame(rows).to_csv(OUT / "refined_paired.csv", index=False, float_format="%.5g")
    checked = pd.read_pickle(LOCAL / "measured_check.pkl")
    seen, best = choose_interval(checked)
    pd.DataFrame([{"candidate": f"{g}, {'separate' if s else 'symmetric'}", **coverage(with_intervals(checked, "outer_test", g, s), "y")} for g, s in CANDIDATES]).to_csv(
        OUT / "interval_test.csv", index=False, float_format="%.5g")
    pd.DataFrame([{"candidate": k, **v, "chosen": k == f"{best[0]}, {'separate' if best[1] else 'symmetric'}"} for k, v in seen.items()]).to_csv(
        OUT / "interval_choice.csv", index=False, float_format="%.5g")
    change = rows[0]["refined_mae"] - rows[0]["looked_up_mae"]
    return {"familiar_before_mae": p["looked_up"], "familiar_after_mae": p["refined"], "familiar_compositions": len(f), "change_on_original_splits": change,
            "allowed_increase": 0.003, "promoted": bool(change <= 0.003), "interval": {"groups": best[0], "separate": best[1]}}


def lookup_rule(paired: pd.DataFrame) -> dict:
    """Amendment 1: looking values up may help where a calculation exists, and must not help where none does."""
    off = paired.loc[("no_calculation_on_record", "looked_up", "taught")]
    on = paired.loc[("calculation_on_record", "looked_up", "taught")]
    return {"delta_without_record": off.delta, "lower_without_record": off.lower, "upper_without_record": off.upper, "delta_with_record": on.delta,
            "upper_with_record": on.upper, "no_leak": bool(off.upper >= 0), "helps_on_record": bool(on.upper < 0)}


def band_gap() -> dict:
    d = with_measurements()
    # The stored predictions were made on Apple silicon and the refit on x86, so LightGBM's sums round
    # differently (mean 8e-5 eV). Anything larger would mean the comparison is not like for like.
    if np.abs(d.refit - d.version2).mean() > 1e-3 or abs((d.refit - d.y).abs().mean() - (d.version2 - d.y).abs().mean()) > 1e-4:
        raise ValueError("The refitted reference differs from the stored Version 2 predictions")
    mp = set(pd.read_pickle(LOCAL / "mp.pkl").canonical_id)
    systems = set(pd.read_pickle(LOCAL / "mp.pkl").chemical_system)
    oxide = d.canonical_id.str.contains(r"(?:^|\|)O:")
    window = d.version2.between(0.8, 2.5)
    populations = {"all": np.ones(len(d), bool), "reported_zero": d.y == 0, "reported_positive": d.y > 0, "reported_above_3_eV": d.y > 3,
                   "predicted_0.8_to_2.5_eV": window, "oxides": oxide, "calculation_on_record": d.canonical_id.isin(mp),
                   "no_calculation_on_record": ~d.canonical_id.isin(mp), "system_not_calculated": ~d.chemical_system.isin(systems)}
    points, deltas, coverage = [], [], []
    for name, mask in populations.items():
        block = d[mask]
        loss = average_repeats(block, GAP_ARMS)
        for arm in GAP_ARMS:
            e = block[arm] - block.y
            points.append({"population": name, "arm": arm, "compositions": len(loss), "mae": loss[arm].mean(), "bias": e.mean(), "rmse": np.sqrt((e**2).mean())})
        for a, b in (("taught", "version2"), ("looked_up", "version2"), ("looked_up", "taught"), ("filtered", "version2"), ("filtered", "taught"),
                     ("refined", "version2"), ("refined", "looked_up")):
            deltas.append({"population": name, "arm": a, "against": b, "relative": loss[a].mean() / loss[b].mean() - 1, **paired_bootstrap(loss, a, b)})
        for arm in GAP_ARMS:
            inside = block.y.between(block[f"{arm}_lo"] - 1e-12, block[f"{arm}_hi"] + 1e-12)
            coverage.append({"population": name, "arm": arm, "level": 0.9, "coverage": inside.mean(), "mean_width": (block[f"{arm}_hi"] - block[f"{arm}_lo"]).mean()})
    units = (d.assign(**{a: (d[a] - d.y).abs() for a in GAP_ARMS}).groupby(["repeat", "fold", "canonical_id"])[list(GAP_ARMS)].mean()
             .groupby(["repeat", "fold"]).mean().reset_index())
    # Screening: the 50 candidates whose estimate is closest to the middle of 0.8-2.5 eV.
    screening = []
    for repeat, block in d.groupby("repeat"):
        one = block.groupby("canonical_id")[["y", *GAP_ARMS]].mean()
        hit = one.y.between(0.8, 2.5)
        for arm in GAP_ARMS:
            order = (one[arm] - 1.65).abs().sort_values(kind="stable").index
            for k in (20, 50, 100):
                screening.append({"repeat": repeat, "arm": arm, "k": k, "precision": hit.loc[order[:k]].mean(), "share_in_window": hit.mean()})
    for name, table in (("band_gap_points", points), ("band_gap_paired", deltas), ("band_gap_intervals", coverage)):
        pd.DataFrame(table).to_csv(OUT / f"{name}.csv", index=False, float_format="%.5g")
    units.to_csv(OUT / "band_gap_by_split.csv", index=False, float_format="%.5g")
    per_k = pd.DataFrame(screening).groupby(["arm", "k"], as_index=False).agg(
        precision=("precision", "mean"), precision_min=("precision", "min"), precision_max=("precision", "max"), share_in_window=("share_in_window", "mean"))
    per_k.to_csv(OUT / "band_gap_screening.csv", index=False, float_format="%.5g")
    p, q = pd.DataFrame(points).set_index(["population", "arm"]), pd.DataFrame(deltas).set_index(["population", "arm", "against"])
    primary = q.loc[("all", "taught", "version2")]
    wide = q.loc[("reported_above_3_eV", "taught", "version2")]
    return {"primary": {"version2_mae": p.mae[("all", "version2")], "taught_mae": p.mae[("all", "taught")], "delta": primary.delta, "lower": primary.lower,
                        "upper": primary.upper, "relative": primary.relative, "splits_improved": int((units.taught < units.version2).sum()), "splits": len(units)},
            "rules": {"upper_bound_below_zero": bool(primary.upper < 0), "at_least_3_percent": bool(primary.relative <= -0.03), "wide_gaps_not_worse": bool(wide.delta <= 0)},
            "lookup": lookup_rule(q)}


def without_metals() -> dict:
    """Amendment 2: does the lookup still help when there are no metals to give away?"""
    d = pd.read_pickle(LOCAL / "transfer_without_metals.pkl")
    mp = set(pd.read_pickle(LOCAL / "mp.pkl").canonical_id)
    arms = ("measurements", "taught", "looked_up")
    known = d.canonical_id.isin(mp)
    points, deltas = [], []
    for name, mask in (("all", np.ones(len(d), bool)), ("calculation_on_record", known), ("no_calculation_on_record", ~known)):
        loss = average_repeats(d[mask], arms)
        points += [{"population": name, "arm": a, "compositions": len(loss), "mae": loss[a].mean()} for a in arms]
        deltas += [{"population": name, "arm": a, "against": b, "relative": loss[a].mean() / loss[b].mean() - 1, **paired_bootstrap(loss, a, b)}
                   for a, b in (("taught", "measurements"), ("looked_up", "measurements"), ("looked_up", "taught"))]
    pd.DataFrame(points).to_csv(OUT / "without_metals_points.csv", index=False, float_format="%.5g")
    pd.DataFrame(deltas).to_csv(OUT / "without_metals_paired.csv", index=False, float_format="%.5g")
    row = pd.DataFrame(deltas).set_index(["population", "arm", "against"]).loc[("calculation_on_record", "looked_up", "taught")]
    return {"delta_with_record": row.delta, "lower_with_record": row.lower, "upper_with_record": row.upper, "still_helps": bool(row.upper < 0)}


def enthalpy() -> dict:
    d = pd.read_pickle(LOCAL / "transfer_enthalpy.pkl")
    arms = ("median", "calculated", "measurements", "taught", "looked_up")
    full = d[d.n == -1]
    curve = []
    size = int(round(len(full) / 3 * 0.8))
    for n, block in d.groupby("n"):
        per = [average_repeats(block[block.repeat == r], arms)[list(arms)].mean() for r in range(3)]
        for arm in arms:
            values = [v[arm] for v in per]
            curve.append({"training_compositions": size if n == -1 else n, "arm": arm, "mae": np.mean(values), "mae_min": min(values), "mae_max": max(values)})
    pd.DataFrame(curve).sort_values(["arm", "training_compositions"]).to_csv(OUT / "enthalpy_learning_curve.csv", index=False, float_format="%.5g")
    points, deltas = [], []
    known = full.stored.notna()
    for name, mask in (("all", np.ones(len(full), bool)), ("calculation_on_record", known), ("no_calculation_on_record", ~known)):
        block = full[mask].assign(database=full.stored[mask])
        use = (*arms, "database") if name == "calculation_on_record" else arms
        loss = average_repeats(block, use)
        points += [{"population": name, "arm": a, "compositions": len(loss), "mae": loss[a].mean(), "bias": (block[a] - block.y).mean()} for a in use]
        pairs = [("taught", "measurements"), ("taught", "calculated"), ("looked_up", "taught")] + ([("taught", "database"), ("looked_up", "database")] if "database" in use else [])
        deltas += [{"population": name, "arm": a, "against": b, "relative": loss[a].mean() / loss[b].mean() - 1, **paired_bootstrap(loss, a, b)} for a, b in pairs]
    pd.DataFrame(points).to_csv(OUT / "enthalpy_points.csv", index=False, float_format="%.5g")
    pd.DataFrame(deltas).to_csv(OUT / "enthalpy_paired.csv", index=False, float_format="%.5g")
    p = pd.DataFrame(points).set_index(["population", "arm"]).mae["all"]
    return {"mae": p.to_dict(), "rules": {"beats_median": bool(p["taught"] < p["median"]), "beats_calculated_estimate": bool(p["taught"] < p["calculated"])},
            "lookup": lookup_rule(pd.DataFrame(deltas).set_index(["population", "arm", "against"]))}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    decision = {"protocol": "research/atlas_protocol.md", "band_gap": band_gap(), "formation_enthalpy": enthalpy()}
    decision["band_gap"]["promoted"] = all(decision["band_gap"]["rules"].values())
    decision["formation_enthalpy"]["served"] = all(decision["formation_enthalpy"]["rules"].values())
    for part in ("band_gap", "formation_enthalpy"):
        rule = decision[part]["lookup"]
        decision[part]["use_database_values"] = rule["no_leak"] and rule["helps_on_record"]
    decision["band_gap"]["without_metals"] = without_metals()
    decision["band_gap"]["use_database_values"] &= decision["band_gap"]["without_metals"]["still_helps"]
    decision["lookup_filter"] = plausibility_filter()
    decision["measured"] = measured()
    (OUT / "decision.json").write_text(json.dumps(decision, indent=2) + "\n")
    print(json.dumps(decision, indent=2))
