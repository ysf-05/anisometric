# Learning Beyond Familiar Chemistry: Generalisation, Chemical Analogy and Predictive Reliability in Materials Informatics

Paper-style draft for independent scientific review — 29 November 2026. Not submitted, accepted or finally typeset. The interactive application described below is planned, not completed.

## Abstract

Composition-based prediction can support materials research, but accuracy, chemical generalisation, error ranking, uncertainty coverage and experimental prioritisation are different objectives. We investigated these distinctions using reported experimental band gaps and a focused replication on superconducting critical temperatures. On 921 protected band-gap compositions from 740 unseen systems, Magpie-safe XGBoost reduced MAE 21.78% relative to elemental fractions. Strict training-analogue OOF residual correction reduced eligible MAE 0.4876→0.4221 eV on 203 compositions, with system/graph intervals below zero; sparse availability limited full-population improvement to 3.03%. Ensemble SD did not outperform predicted gap at the primary full-pool half-retention endpoint, although operational and stratified comparisons supported additional ordering. Frozen window screening found 18/20 hits versus 13/20 for midpoint ranking and 17/20 for classification. Standard nominal 90% intervals covered 90.66%, with broad widths and conditional limitations.

The separate Tc holdout contained 3,033 compositions/672 systems. Principal MAE was 9.5315 K versus 9.3173 K for fractions. Nearest-composition distance again correlated negatively with error despite no exact-zero targets. Ensemble half-retention MAE 4.1735 K did not beat a grouped-OOF predicted-temperature scale 4.0679 K (difference 0.1056 K; interval −0.2355 to 0.6407). Prespecified within-bin retention favoured ensemble by 1.1274 K, with limitations from coarse bins and dependence. These findings support target-mixture-aware evaluation and limited conditional utility, rather than universal ensemble or descriptor superiority. The contribution is controlled empirical extension and cross-property replication of established methods; prospective discovery and algorithmic novelty are not established.

## 1. Introduction

Materials discovery requires more than a small average prediction error. A useful model must cope with unfamiliar chemistry, indicate when its predictions are likely to be poor, and help choose experiments for an objective under a limited budget. A method can improve one of these tasks while contributing little to another. Chemical similarity may transfer useful residual information without furnishing a reliable global error score; an error-rejection rule may preferentially retain easy targets instead of experimentally desirable candidates.

This study follows chemical representations and generalisation through sparse experimental analogy, predictive reliability, conformal assessment and retrospective prioritisation. A second experimental property tests whether the band-gap reliability pattern depends on its large zero-label population. Different chemistry/curation prevents causal attribution solely to target distributions. The eventual model-backed interface is a practical translation objective; scientific limitations determine its supported capabilities.

## 2. Research questions and endpoint hierarchy

The primary band-gap workflow groups chemical systems; a random-composition development fit is secondary on the identical protected outcomes, not independent replication. Prespecified primary endpoints are base full-population composition-balanced MAE; strict-corrected minus base eligible MAE; base risk at approximately 50% ensemble-SD retention against strong controls; standard 90% composition coverage/mean width; and primary-window precision@20. Other workflows/budgets/windows/levels/subgroups are secondary.

The Tc primary endpoint is deliberately stronger: ensemble-SD minus grouped-OOF predicted-temperature-scale median-label MAE at exactly 50% retention. Equal retention within frozen predicted-temperature bins is key secondary. The two properties' endpoints are related methodological tests, not interchangeable replications or a pooled significance analysis. No endpoint/direction was selected from protected results.

## 3. Related literature and originality

