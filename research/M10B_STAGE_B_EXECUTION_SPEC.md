# M10B Stage B — pre-execution integrity gate and executable specification

7 December 2026. This document was written and committed **before any Stage B outcome was computed or scored**.

* **Basis:**
  * the approved Stage A delivery `ac36acc`;
  * the finalist freeze [M10B_STAGE_B_FREEZE.md](M10B_STAGE_B_FREEZE.md);
  * the protocol [protocol_m10b.md](protocol_m10b.md) v1.1.
* **Configuration:** `configs/m10b_stage_b.json`.
* **Code:**
  * `src/bandgap_atlas/m10b_stage_b.py`;
  * `scripts/m10b_stage_b.py`, the runner;
  * `scripts/m10b_stage_b_report.py`, the scorer;
  * `tests/test_m10b_stage_b.py`.

Nothing here changes the finalist selection, the promotion or materiality criteria, the search spaces or the evaluation populations. Where the frozen documents left an implementation detail open, the choice is fixed below before outcomes are seen.

## 1. Integrity gate results

The gate ran with `scripts/m10b_stage_b.py verify`, receipt `results/milestone10b/stage_b/receipt_verify.json`. Every check passed.

| Check | Result |
|---|---|
| Partition manifest file and canonical SHA-256 equal the freeze (`763ef9e3…`) | ✓ |
| Manifest regenerated from the label-free original roles is identical | ✓ |
| Raw data, audited compositions, original roles and protocol configuration hashes equal the freeze | ✓ |
| `validate_nested` on Stage A and Stage B (complete, non-duplicated, outer folds partition the pool, no design row in a Stage B outer test) | ✓ |
| Row, canonical-composition and chemical-system separation across fit / selection / calibration / outer test, for all 21 units (A ×5, B ×15, H ×1) | ✓ |
| Stage B outer-test compositions with an element unseen in inner fit | 0 (as frozen) |
| Stage A receipts (tier1, tier1x, tier1b, uncertainty, ablation): same manifest, Stage A configuration and engine hash as now | ✓ |
| D2 recomputed for all 4,604 records from `sample_id`, `canonical_id` and `atomic_fractions` only; feature names and design-row values identical to the Stage A cache; constant within each composition | ✓ |

## 2. Reproduction of the frozen Stage A methods (dry run)

`scripts/m10b_stage_b.py dryrun` (receipt `receipt_dryrun.json`) re-ran Stage A outer fold 0 through the Stage B procedures. It used the design pool only, with every outer-test label masked to NaN.

Every finalist path reproduced the stored Stage A fold-0 outputs.

| Path | Selected configuration | Max \|Δ\| against Stage A |
|---|---|---:|
| O0, O0-S | — | 0 |
| F1-D3 | Same parameters and the same 136 correlation-filtered columns | 0 |
| F1-D2 | Same parameters | 0 |
| E1a | — | 0 |
| A1-E1a | Same α | 0 |
| Intervals O0-U0, E1a-U0/U2/U4, all levels | — | 0 |
| Z1 | Same classifier, regressor and hard τ | 0 |
| E1b expert searches (xgb, lgbm, et, rf) | Same selected specs | — |
| E1b stack (Stage A expert specs) | Weights within 1.0 × 10⁻⁷ | 3.9 × 10⁻⁷ eV |

The E1b differences are at the level of SLSQP optimiser floating-point noise.

* **CatBoost.** Its search (about 12 minutes) was not repeated in the dry run. Its stored spec was used in the stack check, and its search code path is the same `sa.search` that reproduced the other four families exactly.
* **Labels.** Because the outer-test labels were masked throughout, the reproduction also shows that no frozen procedure reads held-out labels.

**Dry-run timings** at Stage A size (seconds):

| Step | Time |
|---|---:|
| O0 | 4 |
| F1-D3 | 116 |
| F1-D2 | 113 |
| E1a, A1 and intervals | 40 |
| Z1 | 101 |
| xgb / lgbm / et / rf searches | 54 / 85 / 13 / 33 |
| E1b stack | 147 |

**Projection.** Stage B training sets are about 1.8× larger. That projects to about 11 min per unit for the core steps and about 32 min per unit for E1b, including CatBoost. With two workers this is about 6 h of wall time against the 10 h cap.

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

### 3.4 Prediction sealing before scoring

