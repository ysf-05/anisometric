# M10B Stage A — comparative model development: results

7 December 2026. Branch `claude/m10b-predictive-science`.

* **Inputs:** the protocol [protocol_m10b.md](protocol_m10b.md) v1.1 and the pre-experiment amendment [M10B_STAGE_A_AMENDMENT.md](M10B_STAGE_A_AMENDMENT.md), both committed before any fit (`cacca83`).
* **Finalist freeze:** [M10B_STAGE_B_FREEZE.md](M10B_STAGE_B_FREEZE.md).
* **Aggregate evidence:** `results/milestone10b/stage_a/`. That folder holds the tables, figures, receipts and `report_manifest.json` with output hashes.
* **Record-level data:** predictions, fitted specifications and trial logs stay in the ignored `results/milestone10b/local/stage_a/` (16 MB).

**What this is.** Stage A is **exploratory development on the design pool only**:

* 2,929 records, 2,927 compositions and 2,372 chemical systems;
* 5 system-grouped outer folds, each with inner fit / selection / calibration roles.

**Information boundary.** No evaluation-pool (calibration+test) label or forbidden historical record-level output was loaded; the loader drops those rows before any target column is returned. "Best Tier-1 learner" and "best point pipeline" were chosen from Stage A outer-test results. Those choices are **adaptive and exploratory**, and only Stage B can confirm them. Stage B has **not** been run.

**What was not changed.** Every Version 1 model, artifact and historical result is unchanged. No serving model, application, website or Research section was changed, and no Tc work was started.

## 1. Summary

1. **Broader composition descriptors give the largest gain, about 19% lower error.**
   * Adding six matminer composition featurisers to the Magpie-safe set (D2) lowered pooled composition-balanced MAE from **0.527 eV (O0)** to **0.429 eV** with a tuned LightGBM.
   * D3, the correlation-filtered version, reached 0.428 eV.
   * The equal-weight mean of the two (E1a) reached **0.424 eV**, and E1a with strict analogue correction (A1) reached **0.421 eV**.
   * Every outer fold improved, by −0.074 to −0.130 eV.
   * The single most important new feature is matminer's charge-balance flag, `compound possible`. Removing it loses about a quarter of the gain, mostly on reported zeros. Removing the gap-like elemental heuristics makes no demonstrable difference (§6).
2. **Changing the learner alone does little.** On the original descriptors, the five tuned learners range from −0.026 eV (LightGBM) to +0.014 eV (RandomForest) against O0.
3. **The hurdle trades one failure for another.** Z1 lowers overall MAE by 0.062 eV and halves false-window zeros. It does so by predicting exact zeros, and it makes reported positives (+0.099 eV), large gaps (+0.23 eV) and RMSE worse. "Predicted zero" means "predicted reported-zero label", **not** verified metallic behaviour.
4. **Intervals are narrower at matched coverage, but subgroup undercoverage remains.** Conformal intervals on E1a are 15–20% narrower at matched 90% coverage, and fixed-window coverage is higher. Coverage of reported positives (0.86–0.89) and of > 3 eV gaps (0.59–0.81) is still below nominal.
5. **The gate.** Thirteen pipelines pass the frozen Stage A gate. The six largest are frozen as point finalists and three E1a interval procedures as interval finalists. **Stage B is prepared, not run.**

## 2. Execution, budgets and provenance

| Phase | Content | Wall time | Budget |
|---|---|---|---|
| Pilot (fold 0, timing only) | 1 configuration per learner × descriptor set | 1 min | — |
| Tier 1 | O0; xgb, lgbm, cat, et, rf × {D0, D1}; 40 configurations (et/rf 12-point grids) per fold | 3 h 12 min | 6 h (Tier 1 total) |
| Tier 1 (cont.) | F1 D2/D3, Z1 hurdle, O0-S | 34 min | 6 h (Tier 1 total) |
| Tier 1b | P1 (D1 + megnet16/cgcnn92 statistics), E1b stack, E1a | 37 min | 3 h, ≤ 1 GiB (separate) |
| Uncertainty | U0–U5 on O0 and E1a, plus A1 | 13 min | 6 h (Tier 1 total) |
| Descriptor ablation (sensitivity) | F1 D2 minus gap-like heuristics; minus `compound possible` | ≈ 0.5 h compute (wall time spanned sleep) | 6 h (Tier 1 total) |

