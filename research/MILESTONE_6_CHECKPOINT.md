# Milestone 6 checkpoint — cross-property replication and consolidation

29 November 2026. M5 independently approved according to the researcher; M6 only. Protected primary/secondary hierarchy retained. Saved artifacts are authoritative; displayed values are rounded.

## 1. Secondary dataset identity and provenance

UCI Superconductivty Data, repository 464, Kam Hamidieh (2018), DOI [10.24432/C53P47](https://doi.org/10.24432/C53P47), associated paper DOI [10.1016/j.commatsci.2018.07.052](https://doi.org/10.1016/j.commatsci.2018.07.052). Official archive retrieved at 2026-11-29T16:45:56.594411+00:00. Archive/CSV hashes, schemas, source positions and measurement IDs are preserved; see [provenance](superconductivity_provenance.md) and configuration. The source is a curated 2017 SuperCon extraction, not a fresh experimental campaign. No other new dataset was acquired.

## 2. Verified licence and attribution

The official UCI entry identifies CC BY 4.0; retain creator/source/DOI, licence link/notices and indication of adaptations. Credit dataset and paper separately; no endorsement. Direct Elsevier access was restricted, but author full text/Crossref metadata were available. Original SuperCon terms/source-record provenance were not independently resolved. Dataset permission is not treated as automatically settling every public model/service use. Raw records, record-level derivatives and models remain local in this private-delivery milestone; see [release readiness](RELEASE_READINESS.md).

## 3. Feasibility gate

**Passed**, without changing thresholds, deleting hard materials or redrawing splits. There are more than 1,000 valid unique compositions/100 systems; the protected population has more than 300 compositions/30 systems; every source formula is valid, target values finite/positive, exact-zero mass is zero, and remaining fitting/development support is ample. UCI source/licence and formula/amount consistency were verified. These are feasibility heuristics, not a power calculation. The optional analogy gate is separate and failed; that does not invalidate the core property-reliability study.

## 4. Actual record, composition and system statistics

All **21,263 source records** are valid: **15,164 canonical compositions**, **3,365 systems**, **77 elements**, zero invalid formulas/targets, zero negative/exact-zero temperatures. Original formula strings number 15,542; exact scale-invariant grouping explains why this differs from the frequently cited 15,542-string count. Formula/amount fractions agree within 1e-10; original and exact-wrapper canonical groups coincide for this actual dataset, while tiny synthetic dopings remain distinct under the wrapper. Largest all-source system has 182 compositions (1.20%). Cu+O contains 7,510 compositions (49.52%); Fe+pnictogen/chalcogen 1,235; other 6,419. Proxies are not verified structures/mechanisms.

## 5. Duplicates and measurement conflicts

No exact duplicate full `unique_m.csv` records; the precomputed feature/target table has 66 duplicate excess rows and is not used for features. There are **2,422 repeated compositions**, **2,375 with conflicting Tc**, up to 110 measurements per composition. Repeated canonical+Tc excess rows number 70; they remain in lineage. Repeated-composition range median 2.19 K, 90th percentile 21.3 K, maximum 125 K. Preserve all source values, fit one median per composition, score median-label error primarily and equal-total-composition-weight measurement error additionally. A median does not resolve structure/pressure/measurement differences or certify physical truth.

## 6. Target-distribution comparison

Superconductivity source targets span 0.00021–185 K, with no exact zeros; 4.71% are below 1 K. Band gaps have 53.21% reported zeros in the all-source audit. Low-target easy regimes can remain without an exact-zero atom. Chemistry, family concentration, provenance, curation and multiplicity also differ, so no causal attribution solely to zeros. Figure Y keeps separate physical units; dimensionless risk/correlation comparisons do not equate the populations.

## 7. Validation design

| role | compositions | systems | records | composition_fraction |
| --- | --- | --- | --- | --- |
| development | 3033 | 672 | 4095 | 0.2000 |
| test | 3033 | 672 | 4395 | 0.2000 |
| train | 9098 | 2021 | 12773 | 0.6000 |

One identity-only descending-system-size greedy allocation, seeded tie order 20261128, least-filled role relative to its 60/20/20 target. Whole systems and equivalent source records stay together. No resplit selected from targets/performance, no calibration role, no refit on development labels. Training preprocessing and median labels are property-specific. Raw descriptive target exploration is disclosed; subsequent predictive outcomes were computationally protected, not completely researcher-blinded.

## 8. Frozen endpoints and pre-outcome amendment

Primary: ensemble-SD minus OOF predicted-temperature-error-scale MAE at exactly ceil(50% × test compositions), on composition medians. Essential references: raw predicted Tc ascending, both distances, random. Key secondary: equal retention within frozen predicted-temperature bins. Other curves, bins, families, multiplicity, tails, dominant-system sensitivity and representation comparisons remain secondary. Endpoints were not changed after reveal.

Final method freeze `2026-11-29T17:13:36.137599+00:00`; prediction commitment `2026-11-29T17:13:40.480769+00:00`; outcome evaluation began `2026-11-29T17:14:01.458876+00:00`. The first pre-outcome checker found default CSV parsing merged near-equal fraction-L1 scores (1,018 complete-order positions; all half-retained sets unchanged). Preserve pre-reveal v1 freezes/receipt and local source/artifacts; add round-trip numerical loading/test, rerun smoke/tests/preparation and re-freeze before any outcome extraction. All original model/reference and five prediction/ranking artifacts remained byte-identical. This is a disclosed pre-outcome implementation amendment, not post-test optimisation. See `pre_reveal_amendment.json`; no scientific-method correction followed outcome evaluation.

## 9. Baseline prediction performance

| method | compositions | MAE_K | RMSE_K | R2 | median_AE_K | mean_signed_K |
| --- | --- | --- | --- | --- | --- | --- |
| base_K | 3033 | 9.5315 | 14.4960 | 0.8168 | 5.3432 | 0.2956 |
| fractions_K | 3033 | 9.3173 | 13.8729 | 0.8322 | 5.5207 | -0.1884 |
| dummy_K | 3033 | 27.4737 | 38.1654 | -0.2700 | 15.1400 | -17.5962 |
| knn_K | 3033 | 10.3526 | 16.4000 | 0.7655 | 5.1560 | 0.8881 |
| ensemble_mean_K | 3033 | 9.6965 | 14.5082 | 0.8165 | 5.7322 | 0.4401 |

Principal Magpie-safe MAE **9.5315 K**, 65.31% below dummy; measurement-balanced MAE **9.6361 K** on 4,395 measurements/3,033 compositions. Primary macro-system MAE 7.1384 K differs from composition weighting; median AE 5.3432 K, p90 23.8871 K, p99 49.6446 K. Ensemble mean MAE 9.6965 K does not improve point prediction. All fixed parameters/preprocessing come from the existing band-gap architecture, with fresh property-specific fits and no hyperparameter search.

## 10. Chemistry-informed representation results

The band-gap 21.78% descriptor improvement **does not reproduce**. Fractions yield 9.3173 K versus Magpie 9.5315 K, a Magpie improvement of **-2.30%** relative to fractions (negative means worse). Fraction-minus-Magpie delta −0.2142 K, system interval −0.9290 to +0.4478 K; a population-level superiority claim is unsupported. Descriptor KNN is worse than the primary model, but this fixed comparison does not establish optimal representations for superconductivity. No new descriptor ablation/element holdout study was run.

## 11. Chemical-distance reliability

| measure | compositions | rho_error | rho_predicted_temperature | rho_reported_median_temperature |
| --- | --- | --- | --- | --- |
| fraction_L1 | 3033 | -0.2458 | -0.4263 | -0.4632 |
| robust_RMS | 3033 | -0.3758 | -0.5390 | -0.5406 |
| predicted_Tc | 3033 | 0.6418 | 1.0000 | 0.9136 |
| error_scale | 3033 | 0.6597 | 0.8636 | 0.7928 |
| ensemble_sd | 3033 | 0.6370 | 0.7656 | 0.6592 |
| random | 3033 | -0.0116 | -0.0064 | 0.0067 |

Nearest fraction L1 and robust Magpie RMS have negative overall error correlations (−0.2458/−0.3758) and half-retained risks above full risk. Training-only imputation/robust native-unit support floor were reused, not test-fitted. Quintile tables retain distance ties and relate distance to predicted/observed temperature. This replicates failure of a general overall distance gate without exact-zero labels, not universal failure of similarity. Within-bin relationships vary; no direction was reversed after outcomes.

## 12. Ensemble-derived uncertainty

Twelve complete-system bootstrap fits, seeds 20261210–21, unchanged estimator seed 20261128, fresh training preprocessing per member. Raw sample SD (ddof 1) ranks errors of the fixed single-model base. Overall rho 0.6370 is lower than the OOF-scale rho 0.6597 and close to raw prediction 0.6418. Half-retention MAE 4.1735 K is far below distance/random risk, but that alone does not establish added utility beyond strong predicted-property controls. Member predictions/draws/model/fitting identity hashes are local and frozen; variability is not full experimental/structural uncertainty.

## 13. Raw predicted-temperature control

Ascending predicted Tc is fixed, never reversed. Its half-retention MAE is **3.9477 K**, lower than ensemble 4.1735; ensemble-minus-raw delta +0.2258 K, interval −0.0263 to +0.7572. Both retain exactly 1,517 compositions. Raw selection mean predicted/reported Tc is 9.1695/9.2035 K versus ensemble 14.4163/14.9796 K; low-target mixture substantially changes apparent reliability. This is error rejection, not a high-Tc discovery strategy.

## 14. OOF predicted-temperature error-scale results

| bin | compositions | scale_K | fallback_to_global |
| --- | --- | --- | --- |
| 0 | 1820 | 1.1761 | False |
| 1 | 1819 | 2.4412 | False |
| 2 | 1820 | 6.4105 | False |
| 3 | 1819 | 14.5040 | False |
| 4 | 1820 | 10.0679 | False |

Five grouped training-only OOF folds, seed 20261205. Training OOF prediction quantiles define edges 4.4059/11.7641/31.9490/68.2596 K; minimum support 50, global median-error fallback, floor 1 K. All five actual bins are supported and above the floor. Query inputs are predicted Tc only. Half-retention scale MAE **4.0679 K** versus ensemble **4.1735 K**: primary delta **+0.1056 K / +2.60%**, interval **−0.2355 to +0.6407 K**. **The primary endpoint does not establish ensemble superiority.** Coarse nonmonotonic bin scales are a stronger control than simply ascending Tc. No calibrated Tc intervals are claimed.

## 15. Stratified selective prediction

Prespecified equal ceil(half×n_bin) retains **1,518 compositions** for every indicator, versus 1,517 in the global comparison. Ensemble 8.0600 K versus OOF scale 9.1874: delta **−1.1274 K / −12.27%**, interval −1.9420 to −0.3765. Versus continuous raw predicted Tc 8.7248 K: delta −0.6648 K, interval −1.4014 to −0.0330. Fraction/robust stratified risks 8.4471/9.2011 K; the fraction contrast interval spans zero. Because an error-bin scale is constant within its bin, canonical-ID ties determine its within-bin order. The continuous control and all reference comparisons remain important. This is added ordering under partial mixture control, not causal separation or a replacement primary endpoint. Test bin counts 495/588/667/683/600 are all adequate; within-bin SD correlations 0.1868/0.2722/0.1018/0.1841/0.3018 are saved.

## 16. Paired uncertainty and exact counts

| subgroup | reference | retained_ensemble | retained_reference | delta_MAE_K | relative_delta_pct | ci_low_K | ci_high_K |
| --- | --- | --- | --- | --- | --- | --- | --- |
| all | fraction_L1 | 1517 | 1517 | -6.5535 | -61.0937 | -7.4622 | -5.2798 |
| stratified_all | fraction_L1 | 1518 | 1518 | -0.3871 | -4.5824 | -0.9624 | 0.2250 |
| all | robust_RMS | 1517 | 1517 | -8.1999 | -66.2704 | -9.5349 | -6.4981 |
| stratified_all | robust_RMS | 1518 | 1518 | -1.1411 | -12.4019 | -1.7197 | -0.4009 |
| all | predicted_Tc | 1517 | 1517 | 0.2258 | 5.7197 | -0.0263 | 0.7572 |
| stratified_all | predicted_Tc | 1518 | 1518 | -0.6648 | -7.6192 | -1.4014 | -0.0330 |
| all | error_scale | 1517 | 1517 | 0.1056 | 2.5954 | -0.2355 | 0.6407 |
| stratified_all | error_scale | 1518 | 1518 | -1.1274 | -12.2707 | -1.9420 | -0.3765 |
| all | random | 1517 | 1517 | -5.6397 | -57.4708 | -6.7917 | -4.4745 |
| stratified_all | random | 1518 | 1518 | -1.7505 | -17.8430 | -2.7956 | -1.0049 |
| without_top5_systems | error_scale | 1274 | 1274 | 0.0199 | 0.6263 | -0.3422 | 0.2786 |

All principal comparisons use 2,000 chemical-system replicates, seed 20261203, fixed fits/scores, reselection within each resampled population. Integer occurrence weights permit exactly the prescribed number of retained whole composition occurrences; no pairing of unlike retained subsets as individual observations. There are 672 blocks, largest 158 compositions (5.21%); no principal suppression gate fires. Intervals exclude retraining, method-selection and much of experimental/literature dependence, and are not multiplicity-corrected. Random fixed-order contrasts and 200 equal-count subset variation are distinguished.

## 17. Conditional analogue feasibility and deferral

Full dataset: 1,648 pairs, 2,209 matched compositions, 1,174 systems, 862 components, 84 substitution types. Training: 639 pairs/962 nodes/544 systems/400 components/74 types. Development eligible 276/3,033 (9.10%); protected identity-only availability 284/3,033 (9.36%).

**Optional correction deferred before protected outcomes.** One OOF fitting population has 560/656 matched nodes (**85.37%**) in the broad **other** composition proxy, exceeding the fixed 85% cap. Other is heterogeneous, so this does **not** prove concentration in a single physical family. The coarse proxy gate is a conservative methodological limitation, not a power result or evidence that analogy cannot help. An early progress update incorrectly called it Cu–O; corrected from the saved identities/proxy counts. The gate/decision never changed. No Tc alpha selection, correction-performance claim, delta learner or AC placeholder was made. Future changes need independent review and cannot reuse this consumed holdout as fresh confirmation.

## 18. Protected receipts and invariance

Method freeze SHA `96d468024d21bb9284fc26769742897f72b22c27ef879066c135a571913b43d0`; prediction commitment SHA `22e1e6842bf29f6b2bbea13fa6868b995977bc7324b56cbb83b747e936a0f771`. Five artifacts bind wide predictions, six complete reliability orders with global/within-bin retained flags, twelve member predictions, selected composition-only anchors and dependence-block schema. All 3,033 candidates/672 systems are retained before outcomes; half flags total 1,517. Recomputed round-trip ranks and member means/SD agree. Full inference is byte-identical with target loaders blocked; pretest protected-label mutation leaves permitted model inputs unchanged. Separate guarded extraction yields 4,395 original measurements/3,033 medians. Original receipts are immutable; isolated fixed replay does not reopen selection.

## 19. Cross-property scientific synthesis

| property | units | compositions | systems | base_MAE | fraction_MAE | representation_improvement_pct |
| --- | --- | --- | --- | --- | --- | --- |
| experimental_bandgap_eV | eV | 921 | 740 | 0.4757 | 0.6081 | 21.7776 |
| critical_temperature_K | K | 3033 | 672 | 9.5315 | 9.3173 | -2.2995 |

Both properties show negative global distance–error ordering and strong predicted-property controls. Neither property's principal full-pool 50% comparison establishes ensemble superiority over its prespecified control; both have prespecified secondary evidence for additional within-bin/operational information. Descriptor advantages differ. No cross-property analogy effect was estimated. Exact-zero mass is unnecessary for the negative distance association, but these heterogeneous datasets cannot identify its cause. The two band-gap workflows share outcomes and are not independent replications; Tc supplies a separate property-specific holdout, not another band-gap test.

## 20. Scientific figures

Four actual families: [Y dataset](../results/superconductivity/figures/Y_dataset_characteristics.png), [Z prediction](../results/superconductivity/figures/Z_cross_property_prediction.png), [AA reliability](../results/superconductivity/figures/AA_cross_property_reliability.png), [AB selection](../results/superconductivity/figures/AB_cross_property_selection.png), each 300 dpi PNG/PDF/SVG. Source/output manifests and captions saved; all four visually inspected. Separate units and dimensionless normalisation, descriptive versus protected populations and conditional intervals are explicit. No individual plots, unsupported optional figure or placeholders.

## 21. Literature and originality assessment

Four new journal records verified against Crossref, plus UCI dataset metadata, PMLR SelectiveNet and Jacobs et al.'s arXiv record. Hamidieh author full text and Sizochenko–Hofmann publisher full text were available; other detailed access limits are recorded. Experimental Tc modelling, duplicate concerns, chemical generalisation, ensembles/domain guidance, selective risk and online model access have substantial prior art. Existing Chen–Ye/Yang–Ceder/correction/conformal references remain. The defensible description is controlled empirical extension and cross-property methodological replication, with a proposed research-translation interface. No exhaustive search or algorithmic novelty claim. See updated bibliography, literature notes and `milestone6_reference_metadata.json`.

## 22. Scientific report draft

[research/report_draft.md](report_draft.md) contains the paper-style draft, preserving development versus protected and primary versus secondary distinctions, negative findings, limitations, data/code availability and AI-assisted implementation disclosure. This is a draft for independent review, not a submitted/accepted paper or final typesetting.

## 23. Recommended main-paper figures

Eight proposed families: M3 **G** controlled system generalisation (exploratory), M5 **S** protected analogy, **U** target-mixture-aware rejection, **V** conformal coverage/width, **W** discovery; M6 **Z** cross-property representation, **AA** reliability and **AB** selective controls. They connect the five non-equivalent objectives without putting every experiment in the main narrative. Selection is a report plan, not modification of archived plots or endpoint hierarchy.

## 24. Supplementary-information plan

Y source characteristics; original audit/source/identity tables in aggregate; complete baseline/ablation/familiarity/element and Ridge failure/sensitivity results; all analogue/generic/graph comparisons and harms; full reliability bins/curves/target mixtures; all conformal subgroups/levels; every screening window/budget/diversity/ambiguity control; Tc source multiplicity/conflicts, median-versus-measurement metrics, families, dominant-system and within-bin results; exact protocols/freezes/reconstruction/amendment evidence. Restricted row-level data remain local; no selective deletion of unfavourable tables.

## 25. Platform specification

[PLATFORM_SPECIFICATION.md](PLATFORM_SPECIFICATION.md) defines prediction, supported band-gap ranking, analogue explorer, chemical-space and experimental-planner modules; user-list-first candidates, accessibility/provenance/warnings, versioned scientific layer and future lightweight API/React frontend. It is a design, not an application. No frontend or service dependency, deployment, candidate collection or unsupported property was introduced.

## 26. Property-specific inference contract

[INFERENCE_CONTRACT.md](INFERENCE_CONTRACT.md) defines registry entries, feature/preprocessing compatibility, units/estimands, model/calibration matching, supported requests/typed response fields, exact identity status, training/evaluated/novel queries, self-analogue prevention, deterministic ranking, parsing/batch limits and provenance/warnings. Base-band-gap intervals do not transfer to corrected points/Tc. No production inference API was implemented.

## 27. Supported and unsupported application capabilities

Reference evidence supports band-gap point prediction/correction/SD/base intervals and the three evaluated retrospective windows/budgets. Tc supports a useful property-specific regression reference within known-superconductor sampling, pending deployment/intended-use review; it beats dummy substantially but does not detect superconductivity. Unsupported: calibrated Tc intervals, Tc discovery classification/ranking, arbitrary-range calibrated classifiers, synthesis/stability/toxicity/device guarantees, inherited performance for novel pools/refits and embedding confidence. Known-training outputs must be marked in-sample.

## 28. Model deployment readiness

Actual inventory: 16 band-gap primary model files 9,105,713 bytes; 14 Tc base/member/reference files 28,799,375 bytes, excluding environment and additional provenance/anchor/error-scale items. Models/references exist locally, but no portable serving bundle/production engine is completed. Whole-phase final preparation max RSS 421,560,320 bytes, evaluation 263,159,808 bytes on this machine. These are not API latency/concurrency requirements. Registry compatibility, cold/batch memory tests, portable serialization, legal clearance and known-query handling belong to M7+.

## 29. Candidate sourcing considerations

Start with user-supplied formulas/uploaded lists. No arbitrary formula generation or external pool acquired. A later Materials Project/other connector would need explicit approval, source/version/licence/API review, attribution, canonical deduplication, known-measurement detection and structural/stability context. Computed properties cannot silently become experimental labels. Chemical validity of a string is not synthesizability.

## 30. Licensing and release readiness

[RELEASE_READINESS.md](RELEASE_READINESS.md) separates original code/aggregates, upstream datasets, record derivatives, anchors, models and hosted prediction services. UCI CC BY 4.0 is verified; original band-gap/source-chain/model/service rights, complete native/table notice packaging and public hosting conditions remain unresolved or require review. Installed dependency notices/versions were audited. Keep repository private and all raw/record/model artifacts excluded. No external contact or public release.

## 31. Automated tests and corrections

**93 tests passed before the final protected run**, zero failures/errors/skips, two visible upstream Matminer warnings; final suite 27.54 s. All 73 historical tests preserved, 20 new tests cover exact dopings/parser/schema/checksums, median/source lineage/namespaces/roles, training-only preprocessing, protected target mutation, grouped OOF held-label mutation, bootstrap draws/refits, Kelvin scales, exact and stratified multiplicities, conditional effects, target-free formula features, stale freeze/tampering and float round-trip ties.

Initial new ranking fixture incorrectly supplied its `error_K` outcome column and was correctly rejected; fixture fixed. New script import formatting failed preflight and was corrected before full fitting. A read-only development replay checker needed float32 precision for raw unclipped CSV outputs; actual nonnegative scientific predictions matched at 1e-12. The substantive CSV tie-reader issue was detected/corrected before outcomes, preserving v1 evidence. Later exact-pickle reconstruction expectations failed for some routes; numerical state/native buffers were verified, discrepancies disclosed and originals never replaced. No scientific/statistical source was changed after protected outcome access.

## 32. Runtimes and reproducibility

Source audit/features **17.175 s**. Final fitting/development preparation **20.022 s** after relationship-gate work; complete CLI phase 22.89 s, 21 fits. First pre-reveal preparation 22.75 s was preserved; final re-preparation used identical settings/models after the reader amendment. Protected inference **2.299 s**, statistics **5.544 s** (whole outcome command 8.06 s). Recorded fixed-replay inference+statistics sum **7.564 s**. Two isolated 21-fit verification routes were also run; 84 full-population fit calls total across two preparations/two reconstruction routes, plus separate small smoke/test fits. No parameter search.

All five committed artifacts, protected outcomes and all eight statistical tables replay byte-for-byte under frozen models. OOF/draw/error-scale/training lineage is byte-identical. CSV-based model reconstruction reproduces 19 XGBoost pickle files bytewise; dummy/KNN/distance-reference bytes differ but checked numerical states agree. A source-based route also has differing Python pickle bytes despite identical native XGBoost buffers; serialization identity is not claimed universally. No differing file was copied over a freeze. Independent-platform and complete automatic fresh-clone reconstruction remain unverified. All original band-gap artifacts/code/freezes remain unchanged.

## 33. Negative and unexpected findings

No primary ensemble advantage over the stronger Tc scale; raw predicted Tc has lower half-risk, and normalised partial AURC also slightly favours predicted-property controls. Magpie does not beat fractions, ensemble mean does not improve point accuracy, and the optional analogue experiment is deferred. Global distances fail without an exact-zero target mass; within-bin/family relations are heterogeneous. Big systems and Cu+O cases are harder, and measurement medians do not resolve labels. The “other” gate category is too broad to claim physical-family concentration. Numerical tie persistence and pickle reconstruction needed explicit care. No failed/negative experiment was silently replaced.

## 34. Scientific limitations

One fixed split per property; different chemistries/provenance/estimands; positive-only Tc sampling; missing structure/pressure/reference metadata; repeated measurement ambiguity; coarse proxies/bins/floor/gate and native-unit distance scaling; fixed architecture not separately optimised; conditional bootstrap without retraining/multiplicity guarantees; source/literature/family dependence; consumed tests cannot become tuning sets; platform absent; rights/portable reconstruction not fully resolved. Removing the five largest protected systems retains 2,548/667 systems and negative distance correlations; primary SD–scale delta 0.0199 K (−0.3422 to 0.2786) remains inconclusive. This sensitivity does not remove broader chemical dependence.

## 35. Strongest defensible contributions

A controlled separation of prediction accuracy, chemical generalisation, error ranking, marginal interval coverage and experimental prioritisation. Protected band-gap analogy gives a sparse but supported empirical gain; cross-property checks show negative global distance gates and strong predicted-target controls are not limited to exact-zero labels. Added ensemble ordering is conditional rather than globally dominant. Descriptors and discovery benefits are property/objective dependent. The future platform is research translation grounded in these limitations, not established algorithmic novelty or prospective discovery.

## 36. Milestone 7 recommendation and stop

Independent review should assess the primary null/inconclusive reliability endpoints, coarse optional gate, effect sizes, target-mixture controls, reported metadata/rights and numerical amendment. M7 should consolidate/type-set the final scientific paper only after review and implement a reusable versioned inference engine with verified artifact compatibility/portable bundles and explicit unsupported capabilities. M8 builds the interface; M9 validates/reviews release. Do not acquire another dataset, retune consumed tests, implement a production API/frontend, screen external candidates or publish publicly under M6. **Stop after validated private delivery.**

## 37. Researcher learning summary

[MILESTONE_6_LEARNING.md](MILESTONE_6_LEARNING.md) explains superconductivity/Tc, median-versus-measurement estimands, cross-property replication versus transfer learning, OOF error controls, normalised risk, actual positive/negative findings, analogy deferral, inference/deployment limits and interview questions. The researcher specified questions/safeguards and reports staged approvals; Codex implemented/tested and drafted documents. Independent understanding/authorship of every implementation and experimental execution are not established by these notes.
