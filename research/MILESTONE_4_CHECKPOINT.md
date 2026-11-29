# Milestone 4 checkpoint — 29 November 2026

**Chemical analogy, residual learning and uncertainty development complete. Stop for independent scientific review before Milestone 5.** Reserved calibration constructed frozen constant-scale quantiles only; no independent protected test prediction, coverage or screening outcome was computed. The private commit/push receipt is reported after remote verification. Tables are generated from saved numerical outputs by `scripts/build_milestone4_checkpoint.py`; rounding does not express measurement precision.

## 1. Protocol amendments and information boundaries

The researcher states M3 passed independent review and authorises M4 plus private delivery. Emerging direction: **Learning Beyond Familiar Chemistry: Generalisation, Chemical Analogy and Predictive Reliability in Materials Informatics.** `research/protocol_milestone4.md` and `configs/milestone4.json` were frozen before full experiments. Original M1–M3 protocols/configurations/freezes/results remain unchanged by hash. The common fold-0 calibration/test lockbox persists; other original outer folds remain descriptive. The development loader masks protected targets before auditing/features and passes only unlocked training/development rows to an engine that rejects protected IDs. Protected calibration is a separate freeze-gated operation. Prior descriptive exposure prevents researcher-blinding claims.

## 2. Strict analogy methodology and coverage

Existing same-group/non-f-block single equal-fraction substitution relationship; no structural/phase/oxidation equivalence implied. Only applicable training compositions supply measured anchors; equivalent query compositions are forbidden. Choose the lowest robust Magpie RMS distance, fraction L1 tie break, then canonical identity before labels. Scaling uses unique training compositions, training median imputation, M3 support floor. Conflicting anchors use their training-record median with ranges/source lineage retained. Pure analogue fallback is training-record median; hybrids fall back to unchanged base ML.

| regime | sensitivity | query_compositions | eligible_compositions | coverage | mean_anchors_eligible | maximum_anchors | train_compositions |
| --- | --- | --- | --- | --- | --- | --- | --- |
| chemical_system | primary | 568 | 122 | 0.2148 | 1.2377 | 4 | 2359 |
| chemical_system | exclude_conflicts | 567 | 122 | 0.2152 | 1.2377 | 4 | 2358 |
| random_composition | primary | 586 | 126 | 0.2150 | 1.3254 | 3 | 2341 |
| random_composition | exclude_conflicts | 585 | 125 | 0.2137 | 1.3280 | 3 | 2340 |

Original strict-eligible counts match M3 preparation: random 126/586, grouped 122/568. Multiple anchors do not create independent queries. `local/eligible_anchors.csv`, `selected_anchors.csv` and `anchor_values.csv` retain exact restricted lineage; only aggregate counts are shared. A fixed-strength sensitivity removes conflicting groups from both training and query evaluation, refits OOF/base models and reselects anchors without retuning; its population can change.

## 3. Generic-neighbour controls

Primary generic single neighbour uses exactly the same robust scaler, distance, tie breaks, one anchor and training labels as strict selection, without requiring substitution eligibility. Compare on identical strict-eligible queries. Historical standardised distance-weighted k=5 KNN is a separate secondary benchmark; no conflation with the metric-matched control. A generic correction masked to strict eligibility gives exactly the same fallback pattern as the strict hybrid. Generic all-query correction is also retained.

## 4. Grouped OOF residual generation

Five shuffled GroupKFold chemical-system folds, seed 20261205, separately per workflow and conflict policy. Entire canonical groups/systems are excluded from the fit generating each record's OOF prediction. Fresh imputation/model per fold, fixed XGBoost/Magpie-safe settings. Residual=reported gap−nonnegative OOF prediction; anchor residual is the median across source records. Persisted OOF predictions/fold memberships/full fitting IDs and hashes are in `local/oof_predictions.csv` and `oof_lineage.csv`. OOF fit sizes are about 80% of original training, not the final full-training base model.

No simulated-training-query correction assessment is performed. Global OOF residuals are not claimed sufficient for arbitrary nested learning; such designs require query-excluding/nested cross-fitting. Training residual correlations below are descriptive: endpoint predictions can come from different fits, with cross-model label/fitting dependence. No in-sample residual substitution.

## 5. Residual dependence findings

