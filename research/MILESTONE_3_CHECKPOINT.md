# Milestone 3 checkpoint — 29 November 2026

**Development experiments complete; stop for independent scientific review before Milestone 4.** No predictive calibration or test outcomes were computed. The authorised private commit/push is reported in the final delivery receipt; this checkpoint does not preclaim publication. Tables are generated from saved experimental outputs by `scripts/build_milestone3_checkpoint.py`. Rounding conveys results, not physical measurement precision.

## 1. Protocol amendments and safeguards

The researcher states M2 passed independent review and authorises M3 only. `research/protocol_milestone3.md` and `configs/milestone3.json` define the new experiments; the original protocol/configuration/freezes and all M2 aggregate outputs remain unchanged by hash. First M3 freeze: `2026-11-29T11:29:01.825074+00:00`. Supplement hash: `b2196fca44177bb02906bb4bec85b73383341cf0996f4e47896ad22e37a76212`; configuration hash: `d19fbfcd842f7432986aeffbd62db7dcde2c9218429a00670ff080fd78bf8342`. Full hashes and historical inventory: `results/milestone3/freeze.json`.

The original common fold-0 system calibration/test lockbox remains computationally protected. The experiment engine receives unlocked rows/features only and rejects protected IDs. No protected targets determine new populations, scaling, fitting, thresholds or anchors. All predictive outputs are development. Historical full-data descriptive exploration precludes complete researcher blinding. The common outer test has unseen systems in both workflows; it cannot independently establish a complete random-versus-grouped benchmark.

## 2. Descriptor groups and design

Fixed XGBoost depth 6, 200 trees, all M2 fixed settings, no tuning/early stopping. Both original development workflows and identical compositions within each comparison. Magpie-safe: 126 features excluding all six GSbandgap statistics. Five disjoint categories: electronic 66 (60 valence/unfilled, six magnetic moment), electronegativity six, atomic size 12, periodic 24, miscellaneous 18. Every statistic of each removed property is removed; order/retained lists are in `descriptor_variants.json`. Fractions have 118 columns and combined 244. Supplementary electronic decompositions distinguish electron counts from GSmagmom.

Range=max−min, valence totals versus orbital counts, correlated periodic/electronegativity/size information, and fraction identities create redundancy. The historical feature quality audit documents 11 highly correlated safe-feature pairs, no identical Magpie columns. No global statistical filtering was introduced. Imputation is training-only. Ablation assesses predictive contribution conditional on redundant interactions and fixed model capacity; it does not identify physical causation or the best retuned representation.

## 3. Actual ablation results

Record-level outcomes; random n=587 (586 compositions), grouped n=569 (568 compositions). Differences are variant minus full Magpie-safe. Positive differences indicate worse error.

| workflow | variant | features | MAE/eV | RMSE/eV | R² | Δ MAE/eV | relative Δ/% | 95% interval/eV |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_composition | combined | 244 | 0.5056 | 0.8948 | 0.6473 | 0.0025 | 0.4979 | [-0.0186, 0.0227] |
| random_composition | fractions | 118 | 0.6626 | 1.0989 | 0.4680 | 0.1595 | 31.7070 | [0.1134, 0.2064] |
| random_composition | magpie_safe | 126 | 0.5031 | 0.9102 | 0.6350 | 0.0000 | 0.0000 | reference |
| random_composition | without_atomic_size | 114 | 0.5060 | 0.9126 | 0.6331 | 0.0030 | 0.5884 | [-0.0163, 0.0214] |
| random_composition | without_electronegativity | 120 | 0.4928 | 0.8834 | 0.6563 | -0.0103 | -2.0493 | [-0.0269, 0.0061] |
| random_composition | without_electronic | 60 | 0.5165 | 0.9393 | 0.6113 | 0.0134 | 2.6617 | [-0.0159, 0.0437] |
| random_composition | without_magnetic_moment | 120 | 0.5103 | 0.9104 | 0.6349 | 0.0073 | 1.4452 | [-0.0064, 0.0208] |
| random_composition | without_other | 108 | 0.4957 | 0.9021 | 0.6415 | -0.0074 | -1.4689 | [-0.0283, 0.0144] |
| random_composition | without_periodic | 102 | 0.5099 | 0.9214 | 0.6260 | 0.0068 | 1.3499 | [-0.0143, 0.0280] |
| random_composition | without_valence | 66 | 0.5203 | 0.9422 | 0.6090 | 0.0173 | 3.4317 | [-0.0112, 0.0459] |
| chemical_system | combined | 244 | 0.4915 | 0.8580 | 0.6012 | 0.0017 | 0.3382 | [-0.0194, 0.0221] |
| chemical_system | fractions | 118 | 0.6669 | 1.0469 | 0.4063 | 0.1771 | 36.1474 | [0.1221, 0.2306] |
| chemical_system | magpie_safe | 126 | 0.4898 | 0.8648 | 0.5948 | 0.0000 | 0.0000 | reference |
| chemical_system | without_atomic_size | 114 | 0.5081 | 0.9042 | 0.5571 | 0.0183 | 3.7419 | [-0.0007, 0.0380] |
| chemical_system | without_electronegativity | 120 | 0.4853 | 0.8734 | 0.5868 | -0.0045 | -0.9189 | [-0.0194, 0.0117] |
| chemical_system | without_electronic | 60 | 0.5213 | 0.8920 | 0.5689 | 0.0315 | 6.4340 | [0.0038, 0.0602] |
| chemical_system | without_magnetic_moment | 120 | 0.4864 | 0.8652 | 0.5944 | -0.0035 | -0.7073 | [-0.0183, 0.0122] |
| chemical_system | without_other | 108 | 0.4847 | 0.8587 | 0.6005 | -0.0051 | -1.0364 | [-0.0263, 0.0174] |
| chemical_system | without_periodic | 102 | 0.5117 | 0.9067 | 0.5546 | 0.0219 | 4.4649 | [0.0022, 0.0417] |
| chemical_system | without_valence | 66 | 0.5129 | 0.8769 | 0.5834 | 0.0231 | 4.7162 | [-0.0036, 0.0505] |

