# M10B-Tc Stage A — critical-temperature model development: results

8 December 2026. Branch `claude/m10b-predictive-science`.

* **Protocol:** [M10B_TC_PROTOCOL_AMENDMENT.md](M10B_TC_PROTOCOL_AMENDMENT.md) and `configs/m10b_tc.json`. Both were committed with the identity-only partition freeze (`76d6ade`) **before any Tc model was fitted**.
* **Aggregate evidence:** `results/milestone10b/tc/stage_a/`. It holds tables, figures, `gate_decision.json`, `pilot.json`, `selection.json` and `checkpoint_receipt.json` (hashes of every checkpoint read).
* **Record-level files:** fold checkpoints, predictions and partitions stay in the ignored `results/milestone10b/local/tc/` (22 MB).
* **Confirmation freeze:** [M10B_TC_STAGE_B_FREEZE.md](M10B_TC_STAGE_B_FREEZE.md).

**Scope.**

* **Data.** Everything here comes from the Tc **design pool**: Version 1 train+development, 12,131 compositions, 2,693 chemical systems, 16,868 reported measurements. It uses 5 chemical-system outer folds, and each composition is scored once in its outer fold.
* **Confirmation pool untouched.** That pool is the Version 1 Tc test, whose outcomes were revealed in M6. No label from it was loaded; the loader filters those compositions out before any target is read.
* **Not changed.** No serving model, website, Research section or manuscript was changed, and the band-gap results are untouched.

**What the model is.**

* Every composition in the data is a **reported superconductor**. The models predict a conditional Tc given superconductivity. They cannot tell whether a new material superconducts, and no detection probability or discovery claim is made.
* Labels are reported experimental values from UCI 464 / SuperCon. The training target is the composition median.

## 1. Summary

1. **Tuned models beat the Version 1 Tc model clearly.**
   * O0-Tc, refit on identical inner-fit sets, has a composition-median MAE of 9.06 K.
   * Every tuned XGBoost or LightGBM pipeline on D1, D2 or D3 reaches 7.98–8.14 K. That is −0.92 to −1.09 K (−10 to −12%), with 95% system-bootstrap intervals well below zero.
   * The best result is **E1-Tc**, the equal-weight mean of the tuned XGBoost-D2 and LightGBM-D2 models: **7.98 K (−1.09 K, 95% CI [−1.28, −0.91])**.
   * The best single model is **LightGBM-D2: 8.06 K (−1.01 K [−1.20, −0.82])**.
   * Measurement-weighted MAE improves by the same amount: 8.79 → 7.70 K for E1-Tc.
2. **The gain comes from tuning and from adding elemental fractions, not from the band-gap descriptor block.** These comparisons are post hoc and descriptive.
   * **Tuning alone** (XGBoost on D0): −0.29 K [−0.47, −0.11].
   * **Adding fractions** to `magpie_safe`: −0.68 K (XGBoost) and −0.76 K (LightGBM).
   * **The band-gap Matminer block** adds −0.00 K [−0.15, +0.13] and −0.07 K [−0.21, +0.06]: **not demonstrated**. The band-gap D2 advantage did not transfer to Tc.
   * **The correlation filter** neither helps nor hurts (+0.07 K [−0.04, +0.20]).
   * **E1 over the best single model:** −0.08 K [−0.16, −0.01], a small gain.
3. **Objective and target.**
   * **log1p hurts:** +0.19 K [+0.04, +0.35] against raw with an absolute-error objective, and it biases predictions downward (−1.2 to −2.1 K).
   * **Absolute versus squared error** with a raw target is not separable: −0.08 K [−0.24, +0.09].
   * 12 of the 15 selected configurations for the three single-model finalists use a raw target, and 12 of 15 use an L1, absolute or Huber objective.
4. **Gains are broad but high Tc remains hard.**
   * Every Tc range, family and distance tertile improves, with intervals excluding zero.
   * High-Tc materials are still strongly underpredicted:
     * at ≥ 77 K, E1-Tc has MAE 13.3 K against O0's 15.4 K, and bias −11.0 K;
     * at ≥ 100 K, bias is −14.3 K.
