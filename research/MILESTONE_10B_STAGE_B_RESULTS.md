# M10B Stage B — confirmatory model evaluation: results

7 December 2026. Branch `claude/m10b-predictive-science`.

* **Authorised from:** the approved Stage A delivery `ac36acc`.
* **Frozen inputs:**
  * finalist freeze [M10B_STAGE_B_FREEZE.md](M10B_STAGE_B_FREEZE.md);
  * execution specification [M10B_STAGE_B_EXECUTION_SPEC.md](M10B_STAGE_B_EXECUTION_SPEC.md), committed with every code and config hash before the confirmation run (`31b09c9`).
* **Seal:** all 180 prediction checkpoints were hashed and pushed (`eaf92e1`) before any outcome was scored. The 136 secondary checkpoints were sealed separately (`58797bb`), also before scoring.
* **Aggregate evidence:** `results/milestone10b/stage_b/`. It holds tables, figures, receipts and `report_manifest.json` with output hashes.
* **Record-level data:** predictions, fitted specifications and secondary checkpoints stay in the ignored `results/milestone10b/local/stage_b/`.

**What this is.** Stage B is the frozen confirmation of the Stage A finalists on the evaluation pool E:

* E holds 1,675 records, 1,674 compositions and 1,333 chemical systems.
* It is split into 5 chemical-system folds × 3 repeats.
* O0 (the Version 1 method) is refit on identical populations.

**What this is not.** E is a **re-partitioning of data examined before**: labels were inspected in M1, calibration was used in M4 and test outcomes were revealed in M5. Stage B is therefore an internal confirmation under a pre-registered protocol, **not independent or external validation**. All band gaps are reported experimental values from `matbench_expt_gap`. Computed gaps are not used.

**What was not changed.** Every Version 1 model, artifact and historical result is unchanged. No serving model, application, website or Research section was changed. No Tc work, neural experiment, new descriptor, dataset or hurdle extension was started.

## 1. Summary

1. **Five of the six point finalists are promoted against O0. Z1 is not.**
   * The five promoted finalists are A1-E1a, E1a, F1-D3, F1-D2 and E1b.
   * Each passed the Holm-adjusted primary test.
   * Each passed non-inferiority on reported positives, reported zeros, the fixed O0 window and the farthest-distance tertile.
   * Each met the minimum improvement of 0.010 eV.
   * Four of them (A1-E1a, E1a, F1-D3, F1-D2) are also **material**: about 20% lower overall error and about 20% lower fixed-window error, with bootstrap upper bounds below zero.
   * E1b is promoted but not material.
   * Z1 fails positive-gap non-inferiority. Its 97.5% bound is +0.042 eV against the +0.020 eV margin.
2. **The descriptor gain from Stage A is confirmed.**
   * Repeat-averaged composition-balanced MAE: **O0 0.460 eV → E1a 0.368 eV** (−0.092 eV, 95% CI [−0.113, −0.071]).
   * The improvement holds in every one of the 15 fold × repeat units, ranging from −0.060 to −0.125 eV.
   * Errors on reported positives, zeros, the fixed window, gaps above 3 eV and the farthest tertile all fall.
   * Against the Version 1 **serving** point method O0-S, E1a is −0.077 eV [−0.097, −0.057].
3. **All three E1a interval procedures pass the frozen interval rule and are material.**
   * They are 22–29% narrower than O0-U0 at matched overall 90% coverage.
   * **U4** (Mondrian by predicted zero) is the only one that keeps near-nominal coverage of reported positives (0.912) and of the fixed window (0.893).
4. **Recommended serving candidate:** **E1a with E1a-U4 nominal-90% intervals** (§8).
   * A1-E1a has the lowest MAE, but its increment over E1a is −0.005 eV. That is below the frozen 0.010 eV minimum meaningful improvement.
   * It applies only to the 23% of compositions with a strict analogue.
   * It has no compatible confirmed interval: E1a intervals must not be presented for A1-corrected points.
   * The recommendation is scientific only. Replacing the serving model needs separate authorisation.
5. **What remains weak:**
   * Gaps above 3 eV are still underpredicted: E1a bias −0.86 eV, U4 coverage 0.755.
   * Compositions whose *reported* gap lies in 0.8–2.5 eV improve by only −0.021 eV, with a 95% CI including zero.
   * Compositions without a common anion show no demonstrated change.
   * Element shift is not solved. In descriptive element holdouts, every pipeline's error roughly triples when oxygen is unseen. With sulfur unseen, all D2-based pipelines are worse than O0 (E1a +0.024 eV). See §9.
