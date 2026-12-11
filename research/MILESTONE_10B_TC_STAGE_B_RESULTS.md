# M10B-Tc Stage B: confirmation results (critical temperature)

8 December 2026.

* Branch: `claude/m10b-predictive-science`.
* Authorised by the researcher's approval of the Tc Stage A delivery `78204f4`.
* Protocol: [M10B_TC_PROTOCOL_AMENDMENT.md](M10B_TC_PROTOCOL_AMENDMENT.md), including erratum E1.
* Freeze: [M10B_TC_STAGE_B_FREEZE.md](M10B_TC_STAGE_B_FREEZE.md).
* Execution specification: [M10B_TC_STAGE_B_EXECUTION_SPEC.md](M10B_TC_STAGE_B_EXECUTION_SPEC.md).
* Aggregate outputs: `results/milestone10b/tc/stage_b/`.

**What the model is.** It predicts the **conditional** critical temperature of a composition already reported as a superconductor. It does not detect superconductivity. Its intervals target the **composition-median** reported Tc, not individual measurements.

**What was not changed.** Every Version 1 model, artifact and historical result, and all band-gap work, is unchanged. No serving model, website, Research section or manuscript was changed. No neural model, family holdout, external validation or descriptor work was started.

## 1. Summary

1. **All four point finalists improve on the Version 1 Tc model in Stage B.**
   * The improvement is 1.0–1.34 K in composition-median MAE (8–11%) and 0.92–1.24 K in measurement-weighted MAE.
   * Every finalist passes Holm and every one is material.
2. **Only LightGBM-D3 passes every frozen non-inferiority test, so it is the only promoted candidate.**
   * E1-Tc, LightGBM-D2 and XGBoost-D2 fail exactly one test: Fe-based compositions (252).
   * They improve there by point estimate, but their 95% upper bounds (+0.64, +0.70, +1.01 K) exceed the +0.45 K margin. This is a **power** failure, not demonstrated harm. The frozen rule is applied unchanged.
3. **LightGBM-D3 result:**
   * composition-median MAE 12.09 → **10.76 K**, Δ −1.34 K [−1.82, −0.82] (−11.1%), with Holm-adjusted upper bound −0.73 K;
   * measurement-weighted MAE 11.51 → **10.28 K** (−10.7%);
   * R² 0.71 → 0.77; better than O0-Tc in 14 of 15 units.
4. **Both U2 interval finalists pass acceptance, but neither beats the reference on width.**
   * E1-Tc-U2 has coverage 0.917, every Tc bin ≥ 0.878, and mean width 54.7 K against the reference's 56.6 K. The width difference is −1.9 K [−6.8, +2.9].
   * The O0-Tc-U0 reference itself **fails** acceptance: it covers Tc ≥ 100 K only 0.689 of the time.
   * U2 therefore qualifies as a candidate **first** Tc interval procedure, not as an improvement. It is narrower at low Tc (about 20 K against 43 K) and wider at high Tc (about 100 K against 68 K).
5. **Recommendation under the frozen serving rule (§8): LightGBM-D3 as the Version 2 Tc point model. No confirmed interval procedure is compatible with it.**
   * The interval finalists were calibrated on E1-Tc and LightGBM-D2.
   * Presenting their intervals around LightGBM-D3 points would break the frozen rule that an interval is presented only with the point pipeline it was calibrated on.
6. **Caveat that limits the strength of the finding.** FR-Tc, the Version 1 fractions-only baseline, was a descriptive reference and not a finalist.
   * It improved on O0-Tc by −1.37 K in Stage B, and **no finalist is distinguishable from it** (post hoc; LightGBM-D3 − FR-Tc = +0.03 K [−0.58, +0.64]).
   * In Stage B's small-data regime (about 1,550 training compositions), the confirmed gain over Version 1 comes mostly from elemental-fraction information. The added value of tuning and of the extra descriptors is not demonstrated at this scale.
   * The only larger-scale evidence is Stage A (about 6,300 compositions, exploratory), where LightGBM-D3 led FR-Tc by about 0.6 K in point estimate.