* **Totals.** Tier 1 used about 4.5 h of its 6 h, including the ablation; Tier 1b used 0.6 h of its 3 h.
* **Stack experts.** No expert cut was needed: the pilot projected Tier 1b well within its budget.
* **Compute.** CatBoost dominated (59% of the 3.6 h of logged search fits; `cost.csv`, `search_cost_by_family.csv`).
* **Disk.** The `.venv-m10b` environment is 517 MB; local results are 16 MB.

**Receipts.** `receipt_{pilot,tier1,tier1x,tier1b,uncertainty,ablation}.json` record:

* code and configuration SHA-256;
* partition manifest hash `763ef9e3…`;
* environment versions;
* the information-boundary statement.

**Hash caveats.**

* The engine module hash (`c29331c1…`) is unchanged from the pilot through the uncertainty phase.
* The Tier 1 process loaded the runner before a lint-only change to the uncertainty phase's closure binding; its receipt records the post-change file hash `ab41568a…`.
* The ablation phase was appended to the runner afterwards.

**Technical note on the ablation.** The ablation's wall time includes periods when the laptop slept on battery. The process was suspended, not failing, and its results are unaffected.

## 3. Point accuracy (pooled Stage A outer tests, composition-balanced)

Full table: `point_metrics.csv`. Subgroups with n < 10 are suppressed.

| Pipeline | MAE | RMSE | Bias | Median AE | Zero MAE | Positive MAE |
|---|---:|---:|---:|---:|---:|---:|
| O0 original XGBoost (refit) | 0.527 | 0.944 | +0.047 | 0.227 | 0.409 | 0.664 |
| O0-S (strict correction, α = 0.5) | 0.519 | 0.930 | +0.068 | 0.214 | 0.403 | 0.654 |
| T2 LightGBM D0 (best Tier 1 learner) | 0.501 | 0.929 | +0.002 | 0.200 | 0.344 | 0.683 |
| T4 ExtraTrees D1 | 0.510 | 0.917 | +0.032 | 0.232 | 0.388 | 0.652 |
| T3 CatBoost D0 | 0.514 | 0.939 | +0.021 | 0.221 | 0.380 | 0.671 |
| Z1 hurdle D0 (hard τ) | 0.464 | 1.116 | −0.053 | 0.014 | 0.209 | 0.762 |
| Z1 soft p·μ (descriptive) | 0.484 | 0.938 | +0.013 | 0.184 | 0.329 | 0.665 |
| F1 LightGBM D2 | 0.429 | 0.803 | +0.004 | 0.179 | 0.264 | 0.622 |
| F1 LightGBM D3 | 0.428 | 0.791 | +0.011 | 0.183 | 0.274 | 0.607 |
| P1 LightGBM D1 + embeddings | 0.508 | 0.931 | +0.017 | 0.213 | 0.367 | 0.671 |
| E1b cross-fitted stack (D0) | 0.496 | 0.901 | +0.016 | 0.212 | 0.364 | 0.649 |
| **E1a** mean(F1-D3, F1-D2) | **0.424** | **0.785** | +0.008 | 0.182 | 0.269 | 0.604 |
| **A1-E1a** (α selected on inner selection) | **0.421** | **0.775** | +0.014 | 0.181 | 0.268 | 0.599 |

The O0 refit here is trained on inner fit only, about 65% of the design pool. Its 0.527 eV is therefore not comparable with the historical 0.4757 eV development MAE, which is preserved unchanged.

### 3.1 Paired system bootstrap against O0 and O0-S