6. **Secondary checks (descriptive).**
   * The refit O0 reproduces the historical M5 anchor exactly.
   * On that consumed test, E1a is 18.5% better than O0.
   * E1a-U4 raises window coverage from 0.840 to 0.909 at 25% lower overall width.

## 2. Execution and integrity

| Item | Result |
|---|---|
| Integrity gate (manifest, hashes, separation, D2/D3 provenance, masking, inference) | All passed before execution (`receipt_verify.json`) |
| Stage A reproduction dry run | Exact (0.0 eV) for O0, O0-S, F1-D3, F1-D2, E1a, A1, intervals and Z1. E1b weights within 1e-7, points within 4e-7 eV (`receipt_dryrun.json`) |
| Units completed | 15 of 15 (5 folds × 3 repeats). Every finalist complete in every unit |
| Budget (10 h wall cap per worker, two concurrent workers, suspended time excluded) | Worker 1 **6.58 h**, worker 2 **6.04 h** |
| Total process compute | 12.6 h |
| Seal | 180 checkpoints hashed and pushed before scoring. The scorer verified every hash before reading a label |
| Code and config hashes at seal | Identical to those recorded in the execution spec §5 |
| Outcome-driven changes | None. No re-run, re-search or re-weighting after scoring |

**Laptop sleep.** The laptop slept with the lid closed twice, for about 1.5 h during E1b and about 0.4 h during the secondary run. Processes were suspended, not restarted. The budget meter counts process time, so it excludes these intervals, and checkpoints are deterministic, so the results are unaffected. Timings in §7 were measured with two concurrent workers and heavy swap, so they overstate single-job cost.

**Post-seal additions (descriptive, not pre-specified).** The frozen scorer did not report interval zero inclusion or comparisons between finalists. `scripts/m10b_stage_b_supplement.py` verifies the seal and adds two tables:

* `interval_zero_inclusion.csv`, as the standing zero-inflation instruction requires;
* `pairwise_finalists_posthoc.csv`: paired bootstraps between finalists, using the same draws, without multiplicity control.

Neither table affects any promotion decision.

## 3. Final comparison and promotion table (primary inference)

Repeat-averaged composition-balanced MAE on E, against O0. All differences are in eV.

* The paired chemical-system bootstrap uses 2,000 replicates and seed 20261214, over all 1,333 systems, with draws shared across candidates.
* Holm runs over the six finalists on the primary endpoint.
* The non-inferiority bound is the 97.5% quantile, against a margin of +0.020 eV.

| Candidate | MAE | Δ all [95% CI] | Holm adj. upper | NI positives (upper) | NI zeros (upper) | NI fixed window (upper) | NI farthest (upper) | Promoted | Material (Δ% all / window) |
|---|---:|---|---:|---:|---:|---:|---:|:-:|:-:|
| O0 (reference) | 0.460 | — | — | — | — | — | — | — | — |
| O0-S (V1 serving point) | 0.445 | −0.015 [−0.023, −0.007] | n/a | — | — | — | — | reference | — |
| **A1-E1a** | **0.363** | −0.097 [−0.120, −0.077] | −0.070 | −0.065 | −0.069 | −0.113 | −0.037 | **yes** | **yes** (−21.2% / −22.0%) |
| **E1a** | 0.368 | −0.092 [−0.113, −0.071] | −0.065 | −0.060 | −0.065 | −0.106 | −0.031 | **yes** | **yes** (−20.0% / −20.7%) |
| **F1-D3** | 0.370 | −0.090 [−0.111, −0.068] | −0.062 | −0.057 | −0.062 | −0.104 | −0.030 | **yes** | **yes** (−19.5% / −20.6%) |
| **F1-D2** | 0.371 | −0.089 [−0.111, −0.068] | −0.065 | −0.050 | −0.068 | −0.096 | −0.026 | **yes** | **yes** (−19.3% / −19.5%) |
| Z1 hurdle | 0.388 | −0.072 [−0.096, −0.048] | −0.045 | **+0.042** | −0.113 | −0.016 | −0.020 | **no** (positives NI fails) | no |
| E1b stack | 0.436 | −0.024 [−0.033, −0.015] | −0.015 | −0.019 | −0.004 | −0.036 | −0.001 | yes | no (−5.1% / −7.1%) |