7. **High-Tc underprediction persists.**
   * At Tc ≥ 77 K, LightGBM-D3's bias is −14.0 K, against −17.8 K for O0-Tc.
   * At Tc ≥ 100 K it is −15.8 K, against −22.8 K.
   * About a third of compositions at Tc ≥ 77 K are underpredicted by more than 20 K.

## 2. Integrity and execution

| Item | Result |
|---|---|
| Pre-execution gate (`receipt_verify.json`) | All checks pass, with no Tc value read. Hashes match the freeze; the manifest regenerates from identities; every Stage B role is within the confirmation pool; systems are whole; outer folds partition the 3,033 compositions in each repeat; lineage is complete (4,395 measurements) |
| Protocol erratum E1 | The inaccurate band-gap comparison is corrected by an appended erratum. The frozen text is byte-identical (prefix `7907c1cd…` verified by the runner) |
| Stage A tie-rule interpretation | Retained. Finalist membership is unchanged and verified against `gate_decision.json` |
| Stage A reproduction dry run (`receipt_dryrun.json`) | **Exact.** Every prediction, selected configuration, D3 column set and interval bound matches the Stage A fold-0 checkpoints to 0.0 K, with outer-test labels masked to NaN |
| Execution freeze | `7520885`: runner, scorer, configuration and execution specification committed and pushed before any Stage B fit |
| Information boundary | Each unit received a masked copy (outer-test labels NaN, outer-test measurements removed). The runner refuses unmasked data. Outer tests were only predicted |
| Seal (`receipt_seal.json`) | 135 checkpoints (15 units × 9 steps), all complete, committed and pushed in `2adb875` **before** scoring. The scorer verified that the seal was committed at HEAD and re-hashed every checkpoint before reading outcomes |
| Outcome-driven changes | None. No rerun, configuration change or criterion change. The one post hoc analysis (§6) is labelled and changes no decision |
| Compute | 3.37 compute-hours summed over steps; per worker 1.73 h and 1.64 h, within the 3 h cap. Wall clock was 3 h 08 min (17:40–20:48), on battery with Low Power Mode on. Summed step time is below wall clock, which is consistent with system sleep: the per-worker meter uses process step timers that do not count sleep, as in band-gap Stage B. Local storage 10 MB (cap 1 GiB) |

**Geometry (erratum E1).** Tc Stage B trains only within the confirmation pool. Each unit has 1,481–1,596 inner-fit compositions, 347–440 selection, 470–599 calibration and 606–607 outer test (133–135 systems).

* Absolute errors here, about 10.8 K, are higher than Stage A's, about 8.1 K at about 6,300 training compositions.
* They are **not** estimates of a serving model trained on all 15,164 compositions.
* The comparison against O0-Tc is paired and fair.

The confirmation pool is the consumed Version 1 Tc test. This is a pre-registered **internal** confirmation on previously examined data, not independent validation.

## 3. Point promotion (frozen amendment §8)

Repeat-averaged, with a paired chemical-system block bootstrap over 672 systems (B = 2,000, seed 20261214). Holm runs over the four finalists, one-sided α = 0.025 (`promotion_point.csv`, `paired_vs_O0.csv`).

