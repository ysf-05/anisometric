# M10C.1 Version 2 serving-construction protocol (frozen)

9 December 2026. This is the frozen protocol for building the Version 2 serving models. It supersedes the draft [`M10B_VERSION2_SERVING_CONSTRUCTION_PROTOCOL.md`](M10B_VERSION2_SERVING_CONSTRUCTION_PROTOCOL.md) (`6c7eddc`), which is preserved unchanged.

* **Constants:** `configs/m10c_serving_v2.json`.
* **Code:** `src/bandgap_atlas/m10c_serving.py` (construction), `src/bandgap_atlas/v2_runtime.py` (native runtime) and `scripts/m10c_build_serving.py` (runner).
* **Tests:** `tests/test_m10c_serving.py`.
* **Freeze:** the hashes of this document, the config, the code, the inputs and the identity-only role manifests are written to `results/milestone10c/freeze_receipt.json`. That receipt is committed before any model is fitted.

**This is construction, not evaluation.** No new comparative experiment and no model optimisation is performed beyond the prescribed procedure.

## 1. Researcher decisions (9 December 2026)

| | Decision |
|---|---|
| R1 | (a) Choose hyperparameters on serving selection, then refit the selected configuration on serving **fit + selection** |
| R2 | (b) Serve Tc **without** calibrated prediction intervals |
| R3 | Remove the Version 1 outputs tied to the Version 1 models (ensemble dispersion, predicted error scale). Rebuild compatible chemical-support features on the Version 2 training population |
| R4 | Keep the **20%** calibration allocation for both properties |

**Approved models:**
* band gap: E1a with U4 conformal intervals;
* Tc: LightGBM-D3.

No Tc interval and no numerical analogue correction is authorised for Version 2.

## 2. Corrections to the draft (checked against the frozen Stage B code)

An independent source review found discrepancies between the draft and the evaluated implementation. Each was checked against the code that produced the Stage B results. This protocol follows the code.

| # | Draft said | Evaluated code does | Frozen rule | Test |
|---|---|---|---|---|
| C1 | Band-gap search with `positive=True` | `m10b_stage_b.run_f1` calls `m10b_stage_a.search(family, "D2", data, 0, 40, seed_for(fold, family, xname), columns=cols)` with **no** `positive` flag. With `positive=True`, `search` drops zero-label rows from fit and selection, and `sample_configs` samples a raw/log1p target | `positive=False`: raw target; every fit and selection record kept, **including reported zero gaps**. Seed `seed_for(0, "lgbm", "D3")` or `seed_for(0, "lgbm", "D2")` (D3 seed index 3, D2 index 2, positive offset 0) | `test_band_gap_members_use_ordinary_regression_search_and_seed`, `test_band_gap_search_keeps_zero_labels` |
| C2 | Native LightGBM missing-value handling; no imputer | `make_learner` returns `Pipeline([SimpleImputer(median, add_indicator=True, keep_empty_features=True), LGBMRegressor(subsample_freq=1, n_jobs=4, random_state=20261128, verbose=-1, **params)])` for both properties | Reproduce that pipeline exactly. Export the fitted imputer statistics and indicator column indices with a native LightGBM text model. The runtime fills with the frozen medians and appends indicators after the filled block. **The Version 1 imputer is not used** | `test_native_export_reproduces_evaluated_pipeline`, `test_native_model_rejects_unsupported_preprocessing` |
| C3 | E1a clipped after averaging | `run_e1a` averages the member points from `predict_spec`, each already clipped at 0 | Clip each member, then average | `test_e1a_averages_individually_clipped_members` |
| C4 | U4 quantile over calibration rows | `mondrian_interval` takes, within each group, the **maximum** absolute residual per canonical composition (`composition_max`) before the conformal quantile | Keep composition-maximum calibration, including conflicting duplicate records. n, k and the minimum-group check count **unique compositions** | `test_u4_uses_composition_maximum_and_unique_counts` |
| C5 | "Refit once on all labelled data" | Not applicable | The point models are fitted on **fit + selection (≈80%)**. Calibration (≈20%) is excluded from fitting, selection, D3 filtering and preprocessing | `receipt_check.json` disjointness checks |
| C6 | Stage B figures expected to be conservative for the served models | Stage B measured procedures trained on inner-fit subsets | Stage B performance is **attributed to the evaluated procedures**, not to the served bundle. The served procedure differs: it selects on serving selection and refits on about 80% of the data. More training data is **not** claimed to improve accuracy | §7 |
| C7 | Draft Tc D2 description | Tc D2 = `[magpie_safe (126), fractions (118), d2_block (30)]` = 274 columns. Band-gap D2 = `[magpie_safe (126), d2_block (30)]` = 156 columns. `d2_block` uses each property's own identity-policy fractions | Reproduce both orders exactly. Fractions and magpie_safe come from `featurize_formulas` | Feature parity in `receipt_check.json` |
| C8 | Draft budget and local path | The evaluated runs used two workers | One sequential build. Artefacts go in `results/milestone10c/local/` (ignored) | — |

