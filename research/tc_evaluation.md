# Critical-temperature evaluation design

Extract from the original study design and analysis notes. Section numbers follow the source.

## 3. Execution

* **Units.** u = 5 × repeat + fold, 15 units, 2 workers (even and odd units), with 4 threads per tuned fit. O0-Tc and FR-Tc use 2 threads, as frozen.
* **Steps per unit** (9 hash-bound checkpoints, each bound to code, configuration, freeze receipt and protocol-prefix hashes, the unit and the step):
  * `geometry`: roles, outer identities, D3 columns and fraction-L1 distance;
  * `O0_Tc` and `FR_Tc`;
  * `T_xgb_D2`, `T_lgbm_D2` and `T_lgbm_D3`: 40-configuration searches with seed 20261208 + fold;
  * `E1_Tc`: the clipped mean of the two D2 members, with no refit;
  * `oof`;
  * `intervals`: U0, U2 and U3 at 80/90/95% on O0-Tc, LightGBM-D2 and E1-Tc.
* **Reuse of identical computations.**
  * E1-Tc reuses its members' fitted models and predictions.
  * Its OOF residuals are the clipped mean of the members' OOF predictions. These use the same folds, seeds and fits that `fit_spec` would refit, so they are mathematically identical (confirmed by the dry run).
  * CQR quantile models are shared between LightGBM-D2 and E1-Tc, because they use the same descriptor set, as in Stage A.
* **Budget.** A wall-time cap of 3 h per worker, metered from the checkpoint step times. Disk is checked at the seal against 1 GiB.
* **No outcome-driven change.** A unit is rerun only after a documented technical failure, with the configuration unchanged.

## 5. Serving recommendation rule (frozen before outcomes)

The rule chooses only among **promoted** point finalists. If none is promoted, O0-Tc is retained.

1. **Intervals first.** A candidate whose attached 90% U2 procedure is accepted ranks before any candidate without an accepted interval. Version 2 serving needs intervals, and only E1-Tc and LightGBM-D2 carry interval finalists.
2. **Simplicity.** Among eligible candidates, prefer fewer fitted models: single pipelines come before E1-Tc. Among single pipelines, prefer the larger improvement over O0-Tc.
3. **When E1-Tc wins.** E1-Tc is recommended only if it beats the best eligible single pipeline by at least 0.25 K in composition-median MAE, with a paired 95% upper bound < 0.
4. **Interval pairing.** The recommended interval is the U2 procedure calibrated on the recommended point pipeline, if accepted.

**Other preferences:**

* D1 alternatives are not candidates.
* D3 is not preferred for having fewer columns, because it still needs the full D2 featurisation.