| Candidate | MAE (K) | Δ vs O0-Tc (K) [95% CI] | Rel. | Holm upper | Measurement-weighted Δ (rel.) | Non-inferior | Promoted | Material |
|---|---:|---|---:|---:|---|---|---|---|
| O0-Tc (Version 1) | 12.09 | — | — | — | — (11.51 K) | — | reference | — |
| **LightGBM-D3** | **10.76** | **−1.34 [−1.82, −0.82]** | −11.1% | −0.73 | −1.24 (−10.7%) | **all 7** | **yes** | yes |
| E1-Tc | 10.81 | −1.28 [−1.81, −0.74] | −10.6% | −0.66 | −1.19 (−10.3%) | 6 of 7 (Fe fails) | no | yes |
| LightGBM-D2 | 10.85 | −1.24 [−1.73, −0.74] | −10.3% | −0.68 | −1.13 (−9.8%) | 6 of 7 (Fe fails) | no | yes |
| XGBoost-D2 | 11.10 | −1.00 [−1.55, −0.43] | −8.2% | −0.43 | −0.92 (−8.0%) | 6 of 7 (Fe fails) | no | yes |
| *FR-Tc (descriptive)* | *10.72* | *−1.37 [−2.33, −0.50]* | *−11.3%* | — | *−1.25 (−10.9%)* | not tested | not a finalist | — |

**Non-inferiority.** Each entry is Δ in K, with the 95% upper bound in brackets. The margin is +5% of O0-Tc's MAE in that population.

| Population (n per repeat) | Margin | LightGBM-D3 | E1-Tc | LightGBM-D2 | XGBoost-D2 |
|---|---:|---|---|---|---|
| Measurement-weighted, all (4,395 measurements) | 0.58 | −1.24 (−0.70) ✓ | −1.19 (−0.63) ✓ | −1.13 (−0.62) ✓ | −0.92 (−0.29) ✓ |
| Tc < 10 K (1,054) | 0.30 | −0.88 (−0.45) ✓ | −1.12 (−0.70) ✓ | −1.06 (−0.62) ✓ | −1.03 (−0.60) ✓ |
| Tc ≥ 77 K (535) | 0.96 | −3.00 (−1.24) ✓ | −3.29 (−1.13) ✓ | −3.35 (−1.16) ✓ | −2.74 (−0.50) ✓ |
| Cu∧O (1,539) | 0.92 | −2.04 (−1.21) ✓ | −1.86 (−1.05) ✓ | −1.82 (−1.00) ✓ | −1.47 (−0.55) ✓ |
| **Fe∧(pnictogen\|chalcogen) (252)** | **0.45** | −0.39 (**+0.28**) ✓ | −0.28 (**+0.64**) ✗ | −0.07 (**+0.70**) ✗ | −0.03 (**+1.01**) ✗ |
| Other (1,242) | 0.25 | −0.66 (−0.13) ✓ | −0.77 (−0.10) ✓ | −0.76 (−0.10) ✓ | −0.60 (+0.10) ✓ |
| Farthest distance tertile (about a third) | 0.45 | −1.39 (−0.75) ✓ | −1.39 (−0.76) ✓ | −1.19 (−0.53) ✓ | −1.29 (−0.66) ✓ |

**Differences among the finalists** (post hoc, descriptive, `posthoc_pairs.csv`):

* LightGBM-D3 − LightGBM-D2 = −0.10 K [−0.34, +0.15].
* E1-Tc − LightGBM-D2 = −0.05 [−0.18, +0.10].
* E1-Tc − LightGBM-D3 = +0.05 [−0.18, +0.29].
* XGBoost-D2 is worse than LightGBM-D3: +0.34 [+0.05, +0.63].

The three LightGBM-based finalists are statistically indistinguishable. LightGBM-D3 is promoted because only it clears the Fe non-inferiority bound, not because it is shown to be the most accurate.

## 4. Accuracy by population

Composition-median MAE in K, repeat-averaged (`point_metrics.csv`). Populations with fewer than 30 compositions per repeat are suppressed; none were.

