# Milestone 5 checkpoint — protected scientific evaluation

29 November 2026. Completed M5 only; independent review required before M6. Saved numerical outputs, freezes and receipts are authoritative. Values below are rounded for reading; CSVs retain precision.

## 1. Protocol amendments

The researcher reports independent M4 approval and authorises M5/private delivery. The pre-outcome [supplement](protocol_milestone5.md) and `configs/milestone5.json` add six fixed direct classifiers, a development-selected raw-ensemble-SD screening penalty, all requested secondary element/ablation comparisons, and a separately calibrated **secondary** ensemble-adaptive diagnostic. Original M4 adaptive rejection, correction strengths, base models and constant quantiles remain unchanged. No methodological change followed protected outcome reveal. No delta learner, second dataset, external candidate discovery or application was implemented.

## 2. Frozen primary and secondary endpoints

The chemical-system workflow is primary. Its five primary endpoints are full-population base XGBoost/Magpie-safe composition-balanced MAE; strict-corrected minus base MAE on identical strict-eligible compositions; base MAE at approximately 50% retention by ensemble SD, with predicted-gap/distance/random controls; standard 90% composition coverage and mean width; and primary-window precision@20. Random-development fits use the **same** test population as a secondary comparison. Other windows, budgets, bins, subgroups, nominal levels, element exclusions, ablations and adaptive intervals are secondary. They are not independent replications or replacements for the endpoints.

## 3. Final model and screening freeze verification

M5 froze at `2026-11-29T14:49:38.800069+00:00`, before additional adaptive calibration and before protected prediction commitment `2026-11-29T14:49:54.099279+00:00`. M4 freeze, 753-composition constant calibration, raw/feature/role/model hashes and all archived M1–M4 scientific outputs passed preflight. Scientific source/configuration/model hashes are checked again on every protected phase. The first outcome receipt was written after computation at `2026-11-29T14:51:23.685744+00:00`. Timings are local evidence, not external timestamp attestation.

Method-freeze SHA-256: `dcb161d1b569ee70332ec45d013010a3d9924bab289bb84e787c4822c31a9c68`. Prediction-commitment SHA-256: `fd556d166cf4c87cb235f31b7f8e1f74294f14ee5a921d61e8f9362872cf5439`. There are 118 registry entries referencing 98 distinct models (some inclusive controls alias existing models); twelve additional frozen ensemble members per workflow remain in the M4 freeze. Model reconstruction verifies frozen bytes and fitting identities before restoring missing local files.

## 4. Protected test population

The common test has **921 source records / 921 canonical compositions / 740 chemical systems**, with no familiar training systems under either workflow. It contains 473 reported zero labels, 448 positive labels and 241 inclusive 0.8–2.5 eV hits (26.1672% prevalence). Every method/ranking retains all candidate identities before outcomes. No test compositions have conflicting source membership; ambiguity bounds therefore coincide here. Previous full-data descriptive inspection prevents complete researcher-blinding claims. This is protected held-out predictive evaluation, not external prospective validation or an official Matbench outer benchmark.

## 5. Conventional model results

| regime | method | compositions | mae_eV | rmse_eV | r2 | median_ae_eV | mean_signed_eV |
| --- | --- | --- | --- | --- | --- | --- | --- |
| chemical_system | base_xgboost | 921 | 0.4757 | 0.8097 | 0.6606 | 0.2450 | 0.0155 |
| chemical_system | combined_xgboost | 921 | 0.4600 | 0.7741 | 0.6897 | 0.2304 | 0.0208 |
| chemical_system | ensemble_mean | 921 | 0.4897 | 0.8101 | 0.6602 | 0.2603 | 0.0306 |
| chemical_system | fractions_xgboost | 921 | 0.6081 | 0.9391 | 0.5433 | 0.3632 | -0.0117 |
| chemical_system | historical_knn | 921 | 0.5601 | 0.9336 | 0.5486 | 0.2774 | 0.0196 |
| random_composition | base_xgboost | 921 | 0.4773 | 0.8013 | 0.6675 | 0.2381 | 0.0019 |
| random_composition | combined_xgboost | 921 | 0.4679 | 0.7884 | 0.6781 | 0.2189 | 0.0121 |
| random_composition | ensemble_mean | 921 | 0.4881 | 0.8044 | 0.6649 | 0.2477 | 0.0169 |
| random_composition | fractions_xgboost | 921 | 0.6138 | 0.9520 | 0.5307 | 0.3706 | -0.0336 |
| random_composition | historical_knn | 921 | 0.5592 | 0.9337 | 0.5486 | 0.2851 | 0.0055 |

The primary base MAE is 0.4757 eV. Because every test composition has one record, record and composition-balanced results coincide; both are nevertheless computed. Primary base zero/positive/window MAEs are 0.3496/0.6088/0.4425 eV. Its 90th/95th/99th-percentile and maximum absolute errors, as well as over/underprediction proportions, are in `metrics.csv`. The 99th percentile is 3.1046 eV; small mean signed error (0.0155 eV) conceals opposing zero-label overprediction and positive-label underprediction.

## 6. Chemical descriptor comparisons

| comparison | delta_mae_eV | ci_low_eV | ci_high_eV |
| --- | --- | --- | --- |
| combined_xgboost | -0.0157 | -0.0299 | -0.0012 |
| fractions_xgboost | 0.1324 | 0.0925 | 0.1754 |
| without_electronic | 0.0248 | 0.0025 | 0.0469 |
| without_periodic | 0.0108 | -0.0052 | 0.0283 |

Magpie-safe improves on elemental fractions by 0.1324 eV (21.78% of fraction MAE); the table signs use comparison minus base. Combined features improve a further 0.0157 eV in this prespecified secondary comparison. Electronic removal raises error by 0.0248 eV; periodic removal adds 0.0108 eV with an interval spanning zero. These conditional secondary intervals do not establish unique causal roles for correlated descriptors. The primary point endpoint remains the frozen Magpie model; no model was replaced after results.

