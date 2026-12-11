# Version 2 serving-construction protocol (draft for researcher review)

8 December 2026. **Status: draft. Nothing has been fitted.** No serving model, engine, website, application or Research section has been changed. Running this protocol needs researcher approval of this document and of the decisions in §2. Once approved, it is frozen by hash (§9) before any fit.

**Purpose.** Build the Version 2 serving models from the recommendations already confirmed:
- band gap: E1a with E1a-U4 ([Stage B results](MILESTONE_10B_STAGE_B_RESULTS.md) §8);
- Tc: LightGBM-D3 ([Tc Stage B results](MILESTONE_10B_TC_STAGE_B_RESULTS.md) §8).

Each model is refit once on all labelled data under a rule written down in advance. **This is construction, not evaluation.** No held-out data remain after the refit, so this protocol produces no new accuracy estimate. Expected accuracy is quoted from Stage B, which was measured on smaller training sets (§8).

## 1. What is being constructed

| | Band gap | Tc |
|---|---|---|
| Point | E1a: equal-weight mean of LightGBM on band-gap D3 and LightGBM on band-gap D2, clipped at 0 eV | LightGBM on Tc D3, clipped at 0 K |
| Interval | U4: Mondrian split conformal with two groups (predicted < 0.1 eV and ≥ 0.1 eV); 80, 90 and 95% | U2 learned-scale split conformal, if decision R2 chooses it; 80, 90 and 95% |
| Training unit | Reported record, each weighted equally; zeros and conflicting duplicates kept (protocol_m10b §2) | Canonical composition; the target is the median of its reported measurements in the fitting roles |
| Labelled data | 4,601 compositions, 4,604 records, 3,705 chemical systems (design pool plus confirmation pool) | 15,164 compositions, 21,263 measurements, 3,365 systems (design pool plus confirmation pool) |
| Estimand | Experimentally reported gap; zero means a reported zero | Conditional Tc of a known superconductor; composition median |

## 2. Decisions for the researcher

Each decision has a recommendation, but none is presumed.

**R1. Which rows train the final point models.**
* **(a) Recommended: fit plus selection (about 80%).**
  * Choose hyperparameters on selection, then refit the chosen configuration on fit and selection together.
  * Calibration stays held out from every model, so the conformal guarantee is unaffected.
  * The served models see about 23% more data than the confirmed procedure did (80/65).
* **(b) The confirmed procedure exactly: fit only (65%).**
  * The served models are the procedure Stage B confirmed, with 15% of the data used only for selection.

**R2. Tc intervals.**
* **(a) Recommended: U2 on LightGBM-D3, calibrated on held-out serving-calibration compositions.**
  * U2 passed Stage B acceptance on LightGBM-D2 (90% coverage 0.910), E1-Tc (0.917) and the Version 1 model (0.913). Every Tc range stayed at or above 0.85 in each case.
  * The LightGBM-D3 instance itself was not confirmed.
  * Required label: "procedure confirmed on related pipelines; this instance not separately confirmed".
* **(b) No Tc intervals.** This is the literal reading of the frozen serving rule, and the same as Version 1.

**R3. Version 1 auxiliary outputs.** These are the seed-ensemble spread, the predicted error scale, chemical support or distance, and projections.
* **Recommended: drop the spread and the error scale**, because both belong to the Version 1 XGBoost models.
* **Rebuild chemical support** (§5.4) against the Version 2 training compositions. It is label-free and cheap.
* **Projections:** keep them only if they are computed from Version 2 points. Otherwise drop them.

**R4. Calibration share.** **Recommended: 20%**, the frozen inner fraction used in every confirmed U2 and U4 result.
* About 920 band-gap compositions and about 3,030 Tc compositions would be held out of fitting.
* The cost is stated in §8.

## 3. Serving partition (both properties)

