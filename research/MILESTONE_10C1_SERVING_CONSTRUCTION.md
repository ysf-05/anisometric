# M10C.1 Version 2 scientific serving bundle

9 December 2026, branch `claude/m10c-v2-integration`, from the approved delivery `6c7eddc`.

**Status:**
* The Version 2 serving models are built and every pre-specified construction check passed.
* The bundle is local and ignored.
* The application, website, Research section and Version 1 artefacts are unchanged.
* **Stopped before application integration.**

## 1. Summary

* **Protocol.** The draft was reconciled with the evaluated Stage B code. Eight corrections, four of them substantive, were made. The frozen protocol [`M10C1_SERVING_CONSTRUCTION_PROTOCOL.md`](M10C1_SERVING_CONSTRUCTION_PROTOCOL.md) was then committed with its config, code and tests (`7583200`). The identity-only freeze receipt was committed (`e48e3ec`) before any model was fitted.
* **Models built, following the researcher decisions:**
  * R1(a): selection on serving selection, refit on fit + selection;
  * R2(b): no Tc interval;
  * R3: Version 1 dispersion and error scale removed, chemical support rebuilt;
  * R4: 20% calibration.

  | Property | Served model | Trained on | Interval |
  |---|---|---|---|
  | Band gap | E1a: mean of the individually clipped LightGBM-D3 and LightGBM-D2 | 3,683 records (3,681 compositions; 1,945 records with reported zero gap) | U4 Mondrian conformal at 80/90/95%, calibrated on 920 held-out compositions |
  | Tc | LightGBM-D3 | 12,132 compositions (composition-median targets) | None. 3,032 compositions held out as calibration (R4), used only for the stop check |

* **Checks.** All 22 construction checks passed (`results/milestone10c/receipt_check.json`). Native-export predictions match the evaluated sklearn pipelines **exactly** (maximum absolute difference 0.0 over 146 parity rows). The serving featuriser reproduces the training feature caches exactly.
* **Claims.** The Stage B results (band gap −20%, Tc −11.1% against Version 1) belong to the evaluated procedures. They are **not** a measured performance of this bundle (§7).

## 2. Protocol corrections

Each correction is set out in the frozen protocol §2 and has its own test:

| # | Correction | Consequence observed in the build |
|---|---|---|
| C1 | Band-gap search is the ordinary regression search (`positive=False`, raw target, Stage B seed rule at fold 0). It is not the positive-only search | 1,945 of the 3,683 training records (53%) have a reported zero gap. With `positive=True` they would have been dropped. Neither selected configuration has a target transform |
| C2 | Preprocessing is the evaluated median imputer with missing indicators and `keep_empty_features`. It is exported exactly and the Version 1 imputer is not used | 12 indicator columns per band-gap member and 9 for Tc. The native runtime is exact (difference 0.0) |
| C3 | E1a clips each member, then averages | On 11 of the 50 sampled band-gap training compositions, clipping after averaging would have given a different point |
| C4 | U4 uses composition-maximum scores. n, k and the group minimum count unique compositions | The calibration set has 921 records in 920 compositions. One composition has conflicting duplicate records and contributes once, at its maximum residual |
| C5–C6 | Calibration is excluded from fitting. Stage B performance is attributed to the evaluated procedures only. No accuracy gain is claimed from more data | §7 |
| C7 | Exact descriptor orders: band-gap D2 156 columns, Tc D2 274 columns | Feature parity is exact |
| C8 | A single sequential build in `results/milestone10c/local/` | — |

## 3. Exact model configurations

The searches selected these configurations from the frozen 40-configuration lists. Fit was on serving fit and selection on serving selection; each configuration was then refitted on fit + selection. Every model uses `subsample_freq=1`, `random_state=20261128`, 4 threads and the median imputer with indicators.

| Model | Seed | Config index | Columns | Leaves | Learning rate | Trees | min_child | colsample | subsample | λ | Objective | Target |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Band gap F1-LightGBM-D3 | 20261228 | 9 | 134 of 156 | 31 | 0.01412 | 1600 | 5 | 0.622 | 0.759 | 0.380 | huber | raw |
| Band gap F1-LightGBM-D2 | 20261227 | 11 | 156 | 63 | 0.01026 | 1600 | 5 | 0.890 | 0.835 | 7.97 | regression_l1 | raw |
| Tc LightGBM-D3 | 20261208 | 12 | 211 of 274 | 63 | 0.03978 | 1600 | 20 | 0.929 | 0.638 | 0.702 | regression_l1 | raw |

The full parameters and the scores of all 120 trials are in `receipt_build.json` and `search_trials.csv`.

