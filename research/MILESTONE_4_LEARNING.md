# Milestone 4 learning notes — 29 November 2026

This milestone asks whether measured chemical analogues add useful information to conventional composition-based machine learning, and whether prediction-derived variability identifies unreliable predictions better than chemical distance. All comparison results below are exploratory development evidence. Final test evaluation is reserved for Milestone 5.

## Substitution is a chemical relationship, not a structural guarantee

Replacing sulfur with selenium can preserve valence-electron counts and some bonding tendencies. Atomic size, orbital energies and bonding can also change. The compound might adopt a different structure, oxidation state, phase or defect population. Consequently, related compositions can have very different band gaps. A formula does not identify the actual phase or measurement conditions.

Our strict rule replaces one element with another in the same periodic group, preserves all atomic fractions and shared elements, excludes f-block substitutions, and requires at least two elements. It defines a composition relationship. A generic nearest neighbour instead minimises distance across descriptor vectors and need not satisfy a substitution relationship.

Both primary methods use one training anchor and the same robust Magpie distance/scaling. Strict ties use elemental-fraction L1 and then canonical identity. We choose the anchor before reading its gap. A conflicting training anchor supplies the median of its source measurements; all measurements, ranges and source lineage remain saved. No development, calibration or test measurement supplies an anchor.

## Why eligible-only and full-population scores differ

Only 126/586 random-development and 122/568 grouped-development compositions have strict training anchors. Eligible queries form a chemically selected minority. Every method must be compared on these same queries before attributing a difference to strict chemistry.

Pure analogues predict the selected anchor's reported gap. They use the training median when no strict anchor exists. A hybrid correction uses the conventional ML prediction as fallback. Those are intentionally different fallback policies, which must be evaluated separately.

On identical eligible queries, pure-strict MAE is 0.594 eV random and 0.473 eV grouped, compared with conventional ML's 0.442 and 0.428 eV. The metric-matched generic single neighbour is worse at 0.678 and 0.700 eV. Strict chemistry helps this neighbour comparison, but copying a chemical analogue does not beat the stronger conventional model. The many median-fallback queries make full-pool pure-analogue results substantially worse. These are composition-balanced metrics, so a composition with two reported values receives the same total weight as a composition with one.

## Residuals and honest cross-fitting

A residual is the reported gap minus a model prediction. A positive residual means the model underpredicted that observation. Fitted residuals can be artificially small because the model already learned the labels. Using them as if they measured new-material prediction errors gives an unfair impression of reliability.

We divide each training population into five chemical-system folds. For each fold, fit a fresh preprocessing/model pipeline on the other systems and predict only the excluded fold. Every source record has exactly one out-of-fold (OOF) prediction. Equivalent compositions and entire systems remain outside the fitting population that generates their residuals.

Conflicting compositions retain source residuals; an anchor uses their median residual. OOF models see about four fifths of training, whereas the final conventional model sees all of its original training role. Their residual distributions can differ. This is a limitation of using OOF residuals to correct the final model.

OOF is not a universal leakage cure. If a training observation were reused as a simulated query for evaluating a residual learner, its labels could already influence other OOF fits or anchor residuals. That situation may need nested cross-fitting. Here correction strengths are assessed on the separate development role, and we do not report simulated-training-query correction accuracy. Correlations between training residual pairs are descriptive: endpoints can share labels, model-fitting populations, systems and graph components.

## How analogue-assisted correction works

The hybrid predicts:

`base ML prediction + alpha × selected anchor's OOF residual`, followed by nonnegative clipping.

The hypothesis is that related compositions share some systematic model errors. If the model underpredicts an anchor, a related query might also need an upward correction. It is a hypothesis, not a universal substitution law.

We tested only alpha=0, 0.25, 0.5, 0.75 and 1. Alpha=0 exactly recovers conventional ML. Strict and generic methods use identical grids and select by composition-balanced eligible-development MAE. Random development selects strict alpha=0.25; grouped development selects 0.5. Both generic methods select zero.

Strict correction lowers eligible MAE from 0.4415 to 0.4099 eV random and 0.4281 to 0.3922 eV grouped: approximately 7.15% and 8.39%. Full-pool improvements are only about 1.35% and 1.58%, because most queries receive the unchanged ML fallback.

These are modest, selected-development gains. Their paired 95% system-block intervals include zero, as do graph-dependence sensitivities. The grouped correction harms more eligible compositions than it improves, while a smaller number of larger improvements lowers average MAE. An average gain does not mean a typical material improves. Do not present this as independently confirmed analogue benefit or statistical significance.

Training strict-pair residual rank correlations are about 0.38 random and 0.33 grouped. Generic diagnostic edges have different endpoint populations and sample sizes, so their correlation/absolute-difference summaries cannot alone isolate the effect of chemical substitution. The fair method comparisons use identical development queries.

## What delta learning would mean, and why it was deferred

A delta model learns the change in reported gap from a measured anchor to a query, then adds that predicted change to the anchor gap. Pair direction and signs must remain consistent. Reversing an edge does not create a second independent observation.

We required sufficient pairs, endpoints, systems, connected components and substitution/label diversity in every relevant fitting partition. One grouped OOF fitting population has 195 pairs and one random population has 192, below the predetermined 200-pair gate. Other gates are recorded too. We deferred delta learning without changing seeds, weakening gates or fitting a poorly supported model. The gates are feasibility heuristics, not proof of statistical power.

## How the ensemble measures variability

Twelve XGBoost models train on bootstrap samples of chemical systems. Each draw retains every record in a selected system, including equivalent-composition groups. Drawing a system twice repeats its whole group. Member seeds and sampled records are saved.