[Zhuo et al.](https://doi.org/10.1021/acs.jpclett.8b00124), [Matbench](https://doi.org/10.1038/s41524-020-00406-3) and [Magpie/Matminer](https://doi.org/10.1016/j.commatsci.2018.05.018) establish the data and descriptor context. [Meredig et al.](https://doi.org/10.1039/c8me00012c) and [Chen–Ye](https://doi.org/10.1016/j.commatsci.2026.115027) motivate chemistry-shift evaluation; the latter closely overlaps the exact-dataset reliability framework. [Borg et al.](https://doi.org/10.1039/d2dd00113f) distinguish predictive performance from discovery outcomes. [Yang–Ceder](https://doi.org/10.1103/PhysRevB.88.224107) provides chemical-substitution precedent; correction learning has extensive prior art, including [Ramakrishnan et al.](https://doi.org/10.1021/acs.jctc.5b00099). Our compact experimental-anchor residual construction is not claimed as a newly established general method.

[Hamidieh](https://doi.org/10.1016/j.commatsci.2018.07.052) and [Stanev et al.](https://doi.org/10.1038/s41524-018-0085-8) model reported superconducting temperatures; [Sizochenko–Hofmann](https://doi.org/10.3390/molecules26010008) examine duplicate-data concerns. [Ling et al.](https://doi.org/10.1007/s40192-017-0098-z), [SelectiveNet](https://proceedings.mlr.press/v97/geifman19a.html) and [Jacobs et al.](https://arxiv.org/abs/2406.15650) establish uncertainty-guided decisions, selective risk and accessible materials models. We do not implement SelectiveNet or claim to reproduce every cited method. Full-author preprints/publisher text were available for some sources; others informed the review at metadata/abstract/indexed-method level only. Access limits and bibliographic verification are recorded in the literature notes. The appropriate contribution label is controlled empirical extension and cross-property replication, with a distinctive application-oriented combination of established components; methodological novelty remains unproven.

## 4. Datasets, provenance and measurement estimands

Band-gap data contain 4,604 records/4,601 canonical compositions/3,705 systems, with 2,450 reported zeros retained. Zeros are labels, not independently verified diagnoses of metallicity; three conflicting equivalent-composition pairs remain. Formula alone cannot specify phase, dimensions or measurement conditions. Raw compressed bytes match installed Matminer metadata.

The [UCI 464 dataset](https://doi.org/10.24432/C53P47) contains 21,263 records/15,164 exact canonical compositions/3,365 systems/77 elements. Formula strings and 86 elemental amount columns agree; precomputed features are not used. There are 2,422 repeated compositions, 2,375 with conflicting temperatures (median range 2.19 K, maximum 125 K). All records are preserved; fitting and primary Tc evaluation use one median per composition. Individual-measurement error gives every composition equal total weight, targeting a different estimand. Exact source duplicates, repeated measurements and equivalent formula-unit multiples are distinguished.

The Tc dataset samples reported superconductors and excludes zero/missing Tc upstream. A Tc regressor is not a superconductivity detector. Pressure/structure/reference metadata are absent from the supplied package. Exact-zero mass differs from band gaps, but so do chemistry, curation, dependence and target estimands. Whole-data descriptive audits preceded predictive development, precluding complete researcher blinding.

## 5. Chemical representations

Fixed 118-element fractions and 126 permitted Magpie statistics were used; all six elemental GSbandgap statistics are excluded for consistent comparison. Feature tables/ordering/checksums are fixed. Imputation and any scaling are learned only on fitting populations. Descriptors encode elemental statistics, not compound structure or an experimentally established mechanism. Correlated ablations assess conditional predictive contribution rather than physical causality.

## 6. Model development and validation safeguards

Band-gap development selected compact conventional baselines before the common protected system holdout was evaluated. Calibration was reserved for fixed interval construction. Models were not refitted on development/calibration labels merely to improve the test. The common 921-composition holdout has unseen systems under both fitted workflows, so this is not a complete random-versus-grouped outer benchmark.

Tc uses one identity-only size-balanced 60/20/20 system allocation: 9,098 training/3,033 development/3,033 test compositions (2,021/672/672 systems). A greedy decreasing-system-size assignment balances unique-composition counts with a predetermined tie seed; no target-based redraw. Dummy median, fraction XGBoost, principal Magpie XGBoost and descriptor KNN use fixed settings, including depth 6/200 trees/lr 0.05 for XGBoost, inherited as an architecture rather than transferred weights. No new hyperparameter search, ablation/element study or conformal study was conducted for Tc.

## 7. Controlled chemical generalisation

An earlier exploratory band-gap development intervention removed same-system support for an identical 173-composition query population. MAE increased 0.4247→0.5217 eV (paired system interval 0.0331–0.1643 for the change), while three size controls gave 0.4254–0.4422. Remaining chemical/target shifts prevent causal isolation. Protected elemental experiments favour descriptors in eight of ten overlapping cells, but oxygen exclusion remains poor: primary Magpie MAE 1.7745 eV versus 0.8464 inclusive. Element-inclusive algorithm development limits fully element-independent claims.

## 8. Chemical analogue-assisted residual learning

A strict analogue replaces one element by a same-group non-f-block element at preserved fractions. Its composition relationship does not establish isostructurality. Training-only grouped OOF residuals supply a correction to the conventional model; robust descriptor distance/fraction/canonical ties select one anchor without query labels. Strengths were chosen on development; no eligible anchor gives unchanged base fallback. Pure copying uses the frozen training median fallback. Generic alpha 0 is a valid selected control, mathematically equal to base.

On 203 eligible protected band-gap compositions, base MAE 0.4876 eV falls to 0.4221 (13.43%). Chemical-system delta interval is −0.1118 to −0.0198 eV; analogue/shared-anchor and combined-system sensitivities also exclude zero. Full-pool improvement is 0.0144 eV/3.03%, limited by 22.04% availability. About 35% of eligible corrections harm; pure strict copying 0.5426 eV is worse than base. These conditional effects do not include retraining/selection uncertainty.

The Tc optional gate was fixed before correction performance. Counts were sufficient (639 training pairs/962 matched nodes), but one OOF fitting population exceeded the 85% proxy-category cap: 560/656 nodes in heterogeneous “other”. This is a conservative coarse-category limitation, not evidence of dominance by a single physical superconducting family. The gate was retained, so no Tc correction strengths/performance or Figure AC are reported. Cross-property analogue transfer is untested.

## 9. Reliability, target mixture and error-scale controls

All indicators rank absolute errors of the same frozen single model. Distances use training-only unique-composition references and regularised robust scaling. Twelve complete-system bootstrap members supply sample SD; ensemble-mean point accuracy is a separate outcome. Predicted property values are strong controls because error magnitude often changes with target regime.

For band gaps, full-pool SD/error rho 0.7082 is close to predicted gap 0.7041, while distances are −0.2106/−0.1341. At half retention, SD risk 0.1929 eV does not beat raw prediction 0.1905 (delta 0.0023; interval −0.0474 to 0.0457). Raw selection disproportionately retains reported zeros. In the operational predicted 0.8–2.5 eV population, SD half-risk 0.4069 versus 0.7755 eV (159/318 retained each) and stratified controls support added information. These are prespecified secondary findings, not replacement primary results or causal separation.

For Tc, five system-grouped OOF training fits learn predicted-temperature quantile bins and median residual scales, minimum support 50/global fallback/floor 1 K. The model uses only predicted Tc at query time, not hidden target/error. Its nonmonotonic scales form a stronger control than raw temperature ordering. It is an error-ranking scale, not a calibrated interval.

## 10. Conformal assessment

Frozen standard band-gap quantiles from 753 calibration compositions give nominal 90% protected composition coverage 90.66% (conditional system interval 88.53–92.76%) and mean displayed width 2.0782 eV. Operational predicted-window coverage is only 83.96%. A separately frozen secondary adaptive diagnostic gives 91.86%/1.7968 eV, but larger upper-tail widths and conditional undercoverage; it does not reverse the original development rejection. Intervals concern the compatible base point, not automatically corrected or ensemble predictions. Composition units do not restore exchangeability under chemical shift/dependence, and nominal coverage is not an individual material's target-window probability. No Tc intervals are calibrated.

## 11. Retrospective materials screening

Unique candidate IDs, complete ranks and K10/20/50 selections were committed before revealing outcomes. The primary inclusive 0.8–2.5 eV window yields 18/20 hits with midpoint-distance +2×rawSD, 13/20 midpoint, 17/20 classifier and 14/20 strict-corrected ranking. Exact random expectation is 5.2334 hits, versus three in the seeded list. Ensemble enrichment is 3.4394× and recall 7.47%; at K 50 counts are 46/34/43 for ensemble/point/classifier. The one-hit classifier advantage does not establish independent-pool superiority. Uncertainty selection spans 16 systems versus 19/20 for point/classifier. Improved regression does not translate automatically to proportionate screening gains.

Constant conformal radius adds no candidate-specific ranking signal; clipped-width geometry is diagnostic only. Reported hits are existing dataset measurements, not newly discovered/synthesised compounds or device qualification. Ambiguous source memberships would remain selected with consistent bounds; this protected pool happens to be unambiguous. No superconductivity screening experiment was conducted.

## 12. Protected cross-property prediction results

| method | compositions | MAE_K | RMSE_K | R2 | median_AE_K | mean_signed_K |
| --- | --- | --- | --- | --- | --- | --- |
| base_K | 3033 | 9.5315 | 14.4960 | 0.8168 | 5.3432 | 0.2956 |
| fractions_K | 3033 | 9.3173 | 13.8729 | 0.8322 | 5.5207 | -0.1884 |
| dummy_K | 3033 | 27.4737 | 38.1654 | -0.2700 | 15.1400 | -17.5962 |
| knn_K | 3033 | 10.3526 | 16.4000 | 0.7655 | 5.1560 | 0.8881 |
| ensemble_mean_K | 3033 | 9.6965 | 14.5082 | 0.8165 | 5.7322 | 0.4401 |

Tc Magpie MAE 9.5315 K is 65.31% below dummy, but does not reproduce descriptor superiority: fractions 9.3173 K, fraction–Magpie difference −0.2142 K (interval −0.9290 to 0.4478). Measurement-balanced base MAE 9.6361 K differs from median-label 9.5315 K. Macro-system MAE 7.1384 K and high-tail errors expose weighting/heterogeneity. Ensemble mean 9.6965 K is slightly worse. These K errors are not compared directly with eV errors.

## 13. Protected cross-property selective prediction

| measure | retained_compositions | MAE_K | normalised_risk | mean_predicted_Tc_K | mean_reported_Tc_K |
| --- | --- | --- | --- | --- | --- |
| fraction_L1 | 1517 | 10.7270 | 1.1254 | 45.2264 | 46.5446 |
| robust_RMS | 1517 | 12.3734 | 1.2982 | 49.2558 | 49.3082 |
| predicted_Tc | 1517 | 3.9477 | 0.4142 | 9.1695 | 9.2035 |
| error_scale | 1517 | 4.0679 | 0.4268 | 9.7946 | 9.5803 |
| ensemble_sd | 1517 | 4.1735 | 0.4379 | 14.4163 | 14.9796 |
| random | 1517 | 9.8132 | 1.0296 | 34.8778 | 33.9987 |

The primary SD-minus-OOF-scale difference is +0.1056 K/+2.60% (−0.2355 to 0.6407), with 1,517 compositions retained by both methods. Ensemble superiority is not established. Against raw predicted Tc, delta +0.2258 K (−0.0263 to 0.7572); distance/random comparisons favour SD strongly. Global rho values are −0.2458 fraction,−0.3758 robust, 0.6418 raw, 0.6597 scale and 0.6370 SD. Normalised partial AURC over 20–100% is 0.5701 SD versus 0.5638 scale/0.5647 raw, also not a global SD advantage.

Equal retention within frozen predicted bins gives 1,518 per method: SD 8.0600 K versus scale 9.1874 (delta −1.1274; −1.9420 to −0.3765), and raw 8.7248 (delta −0.6648; −1.4014 to −0.0330). The scale is constant within its bin and uses canonical ties there; continuous/raw and other controls prevent overinterpreting this coarse comparison. These secondary results support added ordering after partial mixture control. Removing the five largest test systems (485 compositions) leaves negative distance correlations and an inconclusive primary contrast 0.0199 K (−0.3422 to 0.2786). Global distance failure therefore persists without exact-zero labels, but its cause is not identified.

## 14. Statistical methodology and numerical reproducibility

Paired point comparisons share compositions. Selective contrasts resample whole evaluation chemical systems, then recompute the two selections within each draw using integer occurrence weights; unlike retained subsets are not paired as if identical observations. There are 2,000 fixed-seed percentile replicates, with small/few/concentrated-block suppression and explicit counts. Tc has 672 blocks, largest 158/3,033. No retraining uncertainty or multiplicity correction is included; common literature/families may create additional dependence.

Tc exact-count ties sort score then exact canonical identity; bin-wise ceilings can exceed global half by one. Dimensionless retained/full risk and normalised partial AURC compare methodology across units, not physical error scales. A pre-outcome CSV-reader amendment preserved all first evidence and identical model/prediction bytes before re-freezing. Final fixed inference and eight statistical tables reproduce byte-for-byte. Reconstructed numerical fitted state/native buffers agree, while Python pickle bytes can vary by route; original frozen artifacts remain the reference, and independent-platform/full-fresh-clone claims are withheld.

## 15. Discussion

Chemical knowledge contributes in different ways. Descriptors and sparse residual analogues help protected band-gap prediction, yet representation superiority is not property universal. Proximity fails as a general error gate in both datasets despite different zero mass; dense chemistry, target magnitude and model difficulty can be entangled. Model dispersion supplies conditional information beyond simple controls, but neither principal full-pool half-retention comparison establishes its superiority over the prespecified predicted-property reference. Screening gains are objective- and budget-dependent and must be compared with direct classification. Calibration can achieve marginal coverage without narrow intervals or subgroup validity.

The strongest contribution is this controlled separation and its documented negative results, not a new architecture. The Tc optional gate also illustrates how a coarse proxy criterion can conservatively defer a plausible extension without demonstrating physical infeasibility. Two property-specific holdouts do not establish universality or isolate zero-mass causality.

## 16. Limitations

Single predetermined allocations, earlier descriptive label exposure, heterogeneous/missing experimental metadata, known-superconductor sampling, repeated measurements and composition-only representations limit generalisation. Correlated features, fixed non-optimised capacities, coarse error bins and arbitrary numerical floors/gates constrain mechanistic conclusions. Conditional block intervals omit model-selection/retraining and unmodelled dependence. Secondary findings require hierarchy/multiplicity caution. Analogy coverage is sparse, some corrections harm, oxygen exclusion fails, classification is competitive, and marginal conformal coverage conceals subgroup limitations. Dataset/model/anchor rights, pickle packaging and independent-platform/full-clean-clone reconstruction remain open. No prospective experimental validation, superconductivity detection, external candidate discovery or completed interactive application is claimed.

## 17. Conclusions

Protected evidence supports a limited band-gap analogue-assisted accuracy gain and useful conditional ensemble error information, alongside failures of global chemical-distance reliability gates. The Tc replication shows the latter pattern without an exact-zero target mass, but does not establish primary ensemble superiority or descriptor transfer. Useful prioritisation, reliable error ranking and accurate regression must be assessed separately. These results justify a carefully constrained research interface after scientific, inference-engine and release review.

## 18. Data and code availability

Research code, protocols, aggregate evidence, hashes and figures are maintained in the existing private BandGapAtlas repository. Official source retrieval URLs/checksums and UCI CC BY 4.0 attribution are documented. Raw data, row-level derivatives, rankings/identities and fitted artifacts remain local under this milestone's delivery scope. Upstream band-gap and hosted-model rights require further review. Frozen reference inference/statistics replay is verified locally; independent-platform and complete automatic clean-clone reconstruction are not claimed. See the checkpoint and release-readiness matrix. No public-release authorisation is implied by this draft.

## 19. Contributions, AI assistance and future translation

The researcher specified the scientific direction, requested safeguards and reports staged independent review approvals. Codex implemented/tested the computational workflow and drafted documentation under those instructions. This does not establish independent researcher mastery of every implementation, institutional endorsement or newly performed experimental measurements. Human scientific review and accurate author-contribution statements are required before submission.

The planned platform accepts user formulas/lists and compares validated property-specific predictions/support/rankings. M6 provides specifications and a contract; M7 is the reusable inference engine/final paper, M8 the frontend, M9 final validation/release. No production API/frontend/cloud deployment or unsupported Tc discovery capability exists yet.

## 20. References and figure plan

Verified bibliographic records are in [references.bib](references.bib); access evidence in [literature_review.md](literature_review.md) and [milestone 6_reference_metadata.json](milestone6_reference_metadata.json). Hyperlinked primary references above identify the cited sources; arXiv preprints are distinguished from journal publications.

Proposed eight main families: G (exploratory controlled generalisation), S (protected analogy), U (target mixture), V (conformal), W (screening), Z (cross-property point prediction), AA (reliability), AB (selective controls). Supplementary: Y source characteristics; complete baseline/ablation/element/Ridge evidence; all subgroup/graph/coverage/screening and Tc multiplicity/dominance tables. No AC placeholder or restricted per-record plot. The final selection/typesetting requires independent review; archived scientific figures and endpoints remain unchanged.