Removing electronic descriptors increases grouped MAE by 0.0315 eV (6.43%; interval 0.0038–0.0602 eV); periodic removal increases it by 0.0219 eV. Random-workflow effects are weaker and intervals include zero. Electronegativity and miscellaneous removal slightly improve point MAE in both workflows, with intervals spanning zero. This does not establish those properties are physically irrelevant: retained descriptors contain correlated chemical information. Combining fractions with Magpie provides no clear additional gain.

## 4. Paired uncertainty and unfamiliar-chemistry subgroups

All reported paired intervals use 2,000 chemical-system block replicates, seed 20261203, resampling entire systems with all canonical groups/measurements intact. Percentile 95% intervals describe evaluated-population uncertainty conditional on fitted models; they exclude retraining, tuning and researcher-selection uncertainty. Repeated exploratory comparisons are not multiplicity-corrected; avoid significance/causal language. Record and composition-balanced estimates, relative intervals and counts are in `paired.csv`. `metrics.csv` includes MAE/RMSE/R², zero/positive/primary-window, seen/unseen-system and analogue strata. Tiny groups retain counts with shared errors null.

| reference | subgroup | records | delta_mae_eV | ci_low_eV | ci_high_eV |
| --- | --- | --- | --- | --- | --- |
| chemical_system__ablation__magpie_safe | all | 569 | 0.0315 | 0.0038 | 0.0602 |
| chemical_system__ablation__magpie_safe | positive | 260 | 0.0424 | -0.0070 | 0.0913 |
| chemical_system__ablation__magpie_safe | zero | 309 | 0.0224 | -0.0123 | 0.0548 |
| chemical_system__ablation__magpie_safe | primary_window | 122 | 0.0427 | -0.0042 | 0.0938 |
| chemical_system__ablation__magpie_safe | seen_system | 0 | — | — | — |
| chemical_system__ablation__magpie_safe | unseen_system | 569 | 0.0315 | 0.0038 | 0.0602 |
| random_composition__ablation__magpie_safe | all | 587 | 0.0134 | -0.0159 | 0.0437 |
| random_composition__ablation__magpie_safe | positive | 290 | -0.0133 | -0.0569 | 0.0308 |
| random_composition__ablation__magpie_safe | zero | 297 | 0.0395 | 0.0018 | 0.0779 |
| random_composition__ablation__magpie_safe | primary_window | 141 | 0.0074 | -0.0299 | 0.0435 |
| random_composition__ablation__magpie_safe | seen_system | 174 | -0.0062 | -0.0563 | 0.0469 |
| random_composition__ablation__magpie_safe | unseen_system | 413 | 0.0216 | -0.0166 | 0.0581 |

The random unseen-system electronic-removal penalty is +0.0216 eV versus −0.0062 eV on familiar systems, but both intervals span zero. This is suggestive population-specific evidence, not proof that electronic descriptors uniquely solve unfamiliar chemistry. Grouped development supplies no familiar-system subgroup.

## 5. Controlled chemical-system methodology and findings

