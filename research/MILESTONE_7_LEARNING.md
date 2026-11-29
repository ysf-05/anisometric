# Milestone 7 learning and research interview preparation

This guide explains the completed investigation and the real local inference engine. The researcher chose the questions, scope and safeguards and reports staged ChatGPT-assisted review. Codex implemented/tested much of the workflow and assisted drafting/typesetting. Completion does not prove that the researcher manually wrote or independently understands every component. Use these notes to build and demonstrate that understanding honestly.

## The research story

Five tasks are related but different: predicting a property accurately; generalising to unfamiliar chemistry; ranking likely errors; producing intervals with appropriate coverage; and choosing useful experiments. Evidence for one does not establish another. A close chemical neighbour can be a poor confidence indicator, a covering interval can be too broad to decide anything, and a lower-MAE regressor can produce an inferior shortlist.

Protected band-gap descriptors improve MAE from 0.6081 to 0.4757 eV relative to fractions. Strict training-analogue residual correction helps the 203 eligible queries (0.4876 to 0.4221 eV), but only about 22% have anchors and about 35% of eligible corrections harm. Full-population gain is only 3.03%. Chemical familiarity helps in a controlled exploratory intervention, while oxygen exclusion remains difficult.

Chemical distances have negative overall error correlations in both properties. Positive-only Tc data show that an exact-zero target population is not necessary for that pattern; they do not isolate its cause. Predicted property is a strong error proxy. Neither property's principal full-pool comparison demonstrates ensemble superiority over its strong predicted-property control. Prespecified operational/within-bin comparisons show added conditional ordering. Negative and inconclusive results stop us overstating the application.

The primary band-gap shortlist contains 18 of 20 reported-window hits, versus 13 midpoint and 17 classifier hits. The one-hit classifier contrast is modest, and selected chemistry is narrower. This is retrospective prioritisation, not newly synthesised compounds. Standard nominal-90% intervals cover 90.66% overall but only 83.96% in the operational predicted window; mean width is 2.0782 eV. Adaptive average width improves while tail behaviour and conditional coverage limit it; its earlier rejection remains.

Tc MAE is 9.5315 K versus fraction 9.3173 K and dummy 27.4737 K. The band-gap descriptor advantage does not transfer. The primary SD-minus-OOF-scale half-risk difference is +0.1056 K with an interval spanning zero. Within-bin retention favours SD, but it is secondary and coarse bins leave confounding. The optional Tc analogue experiment was deferred by a gate in heterogeneous “other”, not demonstrated concentration in one physical family. Tc prediction does not detect superconductivity.

## From a chemical formula to a genuine prediction

1. Validate explicit formula syntax, coefficients, nesting and length; preserve the user ID and original input.
2. Apply the property's frozen canonicalisation. Formula-unit multiples share identity. Tiny differences unsupported by the legacy band-gap policy are explicitly rejected instead of merged.
3. Calculate fixed elemental fractions and permitted Magpie statistics. Impute only using the model's stored training statistics/indicators.
4. Run the hash-verified frozen XGBoost model; clip below zero as the original method does. No training happens here.
5. If requested, run twelve frozen members, compute their mean and sample SD, and return the stored predicted-property bin error scale.
6. Match dynamic training analogues without query outcomes, choose the fixed distance/fraction/canonical tie winner and apply alpha=0.5 OOF residual correction. Missing anchors use unchanged base; known-training queries disable correction.
7. Construct only compatible base-model intervals. Tc has none. Return support/provenance/warnings and row errors explicitly.

A trained model stores learned relationships. Inference evaluates them on new input; it does not improve them or prove the formula names a viable material. Native model files plus explicit numerical state reduce Python-serialisation dependence. Full reference parity establishes faithful calculation on this environment, not a fresh scientific performance claim.

## Screening and the future application

For an inclusive target range, midpoint ranking asks which point estimate is nearest its centre. The frozen uncertainty penalty adds 2×raw SD. Classification instead ranks a separate trained window-specific score. These can disagree because they optimise different summaries. None is an individual calibrated success probability. Equivalent compositions occupy one budget slot and all strategies share the same valid pool. Chemical diversity is reported separately; changing it into a score would create a new strategy.

The local engine can predict supplied formulas, compare supported band-gap ranks, export lists and return data for periodic tables, substitution networks and fixed display PCA. PCA is a compressed picture, not an uncertainty map. The future frontend can be redesigned without duplicating scientific calculations. It cannot establish phase, stability, synthesis, toxicity, transport, device performance or arbitrary-compound superconductivity. No frontend or production API exists in M7.

## Thirty-second explanation

“I investigated when composition-based materials ML is useful beyond an average accuracy score. Chemical descriptors and sparse analogue residuals improved protected band-gap prediction, but chemical distance failed as a general reliability ranking. Predicted property was a strong control, and ensembles helped mainly in conditional populations. A separate superconductivity study showed that some patterns extend beyond zero-heavy gap data. I then developed, with substantial AI implementation assistance, a tested local inference foundation that keeps those scientific limits explicit.”

## Ninety-second explanation

“BandGapAtlas separates five objectives: accurate prediction, chemical generalisation, error ranking, interval coverage and experimental prioritisation. I specified a staged investigation with grouped identities/systems, frozen methods and saved predictions before protected outcomes. On 921 unseen-system band-gap compositions, Magpie-safe XGBoost reached 0.4757 eV MAE versus 0.6081 for fractions. Strict training-only OOF residual assistance improved eligible error by 13.43%, but sparse availability limited full benefit to 3.03%, and some corrections harmed.