## 4. Serving partition and calibration diagnostics

| | Fit | Selection | Calibration |
|---|---|---|---|
| Band gap: records / compositions / systems | 2,991 / 2,989 / 2,386 | 692 / 692 / 588 | 921 / 920 / 731 |
| Tc: compositions / systems | 9,853 / 2,169 | 2,279 / 586 | 3,032 / 610 |

**Band-gap U4 quantiles (eV)**

| Level | Predicted < 0.1 eV group (366 compositions) | Predicted ≥ 0.1 eV group (554 compositions) | Stage B per-unit range (zero / positive group) |
|---|---|---|---|
| 80% | 0.0424 | 0.806 | 0.032–0.050 / 0.754–0.960 |
| 90% | 0.0677 | 1.299 | 0.051–0.076 / 1.150–1.408 |
| 95% | 0.0892 | 1.978 | 0.075–0.092 / 1.699–2.217 |

**Held-out calibration errors.** These are a single-split construction diagnostic, not a confirmation:
* band gap: composition-balanced MAE 0.340 eV (Stage B per-unit range 0.320–0.422);
* Tc: composition-median MAE 8.01 K (Stage B per-unit range 8.29–13.21 K).

The Tc value lies just below the Stage B per-unit range. The training set is about 8 times larger than a Stage B inner fit, so this is plausible, but one split cannot establish it. Both values were inside the pre-specified plausibility bounds.

## 5. Construction checks (`receipt_check.json`)

| Group | Checks | Result |
|---|---|---|
| Integrity | Calibration disjoint from training (compositions and systems, both properties); zero labels in band-gap training; no target transform sampled; each U4 group ≥ 30 unique compositions | Pass |
| Reproducibility | Refits of both band-gap members give byte-identical native model text (15 s); D3 reproduced | Pass |
| Plausibility | Six U4 quantiles and both calibration MAEs within [0.5 × min, 1.5 × max] of the Stage B units | Pass |
| Parity | See below | Pass |
| Preservation | All 8 local Version 1 bundle copies have the same manifest hash as the M7 receipt, unchanged since the freeze. No committed result, Research document, application, inference or config file changed apart from the M10C.1 additions | Pass |

**Parity details:**
* The runtime featuriser matches the training caches on 50 band-gap training compositions (37 with reported zero gap) and 40 Tc training compositions. The difference is 0.0 and missing-value patterns are identical.
* Native predictions match the pipelines on those compositions and on 28 fixed formulas across both properties. Difference: 0.0.
* Aggregates are in `parity_summary.csv`. Per-formula predictions stay local.

**Behaviour on the fixed formulas** (for integration, not evaluation):
* **Precision limit.** `Li1.000000000001O` is refused for band gap by the existing `canonical_precision_limit` policy, and accepted for Tc (exact identity policy).
* **Noble gases** (He, Ne, Xe, Kr2) are featurisable, but 11–23 of the descriptors are missing and imputed. They still produce ordinary-looking predictions, so the application must flag imputed descriptors and unseen-element status prominently.
* **UO2** has one imputed descriptor.
* **Elemental metals** (Cu, Al, Fe) get small positive band-gap points, with 90% intervals reaching 0 eV. This is consistent with U4 behaviour, not a metallicity diagnosis.
* **Non-superconductors** get Tc values, because the Tc model is conditional on superconductivity.

## 6. Artefacts, compute and storage

* **Bundle:** `results/milestone10c/local/v2_bundle/`, local and ignored. Trusted manifest SHA-256: `38c760c30ec4b5453ad7608758abc9c232c475734ccdb5e404df6c8880513481` (schema 2.0.0).

  | File | Bytes | Content |
  |---|---|---|
  | `band_gap_F1_lgbm_D3.txt`, `band_gap_F1_lgbm_D2.txt` | 5.0 MB, 9.6 MB | Native LightGBM text models |
  | `tc_T_lgbm_D3.txt` | 9.1 MB | Native LightGBM text model |
  | `band_gap_support.npz`, `tc_support.npz` | 7.2 MB, 23.7 MB | Label-free support arrays (Version 1 layout): fractions, robust-scaled magpie_safe, imputer, centre and scale, ranges, PCA |
  | `band_gap_training.json`, `tc_training.json` | 0.36 MB, 1.5 MB | Training identities (formula, canonical id, system). Restricted: local only |
  | `manifest.json` | 57 kB | Per model: column selection, imputer statistics, indicator indices, target transform and parameters. Feature signature (Magpie names and table hashes, D2 names), U4 quantiles, runtime pins, freeze-receipt hash and SHA-256 of every file |

  The bundle totals 54 MB.