* Every one-sided bootstrap p-value is at its floor of 1/2001, so the Holm order is set by tie-breaks on Δ.
* All six finalists pass the Holm step-down. Promotion also requires non-inferiority.
* Source: `promotion_point.csv` and `paired_bootstrap.csv`; Figure 1 is `figures/fig1_paired_mae_vs_O0`.

**Post hoc comparisons between finalists** (not pre-specified; descriptive; `pairwise_finalists_posthoc.csv`):

| Comparison | All | Positives | Fixed window | > 3 eV |
|---|---|---|---|---|
| A1-E1a − E1a | −0.0054 [−0.0091, −0.0019] | −0.0069 [−0.0140, −0.0000] | −0.0088 [−0.0146, −0.0029] | −0.039 [−0.068, −0.014] |
| E1a − F1-D3 | −0.0025 [−0.0054, +0.0006] | −0.0024 [−0.0073, +0.0025] | −0.0009 [−0.0071, +0.0053] | −0.004 [−0.022, +0.014] |
| E1a − F1-D2 | −0.0033 [−0.0064, −0.0001] | −0.0096 [−0.0147, −0.0045] | −0.0086 [−0.0149, −0.0021] | −0.005 [−0.023, +0.013] |
| E1b − E1a | +0.068 [+0.050, +0.089] | +0.059 [+0.029, +0.091] | +0.096 [+0.060, +0.136] | +0.347 [+0.226, +0.476] |

* A1 and E1a are identical where no strict analogue exists (77% of compositions). On the 393 compositions with a strict analogue, A1 is about −0.023 eV better.

## 4. Point accuracy by population

Repeat-averaged composition-balanced MAE (eV), with RMSE and bias for the main populations. Population sizes are compositions per repeat.

| Population (n) | O0 | O0-S | F1-D3 | F1-D2 | E1a | A1-E1a | Z1 | E1b |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| All (1,674) | 0.460 | 0.445 | 0.370 | 0.371 | 0.368 | 0.363 | 0.388 | 0.436 |
| RMSE, all | 0.828 | 0.808 | 0.675 | 0.674 | 0.667 | 0.662 | 0.931 | 0.796 |
| Bias, all | +0.015 | +0.045 | +0.010 | +0.007 | +0.009 | +0.021 | −0.034 | +0.012 |
| Reported positive (800) | 0.597 | 0.572 | 0.507 | 0.515 | 0.505 | 0.498 | 0.601 | 0.564 |
| Reported zero (874) | 0.335 | 0.329 | 0.245 | 0.240 | 0.243 | 0.238 | 0.192 | 0.320 |
| Fixed O0 window (610) | 0.708 | 0.684 | 0.562 | 0.570 | 0.561 | 0.552 | 0.648 | 0.657 |
| Own predicted window: MAE (n) | 0.708 (610) | 0.684 (593) | 0.571 (537) | 0.580 (540) | 0.566 (541) | 0.562 (532) | 0.489 (474) | 0.677 (589) |
| Own window: reported-zero fraction | 0.179 | 0.178 | 0.134 | 0.141 | 0.132 | 0.134 | 0.088 | 0.185 |
| Reported 0.8–2.5 eV (425) | 0.414 | 0.410 | 0.394 | 0.405 | 0.393 | 0.393 | 0.450 | 0.385 |
| **Wide gap > 3 eV (148): MAE** | 1.360 | 1.225 | 0.950 | 0.951 | 0.946 | 0.907 | 1.253 | 1.293 |
| Wide gap > 3 eV: bias | −1.307 | −1.100 | −0.869 | −0.854 | −0.862 | −0.775 | −1.114 | −1.248 |
| Farthest distance tertile (653) | 0.309 | 0.298 | 0.259 | 0.263 | 0.259 | 0.252 | 0.265 | 0.298 |
| Nearest distance tertile (545) | 0.521 | 0.510 | 0.431 | 0.433 | 0.428 | 0.423 | 0.418 | 0.486 |
| Strict analogue available (393) | 0.452 | 0.388 | 0.358 | 0.366 | 0.358 | 0.335 | 0.424 | 0.424 |
| Strict analogue unavailable (1,281) | 0.462 | 0.462 | 0.374 | 0.373 | 0.371 | 0.371 | 0.377 | 0.440 |

**Chemistry-family and complexity subgroups** (MAE, eV; tags overlap):