Use exactly 174 records / 173 compositions / 136 seen systems from random development. A: original training. B: collectively remove all training compositions in these 136 systems. C: three label-independent random removals from other systems, preserving all familiar support. Seeds 20261129/30/31; identical XGBoost/Magpie-safe settings and queries. These are collective system removal fits, not 136 independent leave-one-system-out fits.

| variant | train_records | train_compositions | train_systems | removed_train_records | removed_train_compositions | train_elements | seen_query_compositions | train_target_mean_eV | train_zero_fraction | mae_eV | rmse_eV |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| familiar | 2342 | 2341 | 1963 | 0 | 0 | 81 | 173 | 0.9409 | 0.5461 | 0.4247 | 0.8397 |
| unfamiliar | 2061 | 2061 | 1827 | 281 | 280 | 81 | 0 | 0.9412 | 0.5774 | 0.5217 | 0.8845 |
| control_20261129 | 2062 | 2061 | 1727 | 280 | 280 | 81 | 173 | 0.9516 | 0.5388 | 0.4331 | 0.8132 |
| control_20261130 | 2062 | 2061 | 1728 | 280 | 280 | 80 | 173 | 0.9423 | 0.5441 | 0.4422 | 0.9290 |
| control_20261131 | 2062 | 2061 | 1734 | 280 | 280 | 81 | 173 | 0.9262 | 0.5441 | 0.4254 | 0.8673 |

All controls have 2,061 training compositions, exactly matching B; they have one extra record because the conflicting duplicate group remains intact. B removes 281 records/280 compositions. Same-system removal preserves all 81 elements; one size control loses a non-query element (80 remain). Controls preserve all 173 supported queries. Query mean label is 1.0729 eV; zero fraction 0.3621. Training label/chemical distributions are not exactly matched, even though mean targets are similar. `population_checks.csv` gives actual same-system training support.

Familiar→unfamiliar MAE change: +0.09698 eV (+22.84%), paired interval [0.03311, 0.16428] eV. Unfamiliar exceeds each control by 0.0795–0.0963 eV; paired intervals [0.02284,0.15757], [0.00585,0.15028], [0.03789,0.15499] eV (seed order). Controls themselves increase MAE by only 0.0007–0.0175 eV. Evidence supports a predictive benefit of retaining related systems in this controlled population beyond this size-only removal control. It does not isolate all training-distribution differences or establish a physical causal effect. System-grouped development cannot supply this familiar contrast.

## 6. Elemental extrapolation methodology and findings

O/S/Se/Cu/Ga were fixed in M2. Evaluate only their development records, separately in both workflows. Original inclusive train, remove every occurrence of the held element, and three size-matched canonical controls preserving held-element support. Both representations share all IDs/controls. Element-excluded training has zero held-element compositions and 80 elements; other query elements remain represented. Controls match canonical counts exactly, with at most one record mismatch. Complete held-element support, remaining elements, removal counts and train/query target summaries are in `support.csv`; all three controls and positive/window/RMSE results are retained in `metrics.csv`.