5. **Repeated-measurement noise is a real floor.**
   * Measurements of the 1,888 repeated design compositions deviate from their median by 3.2 K on average.
   * 23% of repeated compositions span more than 10 K. For Cu∧O compositions the figures are 5.6 K and 46%.
   * Across all measurements, even a perfect median predictor would have a measurement-level MAE of 1.27 K.
6. **Uncertainty.** Only the **learned residual-scale procedure (U2)** keeps every Tc range at or above the 0.80 acceptance floor at nominal 90%.
   * **Constant intervals (U0)** cover Tc ≥ 100 K only 0.78–0.80 of the time.
   * **CQR (U3)** covers it only 0.55–0.58.
   * **E1-Tc with U2:** 90% coverage 0.909 (individual measurements 0.902), mean width 36.1 K. That is 6.6 K [−8.4, −4.7] narrower than constant intervals on the Version 1 model.
   * **Width varies with range:** about 12 K for Tc < 10 K, 58–70 K for high-Tc compositions.
7. **The gate passes, so there is a credible improvement.**
   * **Point finalists:** E1-Tc, LightGBM-D2, XGBoost-D2 and LightGBM-D3.
   * **Interval finalists:** E1-Tc-U2 and LightGBM-D2-U2.
   * Retaining the original Tc model is **not** recommended at this stage. The Stage B confirmation decides promotion.

## 2. Execution and integrity

**Order of operations.**

1. The protocol amendment, configuration, identity-only partitions and the label-free D2 block were committed and pushed (`76d6ade`) before any fit.
2. A scratch smoke run on fold 0 (one cheap configuration) exercised every code path. Its outputs were deleted and never used.
3. **Timing pilot** (fold 0, 3 configurations per family × descriptor set, pilot seed 20261299, discarded): mean 3.7 s per fit.
4. **n = 40** followed from the frozen rule (projected search 0.8 h ≤ 3.5 h). `pilot.json` was written before the search started.
5. **Core** (O0-Tc, FR-Tc and 8 tuned searches per fold, 2 workers × 4 threads): 11:19–12:33.
6. **Adaptive choice of best single and E1 members** (`selection.json`, as frozen): 12:33.
7. **Post** (E1, ablation, intervals): 12:33–13:04.

* **Stage A wall time:** about 1.8 h against the 6 h budget. Local disk: 22 MB against 1 GiB.

**Label boundary.**

* `m10b_tc.load_tc(("design",))` filters measurement lineage to design-pool compositions before reading `critical_temp`.
* A test asserts that no confirmation composition appears.
* Every input hash (identities, roles, lineage, feature caches, raw file) is checked against the Version 1 receipts and the Tc freeze receipt on every run.

**Checkpoints.** Each fold step is bound to the code, configuration, freeze-receipt and pilot hashes (post steps also to `selection.json`). `checkpoint_receipt.json` hashes all 70 checkpoints read by the report.

**Gate implementation correction (disclosed).**

* **What happened.** The first report run implemented the 0.10 K tie rule as: every pipeline within 0.10 K of the 4th-ranked is tied, and the tied group is ordered by simplicity. That displaced the ranks 2 and 3 pipelines (LightGBM-D2 and XGBoost-D2), which are inside the cap. It gave finalists E1-Tc, LightGBM-D3, XGBoost-D3 and XGBoost-D1.
* **The band-gap precedent.** The band-gap Stage B freeze applied the identically worded rule only to the boundary slot. It stated that ties among pipelines inside the cap exclude nothing.
* **The correction.** The implementation was corrected to that precedent before this document and the freeze were written. Ranks 1–3 stay, and the 4th slot goes to the simplest pipeline within 0.10 K of the 4th-ranked.
* **Effect.** Both versions use the same outcomes; only the reading of the rule differs. The corrected rule is tested in `tests/test_m10b_tc.py`.

## 3. Point accuracy (design pool, pooled outer tests)

* Population: 12,131 compositions and 16,868 measurements.
* Δ is against O0-Tc, from a paired chemical-system bootstrap (B = 2,000, seed 20261214, 2,693 systems).
* "Meas." is measurement-weighted MAE (each reported measurement once). "CB meas." is Version 1's composition-balanced measurement MAE.