## 7. Protected elemental extrapolation

| regime | element | representation | compositions | control_20261129 | control_20261130 | control_20261131 | excluded | inclusive |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| chemical_system | Cu | fractions | 80 | 0.5311 | 0.5733 | 0.6052 | 0.7131 | 0.5712 |
| chemical_system | Cu | magpie_safe | 80 | 0.5505 | 0.5336 | 0.5425 | 0.6255 | 0.5379 |
| chemical_system | Ga | fractions | 97 | 0.4380 | 0.4383 | 0.4372 | 0.7486 | 0.4472 |
| chemical_system | Ga | magpie_safe | 97 | 0.3416 | 0.3281 | 0.3033 | 0.3921 | 0.3266 |
| chemical_system | O | fractions | 238 | 1.0352 | 1.0665 | 1.0176 | 1.5940 | 0.9898 |
| chemical_system | O | magpie_safe | 238 | 0.8854 | 0.8768 | 0.8521 | 1.7745 | 0.8464 |
| chemical_system | S | fractions | 153 | 0.6230 | 0.6352 | 0.6359 | 1.5075 | 0.6064 |
| chemical_system | S | magpie_safe | 153 | 0.5033 | 0.5112 | 0.5112 | 0.7905 | 0.5184 |
| chemical_system | Se | fractions | 135 | 0.5346 | 0.5365 | 0.5394 | 1.1118 | 0.5507 |
| chemical_system | Se | magpie_safe | 135 | 0.4684 | 0.4569 | 0.4762 | 0.5776 | 0.4712 |
| random_composition | Cu | fractions | 80 | 0.5842 | 0.5895 | 0.6009 | 0.7229 | 0.5556 |
| random_composition | Cu | magpie_safe | 80 | 0.4425 | 0.4803 | 0.4729 | 0.5992 | 0.4807 |
| random_composition | Ga | fractions | 97 | 0.4779 | 0.4737 | 0.5080 | 0.7749 | 0.4812 |
| random_composition | Ga | magpie_safe | 97 | 0.3403 | 0.3019 | 0.3300 | 0.3574 | 0.3231 |
| random_composition | O | fractions | 238 | 1.0623 | 1.0383 | 1.0369 | 1.5584 | 1.0223 |
| random_composition | O | magpie_safe | 238 | 0.8677 | 0.8798 | 0.8387 | 1.6970 | 0.8706 |
| random_composition | S | fractions | 153 | 0.6338 | 0.6393 | 0.6206 | 1.5294 | 0.6172 |
| random_composition | S | magpie_safe | 153 | 0.4674 | 0.4886 | 0.4752 | 0.7604 | 0.4748 |
| random_composition | Se | fractions | 135 | 0.5731 | 0.5835 | 0.5709 | 1.1561 | 0.5577 |
| random_composition | Se | magpie_safe | 135 | 0.4683 | 0.4759 | 0.4845 | 0.6090 | 0.4943 |

All five original elements and three controls were completed on identical corresponding test compositions. Each excluded fitting population omits its element; original M3 fitting IDs, seeds, parameters and unlocked development predictions were verified before freezing. Magpie has lower excluded-element MAE in **8/10** workflow/element cells; oxygen is the exception in both. Oxygen exclusion is particularly poor (primary 1.7745 eV versus 0.8464 inclusive and 0.8521–0.8854 size controls). Descriptor utility therefore does not imply universally successful element extrapolation. Element subpopulations overlap and parameter development previously included these elements. This is fitted-model extrapolation, not wholly element-independent algorithm design. Paired inclusive/control penalties and intervals are in `element_paired.csv`. No incompatible familiar-system intervention was attempted on this all-unseen-system test.

## 8. Protected analogue-learning results

| regime | method | compositions | mae_eV | rmse_eV |
| --- | --- | --- | --- | --- |
| chemical_system | base_xgboost | 203 | 0.4876 | 0.6939 |
| chemical_system | generic_one | 203 | 0.6062 | 0.9590 |
| chemical_system | generic_selected | 203 | 0.4876 | 0.6939 |
| chemical_system | pure_strict | 203 | 0.5426 | 0.8666 |
| chemical_system | strict_selected | 203 | 0.4221 | 0.6456 |
| random_composition | base_xgboost | 190 | 0.4747 | 0.6934 |
| random_composition | generic_one | 190 | 0.5674 | 0.9763 |
| random_composition | generic_selected | 190 | 0.4747 | 0.6934 |
| random_composition | pure_strict | 190 | 0.5208 | 0.8448 |
| random_composition | strict_selected | 190 | 0.4217 | 0.6278 |

Strict alpha remains 0.5 primary / 0.25 secondary; generic alpha remains zero. On identical eligible primary queries, strict correction lowers MAE from 0.4876 to 0.4221 eV. Pure strict copying (0.5426) beats a metric-matched generic measured neighbour (0.6062), but is worse than conventional ML. Generic residual correction is mathematically identical to the base everywhere; it is a valid selected negative result, not a separate successful algorithm.

## 9. Eligible-only and full-population effects

| regime | query_compositions | eligible_compositions | coverage | distinct_anchors | substitution_types | mean_anchors_eligible | maximum_anchors |
| --- | --- | --- | --- | --- | --- | --- | --- |
| chemical_system | 921 | 203 | 0.2204 | 187 | 54 | 1.3744 | 5 |
| random_composition | 921 | 190 | 0.2063 | 178 | 58 | 1.3684 | 5 |