| workflow | element | representation | n eval | n systems | n train excl. | removed comp. | inclusive MAE/eV | excluded MAE/eV | controls mean [range]/eV | penalty/eV | relative penalty/% | 95% penalty interval/eV |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_composition | O | fractions | 152 | 144 | 1795 | 547 | 1.2602 | 1.9261 | 1.2835 [1.2417, 1.3581] | 0.6659 | 52.8364 | [0.3871, 0.9480] |
| random_composition | O | magpie_safe | 152 | 144 | 1795 | 547 | 1.0477 | 1.7506 | 1.0671 [1.0442, 1.1061] | 0.7029 | 67.0940 | [0.5146, 0.8842] |
| random_composition | S | fractions | 81 | 73 | 2014 | 328 | 0.5985 | 1.5149 | 0.6033 [0.5815, 0.6207] | 0.9163 | 153.0985 | [0.7421, 1.0918] |
| random_composition | S | magpie_safe | 81 | 73 | 2014 | 328 | 0.4322 | 0.8264 | 0.4341 [0.4271, 0.4433] | 0.3942 | 91.2147 | [0.2927, 0.4982] |
| random_composition | Se | fractions | 99 | 81 | 2011 | 330 | 0.5178 | 1.1345 | 0.5356 [0.5273, 0.5403] | 0.6167 | 119.1145 | [0.4297, 0.8181] |
| random_composition | Se | magpie_safe | 99 | 81 | 2011 | 330 | 0.4554 | 0.6626 | 0.4752 [0.4702, 0.4783] | 0.2072 | 45.4996 | [0.1279, 0.2919] |
| random_composition | Cu | fractions | 48 | 39 | 2143 | 198 | 0.5330 | 0.6177 | 0.5309 [0.4971, 0.5545] | 0.0847 | 15.9012 | [-0.0141, 0.1925] |
| random_composition | Cu | magpie_safe | 48 | 39 | 2143 | 198 | 0.4290 | 0.6639 | 0.4725 [0.4708, 0.4741] | 0.2348 | 54.7332 | [0.1180, 0.3673] |
| random_composition | Ga | fractions | 42 | 35 | 2170 | 172 | 0.6237 | 0.9356 | 0.6340 [0.6277, 0.6460] | 0.3119 | 50.0117 | [0.1797, 0.4319] |
| random_composition | Ga | magpie_safe | 42 | 35 | 2170 | 172 | 0.4659 | 0.6079 | 0.4746 [0.4331, 0.5120] | 0.1420 | 30.4759 | [0.0670, 0.2318] |
| chemical_system | O | fractions | 111 | 91 | 1772 | 588 | 1.3251 | 1.7508 | 1.2723 [1.1989, 1.3189] | 0.4257 | 32.1262 | [0.0745, 0.7842] |
| chemical_system | O | magpie_safe | 111 | 91 | 1772 | 588 | 1.0264 | 1.6814 | 1.0387 [1.0332, 1.0480] | 0.6551 | 63.8278 | [0.4068, 0.8718] |
| chemical_system | S | fractions | 94 | 74 | 2045 | 315 | 0.7825 | 1.2553 | 0.7557 [0.7324, 0.7691] | 0.4729 | 60.4363 | [0.1747, 0.7774] |
| chemical_system | S | magpie_safe | 94 | 74 | 2045 | 315 | 0.4970 | 0.7280 | 0.5086 [0.4900, 0.5327] | 0.2309 | 46.4580 | [0.1204, 0.3479] |
| chemical_system | Se | fractions | 70 | 53 | 2000 | 359 | 0.5853 | 1.0771 | 0.5757 [0.5538, 0.6056] | 0.4918 | 84.0370 | [0.2412, 0.7827] |
| chemical_system | Se | magpie_safe | 70 | 53 | 2000 | 359 | 0.5410 | 0.6531 | 0.5410 [0.5275, 0.5510] | 0.1121 | 20.7233 | [0.0007, 0.2376] |
| chemical_system | Cu | fractions | 39 | 31 | 2152 | 207 | 0.6974 | 0.8259 | 0.7104 [0.6986, 0.7204] | 0.1285 | 18.4193 | [0.0455, 0.2243] |
| chemical_system | Cu | magpie_safe | 39 | 31 | 2152 | 207 | 0.5364 | 0.6769 | 0.5501 [0.5245, 0.5675] | 0.1405 | 26.2016 | [0.0367, 0.2453] |
| chemical_system | Ga | fractions | 33 | 29 | 2179 | 181 | 0.4899 | 0.6514 | 0.4527 [0.4021, 0.4902] | 0.1615 | 32.9728 | [0.0035, 0.3041] |
| chemical_system | Ga | magpie_safe | 33 | 29 | 2179 | 181 | 0.3411 | 0.4540 | 0.3271 [0.3037, 0.3497] | 0.1129 | 33.1125 | [0.0370, 0.1972] |

Magpie has lower excluded-element MAE than fractions in nine of ten comparisons; random-development Cu is the exception (0.664 versus 0.618 eV). This is not uniformly smaller generalisation loss. Oxygen penalties are large for both representations, and Magpie's penalty is greater than fractions in both workflows. Sulfur/selenium penalties are generally smaller with Magpie. Development support is limited, especially Cu/Ga; the elements overlap in compositions, and workflows reuse unlocked observations. M2 parameter selection used element-inclusive development labels: these are element-excluded fitted models, not element-independent algorithm development.

Supplementary penalty contrasts in `element_penalty_contrasts.csv` compare (Magpie excluded−inclusive error)−(fractions excluded−inclusive error), with paired system intervals. Negative values favour Magpie's penalty. Random S −0.5221 [−0.6794,−0.3618] eV; Se −0.4096 [−0.6053,−0.2155]; Cu +0.1501 [0.0267,0.2724]. Grouped Se −0.3797 [−0.6062,−0.1887]; several other intervals span zero. These exploratory contrasts use the existing predictions, without new fits. Label-independent potential protected-element identities/roles are saved locally in `future_element_identities.csv`; no outcomes evaluated.

## 7. Applicability-domain methodology

