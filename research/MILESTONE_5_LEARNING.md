# Milestone 5 learning notes — what survives unfamiliar chemistry?

29 November 2026. Read alongside the [checkpoint](MILESTONE_5_CHECKPOINT.md) and saved results. The chemical-system workflow is primary throughout. “Gap” means the reported experimental dataset label; a reported zero is not an independently established diagnosis of metallicity.

## Why development gains need a protected evaluation

Development data help choose models, correction strengths and screening rules. Even an honest researcher can favour choices that happen to work well on that particular collection. Trying several choices and reporting the best therefore tends to overestimate future performance. The development results were useful for designing the experiment, but could not confirm its conclusions.

The common protected population contained 921 compositions from 740 chemical systems. Those predictive outcomes were computationally excluded from model development. The remaining classifiers and screening penalty were prepared using permitted training/development data. The full method specification was frozen, additional calibration used only for the fixed secondary interval procedure, and predictions plus complete candidate rankings were saved and hashed before the separate outcome evaluator ran.

Earlier descriptive inspection means the researcher was not completely blind to the dataset. This is a protected held-out predictive experiment, not a prospective external experiment. Both fitted workflows see the same protected outcomes; they are two comparisons, not two independent replications.

## What the final results establish

The primary conventional Magpie-safe model has MAE 0.4757 eV, compared with 0.6081 eV using elemental fractions. Chemical descriptors help this fixed model predict these held-out compositions. That is predictive evidence, not proof that a particular descriptor causes a material's band gap. Correlated descriptors, crystal structure and measurement conditions complicate physical interpretation.

Strict analogue correction lowers MAE from 0.4876 to 0.4221 eV on the 203 compositions with eligible training analogues: a 13.43% reduction. Conditional system and graph bootstrap intervals remain below zero. This is stronger evidence than the inconclusive development intervals, but it still concerns one dataset and fixed trained models. Purely copying a strict analogue is worse than conventional ML. The useful information comes from combining regression with a training-only, cross-fitted analogue residual.

Only 203/921 compositions have these anchors. Elsewhere the hybrid keeps the original base prediction, so full-population MAE improves by just 0.0144 eV, or 3.03%. Algebraically, 22.04% coverage times a 0.0655-eV eligible gain equals the 0.0144-eV full-pool gain. An impressive eligible percentage cannot be applied to every material.

Some corrections harm individual predictions: about 35% of eligible primary queries worsen. A positive average effect does not make every chemical substitution useful. Composition substitutions do not prove common structure, oxidation state, phase or dimensionality.

## Prediction accuracy, reliability and screening are different questions

Regression asks how close predicted numerical gaps are to reported values across a population. Reliability ranking asks whether a prediction-time score identifies which of those fixed predictions will be more accurate. Screening asks which small set to characterise for a particular goal.

For the inclusive 0.8–2.5 eV goal and budget of 20, midpoint regression ranking finds 13 hits; analogue correction finds 14; direct classification finds 17; the frozen ensemble-dispersion penalty finds 18. Analogue correction's regression benefit does not translate into an equally large discovery benefit. In the narrow-window secondary analysis it can even reduce hit counts.

A laboratory might care more about finding usable candidates with 20 measurements than about reducing mean error over hundreds of unrelated materials. Both questions matter, but they require different evaluations. These are retrospective hits among already reported materials, not newly synthesised discoveries or demonstrated device candidates.

## Why classification is an important control

A direct classifier learns whether a training composition's reported gap is inside the operational window. It need not learn the exact gap everywhere. This matches the screening objective more directly and tests whether an uncertainty method beats a simple, relevant alternative.

The classifiers use Magpie-safe descriptors, a fixed compact XGBoost configuration and training-only preprocessing. Equivalent training compositions contribute one agreed membership outcome. Conflicting training membership is excluded for that window; hidden conflicting candidates would remain in the protected screening pool and receive hit bounds after reveal.

The classifier returns numbers between zero and one, but these were used as ranking scores. They were not shown to be calibrated probabilities. A score of 0.8 does not establish an 80% chance that an individual material meets the criterion.