| Population (n) | O0-Tc | FR-Tc | LightGBM-D3 | LightGBM-D2 | E1-Tc | XGBoost-D2 | Noise floor* |
|---|---:|---:|---:|---:|---:|---:|---:|
| All (3,033) | 12.09 | 10.72 | 10.76 | 10.85 | 10.81 | 11.10 | 1.37 |
| Tc 0–10 K (1,054) | 6.02 | 5.14 | 5.14 | 4.96 | 4.91 | 4.99 | 0.47 |
| Tc 10–30 K (683) | 12.42 | 11.23 | 10.84 | 11.04 | 10.88 | 11.08 | 1.34 |
| Tc 30–60 K (520) | 15.79 | 15.60 | 15.32 | 16.22 | 16.26 | 16.69 | 1.66 |
| Tc 60–100 K (670) | 16.48 | 13.81 | 14.63 | 14.57 | 14.73 | 15.33 | 2.49 |
| Tc ≥ 100 K (106) | 24.38 | 19.55 | 19.14 | 18.38 | 17.47 | 17.71 | 1.90 |
| Cu∧O (1,539) | 18.33 | 15.85 | 16.29 | 16.51 | 16.47 | 16.85 | 2.20 |
| Fe∧(pnictogen\|chalcogen) (252) | 9.03 | 9.31 | 8.65 | 8.97 | 8.76 | 9.01 | 0.57 |
| Other (1,242) | 4.99 | 4.65 | 4.33 | 4.23 | 4.21 | 4.39 | 0.47 |
| Nearest distance tertile | 12.49 | 10.72 | 11.46 | 11.24 | 11.37 | 11.80 | 2.03 |
| Farthest distance tertile | 8.91 | 7.91 | 7.52 | 7.73 | 7.52 | 7.62 | 0.38 |
| Repeated compositions (534) | 10.39 | 8.96 | 8.83 | 9.16 | 8.91 | 9.04 | 3.18 |

\*The noise floor is the measurement-level MAE of a perfect median predictor (`noise_floor.csv`). Repeated reports of one composition differ from their median by 3.18 K on average: 6.1 K at Tc ≥ 77 K, and 47% of repeated Cu∧O compositions span more than 10 K. The confirmation-pool floor (1.37 K over all measurements) is far below every model's error. Prediction error, not measurement scatter, dominates.

**Overall metrics** (repeat mean; range over repeats in brackets):

| Pipeline | MAE (K) | RMSE (K) | Bias (K) | R² | Measurement-weighted MAE (K) | Composition-balanced measurement MAE (K) |
|---|---|---:|---:|---:|---:|---:|
| O0-Tc | 12.09 (11.79–12.33) | 18.24 | +1.09 | 0.71 | 11.51 | 12.19 |
| LightGBM-D3 | 10.76 (10.34–11.10) | 16.33 | +0.91 | 0.77 | 10.28 | 10.86 |
| E1-Tc | 10.81 (10.55–11.07) | 16.60 | +0.91 | 0.76 | 10.33 | 10.91 |
| LightGBM-D2 | 10.85 (10.54–11.06) | 16.71 | +1.02 | 0.76 | 10.38 | 10.94 |
| XGBoost-D2 | 11.10 (10.93–11.42) | 17.03 | +0.80 | 0.75 | 10.59 | 11.20 |
| FR-Tc | 10.72 (10.68–10.76) | 16.60 | +1.18 | 0.76 | 10.26 | 10.83 |

**Where the finalists do not help.** At 30–60 K, LightGBM-D2, E1-Tc and XGBoost-D2 are worse than O0-Tc by point estimate (+0.43, +0.47 and +0.89 K). LightGBM-D3 is −0.47 K. This range is not a frozen non-inferiority population, so it is reported descriptively.

**Chemical-system generalisation.** Every composition is scored by a model that never saw its chemical system. On the farthest fraction-distance tertile, LightGBM-D3 improves by −1.39 K (upper bound −0.75). As in band-gap Stage B, the farthest tertile has *lower* absolute error than the nearest. It also has a much lower repeated-measurement noise floor (0.38 K against 2.03 K), which suggests a different chemistry and Tc mix. Distance is therefore not a monotone difficulty measure here.

## 5. Repeat and fold stability

| Repeat | O0-Tc MAE (K) | LightGBM-D3 Δ | E1-Tc Δ | LightGBM-D2 Δ | XGBoost-D2 Δ | FR-Tc Δ |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 12.33 | −1.51 | −1.53 | −1.37 | −1.39 | −1.57 |
| 1 | 12.16 | −1.05 | −1.09 | −1.10 | −0.74 | −1.43 |
| 2 | 11.79 | −1.45 | −1.24 | −1.25 | −0.86 | −1.11 |