Full table: `paired_bootstrap.csv`; plot: Figure 1. Each Δ is candidate MAE minus reference MAE in eV, with a 95% interval from 2,000 chemical-system resamples (seed 20261214).

| Population (n) | E1a − O0 | A1-E1a − O0 | F1-D3 − O0 | Z1 − O0 | E1b − O0 | E1a − O0-S |
|---|---|---|---|---|---|---|
| All (2,929) | −0.103 [−0.125, −0.080] | −0.106 [−0.129, −0.084] | −0.099 [−0.121, −0.077] | −0.062 [−0.093, −0.034] | −0.031 [−0.045, −0.017] | −0.095 [−0.118, −0.071] |
| Reported positive (1,353) | −0.059 [−0.090, −0.030] | −0.065 [−0.095, −0.036] | −0.056 [−0.086, −0.027] | **+0.099 [0.056, 0.140]** | −0.015 [−0.034, 0.006] | −0.049 [−0.079, −0.018] |
| Reported zero (1,576) | −0.140 [−0.176, −0.109] | −0.141 [−0.177, −0.110] | −0.135 [−0.169, −0.105] | −0.200 [−0.243, −0.164] | −0.045 [−0.066, −0.026] | −0.134 [−0.170, −0.103] |
| O0 predicted window, fixed (1,052) | −0.179 [−0.224, −0.136] | −0.180 [−0.225, −0.137] | −0.179 [−0.225, −0.136] | −0.103 [−0.158, −0.047] | −0.073 [−0.098, −0.049] | −0.162 [−0.207, −0.118] |
| Reported in window (673) | +0.006 [−0.024, 0.034] | +0.008 [−0.023, 0.037] | +0.004 [−0.025, 0.032] | **+0.070 [0.035, 0.109]** | −0.034 [−0.055, −0.013] | +0.001 [−0.032, 0.032] |
| Reported > 3 eV (285) | −0.284 [−0.389, −0.170] | −0.310 [−0.413, −0.203] | −0.273 [−0.375, −0.163] | **+0.231 [0.071, 0.414]** | +0.041 [−0.028, 0.114] | −0.221 [−0.333, −0.105] |
| Farthest distance tertile (985) | −0.079 [−0.113, −0.052] | −0.083 [−0.117, −0.055] | −0.078 [−0.109, −0.051] | −0.062 [−0.106, −0.019] | −0.020 [−0.044, −0.001] | −0.069 [−0.105, −0.037] |

Bold marks a candidate that is significantly worse than O0.

O0-S itself is −0.0079 eV against O0 (95% [−0.0147, −0.0012]). That is a real but sub-threshold gain, so it does not pass the 0.010 eV gate.

### 3.2 Per-fold stability

Candidate minus O0 cb-MAE in each outer fold (`stage_a_gate.csv`):

| Pipeline | Range across the five folds (eV) | Folds improved |
|---|---|---|
| E1a | −0.074 to −0.126 | 5/5 |
| F1-D3 | −0.066 to −0.130 | 5/5 |
| Z1 | −0.050 to −0.091 | 5/5 |
| E1b | −0.008 to −0.068 | 5/5 |
| T2 LightGBM D0 | −0.084 to +0.020 | 3/5 |

LightGBM D0 is worse than O0 in folds 1 and 3.

## 4. The three failure mechanisms

### 4.1 Reported-zero compositions predicted inside the 0.8–2.5 eV window

| Pipeline | O0 fixed-window MAE | Own window: n | Own window: MAE | Own window: reported-zero fraction |
|---|---:|---:|---:|---:|
| O0 | 0.810 | 1,052 | 0.810 | 23.2% |
| O0-S | 0.792 | 1,032 | 0.794 | 23.6% |
| T2 LightGBM D0 | 0.747 | 1,009 | 0.811 | 21.0% |
| Z1 hurdle | 0.707 | 739 | 0.525 | **8.4%** |
| F1-D2 | 0.645 | 881 | 0.704 | 16.9% |
| E1a | 0.630 | 904 | 0.697 | 17.6% |
| A1-E1a | 0.629 | 897 | 0.694 | 17.7% |
| E1b | 0.737 | 1,060 | 0.778 | 21.2% |