Six concise measures: fraction L1 and training-standardised/robust Magpie RMS Euclidean distance, each nearest and mean-five unique training neighbours. Training-only median imputation and scaling. Standard scale=max(SD,floor); robust scale=IQR unless IQR≤floor, then max(SD,floor). Feature floor=0.01×max(1,max absolute training value), in native units. Constant/near-constant columns are retained; unfamiliar values are not clipped or ignored. The floor is explicit and unit dependent, not a universal physical metric or a library default. `scaling_diagnostics.csv` reports support/floor counts; full named scales and provenance remain local. All distances and query populations are persisted locally.

After reviewing all candidates, nearest fraction L1 is selected as the **primary descriptive distance** for interpretability (bounded 0–2, no learned scaling). No candidate is accepted as a validated general error predictor or adaptive uncertainty scale. This post-development decision and target-mixture diagnostics are documented in `milestone3_analysis_notes.md`.

## 8. Distance–error relationships

Composition-level Spearman correlations; no independence-based p-values:

| experiment | measure | compositions | spearman |
| --- | --- | --- | --- |
| chemical_system__ablation__magpie_safe | fraction_l1_k1 | 568 | -0.2819 |
| chemical_system__ablation__magpie_safe | fraction_l1_k5 | 568 | -0.3408 |
| chemical_system__ablation__magpie_safe | magpie_robust_k1 | 568 | -0.2342 |
| chemical_system__ablation__magpie_safe | magpie_robust_k5 | 568 | -0.3212 |
| chemical_system__ablation__magpie_safe | magpie_standard_k1 | 568 | -0.2179 |
| chemical_system__ablation__magpie_safe | magpie_standard_k5 | 568 | -0.3060 |
| random_composition__ablation__magpie_safe | fraction_l1_k1 | 586 | -0.2003 |
| random_composition__ablation__magpie_safe | fraction_l1_k5 | 586 | -0.2585 |
| random_composition__ablation__magpie_safe | magpie_robust_k1 | 586 | -0.1322 |
| random_composition__ablation__magpie_safe | magpie_robust_k5 | 586 | -0.2349 |
| random_composition__ablation__magpie_safe | magpie_standard_k1 | 586 | -0.1157 |
| random_composition__ablation__magpie_safe | magpie_standard_k5 | 586 | -0.2367 |

Every overall correlation is negative in both workflows. Chemical distance alone does not supply the expected positive reliability ordering. Target-mixture diagnostics are post-result, not a deployable use of hidden targets: nearest-fraction positive proportions fall from 0.731 to 0.282 across first/last random quintiles and 0.726 to 0.216 grouped. Positive-label correlations are weakly positive (+0.203/+0.150), zero-label correlations negative (−0.203/−0.261). This explains an associated population mixture, without establishing a complete cause. `distance_target_strata.csv` reports all candidates, including the primary window.

`distance_correlations.csv` retains seen/unseen and analogue strata and all five element-excluded populations; `distance_quantiles.csv` reports counts, median/90th/95th errors and analogue/seen proportions. Under held-element fits, nearest-fraction correlations range from about −0.427 to +0.129: no consistent reliability relation. Strict-analogue coverage and proximity are distinct, and neither proves improved analogue prediction.

## 9. Risk–coverage findings

Retain unique compositions nearest to training, include all cutoff distance ties and all measurements. Primary risk is composition-balanced MAE; record MAE is also saved. Actual coverage can differ from requested coverage. Compare 200 seeded random subsets with the same retained counts. Random bands show subset-sampling variation, not confidence intervals.

At requested 50% coverage:

| experiment | measure | coverage | compositions | mae_eV | random_mean_eV | random_low_eV | random_high_eV |
| --- | --- | --- | --- | --- | --- | --- | --- |
| chemical_system__ablation__magpie_safe | fraction_l1_k1 | 0.5018 | 285 | 0.5868 | 0.4894 | 0.4331 | 0.5545 |
| chemical_system__ablation__magpie_safe | fraction_l1_k5 | 0.5000 | 284 | 0.6361 | 0.4860 | 0.4234 | 0.5413 |
| chemical_system__ablation__magpie_safe | magpie_robust_k1 | 0.5000 | 284 | 0.5430 | 0.4869 | 0.4298 | 0.5411 |
| chemical_system__ablation__magpie_safe | magpie_robust_k5 | 0.5000 | 284 | 0.6002 | 0.4918 | 0.4334 | 0.5600 |
| chemical_system__ablation__magpie_safe | magpie_standard_k1 | 0.5000 | 284 | 0.5337 | 0.4856 | 0.4378 | 0.5471 |
| chemical_system__ablation__magpie_safe | magpie_standard_k5 | 0.5000 | 284 | 0.5928 | 0.4870 | 0.4297 | 0.5480 |
| random_composition__ablation__magpie_safe | fraction_l1_k1 | 0.5000 | 293 | 0.5967 | 0.5022 | 0.4399 | 0.5583 |
| random_composition__ablation__magpie_safe | fraction_l1_k5 | 0.5017 | 294 | 0.6051 | 0.5031 | 0.4487 | 0.5631 |
| random_composition__ablation__magpie_safe | magpie_robust_k1 | 0.5000 | 293 | 0.5091 | 0.5051 | 0.4537 | 0.5537 |
| random_composition__ablation__magpie_safe | magpie_robust_k5 | 0.5000 | 293 | 0.5716 | 0.4993 | 0.4400 | 0.5531 |
| random_composition__ablation__magpie_safe | magpie_standard_k1 | 0.5000 | 293 | 0.5115 | 0.5004 | 0.4397 | 0.5657 |
| random_composition__ablation__magpie_safe | magpie_standard_k5 | 0.5000 | 293 | 0.6056 | 0.5016 | 0.4418 | 0.5548 |