| subgroup | records | endpoints | spearman | pearson | mean_absolute_residual_difference_eV | same_oof_fold_fraction | regime | kind |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| all | 339 | 485.0000 | 0.3306 | 0.4118 | 0.6447 | 0.2035 | chemical_system | strict |
| all | 1722 | 2359.0000 | 0.2265 | -0.0106 | 0.5950 | 0.3531 | chemical_system | generic |
| all | 322 | 482.0000 | 0.3837 | 0.4295 | 0.6554 | 0.1988 | random_composition | strict |
| all | 1711 | 2341.0000 | 0.2303 | 0.0623 | 0.6043 | 0.3320 | random_composition | generic |

Strict residual rank correlations are positive (0.384 random/0.331 grouped). Generic diagnostic edges differ in endpoint populations, counts and duplicate-edge structure, so these aggregate correlations/differences are not a controlled causal comparison. Shared endpoints/systems/components and differing OOF models limit interpretation. All substitution/pair-type diagnostics, including negative patterns, are retained in `residual_structure.csv`; groups below ten pairs have null outcome metrics. Actual query-method comparisons are paired on the same compositions.

## 6. Pure analogue results

Composition-balanced MAE and RMSE, including eligible and fallback populations:

| regime | method | subgroup | compositions | mae_eV | rmse_eV |
| --- | --- | --- | --- | --- | --- |
| chemical_system | base_xgboost | all | 568 | 0.4887 | 0.8636 |
| chemical_system | base_xgboost | strict_eligible | 122 | 0.4281 | 0.6978 |
| chemical_system | base_xgboost | fallback | 446 | 0.5052 | 0.9037 |
| chemical_system | ensemble_mean | all | 568 | 0.5083 | 0.8713 |
| chemical_system | ensemble_mean | strict_eligible | 122 | 0.4934 | 0.8158 |
| chemical_system | ensemble_mean | fallback | 446 | 0.5124 | 0.8858 |
| chemical_system | generic_eligible_masked | all | 568 | 0.4887 | 0.8636 |
| chemical_system | generic_eligible_masked | strict_eligible | 122 | 0.4281 | 0.6978 |
| chemical_system | generic_eligible_masked | fallback | 446 | 0.5052 | 0.9037 |
| chemical_system | generic_one | all | 568 | 0.6176 | 1.2570 |
| chemical_system | generic_one | strict_eligible | 122 | 0.7004 | 1.3996 |
| chemical_system | generic_one | fallback | 446 | 0.5949 | 1.2151 |
| chemical_system | generic_selected | all | 568 | 0.4887 | 0.8636 |
| chemical_system | generic_selected | strict_eligible | 122 | 0.4281 | 0.6978 |
| chemical_system | generic_selected | fallback | 446 | 0.5052 | 0.9037 |
| chemical_system | historical_knn | all | 568 | 0.5823 | 1.0626 |
| chemical_system | historical_knn | strict_eligible | 122 | 0.5947 | 1.1290 |
| chemical_system | historical_knn | fallback | 446 | 0.5789 | 1.0437 |
| chemical_system | pure_strict | all | 568 | 0.7130 | 1.3970 |
| chemical_system | pure_strict | strict_eligible | 122 | 0.4729 | 0.8621 |
| chemical_system | pure_strict | fallback | 446 | 0.7787 | 1.5107 |
| chemical_system | strict_selected | all | 568 | 0.4809 | 0.8480 |
| chemical_system | strict_selected | strict_eligible | 122 | 0.3922 | 0.6017 |
| chemical_system | strict_selected | fallback | 446 | 0.5052 | 0.9037 |
| random_composition | base_xgboost | all | 586 | 0.5020 | 0.9087 |
| random_composition | base_xgboost | strict_eligible | 126 | 0.4415 | 0.7518 |
| random_composition | base_xgboost | fallback | 460 | 0.5185 | 0.9472 |
| random_composition | ensemble_mean | all | 586 | 0.5216 | 0.8916 |
| random_composition | ensemble_mean | strict_eligible | 126 | 0.4419 | 0.7257 |
| random_composition | ensemble_mean | fallback | 460 | 0.5434 | 0.9319 |
| random_composition | generic_eligible_masked | all | 586 | 0.5020 | 0.9087 |
| random_composition | generic_eligible_masked | strict_eligible | 126 | 0.4415 | 0.7518 |
| random_composition | generic_eligible_masked | fallback | 460 | 0.5185 | 0.9472 |
| random_composition | generic_one | all | 586 | 0.6778 | 1.3842 |
| random_composition | generic_one | strict_eligible | 126 | 0.6775 | 1.3114 |
| random_composition | generic_one | fallback | 460 | 0.6779 | 1.4035 |
| random_composition | generic_selected | all | 586 | 0.5020 | 0.9087 |
| random_composition | generic_selected | strict_eligible | 126 | 0.4415 | 0.7518 |
| random_composition | generic_selected | fallback | 460 | 0.5185 | 0.9472 |
| random_composition | historical_knn | all | 586 | 0.5727 | 1.0644 |
| random_composition | historical_knn | strict_eligible | 126 | 0.5567 | 0.9629 |
| random_composition | historical_knn | fallback | 460 | 0.5770 | 1.0905 |
| random_composition | pure_strict | all | 586 | 0.8885 | 1.6594 |
| random_composition | pure_strict | strict_eligible | 126 | 0.5940 | 1.0539 |
| random_composition | pure_strict | fallback | 460 | 0.9692 | 1.7899 |
| random_composition | strict_selected | all | 586 | 0.4952 | 0.8996 |
| random_composition | strict_selected | strict_eligible | 126 | 0.4099 | 0.6991 |
| random_composition | strict_selected | fallback | 460 | 0.5185 | 0.9472 |