| Pipeline | MAE (K) | Δ vs O0 (K) [95% CI] | Meas. MAE | CB meas. | RMSE | Bias | R² |
|---|---:|---|---:|---:|---:|---:|---:|
| O0-Tc (Version 1 method) | 9.06 | — | 8.79 | 9.17 | 14.44 | +0.20 | 0.818 |
| FR-Tc (fractions baseline) | 8.75 | −0.32 [−0.66, +0.00] | 8.60 | 8.85 | 13.69 | +0.18 | 0.837 |
| XGBoost-D0 | 8.78 | −0.29 [−0.47, −0.11] | 8.43 | 8.88 | 14.26 | −0.10 | 0.823 |
| LightGBM-D0 | 8.89 | −0.18 [−0.38, +0.02] | 8.63 | 9.00 | 14.59 | −0.72 | 0.815 |
| XGBoost-D1 | 8.10 | −0.96 [−1.19, −0.72] | 7.79 | 8.21 | 13.36 | −0.11 | 0.844 |
| LightGBM-D1 | 8.13 | −0.93 [−1.15, −0.72] | 7.84 | 8.25 | 13.49 | +0.14 | 0.841 |
| **XGBoost-D2** | 8.10 | −0.97 [−1.17, −0.76] | 7.80 | 8.21 | 13.36 | +0.07 | 0.845 |
| **LightGBM-D2** | 8.06 | −1.01 [−1.20, −0.82] | 7.81 | 8.17 | 13.31 | +0.25 | 0.846 |
| XGBoost-D3 | 8.14 | −0.92 [−1.13, −0.71] | 7.85 | 8.25 | 13.33 | +0.24 | 0.845 |
| **LightGBM-D3** | 8.13 | −0.93 [−1.16, −0.71] | 7.87 | 8.24 | 13.47 | +0.14 | 0.842 |
| **E1-Tc** (mean of XGBoost-D2 and LightGBM-D2) | **7.98** | **−1.09 [−1.28, −0.91]** | **7.70** | 8.09 | 13.18 | +0.16 | 0.848 |

Bold rows are the point finalists. Sources: `point_metrics.csv`, `paired_vs_O0.csv` and `fig1_delta_vs_O0`.

**Measurement-weighted Δ vs O0-Tc** (8.79 K): E1-Tc −1.10 [−1.32, −0.90], LightGBM-D2 −0.98 [−1.23, −0.75], XGBoost-D2 −0.99 [−1.20, −0.78], LightGBM-D3 −0.92 [−1.20, −0.65].

**Context: Version 1 on the consumed test.** O0-Tc and FR-Tc reached 9.53 and 9.32 K there. The Stage A O0-Tc figure of 9.06 K comes from a different, design-pool population with smaller inner-fit sets, so it is not comparable.

### 3.1 Where the gain comes from (post hoc, descriptive; `posthoc_pairs.csv`)

| Comparison | Δ (K) [95% CI] |
|---|---|
| Tuning alone: XGBoost-D0 vs O0-Tc | −0.29 [−0.47, −0.11] |
| Adding fractions: XGBoost-D1 vs D0 | −0.68 [−0.92, −0.45] |
| Adding fractions: LightGBM-D1 vs D0 | −0.76 [−1.00, −0.54] |
| Matminer block: XGBoost-D2 vs D1 | −0.00 [−0.15, +0.13] |
| Matminer block: LightGBM-D2 vs D1 | −0.07 [−0.21, +0.06] |
| Correlation filter: LightGBM-D3 vs D2 | +0.07 [−0.04, +0.20] |
| Ensemble: E1-Tc vs LightGBM-D2 | −0.08 [−0.16, −0.01] |

**Consequence.**

* D1 pipelines need no Matminer featurisation and are statistically indistinguishable from the D2 finalists.
* The frozen gate ranks by improvement, so the D2 pipelines are the finalists.
* The simplicity question (D1 versus D2) is recorded for the serving decision after Stage B. It does not change the frozen selection.