Primary eligible reduction is **0.0655 eV / 13.43%**; full-pool reduction is **0.0144 eV / 3.03%** (0.4757→0.4613). Secondary eligible reduction is 0.0531 eV / 11.18%; full-pool 0.0109 eV / 2.29%. The identity `eligible fraction × eligible absolute effect = full absolute effect` holds because hybrid fallback equals base. Primary fallback MAE is unchanged at 0.4723 eV on 718 compositions; secondary unchanged at 0.4779 on 731. Pure strict fallback uses the frozen training median (zero here), producing primary full MAE 0.7713 and fallback MAE 0.8360 eV. Substitutions indicate composition relationships, not shared structures/phases.

## 10. Paired uncertainty and improvement/harm

| regime | subgroup | block_kind | delta_mae_eV | relative_delta_pct | ci_low_eV | ci_high_eV | blocks | largest_block_compositions | interval_suppressed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| chemical_system | all | chemical_system | -0.0144 | -3.0349 | -0.0240 | -0.0042 | 740 | 23 | False |
| chemical_system | all | analogue_graph | -0.0144 | -3.0349 | -0.0260 | -0.0042 | 521 | 33 | False |
| chemical_system | all | systems_and_anchors | -0.0144 | -3.0349 | -0.0269 | -0.0030 | 432 | 41 | False |
| chemical_system | strict_eligible | chemical_system | -0.0655 | -13.4318 | -0.1118 | -0.0198 | 175 | 6 | False |
| chemical_system | strict_eligible | analogue_graph | -0.0655 | -13.4318 | -0.1137 | -0.0171 | 122 | 15 | False |
| chemical_system | strict_eligible | systems_and_anchors | -0.0655 | -13.4318 | -0.1202 | -0.0110 | 100 | 15 | False |
| random_composition | all | chemical_system | -0.0109 | -2.2936 | -0.0172 | -0.0046 | 740 | 23 | False |
| random_composition | all | analogue_graph | -0.0109 | -2.2936 | -0.0181 | -0.0043 | 545 | 36 | False |
| random_composition | all | systems_and_anchors | -0.0109 | -2.2936 | -0.0181 | -0.0038 | 445 | 62 | False |
| random_composition | strict_eligible | chemical_system | -0.0531 | -11.1770 | -0.0855 | -0.0229 | 168 | 5 | False |
| random_composition | strict_eligible | analogue_graph | -0.0531 | -11.1770 | -0.0858 | -0.0228 | 117 | 19 | False |
| random_composition | strict_eligible | systems_and_anchors | -0.0531 | -11.1770 | -0.0877 | -0.0207 | 97 | 23 | False |

All three primary eligible intervals exclude zero: system −0.1118 to −0.0198 eV; analogue/shared-anchor graph −0.1137 to −0.0171; combined-system graph −0.1202 to −0.0110. Full-pool intervals also exclude zero under these sensitivities. No suppression gate fires for these principal comparisons. Among 203 eligible primary queries, 58.13% improve, 34.98% worsen and 6.90% tie; mean improvement among improved queries is 0.2390 eV, mean degradation among harmed is 0.2099. Secondary fractions are 57.37/33.16/9.47%, magnitudes 0.1622/0.1206 eV. Positive-label/window whole-pool MAEs improve primary 0.6088→0.5823 and 0.4425→0.4279; secondary 0.6135→0.5924 and 0.4460→0.4434. These are conditional 2,000-replicate block intervals with fixed models/selection/calibration, no retraining or multiplicity correction; graph blocking is a sensitivity rather than proof of independence.

## 11. Reliability correlations

| regime | subgroup | measure | compositions | spearman |
| --- | --- | --- | --- | --- |
| chemical_system | all | fraction_distance | 921 | -0.2106 |
| chemical_system | all | robust_distance | 921 | -0.1341 |
| chemical_system | all | ensemble_sd | 921 | 0.7082 |
| chemical_system | all | predicted_gap_scale | 921 | 0.6851 |
| chemical_system | all | predicted_gap_proxy | 921 | 0.7041 |
| chemical_system | positive | fraction_distance | 448 | 0.0707 |
| chemical_system | positive | robust_distance | 448 | 0.0967 |
| chemical_system | positive | ensemble_sd | 448 | 0.3427 |
| chemical_system | positive | predicted_gap_scale | 448 | 0.0963 |
| chemical_system | positive | predicted_gap_proxy | 448 | 0.0785 |
| chemical_system | predicted_window | fraction_distance | 318 | 0.1258 |
| chemical_system | predicted_window | robust_distance | 318 | 0.1964 |
| chemical_system | predicted_window | ensemble_sd | 318 | 0.4939 |
| chemical_system | predicted_window | predicted_gap_scale | 318 | 0.1419 |
| chemical_system | predicted_window | predicted_gap_proxy | 318 | -0.1286 |
| random_composition | all | fraction_distance | 921 | -0.2383 |
| random_composition | all | robust_distance | 921 | -0.1258 |
| random_composition | all | ensemble_sd | 921 | 0.7388 |
| random_composition | all | predicted_gap_scale | 921 | 0.6748 |
| random_composition | all | predicted_gap_proxy | 921 | 0.6921 |
| random_composition | positive | fraction_distance | 448 | 0.0643 |
| random_composition | positive | robust_distance | 448 | 0.1408 |
| random_composition | positive | ensemble_sd | 448 | 0.3813 |
| random_composition | positive | predicted_gap_scale | 448 | 0.1125 |
| random_composition | positive | predicted_gap_proxy | 448 | 0.0701 |
| random_composition | predicted_window | fraction_distance | 319 | 0.1044 |
| random_composition | predicted_window | robust_distance | 319 | 0.2401 |
| random_composition | predicted_window | ensemble_sd | 319 | 0.4928 |
| random_composition | predicted_window | predicted_gap_scale | 319 | 0.1065 |
| random_composition | predicted_window | predicted_gap_proxy | 319 | -0.1492 |