* Each unit step is written as a checkpoint bound to the code, configuration and manifest hashes.
* `seal` writes the SHA-256 of every checkpoint to `receipt_seal.json`, and that receipt is **committed and pushed before** the scorer runs.
* The scorer verifies every hash before it loads any label. A tampered file stops scoring; this is tested.

### 3.5 Checkpoints and resumption

* One checkpoint per (unit, step), saved atomically.
* A checkpoint produced under any other code, configuration or manifest hash is refused, never silently mixed.
* Completed valid steps are not recomputed.

### 3.6 Reuse of identical computations

Each reuse is mathematically identical to recomputing:

| Shared computation | Used by |
|---|---|
| The O0 fit | O0 and the O0-U0 reference interval |
| O0's inner-fit OOF residuals | O0-S |
| The F1-D3 and F1-D2 fits | E1a, as a prediction-level mean with no refit |
| One E1a inner-fit OOF | A1 residuals and the U2 scale model (as in Stage A) |
| The E1a calibration and outer-test predictions | U0, U2 and U4 |

### 3.7 Scheduling, budget and hardware

* **Order:** all 15 units of the core steps run first (O0, O0-S, F1-D3, F1-D2, E1a, A1, intervals, Z1), then the E1b expert searches and stack.
* **Budget:** the protocol's 10 h wall-time cap (§9). Each worker runs its units sequentially, so it meters the summed process-clock time of its own steps. That excludes system sleep and is equivalent to its awake wall time. A worker stops before starting a unit once it reaches 10 h.
* **Not evaluated:** a finalist that is incomplete for any unit when the budget is exhausted is reported as *not evaluated*. It is not partially scored.
* **Parallelism:** two worker processes on disjoint units, with 4 threads per fit (O0 at 2). Thread counts do not change the estimand.
* **Sleep:** runs are wrapped in `caffeinate -i` to prevent idle sleep.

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

### 3.10 Stage A source-hash caveats, resolved

1. **Tier 1 runner hash.** The Tier 1 process loaded the runner before a lint-only edit; its receipt records the post-edit hash.
2. **The ablation phase.** It was appended to the runner later; committed hash `d0270d08…`.

**Resolution.** The engine module that produced all Stage A evidence is hash-identical now (`c29331c1…`; verify check). The dry run in §2 reproduces the Stage A fold-0 outputs of every finalist path through new code that calls that engine unchanged. The finalist evidence therefore does not depend on the unrecorded intermediate runner bytes. The pilot receipt's different runner hash concerns timing only.

## 4. Secondary evaluation (after scoring, promoted candidates only)

* **Historical anchor H.** Original fold-0 roles, run once, for promoted candidates and O0. Reported beside the historical values. Consumed test, not independent.
* **Element holdouts.** Repeat 0; O, S, Se, Cu and Ga removed from all inner roles; scored on evaluation-pool outer-test compositions containing the element; promoted candidates and O0; descriptive.

Neither is used for promotion, selection or tuning. If no candidate is promoted, neither runs.

## 5. Final executable hashes (SHA-256), recorded before the confirmation run

| File | SHA-256 |
|---|---|
| `scripts/m10b_stage_b.py` (runner) | `85998107e6d1c5e3a5982c0af0b85425a7b63cadc04d941f5e173559d4aa0a16` |
| `src/bandgap_atlas/m10b_stage_b.py` (procedures) | `4b59fcaccdc9cc3ce51e96abbac25134f3250a10a11c2c3755434dd599dd0cb0` |
| `src/bandgap_atlas/m10b_stage_a.py` (engine, unchanged from Stage A) | `c29331c11cb13180415272de2bf9b24b011b06b032d41fe7d9f87aa0a820e7db` |
| `configs/m10b_stage_b.json` | `106dfcf04322725f2c871b51865238a88da07b2b77c8e3b48faceb1e64a93a39` |
| `scripts/m10b_stage_b_report.py` (scorer) | `848699feef9960c331dd7981ed2c928757f3ed9dab1620f4fa8aa79d011ad597` |

**Dry-run hash.** The dry run (receipt `receipt_dryrun.json`) used the same procedures module and engine. Its runner hash differs because, after the dry run, two additive changes were made: the secondary-phase entry points and per-worker wall-time metering. Neither changes a procedure.

**Checkpoint binding.** Every Stage B checkpoint is bound to the runner, procedures, engine and configuration hashes above. `receipt_verify.json` was regenerated with them.