Pure strict analogues beat the metric-matched generic single neighbour on eligible queries, but do not beat conventional XGBoost. Median fallback is poor on much of the ineligible population. Do not claim that strict analogue availability alone improves full-dataset accuracy. Record metrics, signed errors and zero/positive/window/seen-system strata are in `metrics.csv`.

## 7. Residual correction results

Correction=max(0,base+alpha×anchor OOF residual). Fixed strengths 0/.25/.5/.75/1; alpha=0 exactly reproduces base. Both kinds select eligible composition-balanced development MAE with smallest-alpha tie break. Random strict alpha=0.25; grouped strict alpha=0.5. Generic alpha=0 in both. No expanded search or multi-anchor architecture.

Eligible strict-corrected MAE is 0.4099 versus base 0.4415 eV random (7.15% reduction) and 0.3922 versus 0.4281 eV grouped (8.39%). Full-pool gains shrink to 1.35%/1.58% because about 79% of queries use the unchanged fallback. Strengths were selected on these outcomes; these gains are optimistic exploratory evidence, not confirmation. Strong correction (alpha=1) worsens both workflows. Grouped correction harms more eligible compositions than it improves; a smaller set of larger improvements lowers mean error.

## 8. Eligible-only/full-pool and conflict comparisons

All methods in each primary eligible comparison use exactly the same 126 or 122 compositions and source labels. Full-pool/fallback scores above preserve every canonical group's source measurements. Conflict sensitivity fixes primary selected strengths, removes conflicting training/evaluation groups and recalculates eligibility. Eligible sensitivity results:

| regime | method | compositions | mae_eV | rmse_eV |
| --- | --- | --- | --- | --- |
| chemical_system | base_xgboost | 122 | 0.4361 | 0.7102 |
| chemical_system | generic_selected | 122 | 0.4361 | 0.7102 |
| chemical_system | pure_strict | 122 | 0.4729 | 0.8621 |
| chemical_system | strict_selected | 122 | 0.3887 | 0.5952 |
| random_composition | base_xgboost | 125 | 0.4355 | 0.7163 |
| random_composition | generic_selected | 125 | 0.4355 | 0.7163 |
| random_composition | pure_strict | 125 | 0.5965 | 1.0578 |
| random_composition | strict_selected | 125 | 0.4019 | 0.6641 |

Sensitivity changes training and potentially query populations; its score difference is not attributable only to label conflicts. `conflict_common_eligible.csv` additionally compares every core method on the exact intersection of primary/sensitivity eligible identities, without refitting or changing strengths. It does not resolve physical measurement ambiguity. No query outcomes determine anchor eligibility or removal beyond the previously documented conflict sensitivity.

## 9. Paired effects and dependence sensitivity