| Subgroup (n) | O0 | E1a | A1-E1a | Z1 | E1b | E1a − O0, 95% upper bound |
|---|---:|---:|---:|---:|---:|---:|
| Oxide (391) | 0.836 | 0.623 | 0.615 | 0.663 | 0.786 | −0.146 |
| Halide (141) | 0.942 | 0.648 | 0.631 | 0.814 | 0.916 | −0.171 |
| Chalcogenide (609) | 0.482 | 0.431 | 0.428 | 0.447 | 0.452 | −0.031 |
| Pnictide (362) | 0.509 | 0.409 | 0.406 | 0.413 | 0.460 | −0.056 |
| No common anion (361) | 0.074 | 0.069 | 0.066 | 0.042 | 0.080 | +0.001 (not demonstrated) |
| Transition metal (1,066) | 0.363 | 0.300 | 0.296 | 0.275 | 0.345 | −0.040 |
| f-block (518) | 0.392 | 0.330 | 0.329 | 0.341 | 0.373 | −0.032 |
| Binary (387) | 0.428 | 0.363 | 0.356 | 0.444 | 0.434 | −0.024 |
| Ternary (778) | 0.411 | 0.317 | 0.313 | 0.322 | 0.386 | −0.064 |
| Quaternary+ (509) | 0.559 | 0.449 | 0.443 | 0.446 | 0.515 | −0.071 |

**Reading the subgroups:**

* No E1a subgroup is worse than O0.
* The gain is largest for oxides and halides, and smallest and undemonstrated for intermetallic-like compositions without a common anion, whose errors are already small.
* The farthest-distance tertile has *lower* error than the nearest tertile for every method. Distance from inner-fit compositions is therefore not a monotone difficulty measure here, and "generalisation" claims rest on the relative gain (−0.050 eV for E1a) rather than on absolute difficulty.
* Z1's strength on zeros, the own window and transition metals comes from predicting exact zeros. Its positives, wide gaps and RMSE are worse than O0's. "Predicted zero" means a predicted reported-zero label, **not verified metallic behaviour**.

## 5. Repeat and fold stability

Per-unit Δ cb-MAE against O0 across the 15 units (`stability_by_unit.csv`; Figure 3 is `figures/fig3_unit_stability`):

| Candidate | Mean | Range | Units < 0 |
|---|---:|---|---:|
| A1-E1a | −0.098 | −0.135 to −0.071 | 15 |
| E1a | −0.092 | −0.125 to −0.060 | 15 |
| F1-D3 | −0.090 | −0.122 to −0.053 | 15 |
| F1-D2 | −0.089 | −0.123 to −0.049 | 15 |
| Z1 | −0.072 | −0.123 to −0.026 | 15 |
| E1b | −0.024 | −0.054 to +0.015 | 14 |

* Repeat-level E1a Δ: −0.085, −0.101 and −0.090 eV (`stability_by_repeat.csv`).
* O0 itself varies from 0.402 to 0.520 eV across units, which is why only the paired differences are interpreted.
* Repeats share compositions. They are averaged, never treated as independent.

**Selections were stable:**

* The A1 α was 0.25 in 10 units, 0.50 in 4 and 0 in 1.
* The Z1 combination was always "hard", with τ between 0.40 and 0.70.
* F1-D3 kept 134–136 of 136 columns.
* E1b weighted only tree experts (XGBoost, LightGBM, CatBoost and occasionally ExtraTrees). kNN, KRR and MLP never received weight.

## 6. Screening (descriptive; no paired screening inference was specified)

The screen ranks unique compositions by distance of the prediction from the window centre, per repeat, and reports the mean over repeats with the range over repeats.

* Primary window 0.8–2.5 eV, prevalence 0.254, random expectation at K = 50 is 12.7 hits.
* Full table in `screening.csv`, all windows and K; Figure 4 is `figures/fig4_screening_precision50`.

| Candidate | Precision@20 | Precision@50 (range) | Precision@100 | Enrichment@50 | Recall@50 | Distinct systems in top 50 | Reported zeros in top 50 |
|---|---:|---|---:|---:|---:|---:|---:|
| O0 | 0.700 | 0.680 (0.58–0.78) | 0.690 | 2.68 | 0.080 | 44.0 | 8.3 |
| O0-S | 0.733 | 0.700 (0.66–0.78) | 0.747 | 2.76 | 0.082 | 44.3 | 8.7 |
| F1-D3 | 0.783 | 0.787 (0.76–0.84) | 0.770 | 3.10 | 0.093 | 46.3 | 6.3 |
| F1-D2 | 0.750 | 0.793 (0.70–0.88) | 0.773 | 3.13 | 0.093 | 45.7 | 5.0 |
| **E1a** | 0.833 | 0.767 (0.70–0.82) | 0.760 | 3.02 | 0.090 | 47.0 | 6.3 |
| A1-E1a | 0.817 | 0.760 (0.68–0.84) | 0.750 | 2.99 | 0.089 | 48.0 | 6.0 |
| Z1 | 0.817 | 0.807 (0.78–0.84) | 0.840 | 3.18 | 0.095 | 47.3 | 6.3 |
| E1b | 0.717 | 0.687 (0.60–0.76) | 0.680 | 2.71 | 0.081 | 47.3 | 9.7 |