**Per unit** (15 units, `stability_by_unit.csv`, Figure 4):

* E1-Tc and LightGBM-D2 beat O0-Tc in all 15 units (Δ from −2.63 to −0.32 K, and from −2.27 to −0.60 K).
* LightGBM-D3 beats O0-Tc in 14 units (−2.46 to +0.21 K).
* XGBoost-D2 beats O0-Tc in 13 units (−3.06 to +0.11 K).

**Selected configurations** (`selected_params.csv`). The selected configuration varies by unit; this is the same instability seen in Stage A. LightGBM-D3 chose a raw target in 12 of 15 units, with the L2 objective 8 times, L1 6 times and Huber once.

## 6. FR-Tc: post hoc comparison (descriptive)

Each finalist minus FR-Tc, composition-median, in K with 95% CI (`posthoc_vs_FR.csv`; `scripts/m10b_tc_stage_b_supplement.py`). These were written after the frozen scorer ran, with no multiplicity control and no change to any decision.

| Population | LightGBM-D3 | E1-Tc | LightGBM-D2 | XGBoost-D2 |
|---|---|---|---|---|
| All | +0.03 [−0.58, +0.64] | +0.09 [−0.55, +0.74] | +0.13 [−0.53, +0.80] | +0.37 [−0.26, +1.00] |
| Tc ≥ 77 K | +0.69 [−0.89, +2.34] | +0.40 [−1.38, +2.18] | +0.34 [−1.31, +1.91] | +0.95 [−1.02, +3.01] |
| Cu∧O | +0.44 [−0.72, +1.46] | +0.61 [−0.52, +1.66] | +0.65 [−0.55, +1.81] | +1.00 [−0.04, +1.97] |
| Fe-based | −0.66 [−1.66, +0.41] | −0.55 [−1.63, +0.64] | −0.34 [−1.33, +0.77] | −0.30 [−1.44, +0.95] |
| Other | −0.33 [−0.78, +0.15] | −0.44 [−0.93, +0.15] | −0.42 [−0.90, +0.12] | −0.26 [−0.81, +0.38] |

**Interpretation:**

* At about 1,550 training compositions, the Version 1 XGBoost on elemental fractions alone matches every tuned finalist.
* The finalists' confirmed advantage over O0-Tc is therefore largely an advantage of **fraction information over Magpie statistics alone**. Stage A had already attributed about 0.7 K to adding fractions.
* At Stage A's larger scale, FR-Tc improved on O0-Tc by only −0.31 K, while the finalists improved by −0.93 to −1.09 K. Tuning and the extra descriptors may matter more with more data, but Stage B neither confirms nor refutes that.
* FR-Tc cannot be promoted, because it was not a frozen finalist.

## 7. Uncertainty (nominal 90% primary; 80% and 95% in `intervals.csv`)

**Estimand.** The composition-median Tc. Coverage of individual reported measurements is shown separately and descriptively. Marginal coverage assumes exchangeability; subgroup coverage is empirical, with no conditional guarantee.

**Interval finalists against the reference** (`promotion_interval.csv`):

| Procedure | Coverage (repeat range) | Min Tc-bin coverage | Mean / median width (K) | Interval score (K) | Width Δ vs O0-U0 [95% CI] | Accepted | Beats reference | Material |
|---|---|---|---|---:|---|---|---|---|
| O0-Tc-U0 (reference) | 0.908 (0.88–0.93) | **0.689** (≥ 100 K) | 56.6 / 56.6 | 77.9 | — | **no** | — | — |
| **E1-Tc-U2** | 0.917 (0.91–0.93) | 0.878 (30–60 K) | 54.7 / 46.4 | 69.4 | −1.87 [−6.83, +2.95] | **yes** | no | no |
| **LightGBM-D2-U2** | 0.910 (0.91–0.91) | 0.883 (30–60 K) | 54.8 / 47.4 | 69.5 | −1.76 [−6.63, +2.93] | **yes** | no | no |

