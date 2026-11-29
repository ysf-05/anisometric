# Milestone 6 learning notes — what carries across properties?

29 November 2026. These notes explain the actual results, including negative findings. Read the [checkpoint](MILESTONE_6_CHECKPOINT.md),[paper draft](report_draft.md) and saved tables for the full hierarchy and qualifications.

## Superconductivity and the meaning of Tc

A superconductor can carry a direct current without electrical resistance and shows the characteristic expulsion of magnetic flux in its superconducting state. Temperature, field, current and material conditions matter. The critical temperature,Tc, marks a transition under the conditions of a measurement; it is measured in Kelvin. A chemical formula alone does not specify structure, phase, pressure, defects or preparation.

Different reported temperatures for the same nominal composition can therefore reflect different physical samples or experimental/reporting differences. The UCI table does not provide enough metadata to distinguish these explanations. We cannot resolve them by choosing the label that makes our model look best.

The data source sampled reported superconductors and removed zero/missing Tc values upstream. It therefore asks “what reported Tc might be expected within this sampling context?”, not “does this arbitrary compound superconduct?”. The absence of a zero label is not a superconductivity classifier, and a positive prediction is not experimental proof.

## Why this second dataset was useful

The band-gap data have a large reported-zero population. Ranking small predicted gaps first can select many easy zero-label cases. The superconductivity data have no exact-zero temperatures, so they test whether poor chemical-distance reliability and added ensemble information persist in a different setting.

All 21,263 source records parsed consistently. They represent 15,164 unique compositions and 3,365 chemical systems. Equivalent formula-unit multiples were grouped exactly, without rounding away distinct declared stoichiometries. Every formula agreed with its elemental amount columns. There were 2,422 repeated compositions, 2,375 with conflicting temperatures; the largest observed range was 125 K.

We fitted one median reported Tc per unique composition. This prevents a heavily measured composition from receiving 110 times another composition's fitting influence. All measurements were retained for a second error calculation giving each composition equal total weight. The median is a statistical summary, not a declaration of the uniquely correct physical Tc.

The second dataset also differs in chemistry, historical sampling and measurement multiplicity. Two datasets cannot isolate a causal effect of zero-target mass. They can show that a large exact-zero population is **not necessary** for the observed negative overall distance–error association.

## Cross-property replication is not transfer learning

We reused a methodology: features, fixed XGBoost architecture, grouped validation, bootstrap ensembles and reliability controls. We trained fresh Tc models with their own targets/preprocessing. No fitted band-gap weights, eV error thresholds or calibration quantiles were transferred to Kelvin predictions.

The fixed split used whole chemical systems and composition counts, not targets: 9,098 training, 3,033 development and 3,033 protected compositions. Equivalent compositions and every measurement of a system stayed together. It was one predetermined allocation, not a sequence of redraws until a favourable result appeared.

## What the point-prediction results say

Primary Tc XGBoost/Magpie-safe MAE was 9.532 K, versus 27.474 K for the training-median dummy, 9.317 K for fractions and 10.353 K for conventional descriptor KNN. The principal model learns useful patterns relative to the dummy, but the band-gap descriptor advantage did **not** reproduce. The small fraction–Magpie difference has a paired interval spanning zero. The fixed settings were not separately optimised for each property; this is not proof that descriptors are generally unsuitable for superconductivity.

Composition-balanced measurement MAE was 9.636 K, distinct from median-label MAE 9.532 K. Error is heterogeneous: the Cu+O composition proxy has MAE 14.938 K, versus 3.268 K for the “other” proxy group. These labels are chemistry proxies, not verified structural/mechanistic families. Small average signed error can conceal large positive and negative errors; the primary 99th-percentile absolute error is 49.645 K.

## What the stronger predicted-property control does

Five grouped OOF training fits predict training compositions while excluding each held chemical system from fitting and preprocessing. Their residuals estimate errors made out of sample. Training OOF predicted-temperature quantiles set bin boundaries near 4.406,11.764,31.949 and 68.260 K. Each bin learns a median absolute error, with a global fallback if fewer than 50 compositions and a1-K numerical floor.