Full composition-balanced risks are 0.5020 eV random and 0.4887 eV grouped. Retaining the closest half is worse for all six indicators in both workflows. Some low-coverage random-workflow values improve, but improvement is nonmonotonic and does not replicate in grouped development. Do not select a favourable cutoff or reverse the distance ranking post hoc. Current evidence does **not** justify assuming distance-adaptive conformal scaling will help in M4. No calibration coverage was computed.

## 10. Ridge robustness case study

Original combined Ridge remains unchanged. One post-discovery sensitivity uses the predetermined training-only support-floor scaling and the M2-selected alpha=100 in both workflows. No retuning, feature deletion or arbitrary upper clipping. XGBoost/Magpie-safe remains the nonlinear reference (MAE 0.5031/0.4898 eV).

| regime | variant | records | mae_eV | rmse_eV | p90_ae_eV | p95_ae_eV | p99_ae_eV | max_ae_eV | top_1pct_absolute_error_share | mae_without_top_1pct_eV |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| chemical_system | original | 569 | 0.7009 | 1.0311 | 1.7549 | 2.3720 | 3.2774 | 3.8965 | 0.0541 | 0.6700 |
| chemical_system | support_floor | 569 | 0.7005 | 1.0307 | 1.7345 | 2.3747 | 3.2768 | 3.8836 | 0.0542 | 0.6696 |
| random_composition | original | 587 | 9.5779 | 214.7063 | 1.9054 | 2.4487 | 4.1165 | 5201.8522 | 0.9294 | 0.6835 |
| random_composition | support_floor | 587 | 0.7164 | 1.1084 | 1.8980 | 2.3926 | 3.8646 | 5.3741 | 0.0649 | 0.6768 |

The random training SD of minimum elemental GSmagmom is 6.4248×10⁻⁶; the alternative floor for that feature is 0.01. Dividing a new value by a nearly zero SD can generate a huge standardised coordinate, which a linear model multiplies by a learned coefficient. Original maximum error is 5,201.85 eV and the largest 1% of record errors contribute 92.94% of total absolute error. The sensitivity gives MAE 0.7164 eV and max error 5.374 eV, but remains worse than XGBoost. Grouped Ridge changes negligibly. Tail-excluded MAE is descriptive only; it never replaces the original full-population score. The floor is a numerical sensitivity, not a validated universal preprocessing solution.

## 11. Analogue feasibility and preparation