* **Neither finalist beats the reference.** Each is within 1.5 points of its coverage, but the width interval includes zero.
* **Materiality, high-Tc route.** U2 raises Tc ≥ 77 K coverage by about +0.10 [+0.05, +0.16]. But it does so with high-Tc intervals about 20 K wider. The frozen rule requires no wider high-Tc intervals, so this route also fails.

**90% coverage and width by population:**

| Population | O0-Tc-U0 | E1-Tc-U2 | LightGBM-D2-U2 |
|---|---|---|---|
| Tc 0–10 K | 0.961 / 42.9 K | 0.926 / 19.7 K | 0.914 / 19.8 K |
| Tc 10–30 K | 0.890 / 56.7 | 0.921 / 52.0 | 0.908 / 52.2 |
| Tc 30–60 K | 0.893 / 65.9 | 0.878 / 78.8 | 0.883 / 78.6 |
| Tc 60–100 K | 0.889 / 68.8 | 0.936 / 85.9 | 0.929 / 86.9 |
| Tc ≥ 100 K | **0.689** / 67.8 | 0.890 / 104.3 | 0.887 / 100.1 |
| Cu∧O | 0.838 / 67.4 | 0.906 / 83.7 | 0.901 / 84.0 |
| Fe-based | 0.988 / 57.0 | 0.885 / 47.7 | 0.901 / 48.0 |
| Other | 0.978 / 43.0 | 0.938 / 20.1 | 0.923 / 20.0 |
| Farthest distance tertile | 0.936 / 47.8 | 0.919 / 34.5 | 0.904 / 33.8 |
| Individual measurements (all) | 0.919 | 0.916 | 0.908 |

**Reading.** The constant reference spends width uniformly, so it over-covers low-Tc and Fe or "other" chemistries and under-covers high-Tc cuprates. U2 reallocates width to where the errors are. Its intervals are honest about high-Tc uncertainty (about 100 K wide at Tc ≥ 100 K), which shows how weakly composition alone determines Tc in that regime.

**Descriptive procedures** (not inference targets):

* **CQR (U3)** is narrower (45 K) but covers Tc ≥ 100 K only 0.60, and fails acceptance.
* **Constant intervals on the tuned models** fail the bin floor (Tc ≥ 100 K: 0.78–0.80).
* **O0-Tc-U2** is accepted (0.913 coverage, minimum bin 0.852) but wider (60.2 K).
* **At 80% and 95%,** the U2 procedures cover 0.817–0.826 and 0.954–0.958.

## 8. Recommended Tc serving architecture

**Frozen rule outcome (`decision.json`).** Only LightGBM-D3 is promoted. No interval finalist is attached to LightGBM-D3, so the rule returns **LightGBM-D3 with no confirmed interval**.

**Recommendation: LightGBM-D3 as the Version 2 Tc point model. Serve it without calibrated intervals unless the researcher authorises one of the options below.**

| Consideration | Evidence | Bearing |
|---|---|---|
| Promotion | The only finalist passing every frozen test; material (−11.1% / −10.7%) | Qualifies |
| Against the other finalists | Indistinguishable from LightGBM-D2 (−0.10 [−0.34, +0.15]) and E1-Tc; better than XGBoost-D2 | Not shown to be the most accurate, but the only confirmed one |
| Simplicity | One LightGBM on about 205 columns, filtered from D2. D2 = Magpie-safe + fractions + the 30-column Matminer block shared with band-gap D2. E1-Tc would need two models and does not beat the single models | Simplest confirmed pipeline. D3's smaller column count gives no serving saving, because the full D2 featurisation is still needed |
| Against FR-Tc | Indistinguishable in Stage B. FR-Tc was not a finalist. Stage A favours LightGBM-D3 by about 0.6 K in point estimate (exploratory) | The tuned model's extra value over fractions alone is unconfirmed |
| Intervals | U2 is accepted on E1-Tc and LightGBM-D2 only. Version 1 serves no Tc intervals, and the Version 1 Tc reference (O0-U0) fails acceptance | No confirmed interval is compatible with LightGBM-D3 |
| High-Tc | Bias −14.0 K at Tc ≥ 77 K (Version 1 −17.8 K) | Improved but unresolved. Needs a user-facing warning |
| Cost | Per Stage B unit: a 40-configuration search in about 230 s; selected fit about 9 s; prediction about 0.08 s per 1,000 compositions (sklearn wrapper; featurisation excluded and not timed); pickled model about 4.6 MB. Version 1: fit 1.6 s, 0.7 MB | Negligible at serving scale |

