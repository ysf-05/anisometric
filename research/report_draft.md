# Learning Beyond Familiar Chemistry: Generalisation, Chemical Analogy and Predictive Reliability in Materials Informatics

Research manuscript for independent review. Author metadata and affiliation require researcher confirmation; no supervisor, institutional endorsement or submission status is asserted.

## Abstract

Composition-based models can estimate materials properties while failing to support reliable decisions. We distinguish property accuracy, chemical generalisation, error ranking, interval calibration and candidate-selection utility using a reported experimental band-gap benchmark and a focused superconducting critical-temperature replication. On 921 held-out band-gap compositions from 740 unseen chemical systems, Magpie-safe XGBoost achieved mean absolute error (MAE) 0.4757 eV, a 21.78% reduction relative to elemental fractions. Training-only chemical-analogue residual correction reduced eligible MAE from 0.4876 to 0.4221 eV; sparse eligibility limited the full-population improvement to 3.03%. Ensemble dispersion did not outperform predicted gap at the primary full-pool selective endpoint, although prespecified conditional comparisons favoured it. Retrospective primary-window screening returned 18 hits in twenty selections, versus 13 for midpoint ranking and 17 for direct classification. Standard nominal-90% intervals covered 90.66% with 2.0782 eV mean width and lower operational coverage. On 3,033 unseen-system Tc compositions, the descriptor advantage did not reproduce. The primary ensemble-minus-OOF-error-scale half-retention difference was +0.1056 K (conditional interval -0.2355 to 0.6407 K); within-bin comparisons were favourable. Negative global distance-error associations persisted without exact-zero temperatures. These results support conditional, objective-specific usefulness of chemical analogy and ensemble diagnostics, rather than universal representation superiority or uncertainty-guided discovery. Methods are established; the contribution is controlled empirical extension and cross-property methodological replication.

## 1. Introduction and research questions

A materials prediction is useful only in relation to a scientific question. Estimating a reported property, extrapolating beyond familiar chemistry, identifying likely errors, constructing intervals and choosing experiments impose different demands. A low average regression error does not establish good performance on an unfamiliar element. An indicator correlated with error may merely distinguish easy low-target cases from harder high-target cases. An interval can cover its target often while remaining too broad for a particular decision. A shortlist can contain many desirable reported labels while revisiting a narrow part of chemical space.