* Every D2-based candidate and Z1 places more reported-window compositions in the top 50 than O0, with fewer reported zeros and similar system diversity.
* The repeat ranges overlap, and with no paired screening inference **no screening superiority is claimed**.
* Z1's slightly higher precision at K = 100 is consistent with its zero-prediction behaviour.

## 7. Uncertainty

Nominal 90% intervals; O0-U0 is the reference. Interval finalists are on E1a only (`promotion_interval.csv`, `intervals.csv`, `interval_zero_inclusion.csv`; Figure 2 is `figures/fig2_interval_coverage_width`).

| Procedure | Coverage, all | Width, all (eV) | Δ width [95% CI] | Positives | Zeros | Fixed window | Fixed-window Δ coverage [95% CI] | > 3 eV | Farthest tertile | Interval rule | Material |
|---|---:|---:|---|---:|---:|---:|---|---:|---:|:-:|:-:|
| O0-U0 (reference) | 0.903 | 1.971 | — | 0.888 | 0.917 | 0.827 | — | 0.583 | 0.937 | — | — |
| **E1a-U4 Mondrian zero** | 0.907 | 1.512 | −0.459 [−0.494, −0.424] (−23%) | **0.912** | 0.902 | **0.893** | +0.066 [+0.043, +0.089] | 0.755 | 0.917 | pass | yes |
| E1a-U2 learned scale | 0.898 | 1.400 | −0.571 [−0.625, −0.512] (−29%) | 0.864 | 0.929 | 0.858 | +0.031 [+0.002, +0.060] | **0.840** | 0.916 | pass | yes |
| E1a-U0 constant | 0.901 | 1.542 | −0.429 [−0.443, −0.415] (−22%) | 0.869 | 0.930 | 0.841 | +0.014 [−0.010, +0.037] | 0.637 | 0.927 | pass | yes |

**Zero inclusion and positive range, reported separately.** Intervals are contiguous [max(c − q, 0), c + q]. A reported zero is covered exactly when the lower bound is 0. The positive-range length equals the width.

| Procedure | Zero included: all | Zero included: reported zeros | Zero included: reported positives | Zero included: fixed window | Positive-range length: positives / zeros (eV) |
|---|---:|---:|---:|---:|---|
| O0-U0 | 0.658 | 0.917 | 0.376 | 0.331 | 2.40 / 1.58 |
| E1a-U4 | 0.647 | 0.902 | 0.368 | 0.381 | 2.38 / 0.72 |
| E1a-U2 | 0.604 | 0.929 | 0.248 | 0.297 | 2.02 / 0.84 |
| E1a-U0 | 0.617 | 0.930 | 0.275 | 0.249 | 1.91 / 1.21 |

* U4's narrower average comes mostly from much tighter intervals around predicted zeros. Its intervals on positives are about as wide as O0-U0's but correctly centred, which restores near-nominal positive and window coverage.
* U2 gives the best wide-gap coverage, but it undercovers positives and the window.
* Undercoverage above 3 eV remains for every procedure.
* Coverage is marginal under exchangeability. It is not a guarantee under chemistry shift, and an interval is not an individual-membership probability.

**Compatibility.** These intervals were calibrated around E1a predictions. They are **not** valid intervals for A1-E1a points, whose centres are shifted by the analogue correction, and no A1-compatible interval was a frozen finalist.

## 8. Recommended serving model

**Recommendation: E1a (equal-weight mean of F1-D3 and F1-D2 LightGBM point predictions), with E1a-U4 Mondrian split-conformal nominal-90% intervals.**

The frozen criteria and the evidence were weighed as follows. Lowest overall MAE was not taken as decisive, and E1a's status as the researcher's provisional preference was not taken as a premise.