The fitted scales were approximately 1.176,2.441,6.411,14.504 and 10.068 K. They are not monotonic with predicted Tc: the highest bin has a smaller scale than the next-highest. This is a stronger control than simply preferring low predicted temperatures. It still uses only the prediction at query time. It never looks up the future measured temperature or actual error.

These are error-ranking scales, not calibrated intervals or complete physical uncertainty. No conformal calibration was performed for Tc. A1-K floor is not an experimentally established noise floor.

## What ensemble uncertainty did and did not establish

Twelve models were trained on whole chemical-system bootstrap samples. Sample SD measures disagreement caused by this training-support perturbation. It is separate from the ensemble mean, which had slightly worse point MAE here, and does not capture every source of experimental/structural uncertainty.

At exactly half retention, every method keeps 1,517/3,033 compositions. Ensemble SD gives MAE 4.174 K; the OOF error scale 4.068 K; raw predicted Tc 3.948 K; fraction distance 10.727 K; robust descriptor distance 12.373 K. The primary ensemble-minus-error-scale difference is +0.106 K, with a conditional system interval −0.235 to +0.641 K. **Ensemble superiority is not established.** A strong-looking ensemble–error correlation does not overturn this endpoint.

Retaining the nearest compositions actually worsens overall risk relative to full MAE 9.532 K. Their overall distance–error correlations are −0.246 and −0.376, while the predicted-temperature scale is 0.660 and ensemble SD 0.637. This repeats the global distance failure without exact-zero labels. It does not mean similarity is useless in every region; distance associations vary within predicted bins and families.

When the same number is kept within each frozen predicted-temperature bin, methods retain 1,518 compositions because bin-wise ceilings add up differently. Ensemble risk is 8.060 K versus 9.187 K for the bin error scale: a −1.127-K difference (interval −1.942 to −0.376), or 12.27% lower risk. Against continuous raw predicted Tc, the stratified difference is −0.665 K (−1.401 to −0.033). These prespecified secondary results support additional ordering within similar prediction ranges, while leaving the primary full-population result inconclusive.

The bin error scale is constant inside its own bin. Its within-bin ordering therefore comes from the predetermined canonical tie rule. That limitation makes the continuous predicted-Tc and other controls important; do not describe the stratified result as complete removal of target-mixture effects.

## Why normalised metrics are necessary

An error in Kelvin cannot be compared directly with an error in eV. Dividing retained MAE by full-population MAE gives a dimensionless risk ratio: ensemble half-retention is about 0.438 of full Tc risk. Fraction/robust-distance retention gives 1.125/1.298, meaning worse selected risk. Correlations and relative differences are also dimensionless.

The normalised partial area under the risk–coverage curve averages relative risk over the preset 20–100% grid. Here ensemble is 0.570, OOF scale 0.564 and raw prediction 0.565. This secondary integrated measure also does not establish a global ensemble advantage. Normalising units does not make the chemistries or estimands identical, or turn two datasets into universal proof.

## Why the analogue replication was deferred

The band-gap strict residual correction has protected supporting evidence, but it does not automatically transfer to another property. The Tc audit found 639 training strict pairs, 962 matched compositions and 74 substitution types. Development/protected availability was 276/284 compositions. Support alone looked adequate.

The pre-outcome diversity gate also required no more than 85% of matched compositions in one proxy family in every fitting population. One OOF fitting population had 85.37% in the broad “other” proxy, so the gate failed. This remainder contains heterogeneous chemistries; it does not demonstrate dominance by one physical family. The coarse gate is conservative and has this interpretive limitation. No Tc correction strengths were selected and no corrected-Tc outcome was reported. The gate is a heuristic, not proof that analogy could never help. Relaxing it after seeing results would change the experiment; it was retained and the optional Figure AC was not created.

## Reproducibility and the numerical-reader lesson