* **D2-based pipelines.** They reduce the false-window zero share by about a quarter and the fixed-window error by 22%.
* **The hurdle.** It removes most false-window zeros but predicts fewer window compositions. It is also worse on compositions whose reported gap is actually in the window (+0.070 eV).
* **What zero means.** All of this concerns the **reported-zero label**. Many such records may be metals, but none is verified metallic behaviour.

### 4.2 Underprediction of large gaps (> 3 eV, n = 285)

| Pipeline | Bias (eV) | MAE (eV) |
|---|---:|---:|
| O0 | −1.356 | 1.503 |
| E1a | −1.046 | 1.219 |
| A1-E1a | −0.997 | 1.193 |
| Z1 | −1.535 | 1.734 |
| E1b | −1.465 | 1.544 |

The D2-based pipelines reduce the shrinkage by about a quarter, but a bias of about −1 eV remains. **Partly addressed, not solved.** Learner changes and the hurdle do not help, and Z1 makes it worse.

### 4.3 Interval width and subgroup coverage (nominal 90%)

Full tables: `intervals.csv` (also the 80% and 95% levels) and `interval_paired.csv`; plot: Figure 2. Each cell gives coverage, with mean set length in eV in brackets where shown.

| Method (base) | All | Reported zero | Reported positive | O0 fixed window | > 3 eV | Farthest tertile |
|---|---|---|---|---|---|---|
| U0 constant (O0), the reference | 0.883 (2.01) | 0.898 | 0.866 | 0.802 (2.58) | 0.512 | 0.923 |
| U1 ensemble SD (O0) | 0.892 (1.77) | 0.933 | 0.844 | 0.821 | 0.726 | 0.908 |
| U2 learned scale (O0) | 0.898 (1.96) | 0.921 | 0.870 | 0.858 | 0.828 | 0.909 |
| U4 Mondrian (O0) | 0.896 (1.97) | 0.898 | 0.895 | 0.878 | 0.635 | 0.907 |
| U0 constant (E1a) | 0.897 (1.71) | 0.933 | 0.856 | 0.850 (2.14) | 0.593 | 0.930 |
| U1 ensemble SD (E1a) | 0.913 (1.49) | 0.956 | 0.863 | 0.863 | 0.768 | 0.931 |
| U2 learned scale (E1a) | 0.894 (1.63) | 0.926 | 0.856 | 0.854 | 0.807 | 0.908 |
| U4 Mondrian (E1a) | 0.896 (1.62) | 0.905 | 0.885 | 0.892 (2.58) | 0.670 | 0.898 |
| U3 CQR (model-free, D1) | 0.885 (1.93) | 0.949 | 0.811 | 0.820 | 0.512 | 0.899 |
| U5 zero-inflated {0}∪[a, b] | 0.959 (3.28 ‡) | 0.957 | 0.961 | 0.932 | 0.870 | 0.959 |

‡ For U5 the length is that of the positive part only; see the U5 notes below.

**What improved.** On E1a, intervals are narrower at matched coverage:

* U4 −0.394 eV (−19.6%);
* U2 −0.388 eV (−19.3%);
* U0 −0.300 eV (−14.9%);
* all with paired 95% intervals below zero.

Fixed-window coverage also rises by 4.8–9.0 points. For E1a-U4 that rise comes with no wider window intervals (2.578 against 2.579 eV).

**Undercoverage that remains.** No construction was narrowed after the fact.

* Reported-positive coverage stays at 0.86–0.89.
* > 3 eV coverage is 0.59–0.81 for the interval finalists.
* Only U2 and U5 bring > 3 eV coverage above 0.80, and U2 does it by widening those intervals (mean 4.3 eV on E1a).

