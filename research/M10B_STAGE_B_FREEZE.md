# M10B Stage B finalist freeze (prepared, not run)

7 December 2026. This is a dated amendment under protocol §4, written **before any Stage B run**, as the protocol requires.

* Branch: `claude/m10b-predictive-science`.
* Stage A evidence: [MILESTONE_10B_STAGE_A_RESULTS.md](MILESTONE_10B_STAGE_A_RESULTS.md) and `results/milestone10b/stage_a/`.

**Status: prepared for researcher review. Stage B has not been run and is not authorised by this document.** Nothing here changes protocol §§1–3 or §5. The populations, metrics, promotion and non-inferiority criteria, Holm adjustment and the interval rule remain exactly as frozen.

## 1. Gate application (protocol §4)

* **Gate.** Stage A composition-balanced MAE, candidate minus O0, must be ≤ −0.010 eV, with the 90% paired chemical-system bootstrap upper bound < 0. The bootstrap uses 2,000 replicates with seed 20261214 over the pooled Stage A outer tests (2,929 records / 2,372 systems).
* **Result.** 13 gate-eligible pipelines pass.
* **Cap.** At most 6 point finalists, chosen by the largest improvement, with simpler pipelines preferred on ties within 0.005 eV.
  * The 6th and 7th ranked pipelines are E1b (−0.0310) and T2 LightGBM D0 (−0.0257). They differ by 0.0053 eV, which is not a tie, so E1b takes the last place.
  * The first two places (A1 −0.1060 and E1a −0.1027) are within 0.005 eV of each other, but both are inside the cap, so the tie rule does not exclude either.

### Point finalists

| # | Finalist | Stage A Δ vs O0 (eV) | 95% CI | 90% upper |
|---|---|---:|---|---:|
| P1 | **A1-E1a**: E1a with strict analogue correction, α re-selected on inner selection | −0.1060 | [−0.1286, −0.0842] | −0.0868 |
| P2 | **E1a**: equal-weight mean of F1-D3 and F1-D2 | −0.1027 | [−0.1248, −0.0805] | −0.0835 |
| P3 | **F1-D3**: tuned LightGBM on D2 after the inner-fit correlation filter | −0.0988 | [−0.1211, −0.0770] | −0.0808 |
| P4 | **F1-D2**: tuned LightGBM on D2 | −0.0972 | [−0.1225, −0.0728] | −0.0769 |
| P5 | **Z1**: LightGBM hurdle on D0 (hard τ) | −0.0623 | [−0.0929, −0.0338] | −0.0382 |
| P6 | **E1b**: cross-fitted simplex-weighted stack on D0 | −0.0310 | [−0.0453, −0.0169] | −0.0193 |

**A1 retention rule (protocol §6).** On strict-eligible compositions (n = 454, 394 systems), A1 changes MAE by −0.0210 eV relative to E1a (95% CI [−0.0395, −0.0027]; 90% upper −0.0054). It makes no full-pool harm: the full-pool Δ is −0.0033 [−0.0063, −0.0003], and compositions that are not strict-eligible are unchanged by construction. A1 is therefore retained.

**Gate-ineligible.** These are reported in the Stage A results but are not finalists:

* the Z1 soft p·μ combination: it was not selected on inner selection, so it is reported only, as §3.6 of the amendment requires;
* the F1 descriptor ablations: exploratory sensitivity analyses.

### Interval finalists

Cap: at most 3. The interval rule was applied at Stage A on the pooled outer tests, as a preview of §5:

* coverage ≥ 0.89 and within 1.5 points of O0-U0;
* width paired 95% upper bound < 0;
* fixed-window coverage drop ≤ 2 points.

Five procedures pass. The three with the largest width reductions are frozen; the next is 0.059 eV behind, which is not a tie.

| # | Procedure | Coverage | O0-U0 coverage | Mean width Δ (eV) | 95% CI | Fixed-window coverage Δ |
|---|---|---:|---:|---:|---|---:|
| I1 | **U4 Mondrian (predicted < 0.1 eV vs ≥ 0.1 eV) on E1a** | 0.896 | 0.883 | −0.394 | [−0.428, −0.357] | +0.090 |
| I2 | **U2 learned residual scale on E1a** | 0.894 | 0.883 | −0.388 | [−0.448, −0.326] | +0.052 |
| I3 | **U0 constant split conformal on E1a** | 0.897 | 0.883 | −0.300 | [−0.313, −0.289] | +0.048 |