**Other draft details confirmed against the code:**
* D3 is `correlation_filter(D2[fit], 0.98)`. It applies median imputation for the correlation only and keeps columns in order. It is computed on serving **fit** only, because the selected configuration was chosen with those columns.
* The band-gap selection metric is composition-balanced MAE of clipped predictions.
* The Tc selection metric is composition-median MAE. Tc's `positive=True` only samples the raw/log1p target, and Tc search never filters labels.
* Ties go to the lower configuration index (strict `<`).

## 3. Serving partition

* **Universe:**
  * band gap: `m10b_stage_b.load_full`, all 4,604 audited records (4,601 compositions). Zeros, values above 10 eV and conflicting duplicates are retained;
  * Tc: `m10b_tc.load_tc(("design", "confirmation"))`, 15,164 compositions and 21,263 measurements. The target is the median of each composition's measurements.
* **Roles:** `m10b_protocol.inner_roles` with fit 0.65, selection 0.15 and calibration 0.20, assigned from identity columns only. Chemical systems and canonical compositions are never split.
  * Seeds: 20261231 for band gap and 20261232 for Tc. Both are new.
* **Role manifests:** these are local and ignored. Their SHA-256 and counts are in the freeze receipt.

## 4. Construction

**Information boundary.** Searches and refits receive copies with calibration labels set to NaN, and Tc calibration measurements removed. Calibration labels are read only after the served models are fixed.

**Band gap (E1a).**
1. D3 = `correlation_filter(D2[fit])`.
2. For F1-LightGBM-D3 (D2 with D3 columns) and F1-LightGBM-D2, run the 40-configuration search of C1 (fit on serving fit, select on serving selection).
3. Refit each selected configuration on fit + selection.
4. The point is the mean of the two individually clipped members.

**Band gap (U4).** Use the served E1a point on calibration records.
* Records are grouped by predicted value: below 0.1 eV, or at or above it.
* Within each group, take the composition-maximum absolute residual and apply k = ⌈(n + 1)·level⌉ over the n unique compositions (infinite if k > n).
* Levels are 0.80, 0.90 and 0.95. Queries are grouped by their served point, and lower bounds are clipped at 0 eV.

**Tc (LightGBM-D3).**
1. D3 = `correlation_filter(D2[fit])`.
2. Draw configurations with `sample_configs("lgbm", 40, 20261208, positive=True)` and run `m10b_tc.search`.
3. Refit the selected configuration on fit + selection.
4. The point is clip(expm1 or raw prediction) at 0 K.
* There is no interval.
* The calibration compositions are held out (R4), and their predictions are used only for the stop check in §5.