| regime | subgroup | block_kind | delta_mae_eV | relative_delta_pct | ci_low_eV | ci_high_eV | blocks | largest_block_compositions | improved_fraction | harmed_fraction |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| chemical_system | all | chemical_system | -0.0077 | -1.5795 | -0.0258 | 0.0096 | 475 | 10 | 0.0880 | 0.1056 |
| chemical_system | all | analogue_graph | -0.0077 | -1.5795 | -0.0252 | 0.0078 | 399 | 9 | 0.0880 | 0.1056 |
| chemical_system | all | systems_and_anchors | -0.0077 | -1.5795 | -0.0269 | 0.0108 | 342 | 11 | 0.0880 | 0.1056 |
| chemical_system | strict_eligible | chemical_system | -0.0359 | -8.3935 | -0.1263 | 0.0395 | 102 | 8 | 0.4098 | 0.4918 |
| chemical_system | strict_eligible | analogue_graph | -0.0359 | -8.3935 | -0.1144 | 0.0401 | 92 | 4 | 0.4098 | 0.4918 |
| chemical_system | strict_eligible | systems_and_anchors | -0.0359 | -8.3935 | -0.1283 | 0.0499 | 76 | 8 | 0.4098 | 0.4918 |
| random_composition | all | chemical_system | -0.0068 | -1.3527 | -0.0151 | 0.0009 | 545 | 6 | 0.1024 | 0.0870 |
| random_composition | all | analogue_graph | -0.0068 | -1.3527 | -0.0146 | 0.0004 | 441 | 6 | 0.1024 | 0.0870 |
| random_composition | all | systems_and_anchors | -0.0068 | -1.3527 | -0.0149 | 0.0003 | 392 | 15 | 0.1024 | 0.0870 |
| random_composition | strict_eligible | chemical_system | -0.0316 | -7.1528 | -0.0733 | 0.0032 | 119 | 2 | 0.4762 | 0.4048 |
| random_composition | strict_eligible | analogue_graph | -0.0316 | -7.1528 | -0.0694 | 0.0016 | 103 | 3 | 0.4762 | 0.4048 |
| random_composition | strict_eligible | systems_and_anchors | -0.0316 | -7.1528 | -0.0699 | 0.0007 | 91 | 7 | 0.4762 | 0.4048 |

Differences are corrected minus base MAE. All principal intervals include zero, including graph sensitivities: the gain is promising but inconclusive. System bootstrap uses 2,000 replicates, seed 20261203, preserving canonical groups. Graph blocks join strict connected components/shared selected generic anchors; conservative blocks also join chemical systems, projected onto query nodes. Primary eligible block counts are random 119/103/91 and grouped 102/92/76 (system/graph/combined). Largest combined eligible block has seven/eight compositions. Intervals are suppressed for <20 graph blocks or a block >25% of queries; the observed effect remains reported. Code tests cover a one-block counterexample.

Intervals condition on fitted/selected models and evaluated populations, omit retraining/selection uncertainty and multiplicity, and do not establish physical causation or independent experiments. Workflows overlap and are not pooled. `paired.csv` also gives record-weighted effects, relative effects, fraction tied and magnitudes of gains/degradations for every strength and control.

## 10. Substitution-type analysis

`substitution_results.csv` gives query performance by selected strict substitution for base, pure, generic and corrected methods, with counts and small-group suppression. `residual_structure.csv` reports training OOF residual differences/correlations for all types and positive/positive, zero/zero and mixed pairs. Figure N displays only types with >=10 pairs. Counts are limited and endpoint-dependent; no physical substitution mechanism or direction-of-change model is established. Signed pair direction follows canonical IDs, not a universal chemical trend.

## 11. Delta-learning feasibility

Every full and OOF fitting subset was checked for pair/endpoint/system/component/diversity/label-support gates. Failed populations:

| regime | sensitivity | population | pairs | matched_materials | chemical_systems | connected_components | mixed_pairs | failed_gates |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| chemical_system | primary | oof_fit_0 | 195 | 312 | 290 | 131 | 9 | pairs;mixed_pairs |
| chemical_system | primary | oof_fit_1 | 232 | 356 | 320 | 147 | 9 | mixed_pairs |
| chemical_system | exclude_conflicts | oof_fit_0 | 194 | 310 | 289 | 130 | 9 | pairs;mixed_pairs |
| chemical_system | exclude_conflicts | oof_fit_1 | 231 | 354 | 320 | 146 | 9 | mixed_pairs |
| random_composition | primary | oof_fit_2 | 192 | 305 | 278 | 129 | 7 | pairs;mixed_pairs |
| random_composition | primary | oof_fit_3 | 208 | 340 | 300 | 147 | 8 | mixed_pairs |
| random_composition | primary | oof_fit_4 | 201 | 320 | 300 | 137 | 6 | mixed_pairs |
| random_composition | exclude_conflicts | oof_fit_2 | 191 | 303 | 278 | 128 | 7 | pairs;mixed_pairs |
| random_composition | exclude_conflicts | oof_fit_3 | 207 | 338 | 300 | 146 | 8 | mixed_pairs |
| random_composition | exclude_conflicts | oof_fit_4 | 201 | 320 | 300 | 137 | 6 | mixed_pairs |