| experiment | query_compositions | eligible_queries | anchors | query_anchor_edges | substitution_types | shared_anchors | training_pairs | training_matched_materials | training_chemical_systems | training_connected_components | training_largest_component |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| chemical_system__ablation__magpie_safe | 568 | 122 | 142 | 151 | 56 | 9 | 339 | 485 | 443 | 190 | 9 |
| chemical_system__element_O__magpie_safe__excluded | 111 | 4 | 4 | 4 | 2 | 0 | 290 | 416 | 377 | 162 | 9 |
| chemical_system__element_S__magpie_safe__excluded | 93 | 7 | 7 | 7 | 2 | 0 | 243 | 361 | 325 | 147 | 8 |
| chemical_system__element_Se__magpie_safe__excluded | 70 | 11 | 11 | 11 | 3 | 0 | 229 | 337 | 316 | 137 | 8 |
| chemical_system__element_Cu__magpie_safe__excluded | 38 | 0 | 0 | 0 | 0 | 0 | 303 | 420 | 392 | 161 | 9 |
| chemical_system__element_Ga__magpie_safe__excluded | 33 | 2 | 2 | 2 | 1 | 0 | 281 | 403 | 386 | 159 | 8 |
| random_composition__ablation__magpie_safe | 586 | 126 | 159 | 167 | 59 | 8 | 322 | 482 | 438 | 197 | 9 |
| random_composition__element_O__magpie_safe__excluded | 152 | 3 | 3 | 3 | 2 | 0 | 276 | 412 | 372 | 169 | 9 |
| random_composition__element_S__magpie_safe__excluded | 80 | 16 | 20 | 20 | 3 | 0 | 246 | 374 | 332 | 154 | 8 |
| random_composition__element_Se__magpie_safe__excluded | 99 | 12 | 12 | 12 | 2 | 0 | 221 | 333 | 315 | 138 | 7 |
| random_composition__element_Cu__magpie_safe__excluded | 47 | 3 | 3 | 3 | 1 | 0 | 295 | 431 | 395 | 173 | 9 |
| random_composition__element_Ga__magpie_safe__excluded | 42 | 5 | 5 | 5 | 1 | 0 | 275 | 408 | 386 | 166 | 9 |
| random_composition__system__familiar | 173 | 29 | 31 | 31 | 19 | 0 | 322 | 482 | 438 | 197 | 9 |
| random_composition__system__unfamiliar | 173 | 21 | 23 | 23 | 16 | 0 | 264 | 397 | 382 | 163 | 9 |
| random_composition__system__control_20261129 | 173 | 28 | 30 | 30 | 18 | 0 | 252 | 389 | 358 | 164 | 9 |
| random_composition__system__control_20261130 | 173 | 26 | 28 | 28 | 17 | 0 | 245 | 388 | 351 | 162 | 8 |
| random_composition__system__control_20261131 | 173 | 28 | 29 | 29 | 18 | 0 | 263 | 396 | 362 | 162 | 9 |

Original development coverage remains 126/586 random and 122/568 grouped. Element exclusion can leave very few strict anchors: grouped Cu has zero eligible queries. The whole training graphs pass the existing numeric feasibility gates, but OOF folds may not and counts alone do not establish power/diversity. Shared anchors/components add dependence beyond the primary chemical-system bootstrap. Local ranked query/anchor links use composition-only robust distance, fraction distance and canonical-ID ties; anchor labels never choose eligibility.

`MILESTONE_4_ANALOGY_DESIGN.md` specifies strict analogue, generic descriptor neighbour, conventional ML, OOF residual correction and conditional delta comparisons on identical eligible queries. Preserve measured training-anchor medians/ranges for conflicts, pure-analogue training-median fallback, conventional-ML hybrid fallback, grouped training-only OOF residual lineage and component sensitivity. No analogue prediction/correction/delta learning is implemented here.

## 12. Scientific figures and output paths

`results/milestone3/figures/`: F_descriptor_ablation, G_controlled_generalisation, H_elemental_extrapolation, I_applicability_domain, J_risk_coverage, K_ridge_robustness. Each has 300-dpi PNG plus vector PDF/SVG, explicit development labels, accessible existing palette and captions in CAPTIONS.md. Figure manifest hashes numerical sources and outputs. Record-level scatter is not shared. Layouts were visually reviewed; H/J legends moved to avoid data overlap, and K's error axis was expanded to retain the original 214.7 eV RMSE.

## 13. Actual runtime and environment

Full run: 68.587 s, 127 newly fitted models, summed fitting 51.031 s, 22,432 persisted prediction rows (including original Ridge comparisons). Repeat run: 66.171 s. Timings are measured warm-machine observations, not portable estimates. Existing Python 3.11.17 / XGBoost 3.2.0; pinned local environment and checksum-verified project OpenMP runtime preserved. No new packages/global installs/paid services.

## 14. Automated tests and actual outcomes

Actual latest JUnit: 46 tests, 0 failures, 0 errors, 0 skipped. Existing tests preserved. New tests cover full descriptor group membership/order/completeness; controls/canonical grouping/label-independent removal; training-only floor/scaling and novel constant values; distance arithmetic/neighbour support; tie-preserving composition risk/random reference; block-bootstrap pairing/reproducibility; metric consistency/small-group suppression; actual-engine protected-label mutation invariance and preservation of historical outputs. The explicit upstream Matminer future-default warning remains visible.

Smoke caught non-JSON NaN in XGBoost parameter metadata (recorded as the explicit missing-value sentinel); one new test assertion needed floating-point tolerance. Full test suite then passed. A direct reproduction-script invocation initially omitted the project runtime environment and failed to import XGBoost; the Make target supplies the documented local runtime and the complete repeat then passed. No failed fit was silently replaced or reported as success.