Before outcomes, a checker found that default CSV parsing could merge almost identical fraction-distance scores and change some complete tie orders. Every half-retained set was unchanged, but the complete-order commitment still mattered. The original evidence was archived, a round-trip reader and regression test added, smoke/tests repeated and methods re-frozen before the first outcome evaluation. Fixed model and prediction/ranking bytes stayed unchanged.

The final frozen inference/ranking and all eight statistical tables reproduced byte-for-byte. Reconstructed numerical model state and OOF/draw/scale lineage also matched, but Python pickle bytes can vary across reconstruction routes. A checksum guard must not be weakened merely because outputs look similar. Numerical equivalence and byte identity are different statements; original frozen artifacts remain the reference. These are research checks, not production application testing or independent-platform validation.

## Translation into a working research tool

The future platform should accept real user formulas/lists, load validated property-specific artifacts, return actual predictions with units/support/provenance, and compare supported band-gap ranking methods. It should mark training compositions, exclude self-analogues and keep base-model intervals attached to the compatible base point. It must not invent a Tc interval, superconductivity probability or classifier for an untrained target window.

M6 delivers specifications, an inference contract and a release-readiness review. M7 will implement the reusable engine after review; M8 the interface; M9 complete scientific/software/release validation. An attractive dashboard is not evidence of a functional model-backed application. Dataset/model/anchor rights, portable reconstruction and user-list privacy require attention before public hosting.

## Interview questions and accurate answers

**What was the principal new hypothesis test?** Whether ensemble-SD retention improved median-label MAE at exactly 50% over a training-OOF predicted-temperature error-scale control. It did not establish superiority: difference +0.106 K with an interval spanning zero. The stratified secondary comparison favoured ensemble.

**What generalised across properties?** Negative overall chemical-distance–error associations and strong predicted-property controls. Ensemble supplied additional within-bin information, but a blanket full-pool superiority claim was unsupported. Representation gains differed, and Tc analogue correction was not evaluated.

**Why use grouped OOF residuals?** A composition's residual must come from a model whose fitting and preprocessing excluded its whole system. Otherwise fitted residuals can look artificially small or encode leakage. The later error-scale function learns from those training residuals and uses only predictions on new queries.

**Why is median-label error different from measurement error?** A prediction can equal the composition's median while missing individual measurements. Equal composition weight prevents heavily measured materials dominating either endpoint, but does not resolve phases or experimental disagreement.

**Could you use this to discover high-Tc superconductors now?** No validated superconductivity detection or discovery ranking was established. The data sample known reported superconductors, and preferring low-risk/low-Tc predictions is not the same objective as finding high-Tc materials.

**How does the band-gap analogy result fit the story?** Strict training-anchor OOF residuals improved eligible protected band-gap MAE 13.43%, but sparse coverage limited full improvement to 3.03% and some corrections harmed predictions. This is stronger than pure copying, not a universal chemical law or demonstrated cross-property transfer.

**Why not claim the absence of zeros explains everything?** The two datasets also differ in chemical families, source curation and repeated measurements. The Tc result shows negative distance ordering can occur without exact-zero labels; it does not isolate the cause.

**Why are confidence intervals conditional?** We resample evaluation chemical systems and recompute selections while keeping fitted models/scores fixed. They omit model-selection/retraining and much of experimental/literature dependence, and secondary comparisons are not multiplicity-corrected.

**What is the proposed practical contribution?** A carefully evidenced distinction between accurate prediction, chemical generalisation, reliability ranking, calibrated intervals and experimental prioritisation, translated later into a model-backed comparison tool. The methods have substantial prior art; originality of an individual algorithm has not been established.

**What can the researcher claim personally?** The researcher specified the scientific questions, requested safeguards and reported staged independent approvals. Codex implemented/tested the software and drafted explanations. These notes do not establish independent mastery or authorship of every implementation. Before interviews, explain the estimands/endpoints, derive one retained-risk comparison, inspect a failure and trace a result to its saved evidence in your own words.