The predeclared 200-pair requirement fails at 195 grouped-fold-0 and 192 random-fold-2 pairs in primary fitting; other failures remain shown. Delta learning is deferred without relaxing a gate/changing seed. No delta MAE/direction score is invented. Feasibility heuristics are not power estimates.

## 12. Ensemble methodology and findings

Twelve XGBoost members per workflow, bootstrap seeds 20261210–20261221; the estimator seed remains 20261128. Sample chemical systems with replacement; every occurrence repeats complete systems and source/composition groups. Fresh pipelines, member draws/fitting IDs/multiplicities and predictions saved locally. Mean of clipped member predictions is an alternative point estimate; SD uses ddof=1. Single-model error is the fixed target for all uncertainty comparisons.

Ensemble mean full composition-balanced MAE is 0.5216 random and 0.5083 grouped, worse than the single model's 0.5020/0.4887. Do not substitute its prediction retrospectively. Dispersion nonetheless ranks single-model error effectively. It measures training-sample/model variability, not complete experimental, structure or shift uncertainty. No ensemble-derived OOF training feature is used; consequently no OOF ensemble is required for this selected compact error model.

## 13. Prediction-dependent error scale

Five fixed predicted-gap bins [0,.25,.75,1.5,2.5,infinity). Train on unique-composition OOF predicted gaps and mean source absolute residual per composition. Bin scale=median error when >=50 compositions, otherwise global OOF median; minimum scale .05 eV. Inference input is **only base predicted gap**, never actual query gap/zero class/error. Bin/scaler parameters and support are saved locally and frozen by hash. The OOF training-to-final-fit residual shift and coarse tied bins limit precision; no large secondary model/search.

## 14. Uncertainty–error relationships

| regime | measure | compositions | spearman |
| --- | --- | --- | --- |
| chemical_system | constant_scale | 568 | — |
| chemical_system | fraction_distance | 568 | -0.2819 |
| chemical_system | robust_distance | 568 | -0.2342 |
| chemical_system | ensemble_sd | 568 | 0.7854 |
| chemical_system | predicted_gap_scale | 568 | 0.7363 |
| chemical_system | predicted_gap_proxy | 568 | 0.7451 |
| random_composition | constant_scale | 586 | — |
| random_composition | fraction_distance | 586 | -0.2003 |
| random_composition | robust_distance | 586 | -0.1322 |
| random_composition | ensemble_sd | 586 | 0.7663 |
| random_composition | predicted_gap_scale | 586 | 0.6735 |
| random_composition | predicted_gap_proxy | 586 | 0.7350 |

Ensemble SD correlations (0.766/0.785) and bin-scale correlations (0.674/0.736) exceed the negative distance correlations. Predicted gap alone also correlates strongly (0.735/0.745), so part of the signal identifies predicted-small-gap chemistry. For true zero labels, absolute error equals the nonnegative point prediction, making its perfect correlation algebraic. Actual target strata are retrospective diagnostics only.

`within_predicted_bins.csv` shows ensemble SD retains positive correlations within all five bins (about 0.449–0.679 random and 0.289–0.623 grouped), suggesting additional ordering beyond coarse predicted-gap classes. These are exploratory conditional associations, not independent proof. True positive/zero/window/seen/unseen/analogue strata are all saved, with small groups suppressed.

## 15. Risk–coverage results

| experiment | measure | coverage | compositions | mae_eV | random_mean_eV |
| --- | --- | --- | --- | --- | --- |
| chemical_system | constant_scale | 1.0000 | 568 | 0.4887 | 0.4887 |
| chemical_system | ensemble_sd | 0.5000 | 284 | 0.1349 | 0.4881 |
| chemical_system | fraction_distance | 0.5018 | 285 | 0.5868 | 0.4894 |
| chemical_system | predicted_gap_proxy | 0.5000 | 284 | 0.1443 | 0.4894 |
| chemical_system | predicted_gap_scale | 0.5581 | 317 | 0.1904 | 0.4890 |
| chemical_system | robust_distance | 0.5000 | 284 | 0.5430 | 0.4869 |
| random_composition | constant_scale | 1.0000 | 586 | 0.5020 | 0.5020 |
| random_composition | ensemble_sd | 0.5000 | 293 | 0.1207 | 0.5034 |
| random_composition | fraction_distance | 0.5000 | 293 | 0.5967 | 0.5022 |
| random_composition | predicted_gap_proxy | 0.5000 | 293 | 0.1612 | 0.5011 |
| random_composition | predicted_gap_scale | 0.5085 | 298 | 0.1749 | 0.5029 |
| random_composition | robust_distance | 0.5000 | 293 | 0.5091 | 0.5051 |