## 15. Reproducibility and integrity

Full repeat: 127 fits, identical selected/fixed parameters, feature ordering and training/query IDs; all 22,432 predictions reproduced within 1e-12 (maximum difference 0 eV). Metrics, paired estimates, distances, risk and support numerically reproduced. All metrics originate from persisted predictions; the verifier recomputes them and checks output hashes/development lineage. Complete population audit verifies canonical groups/system/element/control boundaries. Historical protocol/configuration/M2 outputs remain unchanged by SHA-256. Manifests retain actual source/software/configuration/raw/features/partition/output hashes and runtimes. Rights-restricted local records/models/scalers/roles/links remain excluded from Git.

Executed commands: `make milestone3-smoke`, `make milestone3`, `make verify-milestone3`, `make analyse-milestone3`, `make milestone3-figures`, `make repeat-milestone3`, `make lint`, `make test`. The combined `make reproduce-milestone3` entry point runs the smoke/full/verify/analysis/figure chain without overwriting historical baselines. Original `make reproduce` is preserved and was not used to overwrite M2 outputs during M3. Validation and figure manifests record final checks separately from this generated narrative. Runner manifests hash only fit-owned outputs so later validation/reproduction evidence cannot invalidate those fit hashes.

## 16. Unexpected and negative findings

Electronegativity ablation does not worsen point MAE; miscellaneous removal also slightly improves it. Most group effects have intervals spanning zero. Oxygen remains difficult with Magpie despite lower absolute MAE; Cu contradicts universal descriptor-extrapolation improvement. Every overall distance–error correlation is negative, and proximity rejection generally harms 50%-coverage risk. Ridge repair stabilises a catastrophic numerical failure but does not beat nonlinear prediction. Element-excluded strict-analogue availability can collapse.

## 17. Scientific interpretation and strongest contribution

The strongest current result is a controlled empirical demonstration of same-system training support improving prediction beyond the tested size-only controls, combined with chemistry-dependent elemental extrapolation and a clear failure of naive distance-based reliability. Electronic/periodic categories have modest conditional predictive contributions under grouped development; full chemical descriptors outperform pure identities more clearly than individual ablations separate them. This is a coherent investigation of what chemical familiarity buys and where composition-only ML remains unreliable. It is not an established new method or a universal physical descriptor hierarchy.

## 18. Remaining limitations and blockers

Exploratory reused development data, fixed-model conditional intervals, one allocation per workflow, limited control seeds, target/element/system-distribution differences, duplicate record-count mismatch, overlapping element populations, prior element-inclusive parameter selection and graph dependence limit inference. Custom scale floors are unit dependent. Labels lack phase/structure/measurement provenance and zeros are not confirmed metals. Existing audit exposure is acknowledged. Raw redistribution terms and some literature full-text access remain unresolved; none was silently relaxed. Independent-machine reproduction and independent scientific validation remain outstanding. Fresh-clone reconstruction of ignored M2 inputs without replacing historical runtime manifests is not automated; reconcile regenerated inputs with archived evidence rather than bypassing freeze checks. No final-test/calibration outcomes, screening, classifier, extra dataset or application.

## 19. Distinctiveness assessment

Established descriptors, holdouts, bootstrap and applicability analyses are replication/extension. The controlled comparison and negative reliability finding are useful empirical results, not a methodological novelty claim. Analogue assistance remains the leading possible distinctive contribution, but predictive gain has not been established. Preserve the central direction despite negative distance evidence and avoid forcing an industrial application.

## 20. Recommendations for Milestone 4 review

Start with strict-analogue versus conventional ML and generic-neighbour controls, identical eligible queries and explicit fallbacks. Require grouped OOF residuals before any hybrid correction and fold-level support/diversity before delta learning. Treat shared-anchor/component dependence explicitly. Do not assume a distance-derived uncertainty scale; establish a compact independent development justification before adaptive calibration, if revisited. Freeze all rules before protected outcomes. Retain inclusive windows/budgets and direct classifier control; freeze candidate identities/ranking before revealed conflicting memberships, then report pessimistic/optimistic bounds without replacement. Consider external validation/another property only after analogue assistance is evaluated and separately authorised.

## 21. Researcher learning and stop gate

`MILESTONE_3_LEARNING.md` explains descriptors, ablation, unfamiliar systems/elements, controls, numerical scaling, distances, risk, Ridge failure, block intervals, actual findings and interview answers. The researcher should defend both positive and negative findings independently. **Stop here for independent scientific review; no Milestone 4 experiments are authorised by this milestone.**