**U5 zero-inflated sets.** These are disconnected sets and are not treated as ordinary intervals.

| Quantity | Value |
|---|---|
| Zero included, reported zeros | 95.7% |
| Zero included, all compositions | 68.6% |
| Mean positive-range length | 3.28 eV |
| Coverage: reported zeros | 0.957 |
| Coverage: reported positives | 0.961 |
| Coverage: overall | 0.959 |

* **Why it over-covers.** The frozen α/2 + α/2 split is conservative for this label-conditional construction, as the amendment anticipated.
* **Why it is long.** The positive part is fitted only on positives, at 95% each, which makes it long.
* **No retuning.** The split was not retuned. U5 fails the interval rule by over-coverage and width.

## 5. Screening (descriptive)

Full table: `screening.csv`; plot: Figure 3. Pooled unique compositions are ranked by closeness of the prediction to the window midpoint. Prevalence is 23.0%.

| Pipeline | P@20 | P@50 | P@100 | Reported zeros in top 100 |
|---|---:|---:|---:|---:|
| O0 | 0.70 | 0.66 | 0.61 | 16 |
| E1a | 0.65 | 0.72 | 0.69 | 23 |
| A1-E1a | 0.80 | 0.74 | 0.70 | 22 |
| Z1 | 0.90 | 0.80 | 0.79 | 10 |
| E1b | 0.75 | 0.72 | 0.66 | 19 |

**No screening improvement is demonstrated**, because no paired interval was computed for P@K. Two observations:

* The hurdle's exact-zero predictions keep zeros out of the top ranks.
* E1a still selects 23 reported zeros in its top 100.

## 6. Descriptor mechanism and ablation

**Feature importance.** In a fold-0 refit of F1-D2, the 30 added D2 columns carry 39% of LightGBM gain. The top features are:

| Feature | Share of gain |
|---|---:|
| `compound possible` (IonProperty: a charge-neutral oxidation-state assignment exists) | 11.0% |
| HOMO p-character | 4.3% |
| HOMO energy | 3.6% |
| Mean p valence electrons | 3.6% |
| 0-norm | 2.4% |
| `gap_AO` | 1.8% |

All are computed from composition and elemental tables only; none reads a compound label.

* **`gap_AO` and BandCenter.** They are elemental heuristics (the atomic-orbital HOMO–LUMO difference and a geometric mean of electronegativities), not band-gap measurements.
* **`compound possible`.** It encodes whether a composition can be charge-balanced from common oxidation states. That is a plausible chemical discriminator between reported-zero (often intermetallic) and insulating compositions, and the descriptor works through this route, by reducing zero errors.

**Ablation (sensitivity, not gate-eligible).** Same search seeds as F1-D2; the feature sets differ only in the removed columns. Full table: `descriptor_ablation.csv`.

| Δ against full-D2 F1, 95% CI | All (2,929) | Reported zero (1,576) | Reported positive (1,353) | O0 fixed window (1,052) | > 3 eV (285) |
|---|---|---|---|---|---|
| D2 minus gap-like heuristics (`gap_AO`, HOMO/LUMO energy, band center) | +0.009 [−0.002, 0.021] | +0.014 [−0.001, 0.029] | +0.004 [−0.015, 0.025] | +0.015 [−0.006, 0.035] | +0.036 [−0.027, 0.096] |
| D2 minus `compound possible` | **+0.026 [0.011, 0.040]** | **+0.049 [0.031, 0.066]** | −0.001 [−0.022, 0.022] | **+0.029 [0.004, 0.055]** | +0.067 [−0.008, 0.137] |

Pooled MAE: full D2 0.429; without gap-like heuristics 0.438; without `compound possible` 0.455 eV. Both ablations still beat O0 clearly (−0.088 and −0.072 eV).