“The interesting negative result was that chemical proximity did not reliably identify small errors. Predicted gap was already a strong control, and ensemble dispersion did not win the primary full-pool contrast. Operational and stratified comparisons showed additional conditional information. Retrospective shortlist screening found 18/20 reported-window hits, only one more than classification, with lower diversity. A separate known-superconductor Tc holdout replicated negative overall distance ordering without zeros, while descriptor superiority and primary ensemble superiority were unsupported.

“The local inference engine now reproduces frozen results and accepts actual formulas, with clear provenance, unsupported outputs and no training during requests. Codex assisted heavily with implementation and writing. The next stage is researcher-led interface design, not additional model tuning or a prospective-discovery claim.”

## Detailed technical explanation

Identity and chemical-system grouping prevent equivalent or related fitting/evaluation leakage. The common band-gap outer test is unseen-system under both workflows, so comparing those fits does not reproduce a complete random-vs-grouped outer benchmark. Preprocessing belongs to training only. OOF anchor residuals exclude the anchor's entire system from its predicting fit; this avoids in-sample residual optimism but retains cross-model/dependence limitations. Exact same-group substitution establishes a composition relationship without proving structure.

The engine exports 29 existing principal/member/classifier models to native UBJ, preserving each imputer and missing-indicator state. Separate arrays contain training references and display-PCA parameters. Independently trusted manifests bind files, versions, features and property-specific calibration. Ordinary requests import no experiment runners, load no protected CSVs, deserialize no pickle and fit no model. Full parity compares saved prediction-only artifacts across 921/3,033 queries, complete ranks and selected identities; float32 CSV formatting is distinguished from genuine numerical change. The renderer and scientific dependencies are separate local environments. Restricted bundles/genuine outputs remain local while code, schemas, toy fixtures and aggregates may enter the private origin.

## Fifteen challenging questions and accurate answers

1. **What is the strongest contribution?** A controlled empirical distinction between prediction, generalisation, error ranking, calibration and selection, with limited protected band-gap analogue gains and a focused second-property reliability check. Established components and close prior work preclude a general novelty claim.
2. **Why can distance correlate negatively with error?** Dense familiar representation regions need not contain the easiest target regimes. Chemistry, target magnitude and model difficulty can be entangled. We observe the association, not a unique cause.
3. **Does Tc prove zeros caused the original result?** No. Negative ordering without zeros shows zeros are unnecessary, while different chemistry/curation/estimands prevent causal attribution.
4. **Why compare SD with predicted property?** Error magnitude changes across target regimes. A cheap prediction-dependent control can explain apparent reliability benefit; beating distance alone is weak evidence.
5. **Did the ensemble win?** Not at either principal full-pool endpoint. Conditional operational/stratified comparisons support added ordering, and those remain secondary.
6. **Why can analogue correction harm?** Same-group stoichiometry does not establish common structure/conditions or identical residual behaviour. Sparse anchors and dependent OOF residuals limit transfer. Mean gain does not guarantee individual gain.
7. **Why OOF residuals?** An anchor's own fitting prediction would understate error through training reuse. Group-excluding predictions better expose transferable residuals, without eliminating every source of dependence.
8. **What happens to a known-training query?** It is marked in-sample; strict correction is disabled and no own measured residual is used. The base still returns a model prediction, not a measurement lookup.
9. **Does 90% conformal coverage mean this material has a 90% chance?** No. It is a nominal marginal procedure under assumptions, empirically assessed here with conditional shortfalls. It is not individual window-membership probability.
10. **Why not attach the interval to the corrected estimate?** Its calibration belongs to the frozen base point and score. A different point/method needs compatible calibration and validation.
11. **Does 18/20 establish discovery?** No. Existing reported labels in one retrospective pool were selected. Classification had 17 hits, chemistry was narrower and prospective experimental feasibility was not tested.
12. **Can arbitrary formulas be called superconductors?** No. The Tc source samples known superconductors. A predicted temperature cannot establish superconductivity or substitute for missing structure/pressure information.
13. **Why can fractions beat Magpie for Tc?** Descriptor usefulness depends on property, sampling and model. This fixed comparison does not identify the optimal representation or a microscopic reason for every error.
14. **What does parity establish?** Faithful software implementation of original methods/outputs on the recorded environment. It does not create a new independent scientific validation, legal clearance or cross-platform guarantee.
15. **What did you personally do versus AI?** State actual question-setting, decisions, interpretation and understanding. Codex substantially implemented/tested and drafted; do not claim manual coding or mastery that has not been independently demonstrated.

## Strongest figures and practical walkthrough

Main Figure 1 isolates the tested familiarity contrast and size controls; Figure 2 shows eligible analogy benefit plus dependence sensitivities; Figure 3 protects the primary/conditional distinction; Figure 4 shows marginal/operational coverage and tail-width trade-offs; Figure 5 compares hits with diversity/classification; Figures 6–8 explain property-dependent accuracy and strong reliability controls. Read captions, units, populations and CI definitions before quoting a plot.

Run `make inference ARGS='predict --formula ZnO --formula GaAs'`, then inspect the different analogue flags and cohort metadata. Compare ZnO with Zn2O2 to see identity equivalence; add ZnO0 to see a row error. Run the conditional Tc example in [INFERENCE_DEMO.md](INFERENCE_DEMO.md), a ranking comparison and `make inference-demo` to inspect genuine saved JSON/CSV. Use explicit synthetic fixtures only for interface development. Never edit a model, target, correction strength or consumed test result to make a demonstration look better.
