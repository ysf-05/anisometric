"""Post-seal descriptive supplement to the M10B Stage B report.

Usage:
  python scripts/m10b_stage_b_supplement.py

Adds two descriptive tables that the frozen scorer (scripts/m10b_stage_b_report.py, hash recorded
before scoring) did not write. Neither feeds promotion, selection or tuning:

1. ``interval_zero_inclusion.csv``: for every interval (base, method, level) and population, the
   fraction of intervals whose lower bound is 0 (zero included), the mean positive-range length
   and the coverage, reported separately as the standing zero-inflation instruction requires.
   Stage B intervals are contiguous [max(c - q, 0), c + q], so the positive-range length equals
   the width; reported zeros are covered exactly when the lower bound is 0.
2. ``pairwise_finalists_posthoc.csv``: paired system-bootstrap differences between promoted
   finalists (shared draws, same seed and universe as the frozen report). These comparisons were
   NOT pre-specified: no multiplicity control, descriptive only, used to inform the serving
   recommendation (simplicity versus accuracy), never to change any promotion decision.
"""

from __future__ import annotations

import importlib.util
import json

import numpy as np
import pandas as pd

from bandgap_atlas import m10b_stage_a as sa
from bandgap_atlas import m10b_stage_b as sb

ROOT = sa.ROOT
spec = importlib.util.spec_from_file_location("stage_b_report", ROOT / "scripts" / "m10b_stage_b_report.py")
rep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rep)

OUT = rep.OUT
LO, HI = sa.WINDOW
B, BSEED = rep.INF["bootstrap"]["replicates"], rep.INF["bootstrap"]["seed"]
PAIRS = [("A1_E1a_mean", "E1a_mean"), ("E1a_mean", "F1_lgbm_D3"), ("E1a_mean", "F1_lgbm_D2"),
         ("F1_lgbm_D2", "F1_lgbm_D3"), ("E1b_stack", "E1a_mean")]


def long_frame():
    seal = rep.verify_seal()
    rows = rep.load_rows()
    parts, ivs = [], {}
    for r in range(3):
        for f in range(5):
            u = f"B_r{r}_f{f}"
            geo, o0, f3, f2, e1a, stack = (rep.payload(u, s) for s in ("geometry", "o0", "f1_D3", "f1_D2", "e1a", "e1b_stack"))
            idx = geo["outer_idx"]
            frame = pd.DataFrame({"repeat": r, "row": idx, "O0": o0["O0"]["preds"]["outer_test"]["point"],
                                  "F1_lgbm_D3": f3["preds"]["outer_test"]["point"], "F1_lgbm_D2": f2["preds"]["outer_test"]["point"],
                                  "E1a_mean": e1a["E1a_mean"]["preds"]["outer_test"]["point"],
                                  "A1_E1a_mean": e1a["A1_E1a_mean"]["preds"]["outer_test"]["point"],
                                  "E1b_stack": stack["preds"]["outer_test"]["point"]})
            frame["distance_tertile"] = np.digitize(geo["nearest_fraction_l1"], np.quantile(geo["nearest_fraction_l1"], [1 / 3, 2 / 3]))
            parts.append(frame)
            for key, iv in {**o0["intervals"], **e1a["intervals"]}.items():
                ivs.setdefault(key, []).append(pd.DataFrame({"repeat": r, "row": idx, "lo": iv["lo"], "hi": iv["hi"]}))
    L = pd.concat(parts, ignore_index=True)
    L["y"] = rows.gap_eV.to_numpy(float)[L.row]
    L["canonical"] = rows.canonical_id.to_numpy()[L.row]
    L["system"] = rows.chemical_system.to_numpy()[L.row]
    first = L[L.repeat == 0]
    comp_w = pd.Series(1.0 / first.canonical.map(first.canonical.value_counts()).to_numpy(), index=first.row)
    L["w_rep"] = comp_w.loc[L.row].to_numpy()
    L["w"] = L.w_rep / 3
    universe = np.unique(rows.chemical_system.to_numpy()[np.unique(L.row)])
    return L, ivs, universe, seal


def main() -> None:
    L, ivs, universe, seal = long_frame()
    y, w, rr = L.y.to_numpy(), L.w.to_numpy(), L.repeat.to_numpy()
    pops = {"all": np.ones(len(L), bool), "reported_zero": y == 0, "reported_positive": y > 0,
            "O0_predicted_window_fixed": (L.O0.to_numpy() >= LO) & (L.O0.to_numpy() <= HI), "reported_gt3": y > 3,
            "farthest_distance_tertile": L.distance_tertile.to_numpy() == 2}
    zrows = []
    for key, parts in ivs.items():
        frame = L[["repeat", "row"]].merge(pd.concat(parts), on=["repeat", "row"], how="left")
        lo, hi = frame.lo.to_numpy(), frame.hi.to_numpy()
        zero_in = lo <= 0.0
        cover = (y >= lo) & (y <= hi)
        for pop, m in pops.items():
            per = [rep.wmean(zero_in[m & (rr == r)].astype(float), L.w_rep.to_numpy()[m & (rr == r)]) for r in range(3)]
            zrows.append({"base": key[0], "method": key[1], "level": key[2], "population": pop,
                          "records_per_repeat": int((m & (rr == 0)).sum()),
                          "zero_included_fraction": rep.wmean(zero_in[m].astype(float), w[m]),
                          "zero_included_min_repeat": min(per), "zero_included_max_repeat": max(per),
                          "positive_range_length": rep.wmean((hi - np.maximum(lo, 0.0))[m], w[m]),
                          "coverage": rep.wmean(cover[m].astype(float), w[m])})
    pd.DataFrame(zrows).to_csv(OUT / "interval_zero_inclusion.csv", index=False)
    ae = {n: np.abs(L[n].to_numpy() - y) for n in {c for p in PAIRS for c in p}}
    prow = []
    for cand, ref in PAIRS:
        for pop, m in pops.items():
            res = sb.paired_bootstrap({cand: ae[cand], ref: ae[ref]}, ref, m.astype(float), w, L.system.to_numpy(),
                                      universe, B, BSEED)[cand]
            q = np.quantile(res["replicates"], [0.025, 0.975])
            prow.append({"candidate": cand, "reference": ref, "population": pop, "delta": res["delta"],
                         "reference_mae": rep.wmean(ae[ref][m], w[m]), "ci95_low": q[0], "ci95_high": q[1],
                         "status": "post hoc, not pre-specified, no multiplicity control, descriptive"})
    pairs = pd.DataFrame(prow)
    pairs.to_csv(OUT / "pairwise_finalists_posthoc.csv", index=False)
    manifest = json.loads((OUT / "report_manifest.json").read_text())
    manifest["supplement"] = {p: sb.sha256_file(OUT / p) for p in ("interval_zero_inclusion.csv", "pairwise_finalists_posthoc.csv")}
    manifest["supplement_sealed_files_verified"] = len(seal["prediction_sha256"])
    (OUT / "report_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(pairs.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