* **The gap-like elemental heuristics are not what drives the gain.** Removing them makes no demonstrable difference.
* **`compound possible` is the largest single contributor, but not the only one.** Removing it loses about a quarter of the D2 gain, almost entirely on reported zeros. Most of the gain remains without it, carried by the valence-orbital, orbital-character, stoichiometry and ionic-character features together.
* **Compute.** The ablations used 30 CPU-minutes of search (400 fits). Their wall time spanned laptop sleep (§2).

## 7. Gate, finalists and materiality

* **Gate** (`stage_a_gate.csv`). The rule is Δ ≤ −0.010 eV with the 90% upper bound < 0.
  * 13 of 18 gate-eligible pipelines pass.
  * Failing: T1 XGBoost D0 (−0.0095; upper bound +0.0018), O0-S (−0.0079), T4 ExtraTrees D0 (−0.0062) and both RandomForests. RandomForest D0 is significantly *worse* than O0 (+0.0137 [0.0008, 0.0266]).
* **Point finalists (cap 6).** A1-E1a, E1a, F1-D3, F1-D2, Z1 and E1b.
* **Interval finalists (cap 3).** E1a-U4, E1a-U2 and E1a-U0.
* **Exact procedures and the A1 retention evidence** are in [M10B_STAGE_B_FREEZE.md](M10B_STAGE_B_FREEZE.md).

**Stage A preview of Stage B non-inferiority.** The test is: 95% upper bound below +0.020 eV on positives, zeros, the fixed window and the farthest tertile.

* A1-E1a, E1a, F1-D3, F1-D2 and E1b pass.
* **Z1 fails on positives.** It is still frozen because §4 selects on the gate alone, but it is unlikely to be promoted.

**Materiality** (descriptive, Stage A only; Stage B decides):

| Pipeline | Overall MAE change | Fixed-window MAE change | Material? |
|---|---:|---:|---|
| A1-E1a | −20.1% | −22.3% | Yes |
| E1a | −19.5% | −22.1% | Yes |
| F1-D3 | −18.8% | −22.1% | Yes |
| F1-D2 | −18.5% | −20.3% | Yes |
| Z1 | −11.8% | −12.7% | Meets the thresholds, but fails non-inferiority |
| E1b | −5.9% | −9.0% | No (window threshold missed) |
| T2 LightGBM D0 | −4.9% | — | No |

For intervals, E1a-U4, U2 and U0 reduce width by 15–20% at matched coverage, which is material. E1a-U4 also raises window coverage by 9 points without wider window intervals.

**Caveats.**

* These are Stage A, development-pool estimates after adaptive family selection, so they are optimistic.
* The four D2-based finalists are near-duplicates.
* Stage B is the confirmation.

## 8. Failed, excluded and unevaluated methods

| Method | Status | Reason |
|---|---|---|
| T1 XGBoost D0, T4 ExtraTrees D0, T4 RandomForest D0/D1 | Failed gate | RF D0 is significantly worse than O0 |
| O0-S (frozen α = 0.5) | Failed gate | −0.0079 eV, below the 0.010 eV threshold, although its CI excludes 0 |
| Z1 soft p·μ | Reported, gate-ineligible | Not selected on inner selection (hard τ chosen in 5/5 folds) |
| P1 embedding statistics (megnet16, cgcnn92) | Passed gate, outside cap | −0.019 eV against O0, but worse than LightGBM on D0 without embeddings (0.508 against 0.501 eV) |
| E1b expert members | Ran | kNN, KRR, MLP and RF received **zero weight in every fold**; the stack is effectively a GBM/ExtraTrees blend |
| E1a-U1 | Failed interval rule | Over-coverage (0.913, 3.0 points above O0-U0) |
| O0-U2 | Failed interval rule | Width CI crosses 0 |
| U3 CQR | Failed interval rule | Coverage 0.885 < 0.89 |
| U5 zero-inflated sets | Failed interval rule | Over-coverage 0.959 and +1.27 eV positive length |
| O0-U1, O0-U4 | Passed interval rule, outside cap | — |
| Tier 2 (Roost, MODNet, CrabNet-type), TabPFN, text-trained embeddings | **Not evaluated** | Deferred by researcher decision |
| Hurdle on D2/D3; stack with D2 experts; P1 on D2; U-methods on finalists other than E1a; A1 on other bases | **Not evaluated** | Not in the frozen design. The hurdle and stack used the Tier 1 best descriptor set (D0) as frozen; combining the D2 descriptors with the hurdle is the most obvious untested candidate |
| Additional datasets, multi-fidelity, structure-aware models, Tc | **Not evaluated** | Separate future decisions |
| Stage B, historical anchor, element holdout | **Not run** | Stop before Stage B |

