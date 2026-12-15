# Band-gap evaluation design

Extract from the original study design and analysis notes. Section numbers follow the source.

## 3. Details fixed before scoring

### 3.1 Weighting

The protocol, the code and Stage A agree, and nothing is changed.

| Responsibility | Weighting |
|---|---|
| Model fitting | Every record weighted equally (protocol §1.2: "Training weights each record equally"). No estimator receives sample weights; the Version 1 O0 likewise. |
| Selection: hyperparameters, hurdle τ, A1 α, hurdle classifier log loss | Composition-balanced (protocol §6) |
| E1b simplex weights | Minimise composition-balanced MAE on inner-fit OOF predictions (Stage A implementation, carried unchanged) |
| Conformal scores | Unique-composition maximum |
| Evaluation | Composition-balanced (primary); record-weighted MAE also reported |

### 3.2 Search seeds

The frozen rule is `20261215 + 1000·fold + 10·family + X_code` (+100 for the classifier, +200 for positive-only). The freeze says the "Stage B fold index takes the place of the Stage A one". This is implemented literally: the outer fold index 0–4, identical across the three repeats, whose partitions differ.

### 3.3 Information boundary inside each unit

* Labels: `unit_data` copies the data and sets every label outside inner fit / selection / calibration to NaN before any procedure runs. Any accidental read of a held-out label would propagate NaN; a test asserts it does not.
* Analogue anchors and pair matching read identities only.
* The runner computes no outer-test metric.

### 3.6 Reuse of identical computations

Each reuse is mathematically identical to recomputing:

| Shared computation | Used by |
|---|---|
| The O0 fit | O0 and the O0-U0 reference interval |
| O0's inner-fit OOF residuals | O0-S |
| The F1-D3 and F1-D2 fits | E1a, as a prediction-level mean with no refit |
| One E1a inner-fit OOF | A1 residuals and the U2 scale model (as in Stage A) |
| The E1a calibration and outer-test predictions | U0, U2 and U4 |

### 3.8 Inference

These are pre-specified implementations of protocol §§3.5 and 5.

* **Unit of analysis.** Each composition's absolute error is averaged over the three repeats.
  * Implementation: long-format (repeat × record) rows, each weighted by its composition weight ÷ 3. Summing over repeats gives repeat-averaged composition-balanced quantities.
  * Repeats are never treated as independent observations: there are no per-repeat standard errors, and the bootstrap resamples systems, not repeats.
* **Paired bootstrap.**
  * Chemical-system blocks, 2,000 replicates, seed 20261214.
  * Universe: all 1,333 evaluation-pool systems, with the same draws shared by every candidate and population.
  * The 95% interval is the 2.5–97.5% quantiles. A "95% upper bound" means the 97.5% quantile, the conservative reading of the protocol.
* **Fixed O0 window.** O0's base prediction lies in 0.8–2.5 eV inclusive, determined per repeat and fold.
  * A composition contributes, with its composition weight ÷ 3, in each repeat in which it is inside O0's window. This is the repeat-averaged comparison over identical (repeat, record) pairs for every candidate.
  * Tested with a repeat-varying mask.
* **Farthest distance tertile.** The top tertile of nearest inner-fit fraction-L1 distance, with edges per (repeat, fold) from that unit's outer-test distances (label-free).
* **Holm adjustment** over the six point finalists on the primary endpoint, all-E composition-balanced MAE minus O0:
  * one-sided bootstrap p = (1 + #{Δ* ≥ 0}) / (B + 1);
  * finalists ranked by p (ties broken by Δ, then name);
  * at rank r the adjusted upper bound is the 1 − 0.025 / (6 − r + 1) quantile of Δ*;
  * a finalist passes only if its bound and every better-ranked bound are below 0 (step-down);
  * Holm-adjusted p-values are also reported.
  * If a finalist is not evaluated, the family is the evaluated finalists, and this is reported.
* **Point promotion** (§5) requires all three of:
  * Δ ≤ −0.010 eV;
  * a passing Holm bound;
  * non-inferiority: the 97.5% bound < +0.020 eV on reported positives, reported zeros, the fixed O0 window and the farthest tertile.
* **Point materiality.** Overall relative Δ ≤ −5% and fixed-window relative Δ ≤ −10%, both with the 95% upper bound < 0.
* **Interval rule (90%):**
  * repeat-averaged coverage ≥ 0.890 and within 1.5 points of O0-U0;
  * width Δ 97.5% bound < 0;
  * fixed-window coverage Δ ≥ −2 points (point estimate, as in Stage A).
* **Interval materiality.** Either of:
  * width Δ ≤ −10% with the CI below 0;
  * fixed-window coverage Δ ≥ +5 points with CI lower bound > 0 and no wider fixed-window intervals (window width Δ ≤ 0).
* **Everything else is descriptive:** chemistry tags, distance tertiles, strict-analogue availability, screening and secondary windows. A screening improvement is claimed only with a paired interval; none is specified, so screening is descriptive.

### 3.9 Not computed

* **O0 ensemble SD.** It is "diagnostics only" in protocol §2 and is not a finalist or a reference rule.
* **Intervals for A1-E1a.** The E1a intervals are centred on E1a and are **not** presented as intervals for A1 predictions.

## 4. Secondary evaluation (after scoring, promoted candidates only)

* **Historical anchor H.** Original fold-0 roles, run once, for promoted candidates and O0. Reported beside the historical values. Consumed test, not independent.
* **Element holdouts.** Repeat 0; O, S, Se, Cu and Ga removed from all inner roles; scored on evaluation-pool outer-test compositions containing the element; promoted candidates and O0; descriptive.

Neither is used for promotion, selection or tuning. If no candidate is promoted, neither runs.