Band-gap prediction provides a concrete setting for these distinctions. Electronic structure reflects constituent elements and their interactions, so composition can encode useful regularities. Composition does not specify atomic arrangement, phase, dimensionality, defects or measurement conditions. A band gap is also not electrical conductivity: carrier populations, mobility and other conditions affect transport. Here the target is the supplied reported gap label, not a comprehensive diagnosis of electronic behaviour or device performance. The original composition-based prediction literature and Matbench supply the benchmark context [1](https://doi.org/10.1021/acs.jpclett.8b00124), [2](https://doi.org/10.1038/s41524-020-00406-3).

We ask how chemical representation and training familiarity affect prediction, whether explicit substitution analogues improve a conventional model, and whether chemical distance or ensemble disagreement supplies useful reliability information beyond predicted property values. We then examine interval coverage and fixed-budget retrospective screening as separate objectives. A second experimental-property dataset tests the scope of the reliability pattern. Its different target distribution is informative, but different chemistry, sampling and curation prevent causal attribution to any single distributional feature.

The five objectives organise the manuscript. Positive evidence for one is not carried automatically into another. In particular, favourable conditional error rejection does not replace an inconclusive full-pool endpoint, and retrospective hits are not newly discovered or experimentally validated compounds. The final inference software translates the frozen procedures into local calculations; a future interactive application remains a separate deliverable.

## 2. Related literature and contribution

Chemically informed composition descriptors and their reusable implementation are established by Magpie and Matminer [3](https://doi.org/10.1038/npjcompumats.2016.28), [4](https://doi.org/10.1016/j.commatsci.2018.05.018). Extrapolation-aware materials evaluation has substantial precedent, including Meredig and colleagues [5](https://doi.org/10.1039/c8me00012c). Chen and Ye examine closely related chemistry-shift, size-control and reliability questions on the same band-gap benchmark [6](https://doi.org/10.1016/j.commatsci.2026.115027). Their work is a particularly relevant overlap, not a performance target used for tuning. Our chemical-system intervention, sparse experimental-anchor correction and cross-property comparisons are therefore framed as empirical extensions of established ideas.

Substitution-based compositional similarity predates this project [7](https://doi.org/10.1103/physrevb.88.224107). Our same-group heuristic is simpler than a learned ionic substitution model and does not certify structural substitutability. Correction learning also has extensive prior art, including delta-machine learning for molecular quantum calculations [8](https://doi.org/10.1021/acs.jctc.5b00099). Transferring a training analogue's out-of-fold residual is a different construction; that citation establishes precedent for learning corrections, not validation of the present experimental relationship. The study does not establish a new general residual-learning method.

Materials uncertainty estimates and decision making are treated by Ling and colleagues [9](https://doi.org/10.1007/s40192-017-0098-z). Selective prediction has its own risk-coverage literature [10](https://proceedings.mlr.press/v97/geifman19a.html}
), while conformal prediction concerns a different coverage objective under explicit assumptions [11](https://doi.org/10.1561/2200000101). Borg and colleagues distinguish predictive performance from discovery outcomes [12](https://doi.org/10.1039/d2dd00113f). Superconducting-temperature modelling and duplicate-data limitations are established independently [13](https://doi.org/10.1016/j.commatsci.2018.07.052), [14](https://doi.org/10.1038/s41524-018-0085-8), [15](https://doi.org/10.3390/molecules26010008). Accessible online materials models with uncertainty and domain guidance also exist [16](https://arxiv.org/abs/2406.15650}
). Combining these components in an accessible interface is research translation, not evidence of algorithmic novelty.

Bibliographic metadata and the level of inspected text are recorded separately in the scientific claim audit. Full author or publisher text informed selected sources; restricted papers informed narrower metadata, abstract or indexed-method claims. We do not claim an exhaustive novelty search or full reproduction of every cited method. In particular, duplicate handling, chemical holdouts, bootstrap ensembles, selective risk and conformal intervals are not presented as inventions of BandGapAtlas.

## 3. Dataset provenance and target estimands

The Matbench experimental-gap task contains 4,604 source records, 4,601 canonical compositions and 3,705 chemical systems. Downloaded compressed bytes match installed Matminer metadata. All 2,450 reported zero labels, unusual observations and three conflicting equivalent-composition groups are retained. A zero remains a supplied label, not an independently confirmed metal diagnosis. The source publication's supporting-information description distinguishes experimental gaps from calculated zero-gap information; the curated task lacks row-specific provenance adequate to assign that origin to each retained zero. We consequently use reported-label language throughout.

Formula-unit multiples and element order must not create independent evaluation units. Equivalent source records stay in one role. Band-gap fitting retains measurements, while composition-balanced evaluation assigns each canonical composition equal total weight. The protected population happens to have one source record per composition, so its record and composition scores coincide. Conflicting groups elsewhere remain relevant to fitting and calibration; excluding them is a previously specified sensitivity rather than the primary curation policy.

The UCI Superconductivty Data package contains 21,263 records, 15,164 exact canonical compositions and 3,365 systems [17](https://doi.org/10.24432/C53P47). Formula parsing, elemental-amount columns and target sequences were checked independently. Precomputed descriptors were not used. There are 2,422 repeated compositions and 2,375 conflicting groups; repeated-composition temperature ranges reach 125 K. All measurements remain in the lineage. Fitting and primary scoring use one median temperature per composition, with a separate composition-balanced source-measurement error. The median is an estimand, not a resolution of physical disagreement.

The Tc source samples known superconductors and excludes zero or missing temperatures upstream [13](https://doi.org/10.1016/j.commatsci.2018.07.052). Its 0 exact-zero targets therefore do not constitute evidence about nonsuperconductors. A regressor trained here estimates reported Tc conditional on that sampling context; it cannot detect superconductivity in arbitrary compounds. Pressure, structure and measurement-reference metadata are absent. Formula differences, physical conditions and source curation can all matter, but this dataset does not identify which explains a particular conflict.

## 4. Chemical representations and experimental design

Representations comprise fixed 118-element atomic fractions, 126 permitted Magpie statistics, or their 244-feature combination. The six elemental ground-state band-gap statistics are excluded from modelling consistently. Remaining descriptors summarise elemental electronic, periodic, electronegativity, size and other properties. Atomic fractions encode identities and stoichiometry; descriptors allow chemically related elements to share numerical attributes. These are elemental summaries, not compound-specific orbital calculations or structural measurements. All feature ordering, tables and preprocessing provenance are retained.

For band gaps, compact development comparisons selected conventional baselines before the common fold-zero system holdout was used. The principal workflow trains on chemical-system groups. A second development workflow uses composition grouping within the same unlocked pool. Both later predict the identical 921-composition protected population; they are dependent fits, not independent replications or a complete random-versus-grouped outer benchmark. Other original outer folds remain descriptive. Calibration is separate and does not select predictors. Imputation and scaling use fitting populations only, with no refit on development labels after selection.

Tc uses one label-independent, size-balanced system allocation: 9,098 training, 3,033 development and 3,033 test compositions. Descending system size, a fixed seeded tie order and relative role fill determine allocation; no target-based redraw occurs. The fixed band-gap XGBoost architecture is reused with fresh property-specific weights and preprocessing. Median dummy, elemental-fraction XGBoost and descriptor nearest neighbours remain controls. No Tc hyperparameter search, additional ablation, conformal calibration or screening experiment was added.

The principal XGBoost uses 200 trees, depth 6, learning rate 0.05 and nonnegative predictions without upper clipping. Twelve complete-system bootstrap members provide sample dispersion. Five chemical-system out-of-fold (OOF) training fits produce residual information and error-scale controls. Entire systems and equivalent compositions are excluded from the fit producing each OOF prediction. The supplementary information gives seeds, preprocessing, small-group rules and exact protocols.

Methods and endpoints were frozen, then label-free predictions, complete rankings and hashes were saved before separate outcome extraction. Earlier descriptive audits prevent complete researcher-blinding claims. A disclosed Tc CSV precision amendment preceded any predictive outcome evaluation: round-trip loading preserved near-tied distance ordering, while model and prediction bytes and every half-retained set stayed unchanged. Original evidence was archived; no scientific method was changed after reveal.

## 5. Property accuracy and chemical generalisation

The primary protected band-gap model achieves MAE 0.4757 eV and R2 0.6606, compared with 0.6081 eV for fractions and 0.4600 eV for the combined representation. The 21.78% reduction relative to fractions supports the value of this chemical representation for this model and population. It does not imply that all additional descriptors help, that the representation is optimal, or that a correlated descriptor's contribution has a unique physical interpretation.

A controlled exploratory development intervention evaluates identical queries after collectively removing their same-system training support. MAE increases from 0.4247 to 0.5217 eV; the paired system interval for the change is 0.0331 to 0.1643 eV. Composition-count-matched controls retaining that support remain closer to the original fit (Figure 1). This supports a predictive benefit of related training chemistry beyond the tested size-only removals. Training target distributions and other chemical properties are not exactly matched, so the experiment does not isolate a physical causal effect.

![Figure 1](manuscript/figures/figure_01_chemical_generalisation.png)

**Figure 1.** Controlled chemical generalisation on the same 173 development compositions (174 source records). Points are record-MAE changes relative to the familiar fit; bars are saved conditional 95% chemical-system bootstrap intervals. Three composition-count-matched controls preserve familiar-system support. Training chemistry and target distributions are not fully matched; this is exploratory support evidence, not physical causal isolation.

Previously specified elemental-exclusion experiments make the limits concrete. Descriptors beat fractions in eight of ten protected workflow-element cells, yet oxygen exclusion remains poor: primary Magpie MAE 1.7745 eV versus 0.8464 eV for the inclusive fit. Elements also overlap across compositions, and earlier algorithm development saw element-inclusive data. These are excluded-element fitted-model tests, not wholly element-independent algorithm development.

Ablation similarly concerns conditional predictive contribution. Electronic and periodic removal worsen selected grouped-development scores, but retained attributes are correlated and fixed model capacity may interact with representation. Other removals slightly improve point scores, with uncertain contrasts. The preserved Ridge failure provides a numerical counterexample: dividing an unfamiliar descriptor value by a tiny training standard deviation produced extreme extrapolation. A documented training-only floor sensitivity stabilised it without making Ridge the best predictor. Chemical reasoning and numerical conditioning both matter; neither licenses an untested universal rule.

## 6. Chemical analogue-assisted residual learning

Strict analogues differ by one same-periodic-group, non-f-block element substitution while preserving shared atomic fractions and the replaced element's fraction. Such a relationship is useful because elements in a group can share valence patterns while differing in size, electronegativity and orbital energies. It can also be misleading: substitution may change preferred structures, bonding or phases. Those possibilities explain why the relationship warrants testing, not why any individual correction succeeds. Structure, oxidation states and mechanisms are not established here.

Choose one training anchor by robust descriptor RMS distance, then fraction L1 distance and canonical identity, without query labels. The correction is max(0, base + alpha times anchor OOF residual). The residual is reported anchor label minus its system-excluding OOF prediction, aggregated as specified for repeated sources. Chemically related compositions may share a model's systematic under- or overprediction when a missing representation feature affects them similarly. That is a statistical interpretation of residual transfer, not a demonstrated microscopic mechanism. An in-sample residual would give a misleadingly optimistic anchor.

The primary strength alpha=0.5 was selected on development and frozen. No eligible anchor gives unchanged base fallback; pure copying uses its specified training-median fallback. Generic metric-matched neighbours and zero-strength corrections remain essential controls. Smaller OOF fitting populations, shared anchors and cross-model label dependence limit residual interpretation even when query labels are excluded.

On 203 eligible protected compositions, base MAE 0.4876 eV falls to 0.4221 eV, a 13.43% reduction. The paired corrected-minus-base system interval is -0.1118 to -0.0198 eV; graph and combined-system dependence sensitivities also exclude zero (Figure 2). Eligibility covers only 22.04% of queries, restricting the full-pool gain to 3.03%. Approximately 35.0% of eligible corrections harm, and pure strict copying is worse than conventional ML. An average conditional improvement is therefore compatible with substantial individual risk.

![Figure 2](manuscript/figures/figure_02_chemical_analogy.png)

**Figure 2.** Protected primary band-gap analogy. Left: all methods use the same 203 eligible compositions; pure copying and generic neighbours remain controls. Right: saved 95% system/graph/combined dependence intervals for corrected minus base MAE, conditional on frozen fits. Negative favours correction. Only 203 of 921 queries are eligible; about 35% of eligible corrections harm. Substitution establishes a composition relationship, not shared phase or structure.

## 7. Predictive reliability and target-mixture effects

Every indicator ranks absolute errors of the same frozen single model. Chemical distances use unique training references and training-only imputation/scaling. They quantify representation proximity rather than an assumed physical confidence. Overall protected band-gap Spearman correlations are -0.2106 for fraction distance and -0.1341 for robust descriptor distance, versus 0.7082 for ensemble SD and 0.7041 for predicted gap. Globally, closer candidates are not the lower-error population in this experiment. This does not imply that similarity fails in every conditional subgroup.

Target regime helps explain why an apparent uncertainty indicator can look strong. For a zero label and a nonnegative prediction, absolute error equals the prediction algebraically. Selecting small predicted gaps preferentially keeps easy reported-zero cases. Likewise, a model can have larger absolute errors at larger targets even when its relative behaviour is useful. Correlations and rejection curves should therefore be compared against prediction-dependent controls, not only distances and random selection.

At the primary full-pool half-retention endpoint, ensemble risk 0.1929 eV does not beat raw predicted-gap risk 0.1905 eV; the difference interval includes zero. Prespecified conditional comparisons give a narrower positive result. Within the operational predicted 0.8-2.5 eV population, both rules retain 159 of 318 compositions: SD risk 0.4069 versus 0.7755 eV, difference -0.3686 eV (-0.4818 to -0.2481 eV). Equal retention within frozen predicted-gap bins also favours SD (Figure 3).

![Figure 3](manuscript/figures/figure_03_conditional_selection.png)

**Figure 3.** Target-mixture-aware selective prediction. Both indicators rank errors of the same frozen base model; lower scores are retained. Left: primary full-pool half retention is inconclusive against predicted gap (461 compositions each). Right: prespecified operational predicted-window selection retains 159 of 318 compositions each and favours SD; its saved system interval is -0.4818 to -0.2481 eV. Rejection changes the population. This secondary effect does not replace the primary result; full curves and target mixtures are supplementary.

These conditional results support additional ordering beyond the tested coarse target controls. They are not causal separation of uncertainty from chemistry, and they do not replace the inconclusive principal comparison. Dispersion describes variation among bootstrap training fits, not complete measurement, phase or distribution-shift uncertainty. Ensemble-mean point prediction is a separate control and does not improve the principal base model. An ensemble can consequently provide a useful diagnostic without providing the best point estimate.

## 8. Conformal calibration and usable intervals

Standard split-conformal intervals use one conservative calibration score per composition: the maximum absolute source error for the compatible base prediction. A finite-sample order statistic supplies each nominal level; lower endpoints are clipped at zero without upper clipping. This construction handles repeated measurements conservatively but does not make chemical systems exchangeable. The conventional marginal-coverage result requires assumptions challenged by intentional chemical shift and dependence [11](https://doi.org/10.1561/2200000101). Nominal coverage is not an individual probability that a material lies in a requested target window.

Using 753 calibration compositions, standard nominal-90% protected coverage is 90.66%, with mean displayed width 2.0782 eV. Coverage in the operational predicted window is only 83.96%. Marginal performance can therefore conceal a relevant conditional shortfall, and a wide covering interval may offer little experimental discrimination (Figure 4).

![Figure 4](manuscript/figures/figure_04_conformal_coverage.png)

**Figure 4.** Protected band-gap interval coverage and widths. Primary standard intervals use original reserved-calibration quantiles; the adaptive method is a separately frozen secondary diagnostic whose original development rejection remains. Operational coverage is below marginal coverage, and smaller adaptive mean width accompanies larger upper-tail width. No individual membership probabilities, subgroup guarantees or calibration transfer to corrected/Tc points are implied. Full saved coverage/width intervals are supplementary.

A separately frozen adaptive diagnostic gives 91.86% coverage and 1.7968 eV mean width, but larger upper-tail widths and conditional undercoverage. Its original development-stage rejection remains unchanged. It is not retrospectively promoted because one protected summary looks favourable. Both standard and adaptive constructions remain attached to the base point; moving their endpoints around a corrected or ensemble point would require compatible calibration. No Tc conformal interval exists in this investigation.

## 9. Retrospective experimental prioritisation

A user seeking a property range needs an experimental shortlist, not necessarily the lowest-error candidates. We compare complete frozen rankings on the same unique-composition pool, with inclusive windows and fixed budgets. Core rules are midpoint distance, pure/strict-corrected midpoint distance, a direct window classifier, seeded random order and midpoint distance plus 2 times raw ensemble SD. The penalty was chosen using development only. Classifier outputs are ranking scores; neither they nor dispersion are asserted calibrated success probabilities.

For the primary window and twenty selections, midpoint ranking gives 13 reported hits, strict correction 14, classification 17 and the ensemble penalty 18 (Figure 5). Ensemble precision is 90% and enrichment 3.44 relative to the exact random expectation. Its advantage over direct classification is one hit. At a different budget or window, the comparison can differ; every prespecified result is retained. Improved regression and sparse analogue gains do not translate automatically into proportionate shortlist improvements.

![Figure 5](manuscript/figures/figure_05_experimental_prioritisation.png)

**Figure 5.** Frozen retrospective prioritisation on 921 unique protected compositions. SD penalty selects 18 reported primary-window hits, midpoint 13, strict correction 14 and classification 17. Its classifier advantage is one hit and selected-system diversity is lower. The seeded random list is one realisation; exact expected random hits are 5.2334. Protected memberships are unambiguous. No prospective discovery, experimental success or new-pool precision guarantee follows.

The ensemble list spans 16 systems, versus 19 for midpoint ranking and 20 for classification. Favouring reliable predictions can reduce chemical breadth. Diversity is reported rather than retrospectively added to the score. Outcome ambiguity has a consistent definite/possible-hit policy without replacement; this protected pool happens to have unambiguous memberships. Random-list variation is not generalisation uncertainty for the learned strategy. All hits concern existing reported labels, not prospective syntheses, stability, toxicity, transport or device qualification.

## 10. Cross-property methodological replication

The Tc study asks whether the broad reliability pattern requires the band-gap dataset's large exact-zero population. On 3,033 protected compositions from 672 systems, descriptor XGBoost MAE is 9.5315 K and R2 0.8168, versus fractions 9.3173 K and dummy 27.4737 K (Figure 6). The useful gain over a constant predictor does not reproduce the band-gap descriptor advantage. Fractions-minus-descriptor error has an interval spanning zero; these fixed architectures do not establish the best possible Tc representation.

![Figure 6](manuscript/figures/figure_06_cross_property_accuracy.png)

**Figure 6.** Protected point prediction across separate properties and system holdouts. Physical units have separate axes. Magpie improves on fractions for band gaps; this advantage does not reproduce for fixed Tc models. Ensemble-mean point prediction does not improve the principal single model in either property. The two target estimands and populations differ; this is not transfer of trained weights or a pooled benchmark.

Fraction and descriptor distances again have negative global error correlations, -0.2458 and -0.3758, despite no exact-zero temperatures. Predicted Tc, the grouped-OOF predicted-temperature error scale and SD have correlations 0.6418, 0.6597 and 0.6370 respectively (Figure 7). Exact-zero mass is unnecessary for the observed negative distance relationship. Different chemical families, target estimands, source dependence and curation prevent attributing the cross-property comparison solely to zeros.

![Figure 7](manuscript/figures/figure_07_cross_property_reliability.png)

**Figure 7.** Overall prediction-error associations on separate protected populations. Both distances are negatively correlated with base absolute error, including Tc without exact-zero temperatures. Predicted property and its training-OOF error scale are strong controls. Positive ensemble correlation alone does not establish additional utility beyond these controls or a calibrated error bound. Within-bin associations and saved counts remain supplementary.

The stronger primary control uses only predicted Tc at query time. Five training OOF folds define predicted-temperature quantile bins and median residual scales, with fixed support requirements and a one-kelvin floor. It can capture nonmonotonic error magnitude across temperature regimes. At exactly half retention, SD risk 4.1735 K does not beat scale risk 4.0679 K: difference +0.1056 K, interval -0.2355 to 0.6407 K. Raw predicted-temperature ordering is also competitive. Neither principal full-pool property comparison establishes ensemble superiority.

Prespecified equal retention within predicted-temperature bins favours SD: 8.0600 versus 9.1874 K, a 12.27% reduction with difference interval -1.9420 to -0.3765 K (Figure 8). The continuous raw-temperature control is retained. Because the scale is constant within its own bin, canonical ties determine its within-bin order. Coarse binning only partially controls mixture; the result does not prove an isolated uncertainty mechanism. Removing the five largest systems leaves the principal contrast inconclusive.

![Figure 8](manuscript/figures/figure_08_primary_and_conditional_selection.png)

**Figure 8.** Primary versus prespecified conditional selective effects. Negative favours ensemble-SD ordering. Bars are saved conditional 95% system-bootstrap intervals, not retraining/selection uncertainty. Neither primary full-pool interval excludes zero. Stratified half retention favours SD in both properties, but changes counts (band gap 462; Tc 1,518) and only partly controls target mixture. The Tc scale is tied within bins; continuous predicted-temperature controls remain in the supplementary tables. Physical units differ between panels.

The optional Tc analogy experiment was deferred before outcomes: one OOF fitting population exceeded its predetermined proxy-category concentration cap in heterogeneous “other”. Counts alone were adequate, but that catch-all category does not represent one physical family. The gate is conservative and interpretively weak; its failure is neither evidence against analogy nor permission to relax thresholds after seeing results. No cross-property analogue-correction gain was measured.

## 11. Discussion and chemical interpretation

Chemical information contributes differently at different stages. Elemental statistics can give tree models useful numerical relationships between chemically related constituents; pure identity fractions offer less direct transfer for an element absent from training. Nevertheless, elemental descriptors do not supply missing compound geometry, ordering or measurement conditions. Their advantage on the band-gap holdout and absence of advantage on Tc caution against treating chemical descriptor sets as universally superior. Predictive ablation also cannot identify which electronic interaction controls an individual material's property.

The analogue result is similarly specific. Sparse training relationships can transfer a useful correction where a conventional representation misses correlated variation, but substantial harm and unavailable anchors remain. Same-group substitutions can preserve some compositional regularities while changing others, so no universal substitution law follows. The source lacks the structural and oxidation-state information needed to distinguish those explanations. For superconductors, composition is likewise insufficient to establish the physical state or the conditions under which a reported transition occurs. Repeated labels expose this underdetermination rather than providing interchangeable observations of a uniquely specified material.

Reliability needs a strong comparator. An ensemble may appear highly informative against geometric distance yet add little beyond a prediction-dependent error regime. The primary null or inconclusive contrasts are scientifically valuable because they constrain the operational claim. Conditional comparisons suggest where disagreement contributes useful information, but retaining a different population is not an improvement to the model on the original full population. The relevant target range and cost of error must be stated before interpreting a rejection curve.

Candidate selection then adds a different loss function. Researchers may value a high-hit shortlist, chemical breadth, anchor availability or experimental feasibility differently. The present evidence supports comparing fixed ranking strategies and exposing their trade-offs; it does not justify combining new objectives into a supposedly validated discovery score. A future platform should make compatible predictions, intervals, analogues and provenance inspectable while preserving these boundaries. Its numerical foundation can be useful without claiming to replace structural calculations or experimental expertise.

## 12. Statistical and scientific limitations

Each property uses one predetermined allocation, with descriptive label exposure preceding predictive development. The two band-gap workflows share outcomes. Conditional system/graph bootstrap intervals use fixed fits and scores, omit retraining and selection uncertainty, and do not eliminate shared-literature or experimental dependence. Repeated exploratory comparisons are not multiplicity-corrected. Graph components are dependence sensitivities, not proven independent experiments. Small-group suppression limits unsupported precision rather than making sparse groups informative.

Model grids, error bins, support floors and feasibility heuristics are intentionally compact. They limit conclusions about optimal algorithms and physical mechanisms. Composition identity is distinct from descriptor resolution: the historical band-gap rationalisation policy and the Tc exact-decimal policy must remain explicit. For new formulas whose tiny distinctions cannot be preserved by the former, local inference returns an error instead of silently merging identities. Floating descriptors may still coincide for distinct exact inputs.

Labels have unresolved provenance and physical ambiguity; reported zeros are retained without diagnosis. Known-superconductor sampling sharply restricts Tc interpretation. Analogue gains are conditional on sparse support, chemical extrapolation remains difficult, marginal intervals can under-cover operational subsets, and retrospective screening lacks prospective experimental validation. Software parity confirms faithful calculation, not new scientific generalisation. Public dataset/reference/model/service rights and independent-platform or complete clean-clone reconstruction remain separate release questions.

## 13. Conclusions

The strongest evidence is a controlled separation of five non-equivalent objectives. Chemical descriptors and strict OOF-residual analogues improve protected band-gap prediction under specified conditions, but representation benefit is property dependent and analogue coverage is limited. Global chemical distance fails as a general error gate in both properties, including positive-only Tc data. Ensemble disagreement contributes conditional ordering without demonstrated superiority at either principal full-pool selective endpoint. Covering intervals and successful retrospective shortlists require their own qualifications. These findings support constrained, traceable local inference and careful experimental comparison, not prospective discovery or established methodological novelty.

## 14. Data and code availability

Code, protocols, aggregate evidence, bibliography and figure sources are maintained in the existing private BandGapAtlas repository. Official retrieval URLs, source hashes and UCI CC BY 4.0 attribution are documented. Raw measurements, record-level derivatives, fitted models and local serving bundles remain excluded from Git. The MIT code licence does not grant upstream measurement or hosted-service rights. Supplementary source manifests identify complete aggregate numerical tables. No public-release permission is implied.

The separate versioned inference engine exports trusted frozen models to native XGBoost files with preserved preprocessing and numerical references. Full prediction-only parity covers both held-out populations, anchors, intervals and complete supported band-gap rankings without reading outcomes. This is software validation of the original methods. Portable serialisation reduces reliance on Python pickle snapshots; it does not establish independent-platform feature compatibility or automatically reconstruct missing historical artifacts. No predictor was retrained for deployment.

## 15. Contributions and AI-assisted implementation

The researcher specified the scientific questions, scope, safeguards and interpretation goals, and reports staged ChatGPT-assisted reviews. Codex implemented and tested the computational workflows, prepared local inference packaging and assisted substantially with manuscript drafting and typesetting. These statements do not establish that the researcher manually coded or independently mastered every component. Authorship, final wording and responsibility require researcher review before any submission or public dissemination. No supervisor, institutional affiliation, endorsement, experimental execution or publication acceptance is invented.


## References

1. Zhuo, Ya and Mansouri Tehrani, Aria and Brgoch, Jakoah (2018). *Predicting the Band Gaps of Inorganic Solids by Machine Learning*. [10.1021/acs.jpclett.8b00124](https://doi.org/10.1021/acs.jpclett.8b00124).

2. Dunn, Alexander and Wang, Qi and Ganose, Alex and Dopp, Daniel and Jain, Anubhav (2020). *Benchmarking materials property prediction methods: the Matbench test set and Automatminer reference algorithm*. [10.1038/s41524-020-00406-3](https://doi.org/10.1038/s41524-020-00406-3).

3. Ward, Logan and Agrawal, Ankit and Choudhary, Alok and Wolverton, Christopher (2016). *A general-purpose machine learning framework for predicting properties of inorganic materials*. [10.1038/npjcompumats.2016.28](https://doi.org/10.1038/npjcompumats.2016.28).

4. Ward, Logan and Dunn, Alexander and Faghaninia, Alireza and Zimmermann, Nils E.R. and Bajaj, Saurabh and Wang, Qi and Montoya, Joseph and Chen, Jiming and Bystrom, Kyle and Dylla, Maxwell and Chard, Kyle and Asta, Mark and Persson, Kristin A. and Snyder, G. Jeffrey and Foster, Ian and Jain, Anubhav (2018). *Matminer: An open source toolkit for materials data mining*. [10.1016/j.commatsci.2018.05.018](https://doi.org/10.1016/j.commatsci.2018.05.018).

5. Meredig, Bryce and Antono, Erin and Church, Carena and Hutchinson, Maxwell and Ling, Julia and Paradiso, Sean and Blaiszik, Ben and Foster, Ian and Gibbons, Brenna and Hattrick-Simpers, Jason and Mehta, Apurva and Ward, Logan (2018). *Can machine learning identify the next high-temperature superconductor? Examining extrapolation performance for materials discovery*. [10.1039/c8me00012c](https://doi.org/10.1039/c8me00012c).

6. Chen, Hongyi and Ye, Terry Tao (2026). *A controlled framework for chemistry-shift evaluation in descriptor-based materials screening*. [10.1016/j.commatsci.2026.115027](https://doi.org/10.1016/j.commatsci.2026.115027).

7. Yang, Lusann and Ceder, Gerbrand (2013). *Data-mined similarity function between material compositions*. [10.1103/physrevb.88.224107](https://doi.org/10.1103/physrevb.88.224107).

8. Ramakrishnan, Raghunathan and Dral, Pavlo O. and Rupp, Matthias and von Lilienfeld, O. Anatole (2015). *Big Data Meets Quantum Chemistry Approximations: The Δ-Machine Learning Approach*. [10.1021/acs.jctc.5b00099](https://doi.org/10.1021/acs.jctc.5b00099).

9. Ling, Julia and Hutchinson, Maxwell and Antono, Erin and Paradiso, Sean and Meredig, Bryce (2017). *High-Dimensional Materials and Process Optimization Using Data-Driven Experimental Design with Well-Calibrated Uncertainty Estimates*. [10.1007/s40192-017-0098-z](https://doi.org/10.1007/s40192-017-0098-z).

10. Geifman, Yonatan and El-Yaniv, Ran (2019). *SelectiveNet: A Deep Neural Network with an Integrated Reject Option*. [Official source](https://proceedings.mlr.press/v97/geifman19a.html}
).

11. Angelopoulos, Anastasios N. and Bates, Stephen (2023). *Conformal Prediction: A Gentle Introduction*. [10.1561/2200000101](https://doi.org/10.1561/2200000101).

12. Borg, Christopher K. H. and Muckley, Eric S. and Nyby, Clara and Saal, James E. and Ward, Logan and Mehta, Apurva and Meredig, Bryce (2023). *Quantifying the performance of machine learning models in materials discovery*. [10.1039/d2dd00113f](https://doi.org/10.1039/d2dd00113f).

13. Hamidieh, Kam (2018). *A data-driven statistical model for predicting the critical temperature of a superconductor*. [10.1016/j.commatsci.2018.07.052](https://doi.org/10.1016/j.commatsci.2018.07.052).

14. Stanev, Valentin and Oses, Corey and Kusne, A. Gilad and Rodriguez, Efrain and Paglione, Johnpierre and Curtarolo, Stefano and Takeuchi, Ichiro (2018). *Machine learning modeling of superconducting critical temperature*. [10.1038/s41524-018-0085-8](https://doi.org/10.1038/s41524-018-0085-8).

15. Sizochenko, Natalia and Hofmann, Markus (2021). *Predictive Modeling of Critical Temperatures in Superconducting Materials*. [10.3390/molecules26010008](https://doi.org/10.3390/molecules26010008).

16. Jacobs, Ryan and Schultz, Lane E. and Scourtas, Aristana and Schmidt, KJ and Price-Skelly, Owen and Engler, Will and Foster, Ian and Blaiszik, Ben and Voyles, Paul M. and Morgan, Dane (2024). *Machine Learning Materials Properties with Accurate Predictions, Uncertainty Estimates, Domain Guidance, and Persistent Online Accessibility*. [10.48550/arXiv.2406.15650](https://arxiv.org/abs/2406.15650}
).

17. Hamidieh, Kam (2018). *Superconductivty Data*. [10.24432/C53P47](https://doi.org/10.24432/C53P47).