1. **Universe.** All labelled compositions with cached label-free features, taken from the frozen identities:
   * band gap: `results/milestone10b/freeze_receipt.json`;
   * Tc: `results/milestone10b/tc/freeze_receipt.json`.

   Design and confirmation roles are merged. No record or composition is dropped beyond the existing rules (unfeaturisable formulas are excluded and counted).
2. **Roles.** `bandgap_atlas.m10b_protocol.inner_roles`, unchanged, with fractions fit 0.65, selection 0.15 and calibration 0.20.
   * Whole chemical systems stay together, and canonical equivalents stay together.
   * Seeds: **20261231** for band gap and **20261232** for Tc. These are new and fixed now; they have never been used.
3. **Receipt.** Role counts (compositions, records or measurements, systems) and the SHA-256 of the role manifest are written before any label is read for fitting.
   * The role manifest is record-level, so it stays local and ignored. Only its hash and the counts are committed.
4. **Tc targets.** For each composition, the target is the median over its measurements in the composition's own role.
   * Composition identity determines the role, so no measurement crosses roles.

## 4. Point models

### 4.1 Descriptors
* **D2** is the same block as Stage B for each property:
  * band gap: Magpie-safe plus the 30-column Matminer block;
  * Tc: Magpie-safe plus elemental fractions plus the same 30-column block.
* Missing values use LightGBM's native handling, as in training. **The Version 1 median imputer is not applied.**
* **D3** is `m10b_stage_a.correlation_filter` (|r| > 0.98, in column order) computed on **serving-fit rows only**. The resulting column index list is frozen in the bundle manifest.

### 4.2 Hyperparameters
Re-run the frozen 40-configuration random search once per pipeline. Each configuration is fitted on serving fit and scored on serving selection:
* **Band gap, LightGBM on D2 and on D3:**
  * configurations from `sample_configs("lgbm", 40, seed_for(0, "lgbm", xname, positive=True), positive=True)` in `bandgap_atlas.m10b_stage_b`, which is the Stage B seed rule at fold index 0;
  * selection metric: composition-balanced MAE of clipped predictions.
* **Tc, LightGBM on D3:**
  * configurations from `sample_configs("lgbm", 40, 20261208, positive=True)`, which is the Tc seed rule at fold index 0;
  * selection metric: composition-median MAE of clipped predictions.
* **Ties** go to the lower configuration index.
* **Fixed settings:** 4 threads, and the frozen model seed from the configuration.
* **No other configuration is tried.** The search is not widened and not repeated.

### 4.3 Final fit
* The selected configuration is refit on the rows chosen in R1, with the same objective, target transform and number of trees.
* There is no early stopping on calibration rows.
* Band-gap E1a is the arithmetic mean of the two members, clipped at 0 after averaging (as in Stage B).

## 5. Intervals and auxiliaries

### 5.1 Calibration set
Serving-calibration compositions, each used once (band gap: records, as in Stage B U4). They never enter fitting, selection, D3 filtering or the U2 scale model.

### 5.2 Band gap, U4
* Group each calibration row by the served E1a prediction: below 0.1 eV, or at or above it.
* Within each group, the quantile of |label − point| is the k-th order statistic, with k = ⌈(n + 1)·level⌉. If k > n the quantile is infinite.
* Lower bounds are clipped at 0.
* If either group has fewer than 30 calibration rows, stop and report. Do not merge groups.

### 5.3 Tc, U2 (only if R2 is (a))
1. **Scale model.** Fit the scale model ŝ on 5-fold system-grouped out-of-fold residuals of the served LightGBM-D3 configuration within the R1 training rows. Settings:
   * folds seed 20261205;
   * LightGBM with l2 on |residual|, 31 leaves, learning rate 0.05, 400 trees, min_child_samples 20, seed 20261128.
2. **Calibration quantile.** On calibration, compute scores |e| / max(ŝ, 1.0 K) and take the k-th order statistic as in §5.2.
3. **Interval:** point ± q·max(ŝ, 1.0 K), with the lower bound clipped at 0 K.