* **Loader.** `bandgap_atlas.v2_runtime.BundleV2` loads no pickle. It refuses:
  * an untrusted manifest;
  * a file outside `.json`, `.npz` and `.txt`;
  * an unsafe path;
  * a hash mismatch;
  * a runtime version that differs from the pins.

  Its tests are in `tests/test_m10c_serving.py`.
* **Pins.** The runtime pins are lightgbm 4.7.0, numpy 2.4.6, scikit-learn 1.9.1, matminer 0.9.3, pymatgen-core 2026.10.31, scipy 1.17.1 and pandas 2.3.3. All except LightGBM already match `pyproject.toml` and `requirements.lock`. LightGBM (MIT) must be added there during integration.
* **Compute** (laptop, one process, 4 threads):
  * band-gap searches and refit: 5.8 min;
  * Tc search and refit: 3.2 min;
  * whole build: 9.0 min, with 15 s for the reproducibility refit.
  * Featurisation costs about 0.12–0.13 s per new composition (single-row Matminer D2 path), so a 1,000-candidate batch would take about 2 minutes. Integration should featurise unique compositions only and may need batching or caching.

## 7. Scientific claims for Version 2

* **Accuracy.** Stage B measured the evaluated procedures: band-gap E1a −20% composition-balanced MAE against Version 1 O0, and Tc LightGBM-D3 −11.1% composition-median MAE against Version 1 O0-Tc.
  * The served models are a different instance: selected on a different split and refitted on about 80% of the data.
  * No accuracy is claimed for the served bundle itself, and more training data is not claimed to improve accuracy.
* **Band-gap intervals.** Marginal 80/90/95% coverage under exchangeability with the labelled data, compatible only with the served E1a point.
  * There is no guarantee under chemistry shift.
  * Wide gaps were undercovered in Stage B.
  * Intervals are not membership probabilities.
* **Tc.**
  * Applies to known superconductors only: a conditional, composition-median Tc.
  * There is no interval.
  * High Tc is underpredicted (Stage B bias −14 K at Tc ≥ 77 K).
  * A Tc value does not indicate superconductivity.
* **Chemical distance** is descriptive context, not a calibrated reliability measure.

## 8. Version 2 capability compatibility

| Capability | Version 2 status | Basis |
|---|---|---|
| Predictions | **Rebuild:** the engine must serve E1a (band gap) and LightGBM-D3 (Tc) through `v2_runtime` with the D2 featuriser | Bundle and parity pass |
| Prediction intervals | **Band gap: rebuild** with U4, compatible with the E1a point only. **Tc: disabled.** Version 1 `standard_base` radii and `secondary_adaptive_base` intervals: **disabled** for Version 2 (calibrated on the Version 1 base point) | R2(b); C4 |
| Chemical analogues | **Descriptive relationships valid after rebuilding** the substitution index from the Version 2 training identities (the existing `Support` class accepts the Version 2 arrays). Numerical correction (`analogue_corrected`, `pure_strict`, anchor residual state): **disabled** | No analogue correction authorised; anchor residuals are Version 1 out-of-fold quantities |
| Screening strategies | `point` and `random`: **valid** with Version 2 points. U4 bounds may be shown. `ensemble_penalty`: **disabled** (no ensemble). `strict_corrected` and `pure_strict`: **disabled**. `classifier`: **disabled** for Version 2 (Version 1 window classifiers belong to Version 1). Tc screening stays unavailable | Version 1 retrospective-screening evidence describes Version 1. Stage B screening for E1a is descriptive and procedure-level |
| Ensemble dispersion | **Disabled** (removed) | R3 |
| Predicted error scale | **Disabled** (removed) | R3 |
| Chemical support (distance, nearest composition, unseen elements, familiar system, descriptor ranges, imputed descriptors) | **Rebuilt** on the Version 2 training compositions; descriptive only | R3; `*_support.npz` |
| Known-training and evaluation-cohort flags | **Rebuild:** "training" means fit + selection; calibration compositions are a held-out calibration cohort. The Version 1 cohort map must not be reused | Different training population |
| PCA and periodic-table exploration | **Rebuild:** a display-only PCA state from the Version 2 training descriptors, and periodic-table training context from the Version 2 identities. Version 1 and Version 2 coordinates are not comparable | Label-free; arrays in the bundle |
| Structural visualisation (COD and other providers) | **Valid unchanged.** Independent of the models | — |
| Saved historical investigations | **Valid as Version 1 records** (schema 1.0.0, Version 1 `model_version`). Do not recompute silently or merge with Version 2. Show their model version. Re-running creates a new Version 2 packet | Provenance |
| Material comparison | **Valid** within one model version. Refuse or label side-by-side comparison of Version 1 and Version 2 values | Different estimators |
| Project import and export | Version 1 packets **valid as-is**. Version 2 packets need a schema 2.0.0 response definition in the project validator, carrying `model_version` and the bundle manifest hash | `local_projects/store.py` validates against 1.0.0 only |

