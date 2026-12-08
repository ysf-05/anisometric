# M10B-Tc — dated pre-experiment protocol amendment (critical temperature)

8 December 2026.

* Branch: `claude/m10b-predictive-science`.
* Approved base: the band-gap scientific delivery `a91222ebce70318865305fdb00d0d19e160352ff`.
* Amends [protocol_m10b.md](protocol_m10b.md) §10. Machine-readable form: `configs/m10b_tc.json`.
* **Status:** written and committed before any Tc model in this milestone was fitted and before any Tc outcome was computed. The identity-only partition freeze (`results/milestone10b/tc/freeze_receipt.json`) is committed with it.

## 0. Researcher decisions this amendment records

* **Band gap.** The researcher approves E1a with E1a-U4 conformal intervals as the recommended Version 2 band-gap serving candidate.
  * The band-gap investigation is complete within its current scope.
  * Serving-model construction and application integration will be authorised separately.
  * No further band-gap optimisation, neural, additional-data or structure-aware work is started.
* **Tc.** This milestone authorises:
  * a Tc protocol;
  * Tc Stage A comparative experiments on the design pool;
  * the Tc confirmation freeze.
* **Stop.** The work stops before any confirmation-pool outcome is accessed. No serving model, website, Research section or manuscript is changed.

## 1. Question, data and what the model is

* **Question.** Can inexpensive, tuned, composition-only models predict the reported superconducting critical temperature of a known superconductor better than the Version 1 Tc model? And can defensible prediction intervals be added? Version 1 has no Tc intervals.
* **Data.**
  * UCI superconductivity 464 (Hamidieh 2018): 21,263 reported measurements, 15,164 exact canonical compositions, 3,365 chemical systems.
  * Version 1 identities, roles, measurement lineage and the label-free `fractions` / `magpie_safe` caches are reused unchanged. Their SHA-256 hashes are verified against `results/superconductivity/feature_manifest.json` and `design_freeze.json` before use.
* **Population.** Every row is a reported superconductor. The model predicts a **conditional** Tc, given that the material is a superconductor.
  * It cannot determine whether a new material superconducts.
  * No superconductivity probability, detection score or prospective-discovery claim is made.
* **Composition only.** Pressure, phase, structure, doping state beyond the formula and measurement method are absent from the source. Polymorphs and measurement conditions share one prediction.

## 2. Geometry (as protocol §10)

| Pool | Version 1 roles | Compositions | Systems | Measurements | Use |
|---|---|---:|---:|---:|---|
| Design | train + development | 12,131 | 2,693 | 16,868 | Stage A (this milestone) |
| Confirmation | test | 3,033 | 672 | 4,395 | Stage B (not accessed here) |

* **Stage A.** 5 chemical-system outer folds × 1 repeat on the design pool, with seed 20261208. Each outer-training set is split by chemical system into inner **fit / selection / calibration** = 0.65 / 0.15 / 0.20.
  * The inner seed is `repeat_seed + 1000 × (fold + 1)`.
  * The unchanged band-gap functions `balanced_group_folds` and `inner_roles` are used, applied to unique compositions.
* **Stage B (specified now, run later under separate authorisation).** The confirmation pool is re-folded by chemical system: 5 folds × 3 repeats, seeds 20261221–23, same inner split. O0-Tc is refit on identical folds.
  * Models are trained only within the confirmation pool, as in band-gap Stage B. Inner-fit sets will therefore be about 1,600 compositions, against about 6,300 in Stage A. Absolute errors will differ from Stage A; the paired comparison against O0-Tc remains fair.
* **Responsibilities.**
  * Inner fit trains models.
  * Inner selection chooses hyperparameters.
  * Inner calibration sets conformal quantiles.
  * Outer test is only predicted and scored.
  * Outer-test labels never inform any choice inside a fold.