On the primary full population, ensemble SD correlates 0.7082 with base absolute error, close to predicted gap alone (0.7041), while fraction/robust distances are negative (−0.2106/−0.1341). Within the operational predicted window, ensemble correlation remains 0.4939 while predicted gap is −0.1286. Distance correlations become weakly positive there (0.1258/0.1964). Thus the failure is of an overall/general distance-based reliability gate; distance does not fail in every conditional subset. All indicators refer to the same base predictions, not ensemble-mean point errors.

## 12. Risk–coverage results

| regime | subgroup | measure | compositions | coverage | mae_eV | p90_ae_eV | random_mean_eV |
| --- | --- | --- | --- | --- | --- | --- | --- |
| chemical_system | all | fraction_distance | 474 | 0.5147 | 0.5612 | 1.5012 | 0.4759 |
| chemical_system | all | robust_distance | 461 | 0.5005 | 0.4905 | 1.2239 | 0.4772 |
| chemical_system | all | ensemble_sd | 461 | 0.5005 | 0.1929 | 0.5444 | 0.4772 |
| chemical_system | all | predicted_gap_scale | 482 | 0.5233 | 0.2131 | 0.5673 | 0.4769 |
| chemical_system | all | predicted_gap_proxy | 461 | 0.5005 | 0.1905 | 0.4984 | 0.4772 |
| chemical_system | predicted_window | fraction_distance | 164 | 0.5157 | 0.6291 | 1.5088 | 0.7132 |
| chemical_system | predicted_window | robust_distance | 159 | 0.5000 | 0.6328 | 1.5672 | 0.7162 |
| chemical_system | predicted_window | ensemble_sd | 159 | 0.5000 | 0.4069 | 0.8698 | 0.7162 |
| chemical_system | predicted_window | predicted_gap_scale | 197 | 0.6195 | 0.6856 | 1.8175 | 0.7161 |
| chemical_system | predicted_window | predicted_gap_proxy | 159 | 0.5000 | 0.7755 | 1.5289 | 0.7162 |
| random_composition | all | fraction_distance | 466 | 0.5060 | 0.5847 | 1.5717 | 0.4778 |
| random_composition | all | robust_distance | 461 | 0.5005 | 0.4887 | 1.2722 | 0.4791 |
| random_composition | all | ensemble_sd | 461 | 0.5005 | 0.1679 | 0.4554 | 0.4791 |
| random_composition | all | predicted_gap_scale | 487 | 0.5288 | 0.2264 | 0.5950 | 0.4755 |
| random_composition | all | predicted_gap_proxy | 461 | 0.5005 | 0.1994 | 0.4916 | 0.4791 |
| random_composition | predicted_window | fraction_distance | 161 | 0.5047 | 0.6222 | 1.4228 | 0.6935 |
| random_composition | predicted_window | robust_distance | 160 | 0.5016 | 0.5172 | 1.2593 | 0.6967 |
| random_composition | predicted_window | ensemble_sd | 160 | 0.5016 | 0.4123 | 0.9254 | 0.6967 |
| random_composition | predicted_window | predicted_gap_scale | 188 | 0.5893 | 0.6735 | 1.8628 | 0.6922 |
| random_composition | predicted_window | predicted_gap_proxy | 160 | 0.5016 | 0.7679 | 1.4990 | 0.6967 |

Primary ensemble half-retention MAE is 0.1929 eV on 461/921 compositions (50.0543%), versus predicted gap 0.1905 on the same count, fraction distance 0.5612 on 474 (ties), robust distance 0.4905 on 461, and random mean 0.4772 on 461. The primary full-population comparison against predicted gap **does not show an advantage**: delta +0.0023 eV, interval −0.0474 to +0.0457. Secondary ensemble 0.1679 versus predicted gap 0.1994 also has a contrast interval spanning zero (−0.0795 to +0.0010). Equal-count sensitivity retains exactly 461 for all full-pool measures; fraction risks become 0.5604/0.5906 primary/secondary. Complete 20–100% curves and random equal-count variation are retained; no coverage chosen after reveal. Partial AURC over fixed 0.2–1.0 is primary ensemble 0.1831, predicted gap 0.2047, fraction 0.4194, robust 0.3863 eV; secondary ensemble 0.1735, predicted gap 0.2043. This secondary integrated result does not replace the fixed 50% endpoint. Rejecting queries changes the scored population, not the fitted model's full-pool accuracy.

## 13. Predicted-gap and target-mixture analyses

| regime | subgroup | compositions | retained_ensemble | retained_reference | delta_risk_eV | ci_low_eV | ci_high_eV |
| --- | --- | --- | --- | --- | --- | --- | --- |
| chemical_system | all | 921 | 461.0000 | 461.0000 | 0.0023 | -0.0474 | 0.0457 |
| chemical_system | predicted_window | 318 | 159.0000 | 159.0000 | -0.3686 | -0.4818 | -0.2481 |
| chemical_system | predicted_positive | 579 | 290.0000 | 290.0000 | -0.2165 | -0.3084 | -0.1103 |
| chemical_system | stratified_all | 921 | 462.0000 | 462.0000 | -0.1003 | -0.1574 | -0.0423 |
| random_composition | all | 921 | 461.0000 | 461.0000 | -0.0314 | -0.0795 | 0.0010 |
| random_composition | predicted_window | 319 | 160.0000 | 160.0000 | -0.3556 | -0.4813 | -0.2068 |
| random_composition | predicted_positive | 576 | 288.0000 | 288.0000 | -0.2188 | -0.3166 | -0.1166 |
| random_composition | stratified_all | 921 | 462.0000 | 462.0000 | -0.1571 | -0.2278 | -0.0990 |