The mean of member predictions is an alternative point predictor. Their sample standard deviation measures sensitivity to this training-sample variation. It does not capture every source of uncertainty: experimental variability, unobserved crystal structures and shared systematic biases may remain invisible.

The ensemble mean is slightly worse in full-pool MAE than the fixed single model in both workflows. Nevertheless its dispersion is useful for ranking errors of that same single-model reference. A better error-ranking signal need not come from a better point predictor.

## Predicted-error modelling without using unknown targets

The compact error model groups training OOF predictions into five predetermined predicted-gap bins. Each sufficiently supported bin uses its median composition-level absolute error; sparse bins use a global OOF median. The scale is at least 0.05 eV. At inference, the only input is the base predicted gap. The actual query gap, true zero/nonzero class and actual residual are never inputs.

The model can reflect heterogeneous difficulty: predictions near zero may behave differently from predictions near 2 eV. This does not prove all near-zero predictions are correct. Bins are deliberately simple, produce ties, and may be imperfect because their training residuals come from smaller OOF fits.

## Chemical distance versus predictive uncertainty

The previous distance failure remains. Overall nearest-fraction distance–error correlations are negative: −0.200 random and −0.282 grouped. Ensemble dispersion gives +0.766 and +0.785; predicted-error bins give +0.674 and +0.736.

Predicted gap alone is also a strong error-ranking signal (+0.735/+0.745). Therefore part of the improvement comes from distinguishing predicted-small-gap materials, not necessarily from a sophisticated uncertainty mechanism. Ensemble dispersion still shows positive correlations within each predicted-gap bin, supporting additional within-bin information. This is development evidence and does not establish a universal uncertainty measure.

Risk–coverage analysis retains queries with the lowest indicator values. At 50% coverage, ensemble-ranked single-model MAE is 0.121 eV random and 0.135 eV grouped, versus full-pool 0.502 and 0.489 eV. Closest-fraction rejection gives about 0.597 and 0.587 eV. Error bins achieve different actual coverage because complete ties stay together; compare retained counts as well as requested thresholds. None of these rankings uses actual query targets operationally.

## How split conformal intervals are constructed

A separate calibration sample supplies absolute prediction errors. At nominal level L, calculate k=ceil((n+1)L) and take the kth ordered score. If k exceeds n, the appropriate upper width is infinite. A constant-width interval uses that quantile around the point prediction. Clip the lower boundary at zero; do not clip the upper boundary.

For a sample-dependent scale, divide calibration error by the predicted positive scale, calculate the same quantile, and multiply by the query's scale to obtain its width. A useful scale should make difficult queries wider without unnecessarily widening easy ones.

We use one conservative score per unique composition: the maximum error across its source measurements. This avoids counting conflicting equivalent measurements as independent calibration units and aims to cover all reported labels of that composition. It does not make different compositions chemically independent.

Under exchangeability, standard conformal reasoning supports a marginal coverage statement. Our chemical grouping, dependence and intentional shifts prevent an unconditional exact guarantee. A nominal 90% interval is not a 90% probability that an individual material's gap lies inside a screening window. See the existing verified [Angelopoulos–Bates reference](https://doi.org/10.1561/2200000101) and [accessible author manuscript](https://arxiv.org/abs/2107.07511) for the general method; their guarantees require assumptions beyond computing the quantile correctly.

## Development evaluation versus reserved calibration

We used three development-only simulations. Each splits development systems into pseudo-calibration and separate evaluation portions, with the base/scale models trained on original training only. Empirical coverage is calculated on the complementary evaluation compositions. Simulations overlap; their range is not an independent-replicate confidence interval.

Adaptive ensemble intervals have narrower mean widths, but miss the predetermined acceptance gate because random-workflow mean 80% coverage is about 0.761, below the 0.770 threshold. Constant intervals also under-cover at that level (about 0.765). Thus rejection does not prove adaptive intervals are uniquely defective; it records failure of a conservative predeclared utility rule. Predicted-error bins also fail width/coverage criteria. We retained standard constant-width conformal instead of changing the rule after seeing outcomes.

All point methods, corrections, ensemble/scales and calibration policy are frozen before reserved calibration. Reserved calibration constructs quantiles only. Its own scores cannot provide an independent empirical coverage estimate. Protected test coverage remains for Milestone 5.

## What to defend in an interview

**Did chemical analogues improve the model?** Selected OOF-residual correction modestly improves eligible and full development MAE in both workflows, but intervals include zero and the outcomes were used in selection. Pure analogue copying does not beat conventional ML. Confirmation remains outstanding.

**Why compare a generic single neighbour?** It controls metric, scaler, number of anchors and training labels, allowing a fairer test of whether a strict substitution relationship adds information beyond generic proximity.

**Why use OOF residuals?** They come from models that excluded the anchor's system, rather than from a model fitted to its own label. More complex nested reuse would require additional cross-fitting.

**Why are graph blocks useful?** Queries can share anchors or substitution components across different chemical systems. Graph and combined-system blocks test how such dependence changes paired intervals. They still do not prove experimental independence.

**What is the strongest uncertainty result?** Ensemble variability ranks single-model error much better than chemical distance here, including positive within-predicted-gap-bin associations. Strong ranking does not automatically establish good conformal coverage.

**Why reject narrower adaptive intervals?** They failed the fixed development acceptance criteria. We retain the negative result and constant method rather than altering gates to manufacture success.

**Would a second dataset help?** A limited, independently reviewed replication of the distance-versus-model-reliability distinction is currently more defensible than expanding a weakly confirmed analogue method across properties. Another property could test analogy transfer later, once the current gain has been assessed on protected outcomes. No second dataset was acquired.

**What was your role?** Codex implemented the pipeline and drafted these explanations under the researcher's specification. Describe your actual contribution and independent understanding accurately; do not claim implementation, supervision or validation you did not perform.