**Options for the researcher on Tc intervals.** These are decisions to authorise, not something to presume:

* **(a) Recommended under the frozen rules.** Serve LightGBM-D3 points with no calibrated Tc interval, as in Version 1. If the Version 1 predicted-error-scale display is kept, label it as not a calibrated interval.
* **(b) Separately authorised interval study.** Construct LightGBM-D3-U2 with the same U2 procedure. The confirmation pool would then have been used again, so any such check is weaker than this confirmation and must be reported that way.
* **(c) Researcher-approved departure from the frozen rule.** Serve LightGBM-D2 with LightGBM-D2-U2.
  * This is the only point and interval pair with an accepted interval.
  * LightGBM-D2 failed promotion only on the Fe-based upper bound (point estimate −0.07 K), and it is indistinguishable from LightGBM-D3.
  * This would be a documented exception, not a confirmed result. I do not recommend it by default.

If the researcher prefers the strictest reading, retaining the Version 1 Tc model is not supported: LightGBM-D3 met every frozen promotion criterion.

## 9. Figures (`results/milestone10b/tc/stage_b/figures/`, PNG and SVG)

1. `fig1_stage_b_delta_vs_O0`: composition-median and measurement-weighted Δ against O0-Tc with 95% CI, with the Stage A estimates marked.
2. `fig2_stage_b_by_tc_range`: MAE and bias by Tc range. The pipelines shown (O0-Tc, LightGBM-D2, E1-Tc) were fixed before outcomes; LightGBM-D3 is in the tables above.
3. `fig3_stage_b_intervals_by_tc_range`: nominal 90% coverage and width by Tc range.
4. `fig4_stage_b_unit_stability`: per-unit Δ for the four finalists.

## 10. Files

* **Code:**
  * `scripts/m10b_tc_stage_b.py` (verify, dryrun, run, seal);
  * `scripts/m10b_tc_stage_b_score.py` (frozen scorer);
  * `scripts/m10b_tc_stage_b_supplement.py` (post hoc, descriptive);
  * `configs/m10b_tc_stage_b.json`;
  * `tests/test_m10b_tc_stage_b.py`.
* **Receipts:**
  * `receipt_verify.json`, `receipt_dryrun.json` and `receipt_seal.json`;
  * `report_manifest.json` (output hashes, seal hash, scorer hash).
* **Tables:**
  * `promotion_point.csv`, `paired_vs_O0.csv`, `point_metrics.csv`;
  * `promotion_interval.csv`, `intervals.csv`;
  * `posthoc_pairs.csv`, `posthoc_vs_FR.csv`;
  * `noise_floor.csv`, `high_tc_underprediction.csv`;
  * `stability_by_unit.csv`, `stability_by_repeat.csv`;
  * `cost.csv`, `search_trials.csv`, `selected_params.csv`;
  * `decision.json`.
* **Kept local and ignored:** record-level predictions, interval bounds, fitted models and logs, in `results/milestone10b/local/tc/stage_b/`.
* **Combined integration assessment:** [M10B_VERSION2_INTEGRATION_FEASIBILITY.md](M10B_VERSION2_INTEGRATION_FEASIBILITY.md).