At full-pool 50% retention, primary predicted-gap ranking selects **84.16% reported zeros**, versus ensemble 66.16% and full-pool 51.36%. Ensemble retains more positives (33.84% versus 15.84%) and target-window labels (20.82% versus 7.16%) at similar overall risk. Easy zero predictions account for much of the overall ordering. When the base prediction lies in 0.8–2.5 eV, ensemble retains 159/318 with MAE 0.4069 versus predicted-gap 0.7755 (delta −0.3686, interval −0.4818 to −0.2481). These ensembles retain 92.45% positives versus 68.55% for predicted-gap ranking. Secondary operational risks are 0.4123 versus 0.7679 on 160/319, delta −0.3556 (−0.4813 to −0.2068).

Primary bin counts (<0.25, 0.25–0.75, 0.75–1.5, 1.5–2.5, ≥2.5) are 342/140/131/197/111; all support selective estimates. Ensemble within-bin correlations are 0.4586/0.4099/0.4712/0.4877/0.4638. Predicted gap is stronger in the two lowest bins (0.9358/0.5201) but weaker higher (0.0884/−0.0444/0.2958). Equal retention per bin partially controls mixture: ensemble minus predicted-gap pooled risk −0.1003 eV (−0.1574 to −0.0423), both 462 retained; secondary −0.1571 (−0.2278 to −0.0990). Predicted-positive operational control also favours ensemble. This supports added error information in relevant regions without complete causal separation. Actual positive/zero/window subsets are retrospective diagnostics only; no revealed label defined candidate eligibility or ranking.

## 14. Standard conformal coverage

| regime | level | compositions | composition_coverage | mean_width_eV | median_width_eV | p90_width_eV | coverage_ci_low | coverage_ci_high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| chemical_system | 0.8000 | 921 | 0.7915 | 1.1884 | 1.4272 | 1.4912 | — | — |
| chemical_system | 0.9000 | 921 | 0.9066 | 2.0782 | 2.0592 | 2.7553 | 0.8853 | 0.9276 |
| chemical_system | 0.9500 | 921 | 0.9522 | 2.7488 | 2.5735 | 3.7838 | — | — |
| random_composition | 0.8000 | 921 | 0.7752 | 1.1441 | 1.3618 | 1.4296 | — | — |
| random_composition | 0.9000 | 921 | 0.9034 | 2.0532 | 2.0046 | 2.7152 | 0.8831 | 0.9225 |
| random_composition | 0.9500 | 921 | 0.9457 | 2.6651 | 2.4750 | 3.6560 | — | — |

The primary 90% endpoint is **90.66% composition coverage** (conditional system interval 88.53–92.76%), mean displayed width **2.0782 eV** (2.0271–2.1260). Secondary is 90.34%, width 2.0532. All record-based coverage variants coincide here. M4 quantiles are reused unchanged; no tuning/recalibration against test outcomes. Primary 80/95% empirical coverages are 79.15/95.22%. At 90%, operational predicted-window coverage is only 83.96%, actual positive coverage 89.96%, reported-zero coverage 91.33%, strict-eligible 95.07% and fallback 89.42%. Marginal adequacy does not establish subgroup or individual coverage. Dependence/chemistry shift challenge exchangeability; conditional bootstrap intervals do not restore conformal guarantees. Widths span a substantial part of the 1.7-eV primary window.

## 15. Secondary adaptive conformal diagnostics

| regime | level | composition_coverage | mean_width_eV | median_width_eV | p90_width_eV | coverage_ci_low | coverage_ci_high |
| --- | --- | --- | --- | --- | --- | --- | --- |
| chemical_system | 0.8000 | 0.8132 | 1.2401 | 0.9484 | 2.8296 | — | — |
| chemical_system | 0.9000 | 0.9186 | 1.7968 | 1.4058 | 4.1552 | 0.9003 | 0.9370 |
| chemical_system | 0.9500 | 0.9566 | 2.3018 | 1.8421 | 5.3303 | — | — |
| random_composition | 0.8000 | 0.7698 | 1.1361 | 0.8886 | 2.5164 | — | — |
| random_composition | 0.9000 | 0.9045 | 1.6871 | 1.3607 | 3.7382 | 0.8822 | 0.9248 |
| random_composition | 0.9500 | 0.9587 | 2.2068 | 1.8054 | 4.8138 | — | — |

This was a pre-test research amendment, fixed before additional calibration: same base point, frozen sample SD floored at 0.05 eV, conservative unique-composition scores and the same 753 calibration compositions. At 90%, primary coverage is 91.86% and mean width 1.7968 eV (13.54% narrower than standard); secondary 90.45%, 1.6871 eV. Primary width p90 is **4.1552 eV**, exceeding standard 2.7553 despite the lower average. Primary positive/window coverages are 87.95/89.21%, and operational-window 88.05%. Overall performance therefore hides conditional undercoverage and wide tails. The earlier M4 rejection and primary standard choice remain in force; this result is not retrospective approval under the failed development rule.

## 16. Direct classifier methodology

Six compact fixed XGBoost classifiers (two workflows × three windows): depth 3, 200 trees, learning rate 0.05, full row/column subsampling, CPU histogram/two threads, seed 20261128. Median imputation is learned only from the fitting population. Each unique training composition supplies one binary label if all reported source memberships agree; membership-ambiguous training groups are excluded for that window only. The primary window excludes one ambiguous training composition per workflow. All protected candidates remain eligible regardless of hidden membership. Scores rank candidates; no probability-calibration or material-specific success probability is claimed. Development AP/ROC AUC/Brier/log-loss and fixed threshold precision–recall behaviour are saved in `development_classification.csv`.

## 17. Development-only screening selection