These pass the rule but fall outside the cap:

* O0-U1 (Δ width −0.241);
* O0-U4 (−0.049).

These fail the rule. The rule is not relaxed for any of them.

* E1a-U1: coverage 0.913 is 3.0 points above O0-U0, outside the ±1.5-point matching band.
* O0-U2: the width CI crosses 0.
* U3 CQR: coverage 0.885 < 0.89.
* U5 zero-inflated sets: coverage 0.959, outside the band, and mean positive-part length +1.27 eV.

## 2. Exact Stage B pipelines

Stage B re-runs each **procedure** inside every Stage B fold. The pool is E, with 5 system-grouped folds × 3 seeds and the frozen inner fit / selection / calibration roles from `configs/m10b_protocol.json`. The Stage A per-fold hyperparameters are evidence only and are not transplanted. O0 is refit unchanged on identical folds.

### Shared pieces

* **Data.**
  * Features: Version 1 Magpie-safe D0 (126 columns).
  * Labels: reported `gap_eV`, with zero kept as a reported label.
  * Weighting: composition-balanced throughout.
  * Point predictions are clipped at 0.
* **Search** (`sa.search`): 40 seeded random configurations from the frozen protocol §6 LightGBM space (`sample_configs("lgbm", …)`), each fitted on inner fit. The winner is the lowest inner-selection composition-balanced MAE; ties go to the lower configuration index. There is no refit after selection.
  * Seed: `20261215 + 1000·fold + 10·family_code + X_code` (+100 for the classifier, +200 for positive-only), with the Stage B fold index taking the place of the Stage A one.
  * Each fit uses 4 threads; O0 and O0-S use 2.
* **D2**: D0 plus the matminer 0.9.3 composition featurisers of amendment §3.4 (30 columns; median imputation with missingness indicators, fitted on inner fit).
* **D3**: D2 after the greedy |r| > 0.98 correlation filter, computed on inner fit only.

### Pipeline specifications

| Finalist | Procedure |
|---|---|
| F1-D2 | `search("lgbm", "D2", …)` |
| F1-D3 | `search("lgbm", "D2", columns = correlation_filter(D2[inner fit], 0.98))` |
| E1a | Prediction-level mean of the F1-D3 and F1-D2 point predictions from the same fold; no refit. |
| A1-E1a | E1a corrected by the strict-anchor OOF residual, with α ∈ {0, 0.25, 0.5, 0.75, 1} selected on inner-selection strict-eligible composition-balanced MAE (see the A1 notes below). |
| Z1 | LightGBM hurdle on D0 (see the Z1 notes below). |
| E1b | Cross-fitted stack on D0 (see the E1b notes below). |

**A1 details.**

* Anchors come from inner fit through Version 1 `select_anchors` (strict kind only).
* Residuals are 5-fold system-grouped OOF residuals of E1a within inner fit (seed 20261205).
* Stage A selected α of 0.25 in three folds and 0 in two.

**Z1 details.**

* Classifier: the binary LightGBM space, selected on inner-selection composition-weighted log loss.
* Positive-only regressor: the LightGBM space plus a raw/log1p target dimension, selected on inner-selection positive MAE.
* Combination: hard τ ∈ {0.30, …, 0.70} or soft p·μ, chosen on inner selection.
* Stage A chose hard in all five folds, with τ = 0.70, 0.60, 0.70, 0.55 and 0.45.

**E1b details.**

* Experts are the per-fold selected xgb, lgbm, cat, et and rf configurations on D0 from their own 40-configuration (et/rf: 12-point grid) searches, plus kNN(10), KRR(RBF, α = 1, γ = 1/126) and MLP(256, 128) on standardised D0.
* Weights are simplex weights minimising MAE on 5-fold system-grouped OOF predictions within inner fit (SLSQP from equal weights, seed 20261205). The experts are then refit on inner fit.
* In Stage A, kNN, KRR, MLP and RF received zero weight in every fold.

### Interval procedures

All are on E1a and calibrated on inner calibration only, with composition-maximum scores, the frozen k-rule, lower bounds clipped at 0 and no rescaling.