| Consideration | Evidence | Bearing |
|---|---|---|
| Promotion and materiality | E1a promoted and material (−20% overall, −21% fixed window) | Qualifies |
| Positive-gap accuracy | E1a 0.505 eV, against O0 0.597 and O0-S 0.572. Better than F1-D2 on positives (post hoc −0.010 [−0.015, −0.005]) | Favours E1a over F1-D2. Z1 is excluded (fails positive non-inferiority) |
| vs the simpler single model F1-D3 | Indistinguishable (−0.0025 [−0.0054, +0.0006]) | F1-D3 is one model simpler, but **no confirmed interval procedure exists for F1-D3**. The interval finalists were calibrated on E1a. E1a costs one extra LightGBM on the same D2 descriptors (D3 is a correlation-filtered subset of D2) |
| vs A1-E1a | −0.0054 eV [−0.0091, −0.0019] (post hoc), below the frozen 0.010 eV minimum meaningful improvement. Applies only to 23% of compositions with a strict analogue. Needs analogue lookup plus out-of-fold training residuals at serving | **The increment is real but small, and E1a intervals are invalid for A1 points.** Serving A1 would mean either showing intervals that do not belong to the served point or serving no confirmed interval. A1 is kept as an option for a future, separately authorised A1-compatible uncertainty study. Its benefit is largest for gaps above 3 eV (−0.039 eV) |
| vs E1b | Promoted but not material. Worse than E1a everywhere (+0.068 eV overall, post hoc) and about 4× the training cost | Not recommended |
| Generalisation | Farthest-tertile gain −0.050 eV. No subgroup worse than O0. Historical anchor −18.5% vs O0. Element holdouts (§9, descriptive, one repeat): gains with O, Se, Cu and Ga held out, but **worse than O0 with S held out (+0.024 eV)** | Supports E1a within distribution. No claim of robustness to unseen elements |
| Uncertainty | U4: near-nominal positive (0.912) and window (0.893) coverage, 23% narrower overall. Simple: two conformal quantiles, split at a 0.1 eV predicted gap | U4 over U2 (positives and window undercovered) and U0 (positives 0.869). Wide gaps remain undercovered |
| Screening | Higher precision and enrichment than O0 at K = 50 (descriptive) | Consistent |
| Complexity and inference | Composition-only (no structure). D2 = the Magpie-safe set plus six matminer composition featurisers. Two LightGBM models and two conformal quantiles. No analogue database needed | Simple. Inference latency was not measured |

## 9. Secondary evaluations (descriptive; promoted candidates only)

The secondary analyses run only on promoted candidates and O0. They are never used for selection or tuning.

* **Historical anchor:** the original fold-0 roles, run once. That test was consumed in M5, so this is not independent validation.
* **Element holdouts:** O, S, Se, Cu and Ga are removed from all inner roles. Scoring is on E outer-test compositions containing the element, in repeat 0.

**Scope deviation (researcher-approved, 7 December 2026, before any secondary outcome was scored).** The element holdouts run A1-E1a, E1a, F1-D3, F1-D2 and O0, and **omit E1b**:

* Including E1b would have taken about 20 h of laptop compute against about 4–5 h without it.
* E1b is promoted but not material, and is not a serving candidate.
* The historical anchor includes all five promoted candidates.
* A partial E1b-inclusive holdout unit was set aside unscored in the ignored local folder, not deleted.

**Integrity.**

* All 136 secondary checkpoints were hashed into `receipt_seal_secondary.json` before scoring, and that receipt was committed and pushed (commit `58797bb`).
* The 136 checkpoints are 11 for the anchor and 125 for the 25 holdout units.
* `scripts/m10b_stage_b_secondary.py score` verifies every hash before it reads a prediction.
* The refit O0 on the anchor reproduces the historical M5 values exactly:
  * MAE 0.4757 eV;
  * O0-predicted-window MAE 0.7155 eV;
  * O0-U0 90% coverage 0.9066 overall and 0.8396 in the window;
  * mean width 2.078 eV.
* Source: `results/milestone10b/stage_b/secondary_results.csv`.

### 9.1 Historical anchor

The anchor uses 921 test compositions, all unique, so the record and composition-balanced MAE are identical. The window is the O0-predicted [0.8, 2.5] eV, 318 records. This test was consumed in M5, so the anchor is a consistency check, not new evidence.