| regime | lambda | pessimistic_hits_at_20 | pessimistic_precision_at_20 |
| --- | --- | --- | --- |
| chemical_system | 0.0000 | 11 | 0.5500 |
| chemical_system | 0.2500 | 14 | 0.7000 |
| chemical_system | 0.5000 | 16 | 0.8000 |
| chemical_system | 1.0000 | 17 | 0.8500 |
| chemical_system | 2.0000 | 18 | 0.9000 |
| random_composition | 0.0000 | 11 | 0.5500 |
| random_composition | 0.2500 | 14 | 0.7000 |
| random_composition | 0.5000 | 15 | 0.7500 |
| random_composition | 1.0000 | 15 | 0.7500 |
| random_composition | 2.0000 | 18 | 0.9000 |

Primary development-window precision@20 selected lambda=2 in both workflows from the preset grid; ties prefer smaller lambda. Lambda transfers unchanged to narrow/broad windows. The selection lies on the grid boundary, but the grid was not expanded. Primary classifier development AP/ROC AUC are 0.7239/0.9103; secondary 0.7431/0.9066. These are reused development results, not protected outcomes. No classifier architecture search or calibration tuning was added.

## 18. Frozen screening ranking evidence

All **42 complete orderings** (2 workflows × 3 windows × 7 strategies, including the clipping diagnostic) were persisted before outcome evaluation. Each ranks exactly 921 unique candidates, stores score/window/seed/lambda and K10/K20/K50 flags. The label-free verification recomputed identical identities, orders and selected flags; member-array means/SDs match saved point/dispersion quantities. Classifier float32 short-decimal CSV round trips differ by at most 2.98×10⁻⁸ in scores, with identical complete rankings; original rank files remain unchanged. A subsequent full inference replay matches all original files byte-for-byte. An additional post-evaluation integrity run changed every protected label in memory to alternating ±10⁹⁹; all fourteen prediction/member/scaler artifacts, scores, complete ranks and selections remained byte-identical. Official raw bytes and original outcome evidence were unchanged; this was verification, not pretest development or another outcome evaluation.

`prediction_commitment.json` hashes ten core CSVs plus four member/scaler files, actual model hashes, M4 constant and new secondary quantiles and the method freeze. `prediction_validation.json` records the checks. Raw targets are masked before identity/feature parsing; inference rejects target-bearing queries. The separate evaluator verifies the commitment before extracting labels. Candidate mutation invariance was tested on unlocked/synthetic data before test reveal. The protected commitment is `fd556d166cf4c87cb235f31b7f8e1f74294f14ee5a921d61e8f9362872cf5439`.

## 19. Actual retrospective screening results

| regime | method | hits_low | precision_low | recall_low | enrichment_low | selected_systems | analogue_coverage |
| --- | --- | --- | --- | --- | --- | --- | --- |
| chemical_system | classifier | 17.0000 | 0.8500 | 0.0705 | 3.2483 | 20 | 0.6000 |
| chemical_system | clipped_width_diagnostic | 13.0000 | 0.6500 | 0.0539 | 2.4840 | 19 | 0.1500 |
| chemical_system | ensemble_penalty | 18.0000 | 0.9000 | 0.0747 | 3.4394 | 16 | 0.4000 |
| chemical_system | point | 13.0000 | 0.6500 | 0.0539 | 2.4840 | 19 | 0.1500 |
| chemical_system | pure_strict | 14.0000 | 0.7000 | 0.0581 | 2.6751 | 18 | 1.0000 |
| chemical_system | random | 3.0000 | 0.1500 | 0.0124 | 0.5732 | 20 | 0.2500 |
| chemical_system | strict_corrected | 14.0000 | 0.7000 | 0.0581 | 2.6751 | 19 | 0.2500 |
| random_composition | classifier | 17.0000 | 0.8500 | 0.0705 | 3.2483 | 18 | 0.7000 |
| random_composition | clipped_width_diagnostic | 10.0000 | 0.5000 | 0.0415 | 1.9108 | 17 | 0.2000 |
| random_composition | ensemble_penalty | 18.0000 | 0.9000 | 0.0747 | 3.4394 | 13 | 0.4000 |
| random_composition | point | 10.0000 | 0.5000 | 0.0415 | 1.9108 | 17 | 0.2000 |
| random_composition | pure_strict | 14.0000 | 0.7000 | 0.0581 | 2.6751 | 17 | 1.0000 |
| random_composition | random | 3.0000 | 0.1500 | 0.0124 | 0.5732 | 20 | 0.2500 |
| random_composition | strict_corrected | 11.0000 | 0.5500 | 0.0456 | 2.1019 | 17 | 0.2500 |

Primary ensemble penalty finds **18/20**, compared with point **13/20**, direct classifier **17/20**, pure strict **14/20**, strict corrected **14/20**, and seeded random **3/20**. Secondary counts are 18, 10, 17, 14, 11 and 3. These are successes against reported existing labels in a retrospective pool, not newly synthesised or externally discovered materials. Constant unmodified conformal radius cannot change midpoint rankings; clipped-width geometry is explicitly diagnostic and yields the same primary-budget hits as point ranking here, without representing learned uncertainty.

## 20. Precision, recall and enrichment

Primary uncertainty precision@20 is 90%, recall 18/241=7.47%, enrichment **3.4394×** pool prevalence; point 65%, 5.39%, 2.4840×; classifier 85%, 7.05%, 3.2483×. Ensemble gains five hits / 25 precision percentage points over point ranking and one hit / five points over classification. The exact random expected hit count is **20×241/921=5.2334**, with hypergeometric 95% equal-tailed range 2–9; the seeded list happens to contain three. Random-list variation is not a generalisation interval for the learned strategy.