## Why predicted-gap mixture changes apparent reliability

For a zero label and a nonnegative prediction, absolute error equals the prediction. A rule that prefers small predicted gaps can therefore rank many reported zeros extremely well. It may appear highly reliable while rejecting the positive-gap materials relevant to discovery.

At full-pool half-retention, ranking by predicted gap alone gives primary MAE 0.1905 eV; ensemble SD gives 0.1929 eV. The paired interval spans zero: the primary comparison does **not** show ensemble superiority. Predicted-gap selection contains 84.16% reported zeros, versus 66.16% for ensemble selection. Comparing the MAEs without those populations would hide a substantial scientific difference.

The prespecified operational control instead starts with materials whose **predicted** gap lies in 0.8–2.5 eV. Those identities can be selected before measurements. Within this population, lowest-SD half-retention gives MAE 0.4069 eV versus 0.7755 for predicted-gap ordering. A within-predicted-bin retention control also favours ensemble by 0.1003 eV, with a conditional interval below zero. This supports added error information where positive-gap discovery is plausible, while leaving the primary full-pool result unchanged.

Actual positive/zero/target-window subsets are useful retrospective diagnostics. They cannot be operational eligibility rules because future measurements are unknown. Bin controls partially address mixture; they do not establish complete causal separation.

## Why chemical proximity can mislead

Nearest-composition fraction distance and robust descriptor distance have negative overall distance–error correlations in the protected population. Keeping nearby compositions can preferentially keep harder positive-gap cases, rather than reliable predictions. Overall, these distances are not validated uncertainty gates.

This does not mean chemically similar materials never share useful information: strict residual analogy helps, and distance correlations become weakly positive within some operational subsets. Different representations, metrics and uses answer different questions. A blanket claim that “chemical similarity works” or “chemical similarity fails” would erase these distinctions.

## How uncertainty helps screening here

The score is `abs(base prediction − window midpoint) + lambda × ensemble SD`. Both terms are in eV. Lower is preferred. The development-only grid chose lambda=2 for both workflows before test reveal; the same value was transferred to all windows. No larger value was tried after finding it at the grid edge.

Ensemble SD measures disagreement among twelve fixed system-bootstrap training models. It is an indicator of this model's sensitivity to training support. It does not capture every source of phase, structure, measurement or experimental uncertainty. The ensemble mean is actually a worse point predictor than the single conventional model here.

Good error ranking need not improve screening: low uncertainty can favour accurate predictions outside the useful window, or concentrate selections in a small chemical region. Here the combined rule improves observed precision, but covers 16 systems versus point ranking's 19 and classification's 20 at K20. The advantage over classification is only one hit; at secondary-workflow K10 classification wins. Independent pools would be needed to establish general superiority.

## How conformal coverage should be interpreted

The primary standard intervals use unchanged reserved-calibration quantiles. At nominal 90%, 90.66% of protected compositions are covered; mean displayed width is 2.0782 eV. This is observed marginal coverage for a collection. It is not a 90% probability that a particular future material is within its interval or inside the screening window.

Exchangeability is the assumption that calibration and future examples behave as comparable draws. Chemical-system shift and dependence can challenge it. Composition grouping and bootstrap intervals help describe the evidence; they do not restore an unconditional finite-sample guarantee. The primary predicted-window subgroup covers only 83.96% at nominal 90%, illustrating how overall coverage can hide conditional weakness.

The secondary ensemble-adaptive diagnostic achieves 91.86% overall coverage with 1.7968-eV average width. Its p90 width is nevertheless larger than standard, and positive-label coverage is below 90%. It remains secondary. It does not reverse the original M4 rejection under its predeclared development acceptance rule.

Adding the same constant conformal radius to every midpoint score cannot alter ranking. Displayed widths vary after lower endpoints are clipped at zero, but that geometric variation is not learned candidate uncertainty. The actual screening strategy therefore uses raw ensemble dispersion; clipped-width ranking is disclosed only as a diagnostic.