**Chemical support (label-free, R3).** Built on the Version 2 training compositions (fit + selection):
* nearest elemental-fraction L1 distance and nearest composition;
* robust-scaled magpie_safe distance and descriptor ranges (`SupportScaler(robust=True, floor_fraction=0.01)`);
* a display-only PCA projection.

These use the same array layout as Version 1. They are descriptive and are **not** a calibrated reliability measure.

## 5. Stop checks (written before fitting)

If any check fails, the build stops and is reported. Nothing is re-tuned and nothing is re-run without researcher approval.

1. **Integrity.**
   * Hashes match the freeze.
   * Calibration is disjoint from training in both compositions and systems.
   * The band-gap fit includes zero labels, and no target transform was sampled.
   * Each U4 group has at least 30 unique calibration compositions.
2. **Reproducibility.** Refitting each selected band-gap member gives byte-identical native model text, and D3 is reproduced.
3. **Plausibility.** Each U4 quantile, the band-gap calibration composition-balanced MAE and the Tc calibration MAE must each lie within [0.5 × min, 1.5 × max] of the 15 Stage B units. The ranges are in the config and were taken from sealed Stage B outputs before fitting. A failure indicates a construction fault; it is not a performance verdict.
4. **Parity.**
   * The runtime featuriser matches the training feature caches (≤ 1e-9, with identical missing patterns) on 50 band-gap training compositions (10 of them with reported zero gaps) and 40 Tc training compositions.
   * Native predictions match the evaluated sklearn pipelines (≤ 1e-6) for those compositions and for 28 fixed ordinary, unusual, zero-gap and previously problematic formulas.
   * Refusals and unfeaturisable formulas are reported.
5. **Preservation.** Version 1 bundle manifests are unchanged. No committed historical result, Research document, application or inference file changes, apart from the M10C.1 additions.

## 6. Artefacts

The bundle is in `results/milestone10c/local/v2_bundle/` (local, ignored). It contains:
* `manifest.json` (schema 2.0.0), with the SHA-256 of every file;
* native LightGBM `.txt` models;
* imputer statistics and indicator indices, column selections and target transforms (in the manifest);
* the feature signature (Magpie names and table hashes, D2 names);
* U4 quantiles;
* support `.npz` arrays and training-identity `.json`;
* runtime versions and model versions (`bandgap-m10c-e1a-v2`, `tc-m10c-lgbm-d3-v2`).

**Safe loading.** No pickle is accepted. The loader `v2_runtime.BundleV2` refuses any untrusted manifest, unsafe path, suffix outside `.json`, `.npz` and `.txt`, hash mismatch or runtime-version mismatch.

**Committed:** aggregate receipts only (freeze, build, check, parity and search trials).

**Pinned runtime:** lightgbm 4.7.0, numpy 2.4.6, scikit-learn 1.9.1, matminer 0.9.3, pymatgen-core 2026.10.31, scipy 1.17.1 and pandas 2.3.3.

## 7. Claims allowed with the served models

* **Accuracy.** Stage B measured the evaluated procedures: band-gap E1a −20% composition-balanced MAE against Version 1 O0, and Tc LightGBM-D3 −11.1% composition-median MAE against Version 1 O0-Tc. Those were fitted on inner-fit subsets (band gap about 2,770 records per unit, Tc about 1,500 compositions).
  * The served models come from a different instance of the procedure: selected on serving selection and refitted on about 80% of the data. No accuracy figure is claimed for the served bundle.
  * The calibration-set errors in the build receipt are a single-split construction diagnostic, not a confirmation.
* **Band-gap intervals.** Marginal coverage under exchangeability with the labelled data. There is no guarantee under chemistry shift (for example unseen elements or new families). Intervals target reported values, and wide gaps were undercovered in Stage B.
* **Tc.** Known superconductors only; conditional, composition-median Tc. There are no intervals, and high Tc is underpredicted (Stage B bias −14 K at Tc ≥ 77 K).
* **Chemical distance** is descriptive context, not a calibrated reliability measure.