The target is the composition median, not individual measurements.

### 5.4 Chemical support
Nearest-neighbour elemental-fraction L1 distance from a query to the R1 training compositions. Display tertile edges are fixed from calibration compositions' distances (label-free). This replaces the Version 1 support table for Version 2 points only.

## 6. Pre-specified checks (stop conditions, not tuning)

There is no evaluation set, so these checks can only stop the build. They never adjust it. **If any check fails, the build stops and is reported. Nothing is changed and re-run without researcher approval.**

1. **Integrity:**
   * hashes of the protocol, config, code, identities and role manifest match the freeze;
   * calibration identities are disjoint from all training identities.
2. **Reproducibility:** rebuilding from the same inputs gives byte-identical model text and identical quantiles. This is checked once, in a dry run on one property.
3. **Plausibility:** each 90% conformal quantile, and the U2 median half-width, must fall within the range of the 15 Stage B units, widened by 50% on either side.
   * Failing this means something is wrong with the build. It is not a performance verdict.
4. **Serving parity:** the engine's predictions for 50 fixed reference formulas match the training-side predictions within 1e-6.
   * The formulas are drawn from serving fit by seed 20261233.
   * Featurisation failures are counted and must be zero for the reference set.

## 7. Artefacts and data handling

* **Per property:**
  * native LightGBM text models;
  * the D3 index list;
  * the feature schema (names, order, hash);
  * conformal quantiles (JSON);
  * U2 scale model (Tc, if R2 is (a));
  * chemical-support reference;
  * a bundle manifest with SHA-256 for every file, the code revision, config hash, role-manifest hash and role counts.
* **Local only.** Models, role manifests and any record-level output stay local and ignored (`results/milestone10b/local/serving_v2/`) until the researcher decides on redistribution. Commit only the manifest, receipts and aggregate counts.
* **Version 1 is untouched.** Its serving models, engine and application stay as they are. Integrating Version 2 into the engine and website is a separate authorisation (see [integration feasibility](M10B_VERSION2_INTEGRATION_FEASIBILITY.md) §4).
* **Budget proposal:** 2 h wall time and 1 GiB.
  * Expected cost: three 40-configuration searches, two on about 3,000–3,700 band-gap records and one on about 9,900–12,100 Tc compositions.
  * Stage B took about 230 s per Tc search on about 1,550 compositions. The Tc search is therefore expected to take tens of minutes. This has not been measured.

## 8. Costs and claims to state with the served models

* **Accuracy claims.** The Stage B figures are the evidence: band gap −20% against Version 1; Tc −11.1% composition-median MAE against Version 1.
  * Stage B fitted each model on an inner-fit subset (Tc: about 1,500 compositions per unit), smaller than the full labelled set.
  * The served models train on more data, so Stage B figures are expected to be conservative, but no number is claimed for the served models themselves.
* **Calibration cost.** Holding out 20% means the served point models never see about 920 band-gap and about 3,030 Tc compositions. This is the price of finite-sample interval validity.
* **Coverage.** Coverage is marginal and assumes exchangeability with the labelled data. It is not guaranteed under chemistry shift, such as unseen elements (band-gap S holdout) or new families.
* **Required warnings:**
  * band gap: reported experimental gaps; zero means reported zero;
  * Tc: known superconductors only; conditional Tc; composition median; **high-Tc underprediction (Stage B bias −14 K at Tc ≥ 77 K)**;
  * Tc intervals, if R2 is (a): the label given under R2.

## 9. Freeze procedure (after approval)

1. Record the researcher's answers to R1–R4 in this document and in `research/DECISIONS.md`.
2. Write `configs/m10b_serving_v2.json` with every constant above. Write the build script and tests (role disjointness, refusal on hash mismatch, quantile formula, parity).
3. Commit, then write a freeze receipt holding the hashes of this document, the config, the code, the identities and the role manifest. Commit that receipt **before** the first fit.
4. Run, check (§6), report, and stop for review.
