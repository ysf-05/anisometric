"""M10B-Tc Stage B descriptive supplement (post hoc; written after the frozen scorer ran).

Usage:
  python scripts/m10b_tc_stage_b_supplement.py

FR-Tc (the Version 1 fractions-only baseline, a descriptive reference and not a finalist) matched
the finalists in Stage B. This script reports paired differences between each finalist and FR-Tc
from the sealed predictions: no new fit, no change to any frozen decision, no multiplicity control.
Writes results/milestone10b/tc/stage_b/posthoc_vs_FR.csv.
"""

from __future__ import annotations

import importlib.util

import numpy as np
import pandas as pd

from bandgap_atlas import m10b_stage_b as sb
from bandgap_atlas import m10b_tc as tc

_spec = importlib.util.spec_from_file_location("tc_b_score", tc.ROOT / "scripts" / "m10b_tc_stage_b_score.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)


def main() -> None:
    S.verify_seal()
    _, _, d2 = S.run.frozen_inputs()
    data = tc.load_tc(("confirmation",), d2=d2)
    L, _, _, _ = S.assemble(data)
    L["lrow"] = np.arange(len(L))
    M = data.measurements[["row", "Tc_K"]].merge(L, on="row", how="inner", validate="many_to_many")
    pops = S.populations(L)
    universe = np.unique(L.system)
    rows = []
    for estimand, frame, target in (("composition_median", L, L.y.to_numpy()), ("measurement_weighted", M, M.Tc_K.to_numpy())):
        for pop in ("all", "high_Tc_ge77", "low_Tc_lt10", "family_Cu_and_O", "family_Fe_and_pnictogen_or_chalcogen",
                    "family_other", "farthest_distance_tertile"):
            m = pops[pop] if estimand == "composition_median" else pops[pop][M.lrow.to_numpy()]
            vals = {n: np.abs(frame[n].to_numpy() - target) for n in ["FR_Tc", *S.FINALISTS]}
            res = sb.paired_bootstrap(vals, "FR_Tc", m.astype(float), frame.w.to_numpy(), frame.system.to_numpy(),
                                      universe, S.B, S.SEED)
            for name, r in res.items():
                q = np.quantile(r["replicates"], [0.025, 0.975])
                rows.append({"candidate": name, "reference": "FR_Tc", "estimand": estimand, "population": pop,
                             "delta_K": r["delta"], "ci95_low": q[0], "ci95_high": q[1],
                             "status": "post hoc, descriptive, no multiplicity control"})
    out = pd.DataFrame(rows)
    out.to_csv(S.OUT / "posthoc_vs_FR.csv", index=False)
    print(out.pivot_table(index=["estimand", "population"], columns="candidate", values=["delta_K", "ci95_high"]).round(2))


if __name__ == "__main__":
    main()