At primary-window K10/K20/K50, primary ensemble hits are 10/18/46, point 7/13/34 and classifier 8/17/43. Secondary ensemble 9/18/46, point 6/10/31, classifier 10/17/41: classification beats ensemble at secondary K10. Narrow primary ensemble 8/15/33 versus point 2/7/24 and classifier 7/14/31; broad 10/20/49 versus point 9/15/38 and classifier 10/20/49. All nine window/budget cells per workflow, consistent ambiguity bounds and paired hit gains against point/classifier/random are in `screening.csv`. The one-hit primary classifier contrast does not establish general superiority across independent pools.

## 21. Chemical diversity and ambiguity

Primary uncertainty top20 covers 16 systems/27 elements, versus point 19/35 and classifier 20/29. Pairwise fraction L1 diversity is 1.6129 versus 1.8335/1.3375; nearest-fraction distance 0.3786 versus 0.3615/0.2688. Robust distance is 0.2012 versus 0.3431/0.2016, ensemble SD 0.1442 versus 0.4133/0.1505 eV; strict availability is 40% versus 15%/60%. Thus uncertainty selection favours lower dispersion and somewhat greater anchor availability than midpoint ranking, with fewer systems/elements, but is not simply the closest fraction-distance set. All selected systems are globally unseen in training.

Secondary uncertainty top20 spans only 13 systems/21 elements (classifier 18/28; point 17/35), a larger concentration tradeoff. No protected composition is outcome-ambiguous in any window. General code still preserves ambiguous candidates and jointly computes pessimistic/optimistic hits, precision, recall and enrichment; shared ambiguous selections cancel in paired hit bounds. Undefined recall/enrichment are null, never zero. Exhaustive small-pool tests check these bounds. No hidden-label replacement is used.

## 22. Scientific figures and paths

[R representations](../results/milestone5/figures/R_prediction_generalisation.png), [S analogy](../results/milestone5/figures/S_chemical_analogy.png), [T reliability](../results/milestone5/figures/T_reliability_comparison.png), [U target mixture](../results/milestone5/figures/U_target_mixture_selection.png), [V conformal](../results/milestone5/figures/V_conformal_coverage.png), [W discovery](../results/milestone5/figures/W_fixed_budget_discovery.png), [X diversity](../results/milestone5/figures/X_discovery_diversity.png). Each has 300-dpi PNG and PDF/SVG versions; [captions](../results/milestone5/figures/CAPTIONS.md) and source/output hashes are saved. Protected labels/workflow roles, units and conditional intervals are explicit. Visual QA inspected all seven figures at contact-sheet scale and verified readable axes/legends without result-dependent relayout. No candidate-level scatter or identities are shared.

## 23. Automated tests and actual outcomes

Before protected generation, **73 tests passed**, zero failures/errors/skips, one visible upstream Matminer future-default warning (48.90 s). All 59 historical tests remain. New tests cover stale freeze/commitment and member tampering, outcome-bearing query rejection before model loading, protected-label mutation invariance, ranking and lambda/constant-radius correctness, clipped geometry, exact retention/whole composition multiplicities, composition coverage and conservative quantiles via preserved tests, exhaustive ambiguity/paired gain bounds, random expectations and no candidate replacement. Preparation and open smoke verification check classifier train-only unique IDs, original element exclusion/control populations and M4 prediction equivalence. All smoke statistics were independently recomputed from saved unlocked outcomes.

An initial CI test incorrectly expected an interval for eight units despite the small-group suppression rule; its fixture was corrected before freeze (point estimate unchanged). A new post-freeze read-only ranking checker initially demanded float64 precision after classifier float32 decimal serialisation; it now checks exact identities/ranks and appropriate numeric precision. This was a verification expectation issue, not changed ranking code or replaced protected evidence. A model-restoration checker also initially compared classifier summary rows positionally after sorted JSON changed window iteration order; matching by workflow/window/threshold verified identical values and frozen model bytes without another refit. No protected scientific implementation correction was required.

## 24. Reproducibility checks

Complete isolated inference/evaluation replay reproduced all ten prediction/ranking CSVs plus two member arrays/two scaling JSONs **byte-for-byte**, the outcomes byte-for-byte, and all twelve aggregate tables byte-for-byte. Original receipts/evidence remained unchanged; no method selection reopened. Separate reconstruction repeats the 90 new fits (84 historical regression/control refits and six classifiers), verifies model bytes/fitting IDs/development outcomes against the registry, and restores only missing files after all checks. 98 distinct registered models passed frozen checks; historical aliases avoid extra fitting.

Commands: `make repeat-milestone5` (writes `results/milestone5/local/reproduction`, refuses overwrite), `make verify-milestone5-models` (isolated refit, refuses overwrite), and `make restore-milestone5` (verify/restore missing models). See README for historical input prerequisites. Primary and secondary calibration scores/quantiles and all local identities/ranks/outcomes remain available with SHA-256 receipts. Same-machine numerical/byte reproduction is verified; independent-platform/fresh-complete-clone reconstruction is not claimed. The repository's existing M2/M4 isolated reconstruction procedures remain available, and M5 model restoration requires original M3 local prediction/partition inputs. All scientific source hashes remain at the pretest freeze.

## 25. Actual measured runtimes

CPU wall times from saved receipts: model preparation **51.866 s** (90 fits); protected inference/ranking **8.380 s**; protected outcome/statistics evaluation **35.661 s**; full fixed inference/statistics replay **45.153 s**; isolated model reconstruction **52.390 s** (plus 0.175 s to verify saved reconstruction). The last two are verification, not new development searches. The additional calibration phase was not separately timed; no runtime is invented. Smoke and test logs remain local. Environment: existing Python 3.11.17/macOS arm64, pinned `requirements.lock`, local checksum-verified OpenMP, no paid/global services.

## 26. Negative and unexpected findings