### 3.2 Objective × target ablation (LightGBM-D2, each fold's selected configuration refit; descriptive)

| Target, objective | MAE (K) | Meas. MAE | Bias (K) |
|---|---:|---:|---:|
| raw, squared | 8.15 | 7.91 | +0.24 |
| raw, absolute | **8.07** | 7.82 | +0.26 |
| log1p, squared | 8.53 | 8.23 | −2.08 |
| log1p, absolute | 8.25 | 8.00 | −1.19 |

* The log1p target shrinks predictions toward low Tc. It costs 0.19–0.38 K and adds a large negative bias.
* Absolute and squared error are not distinguishable on a raw target.
* The search selected a raw target in 12 of the 15 finalist-fold configurations.

## 4. Subgroups (composition-median MAE, K; Δ vs O0-Tc with 95% CI)

| Population | n | O0-Tc | LightGBM-D2 | XGBoost-D2 | LightGBM-D3 | E1-Tc | E1 Δ [95% CI] |
|---|---:|---:|---:|---:|---:|---:|---|
| Tc < 10 K (low) | 4,628 | 3.77 | 3.11 | 3.12 | 2.99 | 3.07 | −0.70 [−0.86, −0.56] |
| 10–30 K | 2,605 | 9.46 | 8.50 | 8.46 | 8.61 | 8.38 | −1.09 [−1.46, −0.76] |
| 30–60 K | 1,786 | 13.93 | 12.75 | 12.34 | 13.04 | 12.36 | −1.57 [−2.24, −0.89] |
| 60–100 K | 2,641 | 12.96 | 11.72 | 12.11 | 12.09 | 11.77 | −1.19 [−1.85, −0.44] |
| ≥ 100 K | 471 | 18.60 | 15.94 | 16.49 | 15.24 | 16.08 | −2.52 [−4.04, −0.96] |
| ≥ 77 K (high) | 2,135 | 15.37 | 13.24 | 13.57 | 13.21 | 13.30 | −2.07 [−2.76, −1.42] |
| Cu∧O | 5,971 | 14.45 | 13.06 | 13.11 | 13.17 | 12.93 | −1.52 [−1.86, −1.16] |
| Fe∧(pnictogen/chalcogen) | 983 | 7.96 | 7.17 | 7.36 | 7.28 | 7.17 | −0.79 [−1.24, −0.32] |
| Other | 5,177 | 3.06 | 2.46 | 2.46 | 2.49 | 2.41 | −0.65 [−0.78, −0.53] |
| Farthest distance tertile | 4,046 | 6.69 | 6.02 | 6.07 | 5.92 | 5.96 | −0.73 [−0.96, −0.52] |
| Nearest distance tertile | 4,045 | 10.27 | 8.97 | 8.85 | 9.10 | 8.78 | −1.49 [−1.82, −1.13] |
| Single measurement | 10,243 | 9.42 | 8.39 | 8.46 | 8.48 | 8.33 | −1.09 [−1.28, −0.91] |
| Repeated measurements | 1,888 | 7.14 | 6.26 | 6.15 | 6.25 | 6.07 | −1.08 [−1.42, −0.74] |

**Findings.**