## Enrichment, recall and ambiguity

There are 241 target-window hits among 921 protected candidates: prevalence 26.17%. Twenty random selections have expected hits `20 × 241/921 = 5.2334`. The actual seeded random list has three; one list is not the exact expectation.

The ensemble strategy's precision is `18/20 = 90%`. Its enrichment is `0.90 / (241/921) = 3.4394`: about 3.44 times the candidate-pool hit fraction. Its recall is only `18/241 = 7.47%`. A precise shortlist can still find a small fraction of all useful candidates because the budget is limited.

If different reports of one selected composition disagreed about window membership, it would remain selected. Counting only definite hits gives a pessimistic bound; counting possible hits gives an optimistic bound. Recall/enrichment must account jointly for selected and unselected ambiguous outcomes, because numerator and denominator can change together. Undefined recall is not zero. No protected membership conflicts occur here, so all bounds coincide.

## Transfer to experimental research and remaining uncertainty

The workflow could help plan a small characterisation budget when composition and credible training measurements are available. Preserve an independent evaluation population, compare a simple classifier, report chemical coverage and diversity, and check reliability in the region researchers would actually explore. A band-gap window alone does not establish synthesis feasibility, stability, mobility, contacts, toxicity or device performance.

A focused next question is whether ensemble ranking beyond predicted target value, and the weakness of global chemical-distance gates, persist for another experimental property without a large zero-label mass. No additional dataset was acquired in M5; independent review must approve any extension. Cross-property analogy replication is now more motivated, but would be a separate question with its own support checks.

## Research interview questions and answers

**What was the main protected accuracy result?** Strict residual correction reduced eligible primary MAE by 0.0655 eV, with system and graph intervals below zero. Its low coverage limited the full-population reduction to 0.0144 eV. Descriptor-based XGBoost also outperformed elemental-fraction XGBoost.

**Did ensemble uncertainty beat predicted gap alone?** Not on the primary full-population 50%-retention endpoint. It did on the prespecified operational predicted-window and bin-stratified secondary comparisons. Both statements should be reported together.

**Why not just remove all zero-gap materials?** A future material's true gap is unknown, reported zeros are not all independently verified metals, and deleting them after outcome reveal changes the research population. Prediction-time subsets and retrospective diagnostics have separate roles.

**What did the analogue model learn?** It uses an eligible training analogue's out-of-fold residual to adjust a conventional prediction. The anchor's residual comes from a model that did not fit that endpoint. This differs from assuming a measured neighbour has exactly the same gap or using a fitted training residual.

**Why does alpha=0 remain a useful generic control?** It is what development selected. The resulting prediction equals the base and shows that generic residual transfer was not supported by that selection. Choosing a nonzero value to make the comparison look different would bias the experiment.

**Why keep the classifier?** It tests a simple method directly matched to target-window discovery. Seventeen versus eighteen hits is a much smaller difference than thirteen versus eighteen, so omitting classification would exaggerate the uncertainty method's practical advantage.

**Does 90% conformal coverage mean 90% confidence in each material?** No. It concerns marginal coverage of a population under assumptions, which chemistry shift can violate. Empirical subgroup coverage and width determine how useful the intervals are in this experiment.

**How were results protected from test tuning?** Methods/code/models were frozen; all predictions and complete rankings were hashed before outcome extraction; the evaluator checked those hashes; later replay wrote to isolated storage. The test is now consumed and cannot become a new tuning set.

**What are the largest limitations?** One curated property dataset, missing structural/measurement metadata, prior descriptive exposure, limited analogue coverage, conditional fixed-model intervals, selection diversity costs, one-hit classifier contrast and lack of external prospective validation.

**What work can the researcher claim personally?** The researcher specified the scientific questions and requested safeguards. Codex implemented, tested and documented the pipeline. These notes support learning; they do not demonstrate that the researcher independently wrote every method or has already mastered it. Before interviews or publication, independently explain the endpoints, trace a saved comparison, inspect failure cases and reproduce the reasoning in your own words.