At 50% retained compositions ensemble dispersion gives base MAE 0.1207 random/0.1349 grouped, versus full 0.5020/0.4887. Closest-fraction rejection remains poor at 0.5967/0.5868. Predicted gap alone is a useful simpler control; bin-scale ties yield actual coverages 0.5085/0.5581. Complete ties and source groups are retained. Random bands use 200 equal-count composition subsets and show sampling variation, not confidence intervals or calibrated probabilities. All rankings use prediction-time quantities only.

## 16. Standard/adaptive conformal methodology

Calibration unit=unique composition, score=max source absolute error divided by its positive common scale. Constant scale=1; adaptive candidates are floored ensemble SD and OOF predicted-gap bins. k=ceil((n+1)×nominal level); kth order score, infinity if k>n. Intervals=[max(0,point−q×scale),point+q×scale], no upper clipping. One conflicting composition contributes one conservative score. This does not restore exchangeability among chemical systems/compositions or under intentional shift; no unconditional exact guarantee is claimed. A nominal interval is not individual target-window membership probability.

## 17. Development-stage interval evaluation

Three predetermined development-system splits (seeds 20261230, 20261231, 20270101), 40% pseudo-calibration systems and separate evaluation systems; base/scale models use original training only. Coverage/width is recomputed from persisted complementary-evaluation intervals, not calibration self-coverage. The three simulations overlap. Descriptive means and ranges:

| regime | measure | level | mean_coverage | minimum_coverage | maximum_coverage | mean_width_eV |
| --- | --- | --- | --- | --- | --- | --- |
| chemical_system | constant_scale | 0.8000 | 0.8323 | 0.8269 | 0.8424 | 1.3994 |
| chemical_system | constant_scale | 0.9000 | 0.9033 | 0.8866 | 0.9294 | 2.0079 |
| chemical_system | constant_scale | 0.9500 | 0.9547 | 0.9542 | 0.9552 | 3.1541 |
| chemical_system | ensemble_scale | 0.8000 | 0.8061 | 0.7910 | 0.8220 | 1.2214 |
| chemical_system | ensemble_scale | 0.9000 | 0.9046 | 0.9015 | 0.9068 | 1.6962 |
| chemical_system | ensemble_scale | 0.9500 | 0.9489 | 0.9456 | 0.9548 | 2.1547 |
| chemical_system | predicted_gap_scale | 0.8000 | 0.7950 | 0.7708 | 0.8149 | 1.1500 |
| chemical_system | predicted_gap_scale | 0.9000 | 0.8979 | 0.8825 | 0.9096 | 1.9792 |
| chemical_system | predicted_gap_scale | 0.9500 | 0.9643 | 0.9599 | 0.9689 | 2.7982 |
| random_composition | constant_scale | 0.8000 | 0.7651 | 0.7343 | 0.7920 | 1.2721 |
| random_composition | constant_scale | 0.9000 | 0.8892 | 0.8600 | 0.9117 | 2.1188 |
| random_composition | constant_scale | 0.9500 | 0.9554 | 0.9229 | 0.9803 | 3.1935 |
| random_composition | ensemble_scale | 0.8000 | 0.7612 | 0.7200 | 0.7859 | 1.2084 |
| random_composition | ensemble_scale | 0.9000 | 0.8901 | 0.8829 | 0.8946 | 1.7584 |
| random_composition | ensemble_scale | 0.9500 | 0.9554 | 0.9429 | 0.9662 | 2.4029 |
| random_composition | predicted_gap_scale | 0.8000 | 0.7697 | 0.7086 | 0.8006 | 1.2880 |
| random_composition | predicted_gap_scale | 0.9000 | 0.8834 | 0.8400 | 0.9155 | 2.0654 |
| random_composition | predicted_gap_scale | 0.9500 | 0.9478 | 0.9171 | 0.9718 | 2.7118 |

Adaptive ensemble mean 90% widths are 1.7584/1.6962 eV versus constant 2.1188/2.0079 eV (random/grouped), with similar 90% coverage. Nevertheless it fails the predeclared cross-workflow rule: random mean 80% coverage 0.7612 <0.7700. Constant also under-covers there (0.7651), so this gate failure does not prove adaptive methods uniquely fail. Bin scale fails 5% width-improvement and coverage criteria. **Neither adaptive method is accepted; standard constant-width is retained.** All criteria/failures remain in `selection.json`; no threshold was relaxed after outcomes.