| Pipeline | MAE (eV) | Window MAE (eV) | MAE vs O0 |
|---|---:|---:|---:|
| O0 | 0.4757 | 0.7155 | — |
| O0-S | 0.4613 | 0.6989 | −3.0% |
| F1-D3 | 0.3921 | 0.5708 | −17.6% |
| F1-D2 | 0.3889 | 0.5571 | −18.2% |
| **E1a** | **0.3875** | 0.5597 | **−18.5%** |
| A1-E1a | 0.3884 | 0.5577 | −18.4% |
| E1b | 0.4487 | 0.6565 | −5.7% |

* The ordering is consistent with the confirmation pool.
* The four D2-based pipelines improve on O0 by 17–19% overall and 20–22% in the window. They are within about 0.005 eV of each other overall.
* E1b remains clearly weaker.
* The confirmation-pool advantage of A1-E1a over E1a (−0.005 eV) does **not** appear here: A1-E1a is +0.0009 eV. No anchor uncertainty interval is computed, and with one 921-composition test set this difference is not interpretable.

90% intervals (record-level; window = O0-predicted window):

| Interval | Coverage | Width (eV) | Window coverage | Window width (eV) |
|---|---:|---:|---:|---:|
| O0-U0 (Version 1) | 0.907 | 2.078 | 0.840 | 2.648 |
| E1a-U0 | 0.906 | 1.618 | 0.868 | 2.001 |
| E1a-U2 | 0.900 | 1.519 | 0.868 | 2.153 |
| **E1a-U4** | 0.903 | 1.564 | **0.909** | 2.449 |

* **E1a-U4 versus Version 1:** E1a-U4 keeps nominal overall coverage at 25% lower mean width than O0-U0. It raises window coverage from 0.840 to 0.909, with narrower window intervals than O0-U0.
* **Window width within E1a:** U4 is wider in the window than U0 or U2. U4 spends width where the error is.
* **Other levels:**
  * At 80%, E1a-U4 window coverage is 0.818 against 0.635 for O0-U0.
  * At 95%, E1a-U4 undercovers slightly: 0.940 overall and in the window, against a nominal 0.95. U0 and U2 cover 0.953 and 0.950.
* These intervals are calibrated for E1a. They are not intervals for A1-E1a predictions.

### 9.2 Element holdouts (repeat 0)

Each element is removed from every inner role and scored on the E outer-test compositions that contain it. Errors are composition-balanced. All five elements have at least 143 compositions, so none is suppressed. Only point predictions were scored here; holdout intervals were not part of the secondary scoring.

| Held-out element (compositions) | O0 MAE | O0-S | F1-D3 | F1-D2 | E1a | A1-E1a |
|---|---:|---:|---:|---:|---:|---:|
| O (391) | 1.548 | −0.007 | −0.273 | **−0.303** | −0.289 | −0.292 |
| S (243) | 0.827 | **−0.005** | +0.044 | +0.012 | +0.024 | +0.006 |
| Se (245) | 0.625 | −0.018 | −0.072 | −0.063 | −0.073 | **−0.082** |
| Cu (143) | 0.680 | −0.003 | −0.040 | −0.033 | −0.042 | **−0.044** |
| Ga (157) | 0.358 | −0.001 | −0.020 | −0.013 | −0.022 | **−0.036** |

The O0 column is in eV. The other columns are differences from O0 in eV; negative is better.

* **Element shift costs every model a lot.** Removing oxygen roughly triples the error for all pipelines: O0 has 1.55 eV on held-out oxides against 0.46 eV in the confirmation pool. The D2 pipelines remain far better than O0 there, at about −0.29 eV, but still give errors above 1.2 eV. No candidate makes element extrapolation reliable.
* **Sulfur is a deterioration, reported rather than hidden.**
  * With S held out, every D2-based pipeline is worse than O0: E1a by +0.024 eV and F1-D3 by +0.044 eV.
  * Only O0-S is marginally better.
  * The D2 descriptor gains seen within distribution do not transfer when sulfur chemistry is absent from training.
* **Se, Cu and Ga.** The D2 pipelines improve on O0 by 0.01–0.08 eV, and A1-E1a is best in all three. The analogue correction can only use strict same-group anchors from inner fit, so this is plausible, but it is a single repeat with no uncertainty interval.
* **E1b** was not run in the holdouts (scope deviation above).
* **Status.** These results are descriptive. They do not change any promotion decision or the serving recommendation in §8. They were not used to retune anything. They show that the recommended model's advantage is a within-distribution, chemical-system-grouped result and should not be presented as robustness to unseen elements.

## 10. Computational cost