* **Non-inferiority preview.** Every finalist improves in every population, with 95% intervals excluding zero. All therefore meet the Stage B non-inferiority margin (+5% of O0's subgroup MAE) in Stage A. That previews the criteria but does not confirm them.
* **High-Tc underprediction persists.** Bias for the finalists:
  * Tc ≥ 100 K: −13 to −14 K (O0 −17.6 K);
  * 60–100 K: −6.9 to −7.3 K;
  * Tc < 10 K: +1.8 to +2.1 K.

  This is regression toward the bulk of the distribution, and every model shares it.
* **Distance tertiles are not a monotone difficulty measure here.** The farthest fraction-L1 tertile has *lower* error than the nearest (6.0 against 8.8 K), because Cu∧O compositions are dense in composition space but have high and variable Tc. The same was seen for band gaps.
* **Families are composition proxies,** not verified structural classes.

## 5. Repeated-measurement variability (`noise_floor.csv`)

| Population | Repeated compositions | Mean \|measurement − median\|, repeated (K) | Median range, repeated (K) | Repeated with range > 10 K | Measurement MAE of a perfect median predictor (K) |
|---|---:|---:|---:|---:|---:|
| All | 1,888 | 3.23 | 2.10 | 23% | 1.27 |
| Tc < 10 K | 768 | 0.67 | 0.41 | 1% | 0.26 |
| ≥ 77 K | 306 | 5.14 | 7.00 | 38% | 2.28 |
| Cu∧O | 822 | 5.61 | 8.90 | 46% | 2.11 |
| Fe-based | 186 | 2.34 | 2.50 | 15% | 1.03 |
| Other | 880 | 0.86 | 0.47 | 3% | 0.35 |

**What this means.**

* Prediction error against the composition median (8.0 K for E1-Tc) is much larger than the measurement floor overall (1.3 K). So the model, not label noise, dominates the current error.
* For high-Tc and Cu∧O materials, repeated reports routinely disagree by 5–10 K. This is a material part of the remaining error there.
* The median target is a statistical estimand, not a certified physical value: doping, oxygen content, pressure and phase are not in the source.

## 6. Stability (Δ vs O0-Tc by outer fold, K; `by_fold.csv`)

| Fold | O0-Tc MAE | LightGBM-D2 | XGBoost-D2 | LightGBM-D3 | E1-Tc | FR-Tc |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 8.70 | −0.86 | −0.95 | −0.91 | −1.09 | −0.19 |
| 1 | 9.41 | −1.09 | −0.94 | −1.13 | −1.11 | −0.42 |
| 2 | 8.84 | −0.88 | −0.85 | −0.41 | −0.91 | +0.34 |
| 3 | 8.93 | −1.13 | −1.13 | −1.20 | −1.21 | −1.04 |
| 4 | 9.44 | −1.07 | −0.95 | −1.02 | −1.13 | −0.26 |

* **Finalists.** All four improve in every fold. E1-Tc is the most stable, at −0.91 to −1.21 K. LightGBM-D3 is the most variable: −0.41 K in fold 2, because its correlation filter changes per fold.
* **FR-Tc.** The Version 1 fractions-only baseline is unstable (+0.34 to −1.04 K) and does not pass on its own at the 95% level.

## 7. Uncertainty (target: composition-median Tc; `intervals.csv`, `fig3`)

At nominal 90%, pooled over the design outer tests:

| Base | Procedure | Coverage (median) | Coverage (measurements) | Mean width (K) | Median width (K) | Interval score (K) | Lowest Tc-range coverage | Width Δ vs O0-Tc-U0 (K) [95% CI] |
|---|---|---:|---:|---:|---:|---:|---:|---|
| O0-Tc | U0 constant (reference) | 0.919 | 0.924 | 42.7 | 46.9 | 63.7 | 0.796 (≥ 100 K) | — |
| O0-Tc | U2 learned scale | 0.915 | 0.915 | 39.9 | 30.9 | 52.8 | 0.880 | −2.8 [−4.9, −0.6] |
| O0-Tc | U3 CQR | 0.913 | 0.912 | 41.2 | 38.0 | 52.0 | 0.546 (≥ 100 K) | −1.5 [−3.2, +0.1] |
| LightGBM-D2 | U0 | 0.911 | 0.917 | 38.4 | 43.5 | 59.4 | 0.790 (≥ 100 K) | −4.3 [−4.5, −4.1] |
| **LightGBM-D2** | **U2** | 0.917 | 0.911 | 37.6 | 27.7 | 50.5 | 0.884 | −5.1 [−7.0, −3.0] |
| LightGBM-D2 / E1 | U3 CQR (D2) | 0.906 | 0.904 | 39.3 | 35.2 | 50.0 | 0.580 (≥ 100 K) | −3.4 [−5.0, −1.9] |
| E1-Tc | U0 | 0.911 | 0.918 | 38.1 | 42.9 | 58.9 | 0.781 (≥ 100 K) | −4.6 [−4.9, −4.4] |
| **E1-Tc** | **U2** | 0.909 | 0.902 | **36.1** | 26.9 | **49.4** | 0.875 (30–60 K) | **−6.6 [−8.4, −4.7]** |

90% coverage by group (composition median); mean width in brackets, in K:

| Group | O0-Tc U0 | E1-Tc U0 | E1-Tc U2 | E1-Tc U3 |
|---|---:|---:|---:|---:|
| Tc < 10 K | 0.978 (32) | 0.979 (29) | 0.928 (12) | 0.952 (17) |
| 10–30 K | 0.899 (44) | 0.900 (41) | 0.881 (35) | 0.888 (35) |
| 30–60 K | 0.867 (51) | 0.848 (45) | 0.875 (59) | 0.920 (55) |
| 60–100 K | 0.893 (52) | 0.870 (46) | 0.926 (58) | 0.889 (65) |
| ≥ 100 K | 0.796 (51) | 0.781 (45) | 0.911 (71) | 0.580 (81) |
| Cu∧O | 0.845 (51) | 0.829 (45) | 0.903 (58) | 0.859 (60) |
| Fe-based | 0.983 (45) | 0.972 (41) | 0.900 (34) | 0.886 (34) |
| Other | 0.993 (33) | 0.995 (29) | 0.918 (11) | 0.963 (17) |
| Farthest tertile | 0.939 (37) | 0.934 (33) | 0.889 (24) | 0.909 (26) |

**Findings.**

* **Constant intervals hide large conditional miscoverage.** They over-cover low-Tc and "other" compositions at about 0.98–0.99 with roughly 30 K-wide intervals. They under-cover Tc ≥ 100 K and Cu∧O at 0.78–0.85.
* **U2 redistributes width to where errors are.** Intervals are about 11–12 K for low-Tc and non-Cu∧O materials and 58–71 K for high-Tc materials, with all groups between 0.875 and 0.928.
* **U3 CQR undercovers the highest-Tc compositions** (0.55–0.58). Its quantile models share the point models' shrinkage toward the bulk, and the global conformal correction cannot repair the upper tail.
* **The point is usually inside the interval.** The U3 interval contains the point prediction for 99.5% of compositions; U0 and U2 always do by construction.
* **Measurement-level coverage is close to median-level coverage** (0.90–0.92 at nominal 90%). Measurement spread is small relative to the 30–70 K interval widths.
* **What the intervals are not.** They are not ranges for repeated measurements, and they give no conditional guarantee. Coverage under chemistry shift is empirical.
* **Width is the honest cost.** A typical 90% interval for a cuprate-range composition spans about 60 K. That reflects the real uncertainty of composition-only Tc prediction and is not artificially narrowed.

## 8. Stage A → B gate (frozen §7; `gate_decision.json`, `gate_ranking.csv`, `interval_gate.csv`)

**Point gate:** Δ ≤ −0.25 K and 90% upper bound < 0. Nine pipelines pass:

* the D1, D2 and D3 tuned pipelines;
* E1-Tc;
* FR-Tc (Δ −0.32, 90% upper −0.04);
* XGBoost-D0 (−0.29, −0.14).

LightGBM-D0 fails (Δ −0.18 K).

**Cap of 4 and boundary tie rule.** Ranks 1–3 are E1-Tc (−1.09), LightGBM-D2 (−1.01) and XGBoost-D2 (−0.97).

* Rank 4, XGBoost-D1 (−0.96, 244 columns), is within 0.10 K of the four pipelines below it.
* The simplest of them is LightGBM-D3, which uses a mean of 210 columns after the per-fold filter (−0.93). XGBoost-D3 has the same column count but a smaller improvement (−0.92).
* LightGBM-D3 therefore takes the 4th slot.

| # | Point finalist | Stage A Δ (K) [95% CI] | 90% upper |
|---|---|---|---:|
| P1 | E1-Tc: equal-weight mean of tuned XGBoost-D2 and LightGBM-D2 | −1.09 [−1.28, −0.91] | −0.94 |
| P2 | LightGBM-D2 (tuned) | −1.01 [−1.20, −0.82] | −0.85 |
| P3 | XGBoost-D2 (tuned) | −0.97 [−1.17, −0.76] | −0.79 |
| P4 | LightGBM-D3 (tuned, inner-fit correlation filter) | −0.93 [−1.16, −0.71] | −0.75 |

**Interval gate:** attached to a point finalist, 90% coverage ≥ 0.89, and every Tc range covered ≥ 0.80.

* **Passing, ranked by width:**
  * **I1: E1-Tc-U2** (0.909, 36.1 K);
  * **I2: LightGBM-D2-U2** (0.917, 37.6 K).
* **Failing the Tc-range floor:** every U0 procedure (≥ 100 K covered 0.78–0.80) and every U3 procedure (0.55–0.58).
* **Not eligible:** O0-Tc-U2 passes coverage but is attached to the reference, not a finalist.

## 9. Computational and serving cost (`cost.csv`; means per fold, Apple M-series laptop, 4 threads)

| Pipeline | Search, 40 configurations (s) | Selected fit (s) | Predict (s per 1,000) | Model size (MB) | Columns |
|---|---:|---:|---:|---:|---:|
| O0-Tc | — | 1.3 | < 0.01 | 0.8 | 126 |
| LightGBM-D2 | 214 | 10.2 | 0.05 | 8.7 | 274 |
| XGBoost-D2 | 208 | 16.9 | 0.02 | 10.0 | 274 |
| LightGBM-D3 | 232 | 9.7 | 0.05 | 7.2 | ≈ 210 |
| E1-Tc | (both) | 27 | 0.07 | 18.7 | 274 |

**Costs on top of the models.**

* **U2** adds a 5-fold OOF refit of the base pipeline and one 400-tree LightGBM scale model (seconds at prediction).
* **D2 featurisation** (Matminer, label-free) took 14 s for all 15,164 compositions.
* **D1** needs no Matminer featurisation.

**Feasibility.** All finalists are composition-only and serve in milliseconds per composition, with model files of 7–19 MB. Version 1 Tc models are 0.8 MB.

## 10. Limitations

* **Internal, not external.**
  * Stage A is exploratory development on the design pool.
  * The adaptive choices (best single model, E1 members, gate ranking) use Stage A outer outcomes.
  * Stage B is the confirmation, on previously examined data. It is not independent validation.
* **D2 rationale used consumed information.** Including fractions in D2 drew on Version 1's consumed-test fractions result (disclosed in the amendment §4). The post hoc analysis shows fractions are where the gain comes from.
* **Reported superconductors only.** The model predicts conditional Tc. It cannot identify superconductors, and no discovery claim is made.
* **Composition only.** Pressure, oxygen stoichiometry, phase and measurement method are absent. Repeated reports disagree by 5–10 K for cuprate-range compositions.
* **High-Tc underprediction** remains −10 to −14 K, and intervals there are 60–70 K wide.
* **Families are composition proxies.** Distance tertiles do not track difficulty.
* **Timings** are from one laptop, with two concurrent workers.

## 11. Reproduction

```bash
export DYLD_FALLBACK_LIBRARY_PATH=$PWD/.cache/openmp/libomp/23.1.6/lib PYTHONPATH=src
.venv-m10b/bin/python scripts/m10b_tc_freeze.py              # identity-only (already frozen; reproduces hashes)
.venv-m10b/bin/python scripts/m10b_tc_stage_a.py pilot
.venv-m10b/bin/python scripts/m10b_tc_stage_a.py core --folds 0,2,4   # and --folds 1,3 in parallel
.venv-m10b/bin/python scripts/m10b_tc_stage_a.py select
.venv-m10b/bin/python scripts/m10b_tc_stage_a.py post --folds 0,2,4   # and --folds 1,3
.venv-m10b/bin/python scripts/m10b_tc_stage_a_report.py
.venv-m10b/bin/python -m pytest tests/test_m10b_tc.py
```

**Required local inputs.** The Version 1 Tc local cache: identities, roles, lineage, feature caches and the raw UCI file. All are hash-verified. Receipts are `results/milestone10b/tc/freeze_receipt.json` and `results/milestone10b/tc/stage_a/checkpoint_receipt.json`.