The primary full-pool 50% reliability comparison does not beat predicted gap alone. Pure strict copying and ensemble mean point prediction are worse than the base. Generic correction remains alpha zero. Oxygen exclusion fails badly despite descriptor advantages elsewhere. Periodic ablation has an uncertain small effect. Standard 90% marginal coverage masks operational-window undercoverage and broad intervals; adaptive mean-width gains coexist with a wider p90 and conditional undercoverage. Strict correction improves regression but adds only one primary-budget screening hit; narrow-window primary K20 correction gives five hits versus seven for base. Classifier remains a strong simple control, matching broad-window uncertainty screening and winning secondary primary-window K10. High-precision uncertainty lists cover fewer systems. No failed result is discarded.

## 27. Scientific interpretation

Chemical descriptors improve prediction beyond fractions on this protected population. Sparse strict training analogues provide useful residual information rather than replacing learned regression. Overall chemical proximity is unreliable as a universal error gate and strongly reflects target mixture. Ensemble variability adds useful ordering among operational positive-gap candidates, while the full-population primary proxy comparison is inconclusive. A frozen dispersion penalty translates this information into higher observed primary-budget precision, with a diversity cost and a very small advantage over classification. Conformal calibration yields near-nominal marginal coverage but limited individual decision resolution. None establishes structure-sensitive mechanism, causation, physical metal/semiconductor diagnosis, external generalisation or prospective discovery.

## 28. Assessment of principal hypotheses

| Prespecified question | Assessment on this held-out population |
| --- | --- |
| Chemical descriptors improve generalisation | Supported versus fractions; electronic ablation supports incremental predictive value, with correlated-feature caveats. |
| Strict correction adds information | Supported for primary eligible endpoint and block sensitivities; modest full-pool gain, low coverage and some harm. |
| Model uncertainty beats chemical distance | Supported for full-pool half-retention and operational risk; distances have limited conditional utility. |
| Ensemble beats predicted gap alone | **Not supported by the primary full-pool 50% contrast**; supported by prespecified operational/stratified secondary comparisons. |
| Conformal intervals attain coverage | Primary 90% marginal coverage near nominal, conditional undercoverage and wide intervals persist. |
| Reliability improves fixed-budget screening | Higher observed primary-window P20 than point ranking; only one hit above direct classifier, no independent-pool superiority claim. |

## 29. Strongest defensible scientific contribution

A controlled empirical account separating three things often conflated: aggregate prediction accuracy, error ranking under target-mixture shifts, and fixed-budget discovery utility. On one protected chemical-system population, strict residual analogy gives a limited but supported accuracy gain, while ensemble dispersion helps operational positive-gap prioritisation beyond a strong predicted-gap control. Their screening benefits differ substantially. The contribution is empirical and dataset-conditional; methodological novelty is unestablished and the verified prior-art/access limitations remain. The secondary fit is a robustness comparison on the same outcomes, not a new replication.

## 30. Updated limitations

One curated experimental dataset and one common protected test; previous descriptive researcher exposure; heterogeneous source labels without structural/measurement metadata; reported zeros are not independently verified metal diagnoses; overlapping elements/systems/literature/anchors; no retraining/selection uncertainty or multiple-comparison correction; fixed classifiers/penalty grid; sparse analogy; selection concentration; one-hit classifier contrast; marginal versus conditional coverage; no prospective synthesis or independent external property. Test outcomes are now consumed and must not be treated as a new tuning/development set. Restricted data/model rights and platform-specific byte reproducibility remain unresolved. Full details are appended to [limitations](limitations.md).

## 31. Recommendation regarding a second dataset

Recommend independent review of **one question**: “For a second experimental composition–property dataset without a large structural-zero target mass, does ensemble dispersion still improve fixed-retention error ranking beyond the predicted target value, while nearest-composition distance fails as a general reliability gate?” This directly tests whether the band-gap result depends on zero/positive mixture. Require credible experimental provenance, adequate chemical-system diversity/sample support, composition compatibility, usable rights and a separately frozen system-held-out evaluation. Compare the same simple controls, not a broad new model search. No dataset is selected, acquired or fitted in M5. Protected analogy evidence now also justifies considering a narrow cross-property residual-analogy replication, but that is a separate question; prioritise the reliability/target-mixture test to avoid an unfocused extension.

## 32. Proposed final research-report narrative

“Learning Beyond Familiar Chemistry” should follow chemical generalisation → representation effects → sparse residual analogy → target-mixture-aware reliability → calibration → retrospective decisions. Distinguish M2–M4 selected-development findings from M5 frozen protected endpoints. Lead with the primary workflow and endpoint hierarchy, keep the secondary fit explicitly dependent, show harmful/negative outcomes and the classifier control, and connect effect sizes to coverage, laboratory budget and chemical diversity. Use existing verified bibliography for methods and prior art; do not claim novelty or an industrial/device application from this gap window.

## 33. Recommendations for Milestone 6 and stop

Independent scientific review should audit the protected boundary, endpoint hierarchy, strongest claims, graph/system dependence, subgroup coverage and classifier/diversity tradeoffs. Then decide whether to write the final report using current evidence or approve the single focused external-property question. Resolve redistribution/provenance before any public release. Do not optimise on the consumed test, retune alpha/lambda/intervals, add a delta learner, acquire another dataset, launch an application or screen external candidates under M5. **Stop after validated private delivery.**

## 34. Researcher learning summary

The researcher should be able to explain why sparse analogue corrections yield larger eligible than full-pool effects; why low-gap ranking can look reliable merely by selecting reported zeros; why operational/bin-controlled comparisons matter; why conformal marginal coverage does not imply individual-window probability; and why a screening classifier can be competitive even when regression MAE improves. [M5 learning notes](MILESTONE_5_LEARNING.md) provide chemistry-level explanations and interview questions. Codex implemented/tested the pipeline and drafted these documents under the researcher's instructions. Implementation assistance is not evidence of independently demonstrated researcher understanding or institutional validation.