## 18. Reserved calibration status and frozen settings

All model/correction/ensemble/scale/calibration/screening-interface settings were frozen at `2026-11-29T12:50:59.575102+00:00` in `final_method_freeze.json`, including exact inference-code and fitted-model hashes, before calibration extraction. Primary conformal point model is fixed conventional XGBoost; selected strict/generic and ensemble point controls are separately frozen. Only base constant-scale quantiles were constructed using **754 records / 753 compositions / 593 systems**. No method selection, uncertainty redefinition, empirical self-coverage or protected test predictions.

| regime | measure | level | quantile | quantile_rank | calibration_records | calibration_compositions | calibration_systems |
| --- | --- | --- | --- | --- | --- | --- | --- |
| chemical_system | constant_scale | 0.8000 | 0.7456 | 604 | 754 | 753 | 593 |
| chemical_system | constant_scale | 0.9000 | 1.3777 | 679 | 754 | 753 | 593 |
| chemical_system | constant_scale | 0.9500 | 1.8919 | 717 | 754 | 753 | 593 |
| random_composition | constant_scale | 0.8000 | 0.7148 | 604 | 754 | 753 | 593 |
| random_composition | constant_scale | 0.9000 | 1.3576 | 679 | 754 | 753 | 593 |
| random_composition | constant_scale | 0.9500 | 1.8280 | 717 | 754 | 753 | 593 |

Calibration predictions/scores remain local, receipt hashes in `reserved_calibration.json`. These are construction quantiles, not independent empirical coverage results. They apply to the frozen base model, not automatically to corrected or ensemble point predictions. Protected empirical coverage remains M5.

## 19. Scientific figures

`results/milestone4/figures/`: L_strict_analogue_prediction; M_residual_correction; N_substitution_residuals; O_uncertainty_comparison; P_risk_coverage; Q_conformal_development. Each 300-dpi PNG plus PDF/SVG, explicit development labels, accessible existing palette, saved-source hashes and CAPTIONS.md. N uses sufficiently supported aggregate pairs only; no individual scatter. Q uses separate development evaluation only, no reserved coverage. Visual inspection corrected legend/data overlap, title lengths and O's correlation axis to show the full +1 algebraic correlation.

## 20. Actual runtime and environment

Full run 96.292 s; 52 fits, summed fit/predict time 56.503 s; 28,872 persisted development prediction rows. Complete repeat 106.231 s. Scratch reconstruction 107.722 s. These are measured same-machine warm times, not portable budgets. Existing Python 3.11.17 / XGBoost 3.2.0 and local checksum-verified OpenMP preserved; no dependency/global installation or paid service.

## 21. Automated tests and actual outcomes

Latest JUnit: 59 tests, 0 failures, 0 errors, 0 skipped. Historical tests preserved. New tests cover strict/generic anchor rule/ties/label-independence/canonical exclusion, conflicting-anchor medians/source lineage, OOF completeness/system isolation and held-fold label mutation, fitted-residual rejection, alpha-zero/fallback correctness, complete/reproducible system bootstrap, OOF error-bin inference inputs, conformal order statistic/infinity/scale/lower clipping, conservative composition scores, independent pseudo roles/recomputed interval metrics, graph dependence/interval suppression, protected-label input mutation and pre-freeze calibration gate, immutable screening conflicts/random ordering/invalid intervals. One upstream future-default warning remains visible.

A new graph test caught loss of the observed point effect when only one bootstrap block remained; corrected to preserve the estimate while suppressing its unsupported interval. Development aggregates were recomputed from persisted outputs before freeze. A figure-generation array-index error was corrected. Final repeat-use reconstruction caught empty family tags being parsed as NaN; lossless CSV parsing and a roundtrip integrity test corrected it without overwriting input or result bytes. No fit or result was replaced. Smoke-first and lint checks passed; failures were not hidden.

## 22. Reproducibility and fresh reconstruction

Complete repeat reproduced all 28,872 predictions exactly (maximum difference 0 eV), plus OOF residuals/lineage, anchors, ensemble draws/scales, pseudo intervals, aggregates and selected procedures, within 1e-12 tolerance. No reserved labels used in the rerun. Metrics/inference derive from saved predictions and graph assignments. Full hashes, parameters, seeds, versions and runtimes are in manifests.