| Procedure | Construction |
|---|---|
| U0 | Constant quantile of \|y − ŷ\|. |
| U2 | Score \|y − ŷ\| / max(ŝ, 0.05), where ŝ comes from LightGBM (regression; 31 leaves, learning rate 0.05, 400 trees, min_child_samples 20, seed 20261128) on D1, trained on the absolute residuals of E1a's 5-fold system-grouped OOF predictions within inner fit. |
| U4 | Separate constant quantiles for ŷ < 0.1 eV and ŷ ≥ 0.1 eV. |

Levels are 0.80, 0.90 and 0.95, with 0.90 as the primary level.

### Code and configuration hashes (SHA-256)

These cover the code that produced the Stage A evidence.

| File | SHA-256 |
|---|---|
| `src/bandgap_atlas/m10b_stage_a.py` | `c29331c11cb13180415272de2bf9b24b011b06b032d41fe7d9f87aa0a820e7db` |
| `src/bandgap_atlas/m10b_protocol.py` | `0fd242b2483b9ca5a1d3310bb555d21fc6570f338405a485de13deec8554fef0` |
| `scripts/m10b_stage_a.py` (Tier 1 to uncertainty phases) | `ab41568a7fe9705bc3a4ef019cfeb6aaac1b6fb0b548265d48ae3d57b7294e64` |
| `configs/m10b_stage_a.json` | `156236c7c03c7d9ad4287b37e014c8dffcbe452ee15673e56af1d5ac9d868d0f` |
| `configs/m10b_protocol.json` | `23cdf6c442cf99309b5a8d1f38f968e6c5b9473c15fe554e3a470ee05d281278` |
| Partition manifest (local) | `763ef9e39b110b87ca59403a621d995c3e25e4d8a62a543d9176de4470528acf` |

Notes on the hashes:

* The `ablation` phase was appended to the runner afterwards; it does not touch the finalist code paths. Its receipt records the runner hash at that time.
* The Tier 1 process loaded the runner before a lint-only edit to the uncertainty phase's closure binding; the recorded hash is the post-edit file.
* Environment: `.venv-m10b` (Python 3.11.17, xgboost 3.2.0, lightgbm 4.7.0, catboost 1.2.10, scikit-learn 1.9.1, numpy 2.4.6, pandas 2.3.3).

Before Stage B, a Stage B runner must be written that reuses these engine functions unchanged and records its own hash. It must load E-pool labels only inside Stage B.

## 3. Stage A signals Stage B is likely to test hard

These are observations, not changes to any criterion.

* **Z1 is unlikely to pass Stage B non-inferiority.** On Stage A reported positives, it is +0.0985 eV worse than O0 (95% CI [0.056, 0.140]), above the +0.020 eV margin. On > 3 eV it is +0.231 eV worse, and its RMSE is higher (1.116 against 0.944 eV). Its MAE gain comes from predicting exact zeros. It remains a finalist because §4 selects on the gate alone.
* **E1b's** Stage A preview passes non-inferiority, but the paired gain on positives is not demonstrated (CI crosses 0).
* **The four D2-based finalists (P1–P4) are highly redundant.** Holm adjustment over six finalists is the frozen multiplicity cost.
* **Interval finalists inherit E1a's subgroup undercoverage.** At 90%, reported > 3 eV coverage is 0.59 (U0), 0.81 (U2) and 0.67 (U4); reported-positive coverage is 0.86–0.89.

## 4. Stage B cost estimate

Stage A per-fold wall times, from the receipts and the trial logs:

| Step | Per fold |
|---|---|
| F1 ×2 searches and Z1 (classifier + positive regressor) | ≈ 7 min |
| E1b expert searches on D0 (xgb ≈ 1, lgbm ≈ 1.7, cat ≈ 12, et ≈ 0.3, rf ≈ 0.7 min) | ≈ 16 min |
| E1b cross-fitting and refit | ≈ 4 min |
| Uncertainty for E1a and O0 | ≈ 2.6 min |

E1b needs its experts' own searches, and CatBoost dominates them. Stage B has 15 fold-repeats, so the estimate is about 7–8 h of wall time on the same Apple M2 (8 GiB), with no new environment or downloads. Without E1b it would be about 3 h.

## 5. Not frozen

These remain future decisions:

* Tier 2 neural models, TabPFN and text-trained embeddings;
* a hurdle on D2/D3;
* a stack with D2 experts;
* additional datasets, multi-fidelity and structure-aware models;
* Tc.

Adding any of them would need a new dated Stage A amendment and new Stage A evidence before any Stage B.