* **Label boundary.** Stage A reads measurements of design-pool compositions only. Confirmation-pool rows are filtered out before any target is aggregated, and the loader asserts this.
* **Disclosure.** The confirmation pool is the Version 1 Tc test, whose outcomes were revealed in M6. Version 1 test results are therefore known: base MAE 9.53 K, fractions-only 9.32 K. The descriptive M6 audit also inspected the whole target distribution. Stage B is a pre-registered **internal** confirmation on previously examined data, **not independent or external validation**.

## 3. Targets, estimands and measurement variability

* **Training target.** One median reported Tc per canonical composition, computed from the measurements of the fitting-role compositions only (Version 1 rule).
* **Primary metric.** Composition-median MAE: each composition is scored once against the median of its reported measurements.
* **Also reported:**
  * **measurement-weighted MAE**, with every reported measurement weighted 1 (compositions with many reports count more);
  * Version 1's **composition-balanced measurement MAE**, with measurements weighted 1 / count;
  * RMSE, bias (mean prediction − label) and R².
* **Noise floor.** Repeated reports of one composition disagree. Design-pool training measurements deviate from their composition median by 3.4 K on average (audit §2.8). The **measurement-level MAE of a perfect median predictor** is reported for every population as the irreducible floor. Prediction error against the median is kept distinct from repeated-measurement variability.

## 4. Pipelines (Stage A)

All tuned pipelines use the frozen protocol §6 search spaces through `sample_configs(..., positive=True)`. That puts objective and target transform in the search:

* XGBoost: squared, absolute or pseudo-Huber error;
* LightGBM: L2, L1 or Huber;
* target: raw or log1p.

Huber and pseudo-Huber use library defaults, which act on the target scale. Predictions are clipped at 0 K, and unclipped values are kept locally.

| ID | Pipeline | Descriptors |
|---|---|---|
| O0-Tc | Version 1 Tc estimator: XGBoost depth 6, 200 trees, learning rate 0.05, squared error, seed 20261128, 2 threads; median imputation with indicators | D0 |
| FR-Tc | Same estimator: the Version 1 elemental-fractions baseline | FR |
| T-xgb-Dk, T-lgbm-Dk | Seeded random search; selection on inner-selection composition-median MAE | Dk ∈ {D0, D1, D2, D3} |
| E1-Tc | Equal-weight mean of the best XGBoost and the best LightGBM pipeline | — |

**Descriptor sets:**

* **FR:** fractions, 118 columns.
* **D0:** `magpie_safe`, 126 columns (the O0-Tc representation).
* **D1:** D0 + FR, 244 columns.
* **D2:** D1 + the band-gap Matminer composition block from the band-gap amendment §3.4, 30 columns, label-free, computed per composition. BandCenter and `gap_AO` are elemental heuristics.
* **D3:** D2 after the inner-fit-only correlation filter (|r| > 0.98).

**Disclosed rationale for D2 = D1 + block.** FR enters D2 because Version 1 fractions-only (9.32 K) beat `magpie_safe` (9.53 K). That comparison was on the test set that is now the confirmation pool, so it is a disclosed use of consumed information to define the descriptor set. It does not choose a winner: D0, D1, D2 and D3 are all searched for both families. The band-gap D2 advantage is **not assumed to transfer**.

**Seeds.** The search seed is 20261208 + outer fold. The same configuration list is drawn for every descriptor set of a family.

**Fixed experiments:**

* **Objective × target ablation (descriptive).** For the best tuned (family, descriptor) pipeline, each fold's selected configuration is refit with {raw, log1p} × {squared error, absolute error}, with all other hyperparameters held. It is never used for selection.
* **E1-Tc** is the only ensemble. It is adaptive because its members are chosen on Stage A outer results, and it is labelled exploratory. No diverse-model stack and no neural architecture is run.

## 5. Uncertainty

* **Target.** Intervals target the **composition-median Tc** of a new composition: the same estimand as the point model.
  * Coverage of **individual reported measurements** is reported descriptively and is expected to be lower, because measurement spread adds to prediction error.
  * Intervals are not presented as ranges for repeated measurements, and are not converted into probabilities for individual materials.