The new scratch reconstruction regenerates official-row identities/features/roles/pairs and historical baselines, checks original feature/role hashes and numerical outputs, and copies only missing ignored files. It refuses to overwrite conflicting existing inputs or tracked evidence. An empty same-machine destination reconstructed 71 ignored files, byte-identical features/roles and numerically matching historical predictions, preserving all archived outputs. `make reconstruct-inputs` now supports a fresh checkout before M4; it is not a claim of independent-machine/package reproduction. Receipts: `reconstruction.json` and `restoration_verification.json`; `make restore-milestone4` verifies all 79 frozen local artifacts against an isolated refit before copying only missing files. Procedural details in README. No freeze bypass or historical timing-manifest overwrite.

## 23. Negative/unexpected findings

Pure strict analogues do not beat conventional ML. Most queries have no strict anchor. Selected residual gains are small full-pool and all principal intervals include zero; large strengths harm accuracy and grouped correction harms more queries than it improves. Generic correction selects no correction. Ensemble mean MAE worsens despite useful dispersion. Both adaptive candidates fail the utility rule even though ensemble-scaled widths improve. Constant 80% pseudo coverage also falls short in random development. Delta feasibility fails. All are retained.

## 24. Limitations and blockers

Repeated development selection and overlapping workflows/simulations, limited anchor coverage/substitution support, OOF smaller-fit residual shift, possible cross-model label dependence, shared graph endpoints, incomplete experimental provenance, missing compound structure and retained conflicting labels constrain conclusions. Block intervals omit fitting/selection uncertainty. Coarse bins/floors and three pseudo splits may reject useful adaptive methods or misestimate coverage. Chemical dependence/shift prevents unconditional conformal guarantees. Dataset redistribution and some full-text access remain unresolved; raw/record-level artifacts/models are local. Independent scientific and external-platform validation remain outstanding; no final-test/screening/secondary-dataset result.

## 25. Strongest emerging contribution

The clearest result is an empirical distinction: chemical information/support can help point prediction, yet chemical distance fails as a reliability ranking, while model-derived dispersion ranks errors much better and retains within-predicted-gap-bin information. Strict OOF-residual assistance is a possible small additional contribution, not confirmed novelty or robust superiority. Existing descriptors, analogy, cross-fitting and conformal methods are established; frame the work as a controlled empirical investigation.

## 26. Second-dataset strategic assessment

Finish protected M5 evaluation before widening scope. If further evidence is warranted, a compact replication of distance-versus-model reliability and target-mixture behaviour (direction B) currently has a clearer rationale than broad transfer of an unconfirmed small analogue gain. Another experimental property (direction A) becomes more useful if M5 confirms analogy and the proposed property has adequate strict pairs and measurement provenance. A second dataset should test a specific generalisation question, not increase project size. None was acquired/modelled; any next dataset requires independent review.

## 27. Proposed Milestone 5 design

Review this checkpoint, then freeze confirmatory point/uncertainty/screening comparisons before a single protected test evaluation. Preserve common test identities and development-derived settings; the common test is system-held-out in both workflows and not a complete random outer benchmark. Compare base, strict/generic controls and frozen selected hybrids on identical eligible/full populations with both weightings and dependence intervals. Evaluate constant conformal coverage/width on independent protected test compositions using the saved construction quantiles. New secondary point-model calibration, if approved, must use already frozen procedures and cannot select models using calibration outcomes.

Prepared prediction-only ranking interfaces support regression/pure/hybrid midpoint distance, uncertainty penalty, direct-classifier scores and seeded random ranking; no protected rankings executed. Keep inclusive windows .8–2.5, 1–2 and .5–3 eV and unique K10/20/50. Direct classifier fitting/procedure still needs its M5 development-only specification/freeze; it is not trained in M4. Candidate identities/rankings precede target inspection; conflicts yield pessimistic/optimistic hit bounds without removal/replacement. No nominal interval-to-membership probability conversion. Any tuning uses permitted development/internal pseudo-calibration only, never reserved calibration or final test outcomes.

## 28. Researcher learning and stop condition

`research/MILESTONE_4_LEARNING.md` explains chemistry/substitution limits, strict versus generic neighbours, OOF residuals/correction, deferred delta learning, ensemble variability, error bins, conformal assumptions, real findings and interview answers. It explicitly distinguishes AI implementation from the researcher's actual work and understanding. **Stop after M4 for independent scientific review; no M5 protected evaluation, full screening, second dataset or external discovery is authorised here.**