Mean process seconds per unit (`unit_selections_and_cost.csv`). These were measured with two concurrent workers and heavy swap, so they are upper bounds on single-job cost.

| Candidate | Training steps per unit | Mean minutes per unit | Total over 15 units |
|---|---|---:|---:|
| O0 | XGBoost, fixed parameters | 0.1 | 0.04 h |
| F1-D3 / F1-D2 | 40-trial LightGBM search each | 3.6 / 3.4 | 0.9 / 0.8 h |
| E1a (and A1-E1a, U0/U2/U4) | Both F1 searches + intervals + A1 OOF | 9.1 | 2.3 h |
| Z1 | Classifier + positive regressor searches | 4.5 | 1.1 h |
| E1b | Five expert searches (CatBoost 20 min) + cross-fitted stack | 36.8 | 9.2 h |

## 11. Deployment feasibility (concise)

* **Feasible:**
  * Composition-only inputs.
  * Gradient-boosted trees.
  * Deterministic seeds.
  * Two conformal quantiles.
  * Training of the order of minutes on a laptop.
* **Additional work needed before any deployment, which requires separate authorisation:**
  1. A final fit of F1-D3, F1-D2 and U4 under a frozen protocol on the deployment roles. The 15 Stage B fold models are evaluation models, not a serving bundle.
  2. Serving-time D2 featurisation (matminer composition featurisers) and a LightGBM runtime or native export, since Version 1 serves XGBoost UBJ.
  3. Parity tests against the research pipeline.
  4. Labelling of zero-gap predictions as "predicted reported-zero label", not "metal".
  5. Explicit communication of the wide-gap (> 3 eV) underprediction and undercoverage.
* **Unchanged:** Version 1 remains the serving model until the researcher decides otherwise.

## 12. Limitations

* **Not external validation.** E re-partitions previously inspected and consumed data. A truly independent external experimental test remains future work, paused under M8E.
* **Stage A choices were adaptive.** Stage B confirms the finalists against O0. The post hoc comparisons between finalists are descriptive.
* **Wide gaps.** Gaps above 3 eV are underpredicted by about 0.86 eV, and every interval procedure undercovers them (0.64–0.84).
* **Reported-window compositions.** For compositions with reported gaps in 0.8–2.5 eV, E1a's gain is −0.021 eV and not demonstrated. The large window gains are on the *predicted* window, which mixes in mispredicted zeros and wide gaps.
* **Zero labels.** Zero is a reported label, and some may reflect measurement or curation rather than metallic behaviour.
* **Composition only.** Polymorphs share one prediction.
* **Exchangeability.** Coverage is marginal under exchangeability, with no guarantee under chemistry shift.
* **Element shift.** Element holdouts are descriptive, single-repeat and point-only. Held-out oxygen gives errors above 1.2 eV for every pipeline. With sulfur held out, the D2-based pipelines are worse than O0. E1b was not run in the holdouts (researcher-approved cost deviation).
* **Distance tertiles.** These are not a monotone difficulty measure in this dataset.
* **Timings.** Timings were measured under contention, and serving latency was not measured.

## 13. Reproduction

```bash
export DYLD_FALLBACK_LIBRARY_PATH=$PWD/.cache/openmp/libomp/23.1.6/lib PYTHONPATH=src
.venv-m10b/bin/python scripts/m10b_stage_b.py verify
.venv-m10b/bin/python scripts/m10b_stage_b.py run --phase core --units 0,...,14   # then --phase e1b
.venv-m10b/bin/python scripts/m10b_stage_b.py seal
.venv-m10b/bin/python scripts/m10b_stage_b_report.py
.venv-m10b/bin/python scripts/m10b_stage_b_supplement.py
.venv-m10b/bin/python scripts/m10b_stage_b.py anchor  --candidates A1_E1a_mean,E1a_mean,F1_lgbm_D3,F1_lgbm_D2,E1b_stack
.venv-m10b/bin/python scripts/m10b_stage_b.py holdout --candidates A1_E1a_mean,E1a_mean,F1_lgbm_D3,F1_lgbm_D2
.venv-m10b/bin/python scripts/m10b_stage_b_secondary.py seal && .venv-m10b/bin/python scripts/m10b_stage_b_secondary.py score
```

Hash receipts: `receipt_verify.json`, `receipt_dryrun.json`, `receipt_seal.json`, `receipt_seal_secondary.json` and `report_manifest.json`. They record input, code, config and output hashes.