* **Calibration.** Inner-calibration compositions, each once, with k = ⌈(n + 1) × level⌉ (infinite if k > n). Lower bounds are clipped at 0 K, and there is no post hoc rescaling.
* **Levels.** 80%, 90% and 95%, with 90% primary.
* **Pipelines.** Intervals are attached to O0-Tc, the best tuned single pipeline and E1-Tc. Each interval is calibrated on the point pipeline it accompanies and is valid only for that pipeline.

| ID | Procedure |
|---|---|
| U0 | Constant split conformal on \|median label − point\| |
| U2 | Learned residual scale: score \|e\| / max(ŝ, 1.0 K). ŝ is a LightGBM regression on \|OOF residual\| (31 leaves, learning rate 0.05, 400 trees, min_child_samples 20, seed 20261128), trained on 5-fold system-grouped OOF residuals of the attached pipeline within inner fit (seed 20261205). The 1.0 K floor is Version 1's `error_scale_floor_K` |
| U3 | CQR: LightGBM quantile models at (1 − level)/2 and (1 + level)/2, with the same settings, on the attached pipeline's descriptor set, trained on inner fit and conformalised on inner calibration with max(lo − y, y − hi). For E1 the descriptor set is its best member's. A CQR interval is centred on its own quantile models, so whether it contains the point prediction is reported |

* **Reporting.** Coverage, mean width, the interval (Winkler) score and the fraction of points inside the interval are reported:
  * overall;
  * by Tc range: bins 0–10, 10–30, 30–60, 60–100 and ≥ 100 K by median label, plus high-Tc ≥ 77 K;
  * by family: Cu∧O, Fe∧(pnictogen|chalcogen), other;
  * by distance tertile;
  * for single versus repeated compositions.
* **No conditional guarantees.** Marginal coverage holds under exchangeability only, with no conditional guarantee under chemistry shift. Subgroup coverage is empirical.

## 6. Populations and reporting

* **Low-Tc:** median label < 10 K.
* **High-Tc:** median label ≥ 77 K (liquid nitrogen).
* **Families:** the Version 1 label-free proxies Cu∧O, Fe∧(As|P|Se|S|Te) and other. These are composition proxies, not verified structural classes.
* **Shift:** the farthest tertile of nearest inner-fit fraction-L1 distance, with edges per outer fold from that fold's outer-test distances (label-free).
* **Generalisation:** the whole design is chemical-system-grouped.
* **Suppression:** subgroups with fewer than 30 compositions are not given error figures.

## 7. Stage A → Stage B gate (frozen)

* **Point finalist.** Pooled Stage A outer-test composition-median MAE, candidate minus O0-Tc:
  * the improvement is at least **0.25 K**; and
  * the 90% paired chemical-system bootstrap upper bound is below 0 (B = 2,000, seed 20261214).
* **Point cap.** At most **4** point finalists, ranked by improvement. Ties within 0.10 K go to fewer fitted models, then to fewer descriptor columns.
* **Interval finalist.** Attached to a point finalist, with:
  * pooled 90% coverage of at least 0.89; and
  * every Tc bin with at least 30 compositions covered at least 0.80.
* **Interval cap.** At most **2** interval finalists, ranked by lowest mean width.
* **No credible improvement.** If no pipeline passes, the negative result is reported and retaining O0-Tc is recommended.

**Why 0.25 K.**

* It is about 2.6% of the Version 1 MAE of 9.5 K. That is comparable to the band-gap 0.010 eV minimum, which is 2.2% of 0.46 eV.
* It is about 7% of the 3.4 K repeated-measurement noise. Gains below this are not practically meaningful for a quantity reported with several-kelvin scatter.

## 8. Stage B promotion and materiality (frozen now; not run in this milestone)

**Point (against O0-Tc, repeat-averaged, identical populations).** A candidate is promoted only if all of these hold:

* composition-median MAE, candidate minus O0-Tc, is at most −0.25 K;
* its Holm-adjusted (over the point finalists) 95% paired upper bound is below 0;
* it is **non-inferior** on each of these populations, meaning the 95% paired upper bound is below +5% of O0-Tc's MAE in that population:
  * measurement-weighted MAE over all measurements;
  * low-Tc;
  * high-Tc;
  * Cu∧O;
  * Fe∧(pnictogen|chalcogen);
  * other;
  * the farthest distance tertile.

A relative margin is used because subgroup MAE ranges from a few kelvin to about 20 K.

**Point materiality.** Composition-median MAE at least 5% lower **and** measurement-weighted MAE at least 5% lower, each with the paired interval excluding zero.

**Interval (90%, composition-median target).** A procedure is accepted only if:

* repeat-averaged coverage is at least 0.89;
* every Tc bin with at least 30 compositions is covered at least 0.80.

**Interval against the reference.** It is compared with O0-Tc-U0. It must have coverage within 1.5 points of the reference and a lower mean width, with the paired 95% interval below 0.

**Interval materiality.** Width at least 10% lower, **or** high-Tc coverage at least 5 points higher without wider high-Tc intervals. Either requires the paired interval to exclude zero.

**Version 1 has no Tc intervals.** A procedure that passes acceptance but not improvement is therefore still a candidate for the first Tc intervals. That is reported as such, never as an improvement.

## 9. Budget, records and stopping

* **Timing pilot.** Fold 0 only, 3 configurations per family and descriptor set, pilot seed 20261299. It is for timing only; pilot predictions are discarded.
* **Search size.** n is the largest value in {15, 20, 30, 40} whose projected search time (pilot mean seconds per fit × 40n ÷ 2 workers) is at most 3.5 h. The value chosen is recorded before the search starts.
* **Limits.**
  * Stage A as a whole: at most **6 h wall** and at most **1 GiB** of new disk.
  * Workers: 2, with 4 threads per search fit.
  * O0-Tc and FR-Tc keep 2 threads.
* **Records.**
  * Fitted models, predictions and record-level files go to the ignored `results/milestone10b/local/tc/`.
  * Aggregate tables, figures and receipts go to `results/milestone10b/tc/`.
  * Every fold checkpoint is hashed. Receipts hold code, configuration and input hashes, environment versions and per-fit timings.
* **Stop.** After the Stage A report and the Tc confirmation freeze, work stops before any confirmation-pool label is read.

## Erratum E1 (8 December 2026, before any Stage B fit or confirmation outcome)

This erratum is appended without changing any text above. The frozen bytes above it still hash to `7907c1cd…` (SHA-256 of the file up to this heading), and the Stage B runner verifies that prefix.

* **What was wrong.** §2 says Stage B models are "trained only within the confirmation pool, as in band-gap Stage B". The comparison is inaccurate.
  * Band-gap Stage B (protocol_m10b §1.5) trained each outer fold on the **design pool plus the other four evaluation folds**.
  * Tc Stage B, as frozen in `configs/m10b_tc.json` and the committed partition manifest (`B_confirmation` rows), trains **only within the confirmation pool**. No design-pool composition appears in any Stage B role.
* **What is unchanged.** The frozen Tc geometry, partitions, criteria, populations and finalists. The Tc design is what the manifest implements and what the researcher approved, so it is kept.
* **Consequences for interpretation.**
  * Stage B inner-fit sets are about 1,480–1,580 compositions, about a quarter of Stage A's roughly 6,300 and about an eighth of the 12,131-composition design pool.
  * Stage B therefore tests whether the improvement over O0-Tc holds **in a small-data regime on chemically distinct systems**.
  * Absolute Stage B errors are expected to be higher than a model trained on all available data. They are **not** estimates of the error of a serving model trained on the full Tc data.
  * The paired comparison against O0-Tc remains fair, because both are refit on identical units.
  * A Stage B advantage measured at about 1,550 training compositions is not guaranteed to have the same size at serving scale. Stage A, at about 6,300, is the only in-protocol evidence at a larger scale, and it is exploratory after selection.
