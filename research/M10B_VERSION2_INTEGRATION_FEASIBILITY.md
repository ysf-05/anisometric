# Version 2 integration feasibility: band-gap E1a-U4 and Tc LightGBM-D3

8 December 2026. This is an assessment only. No serving model, engine, website or Research section was changed. Building a Version 2 serving bundle needs separate authorisation.

## 1. What would be served

| | Band gap | Tc |
|---|---|---|
| Point | **E1a**: equal-weight mean of LightGBM-D3 and LightGBM-D2 ([Stage B results](MILESTONE_10B_STAGE_B_RESULTS.md) §8) | **LightGBM-D3**: one tuned LightGBM on the correlation-filtered Tc D2 ([Tc Stage B results](MILESTONE_10B_TC_STAGE_B_RESULTS.md) §8) |
| Interval | **E1a-U4**: Mondrian split conformal, two calibration groups split at a predicted 0.1 eV gap; 80/90/95% | **None confirmed** for LightGBM-D3. Options (a)–(c) in Tc results §8 await a researcher decision |
| Confirmed gain | −20% composition-balanced MAE against Version 1 O0 | −11.1% composition-median MAE against Version 1 O0-Tc (small-data regime; not distinguishable from Version 1 FR-Tc) |
| Main limits | Wide gaps underpredicted; no robustness to unseen elements (S holdout worse than O0) | High-Tc underprediction (bias −14 K at Tc ≥ 77 K); predicts conditional Tc only |

## 2. Shared requirements

* **One featurisation path.**
  * Both properties use the same 30-column Matminer composition block (`m10b_stage_a.d2_block`: Stoichiometry, ValenceOrbital, IonProperty fast, BandCenter, TMetalFraction and AtomicOrbitals).
  * Band-gap D2 adds this block to its Magpie-safe set.
  * Tc D2 adds it to Magpie-safe plus elemental fractions.
  * Each D3 is a frozen column index list chosen at training time.
  * Matminer 0.9.3 and pymatgen are already pinned in the project.
* **LightGBM runtime.**
  * The Version 1 engine (`inference/bandgap_engine/artifacts.py`) loads only native XGBoost boosters and refuses request-time pickles.
  * Version 2 needs native LightGBM text models (`lightgbm.Booster(model_str=…)`), hash-bound like the current boosters.
  * LightGBM is **not** in `pyproject.toml` or `requirements.lock`; it exists only in the local M10B environment. Adding it needs a pinned dependency and a licence record (MIT).
* **Missing values.**
  * Version 1 uses frozen training-median imputation with indicators.
  * The M10B LightGBM models were trained on raw D2 with native missing-value handling (the Tc D2 block has 385 missing values across 15,164 compositions).
  * Serving must reproduce the training treatment exactly, not apply the Version 1 imputer.
* **Feature compatibility.** `check_feature_compatibility` and the feature signature must cover the larger D2 schema, with order, names and hashes frozen in the bundle manifest.

## 3. Scientific prerequisites (not engineering)

1. **A serving-construction protocol.** Stage B models were trained per unit on subsets, and their selected hyperparameters vary by unit. A serving model must be **refit on all available labelled data** under a pre-specified rule that covers:
   * the hyperparameter choice: for example, rerun the frozen 40-configuration search with an inner selection split, or adopt a fixed configuration chosen by a stated rule;
   * the composition-median targets (Tc);
   * the calibration split for band-gap U4.

   The conformal guarantee only holds if the calibration compositions are held out from fitting. That costs training data, and the cost must be stated.
2. **Tc intervals.** Choose option (a), (b) or (c) of Tc results §8. Under (a), the Tc interface shows no calibrated interval, as in Version 1.
3. **Version 1 auxiliary capabilities.** Version 1 serves seed-ensemble spread, a predicted error scale, chemical support/distance and projections around its XGBoost points. These belong to the Version 1 models. Either rebuild them for the Version 2 points or remove them; mixing Version 1 spread with Version 2 points would be inconsistent.
4. **Warnings and estimands.** Keep the required warnings:
   * band gap: experimental reported gaps; zero means reported zero;
   * Tc: known superconductors only, conditional Tc and a composition-median estimand, plus a new high-Tc underprediction warning.

## 4. Effort and risk

| Work item | Size | Risk |
|---|---|---|
| D2 featuriser in the engine (shared) plus D3 index lists | Small–medium | Matminer featurisation speed and failures for unusual formulas (not timed here). Needs unfeaturisable-formula handling, as Version 1 has |
| Native LightGBM loading, manifest, hashes | Small | New pinned dependency |
| Band-gap Mondrian U4 quantiles (JSON) and the engine interval path | Small | The engine currently has only constant `standard_base` intervals for band gap |
| Refit both properties under the serving-construction protocol | Small compute (minutes per property) | Scientific: the protocol must be frozen first |
| Rebuild or drop the auxiliary capabilities | Medium | Scope decision |
| Fixtures, contract tests, provenance, registry `model_version` | Medium | Application change; needs separate authorisation |

**Verdict.** Integrating both recommendations into one Version 2 bundle is **feasible**, and the two share most of the new machinery (D2 featuriser and LightGBM runtime). The blocking items are decisions rather than engineering:

* the serving-construction protocol;
* the Tc interval option;
* the treatment of the Version 1 auxiliary outputs.

Inference cost is negligible: about 0.1 s per 1,000 compositions for the models, with featurisation not yet measured.