No method failed technically, and no run was repeated.

## 9. Recommendation on neural experiments

**Do not start Tier 2 neural experiments now.** The reasons:

1. **Representation, not learner capacity, drives the gain.** Five tuned learners on the original descriptors fall within 0.04 eV of each other, while chemically informed descriptors gave about 0.10 eV. The pretrained element-embedding statistics (P1) did not help. Neural composition models (Roost, CrabNet) learn from element embeddings, so their expected gain over E1a is uncertain.
2. **The Tier 2 gate is demanding.** It needs a single-fold pilot within 0.02 eV of the best Tier 1 pipeline, now 0.424 eV. Published Roost/CrabNet results on the random-split Matbench `expt_gap` do not transfer to system-grouped splits.
3. **The hardware is constrained.** It is a CPU-only Apple M2 with 8 GiB RAM, and swap ran close to full during this session. Tier 2 would need a separate torch environment of several GB.
4. **Higher-value next steps exist,** each needing a dated Stage A amendment:
   * a hurdle and stack on D2;
   * a positive-gap-specific model for large gaps;
   * these would address the remaining failure mechanisms (> 3 eV bias, positive undercoverage) directly.
5. **If the researcher still wants a neural arm,** run Roost only as a single-fold, ≤ 30-minute pilot under the frozen Tier 2 rules, after Stage B. It would be judged against E1a, not O0.

## 10. Limitations

* **Adaptive selection.** Choosing LightGBM, D0 → D2 and E1a used Stage A outer-test results, so Stage A estimates for the finalists are optimistically biased.
* **Not independent or external.** Stage B's confirmation pool was previously exposed (M1 labels, M4 calibration, M5 test). It is not independent or external validation.
* **Pooled conformal coverage.** Coverage is pooled over five outer folds calibrated separately. Exchangeability is not guaranteed under chemistry shift, and intervals are not individual membership probabilities.
* **Matched training size.** O0 and all candidates are trained on inner fit only, so absolute errors are higher than for models trained on the full design pool.
* **Matminer heuristics.** IonProperty's `compound possible` depends on pymatgen's oxidation-state guesses; it is a heuristic, not a verified valence assignment.
* **No screening claim.** No paired interval was computed for screening P@K.

## 11. Files

| Path | Content |
|---|---|
| `src/bandgap_atlas/m10b_stage_a.py` | Engine: loader with information boundary, search, hurdle, stack, OOF, conformal and zero-inflated sets, strict-anchor residuals |
| `scripts/m10b_stage_a.py` | Phase runner: pilot, tier1, tier1x, tier1b, uncertainty, ablation |
| `scripts/m10b_stage_a_report.py` | Aggregate tables, bootstrap, gate, interval rule, figures |
| `tests/test_m10b_stage_a.py` | 9 synthetic integrity tests |
| `results/milestone10b/stage_a/*.csv` | `point_metrics`, `paired_bootstrap`, `stage_a_gate`, `a1_strict_eligible`, `descriptor_ablation`, `intervals`, `interval_paired`, `screening`, `cost`, `search_cost_by_family`, `pilot_timings` |
| `results/milestone10b/stage_a/figures/` | Figure 1 paired MAE against O0; Figure 2 interval coverage and length; Figure 3 P@50 (PNG and SVG) |
| `results/milestone10b/stage_a/receipt_*.json`, `report_manifest.json` | Provenance and output hashes |