## 9. Application integration instructions (next authorisation)

1. **Dependency.** Add `lightgbm==4.7.0` to `pyproject.toml` and `requirements.lock`, with an MIT licence record. Keep the other pins.
2. **Trust.** Record the bundle manifest SHA-256 (above) in a committed receipt. Load with `BundleV2(directory, expected_manifest_sha256)`; never load the local pickles.
3. **Featurisation.**
   * Use `validate_formula` unchanged for each property's identity policy.
   * Then call `v2_runtime.featurise(formula, meta["parts"], meta["canonical_id"], "band_gap" | "tc")`.
   * Check the Magpie signature against `manifest["magpie_feature_signature"]`.
   * Treat infinite descriptors as unfeaturisable, as Version 1 does.
   * Report imputed descriptors.
4. **Prediction.** `BundleV2.predict(prop, x)` returns the point, the clipped members and, for band gap, U4 bounds per level. Do not average unclipped members and do not reuse Version 1 radii.
5. **Support.** Build `Support` from the Version 2 `*_support.npz` and `*_training.json`, with a Version 2 cohort map (train / calibration). Disable numerical analogue correction.
6. **Registry and schema.**
   * New `model_version` values: `bandgap-m10c-e1a-v2` and `tc-m10c-lgbm-d3-v2`.
   * Capabilities as in §8.
   * Interval definition: "U4 Mondrian split conformal (two groups at a predicted 0.1 eV), composition-level calibration".
   * Keep the required warnings, adding the Tc high-temperature underprediction warning and the "no Tc interval" statement.
7. **Projects.** Add the schema 2.0.0 packet definition. Keep Version 1 packets readable and labelled.
8. **Fixtures and regression.** Regenerate Version 2 fixtures locally from the 28 parity formulas. Add contract tests for the disabled capabilities, and repeat parity through the engine and HTTP layers.
9. **Leave unchanged** the website, Research section and Version 1 bundle. Integration should be authorised separately.

## 10. Limitations

* **No independent accuracy estimate.** The bundle has no confirmation of its own. The calibration errors come from one split and serve as a stop check only.
* **Smaller training sets.** Holding out 20% means the point models never see 920 band-gap and 3,032 Tc compositions. For Tc that held-out set currently serves no interval (R2(b), R4).
* **Selection drift.** Hyperparameters chosen on fit (65%) are refitted on 80%. Tree counts and learning rates were not re-tuned for the larger set (C6).
* **Unsupported inputs.** Inputs with heavily imputed descriptors (noble gases) receive ordinary-looking predictions. They need clear warnings.
* **Featurisation cost.** About 0.12 s per composition, not yet optimised.

## 11. Files

* **Protocol and config:**
  * `research/M10C1_SERVING_CONSTRUCTION_PROTOCOL.md`;
  * `configs/m10c_serving_v2.json`;
  * the draft `research/M10B_VERSION2_SERVING_CONSTRUCTION_PROTOCOL.md`, unchanged.
* **Code:**
  * `src/bandgap_atlas/m10c_serving.py`;
  * `src/bandgap_atlas/v2_runtime.py`;
  * `scripts/m10c_build_serving.py` (phases `freeze`, `build`, `check`).
* **Tests:** `tests/test_m10c_serving.py` (11 tests). Together with the M10B and feature tests, 58 pass.
* **Aggregate evidence** in `results/milestone10c/`:
  * `freeze_receipt.json`;
  * `receipt_build.json`;
  * `receipt_check.json`;
  * `search_trials.csv`;
  * `parity_summary.csv`.
* **Local only** in `results/milestone10c/local/`:
  * the bundle;
  * `build_state.pkl`;
  * role manifests;
  * per-row `parity.csv`;
  * logs.

**Reproduce** (from the repository root):

```
DYLD_FALLBACK_LIBRARY_PATH=$PWD/.cache/openmp/libomp/23.1.6/lib PYTHONPATH=src:secondary:inference .venv-m10b/bin/python scripts/m10c_build_serving.py build
```

Then run the same command with `check` in place of `build`.

The `build` and `check` phases refuse to run unless the committed freeze matches the current protocol, config, code, inputs and roles.
