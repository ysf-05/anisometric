# Milestone 3 learning notes — 29 November 2026

These are exploratory development results, not final independent test performance. The main lesson is that chemical knowledge helps some predictions, but chemical similarity alone does not reliably tell us which predictions are safe.

## Why descriptors can improve on elemental identities

An elemental-fraction vector records how much of each element is present. It distinguishes identities and stoichiometry, but it does not tell a model that sulfur and selenium have related electronic properties. If an element is absent from training, its fraction column is always zero. A tree cannot learn a useful response to that column becoming nonzero from those data alone, although it can still respond to the other elements and fractions.

Magpie describes a composition using statistics of fixed elemental properties: electron counts, electronegativity, covalent radii, periodic position and other elemental reference values. These provide shared numerical descriptions across elements. For example, a new composition can have electron-count statistics within a familiar range even if its exact elemental identity was absent. That makes transfer plausible, not guaranteed. Trees also have limited extrapolation outside numerical training support.

Magpie-safe uses 126 descriptors. Six elemental GSbandgap statistics were excluded before fitting because they are target-adjacent external information. This is a deliberate conservative representation, not the complete 132-feature preset. Nothing in these composition statistics identifies the actual compound phase, structure, oxidation state, defects or measurement conditions.

## What an ablation measures

An ablation removes a defined category of inputs, refits the same fixed model on the same training compositions, and evaluates the same development compositions. Every minimum, maximum, range, mean, deviation and mode statistic of an ablated property must disappear. Leaving its range behind would still reveal information about the removed property.

Here, removing all electronic descriptors increases grouped-development MAE from 0.4898 to 0.5213 eV, a 0.0315 eV increase. Removing periodic descriptors gives 0.5117 eV. Effects in random development are weaker. Removing electronegativity descriptors slightly lowers the point MAE in both workflows; its paired intervals include zero.

This does not mean electronegativity is physically irrelevant to band gaps. It means this fixed fitted model did not need that additional representation to improve these evaluated predictions. Periodic position, electron counts and atomic size carry overlapping information. The model can partly substitute one for another. Interactions mean the value of a descriptor also depends on which other descriptors remain. Fixed hyperparameters make the comparison controlled but do not give each reduced representation its individually optimal model.

Electronic properties are chemically plausible because occupied/unoccupied electronic states and orbital interactions contribute to a material's band structure. Electronegativity can reflect bonding tendencies and differences in atomic orbital energies. Composition summaries omit the actual solid-state arrangement. A predictive effect is an association learned from this dataset, not an intervention establishing a physical cause.

The supplementary electronic comparison separates 60 valence/unfilled-count descriptors from six elemental magnetic-moment statistics. Magnetic moment is not a measured magnetic state of the compound. It had a particular numerical role in the Ridge failure; that does not make it a universal bad feature for trees.

## Familiar systems versus familiar elements

A chemical system is the set of elements present, regardless of their ratios. Two different compositions can have the same system. A new system can still contain elements seen many times separately. A completely unseen element is a more demanding case because all training examples containing it have been removed.

Random composition splitting already gives 413 unseen-system compositions out of 586 random-development compositions. Comparing its overall error with grouped-development error does not isolate familiarity: the two sets contain different materials, targets and training populations.

We therefore used 173 identical random-development compositions with familiar systems. Original training gives MAE 0.4247 eV. Removing all examples in their 136 systems gives 0.5217 eV. Three controls remove the same number of canonical compositions while retaining all familiar-system support; their MAEs are 0.4331, 0.4422 and 0.4254 eV. The paired unfamiliarity penalty is 0.0970 eV, with a system-bootstrap interval of 0.0331–0.1643 eV.

The size controls matter because any removal reduces training data. They show that this particular system removal hurts more than the tested size-only removals. Remaining chemistry and label distributions still differ. We cannot describe the error increase as a perfectly isolated physical causal effect. All examples from the relevant systems were removed together; this is not a separate model for each held-out system. Canonical grouping creates a one-record mismatch between exclusion and controls because a conflicting duplicate group must remain intact.

## Element extrapolation findings

The five predetermined elements are O, S, Se, Cu and Ga. For each, every held-element training composition is removed; only the corresponding development compositions are evaluated. Inclusive, excluded and three size-matched inclusive controls use the same queries. The two representations share their training controls.

Magpie has lower excluded-element MAE in nine of ten workflow/element comparisons, but absolute accuracy and extrapolation penalty answer different questions. Random Cu is an exception: fractions give 0.618 eV and Magpie 0.664 eV. For oxygen both representations struggle; Magpie's exclusion penalties are 0.703 eV random and 0.655 eV grouped. Its lower starting error does not make those penalties small. Sulfur/selenium show clearer reductions in the penalty with chemical descriptors.

The XGBoost settings were previously selected using element-inclusive development data. We can say the fitted holdout model never trained on oxygen-containing examples. We cannot say the entire algorithm-development process was independent of oxygen outcomes. The evaluation support is also small for some elements, and multi-element compositions make the five experiments overlap.

## How chemical distances work

Fraction L1 distance adds absolute differences between atomic fractions. For equally proportioned AB and AC, A is unchanged while B disappears and C appears. L1 distance is 1. It ranges from 0 to 2 for normalised fraction vectors. It does not itself recognise that two different elements are in the same periodic group.

For descriptor distances, first put each feature on a training-derived scale, then calculate root-mean-square Euclidean difference between the query and a training composition. We compare the nearest training composition and the mean distance to five unique training compositions. Duplicate measurements do not count as multiple identical neighbours.

Standard scaling uses training mean/standard deviation. Robust scaling uses median/interquartile range. A constant or almost constant feature can create a tiny denominator. We explicitly floor each scale at 1% of the larger of one native unit and its largest absolute training value. Robust scaling falls back to the larger of standard deviation and this floor when its IQR is too small. This custom rule keeps unfamiliar feature values visible without allowing an almost zero denominator. It depends on feature units and is a numerical convention, not a fundamental chemical law. All fitted transformations use training only.

An applicability domain describes how close a query is to the chemistry represented in training under a specified measure. Distance is not the probability a prediction is correct, and it is not a calibrated error interval. Even if a correlation were positive, two queries at the same distance could have very different errors.

## What the distance results actually show

All six measures have negative overall distance–error correlations in both workflows. For the primary descriptive nearest-fraction L1 measure, Spearman correlation is −0.200 random and −0.282 grouped. A negative value means more distant compositions tend to have smaller absolute errors in these evaluated populations, contrary to the assumed reliability ordering.

We checked the target mixture after discovering this result. Nearby compositions are much more often positive-gap materials, where the model's errors are generally larger. Across nearest-fraction distance quintiles, positive proportions fall from about 73% to 28% random and 73% to 22% grouped. Within positive labels, correlations become weakly positive (+0.203/+0.150), while zero-labelled correlations remain negative. This diagnostic reveals an association with population mixture. It does not justify using unknown true gaps to decide which future queries are eligible.

We selected nearest-fraction L1 as a descriptive primary measure because its meaning is transparent and it needs no scaling. We did not accept any tested distance as a general reliability gate, reverse its ranking after seeing results or choose a favourable cutoff. The holdout-element correlations are also inconsistent. The negative finding is part of the research result.

## Risk–coverage analysis

Coverage is the fraction of unique query compositions retained. Risk is their mean absolute error, giving each composition equal total weight. Sort by distance using no evaluation labels, keep the closest fraction and evaluate their predictions. Complete distance ties are retained, so achieved coverage can differ from the requested value. All measurements of retained conflicting compositions remain together.

A useful rejection indicator should consistently reduce error when it retains closer chemistry. A random-subset reference shows how much change could arise merely from retaining fewer compositions. Here, retaining the closest half worsens risk for every tested measure in both workflows. Nearest-fraction risk is 0.597 eV random and 0.587 eV grouped, compared with full composition-balanced errors of 0.502 and 0.489 eV. Some lower-coverage random results improve, but the curves are nonmonotonic and do not replicate under grouped development. Gray bands in the figure describe variation among 200 random subsets, not inferential confidence intervals.

These findings do not support assuming distance-adaptive uncertainty will help in Milestone 4. We have not calibrated or measured any conformal interval. A simple distance could still be a useful descriptive quantity or anchor-selection rule; that separate use needs its own evaluation.

## Why Ridge failed

A linear Ridge model standardises a feature, then multiplies its standardised value by a fitted coefficient. The training standard deviation of minimum elemental magnetic moment was only 0.0000064248 in random training. A new value outside that tiny training range can become enormous after division, even though the original number looks ordinary. The model then extrapolates with a huge contribution.

The preserved original combined Ridge MAE is 9.5779 eV and its maximum absolute error is 5,201.85 eV. The largest 1% of errors account for 92.94% of total absolute error. The fixed training-support scale floor reduces MAE to 0.7164 eV and maximum error to 5.374 eV. This stabilises the observed numerical mechanism; XGBoost/Magpie remains better at 0.5031 eV. Grouped Ridge changes very little. We did not clip predictions at an arbitrary upper gap, delete a difficult observation, overwrite the original result or optimise many repairs.

Because we chose a remedy after discovering the failure, this is a post-discovery robustness sensitivity, not an originally prespecified success. The rule may need independent evaluation before future use.

## How to read the paired intervals

Compare predictions for exactly the same source records. For each method, calculate its absolute errors. Their paired mean difference measures how much one method changes MAE on those materials. Sample complete chemical systems with replacement 2,000 times using a predetermined seed. Each sampled block keeps all its compositions and measurements. The middle 95% of resampled differences forms the percentile interval.

This recognises that examples in a chemical system can be dependent. It does not establish complete independence between systems or account for shared analogue anchors/components. The intervals condition on the fitted models; they do not include what would happen if training and hyperparameter selection were repeated. They are also exploratory across many comparisons. An interval spanning zero is inconclusive about the direction at this support, not proof that an effect is absent. An interval away from zero is not proof of physical causation or universal superiority.

## What is established and what remains unproven

Chemical descriptors improve these nonlinear composition predictions over identities alone. Electronic and periodic information show modest conditional contributions under grouped development. Related-system training support helps beyond these size-only controls. Descriptor transfer to absent elements is chemically variable. Numerical scaling can catastrophically destabilise a linear model. The tested distances fail as general monotonic reliability indicators in these populations.

Nothing here establishes final-test performance, calibrated uncertainty, a causal bonding mechanism, new materials discovery, device suitability or predictive benefit from strict chemical analogues. Strict analogue availability is only about one fifth in the original development sets and can collapse after element exclusion. We prepared label-independent anchor manifests, but no correction/delta learner has been run. The next reviewed experiment should compare actual analogue predictions with conventional ML and generic descriptor neighbours on identical eligible compositions, with explicit fallbacks and grouped OOF residuals.

## Research internship interview practice

**What question were you investigating?** Whether explicit chemical information improves composition-based band-gap prediction, how unfamiliar chemistry changes performance, and whether distance anticipates unreliable predictions.

**What is your clearest controlled finding?** On 173 identical familiar-system development compositions, removing same-system training examples raises MAE by about 0.097 eV. Three equal-composition-count controls preserving support have much smaller changes. Training populations still differ in other ways.

**Which hypothesis failed?** Simple increasing chemical distance did not reliably imply increasing error. All six overall correlations were negative, and keeping the closest half generally worsened error. Target-mixture diagnostics explain an association, not a deployable target-dependent filter.

**Why didn't electronegativity ablation prove it is unimportant?** Correlated descriptors can replace its predictive information. We measured fixed-model contribution conditional on other features, not the physical influence of electronegativity on a solid.

**Did Magpie solve extrapolation?** No. It generally lowers absent-element absolute MAE, but oxygen remains difficult, copper gives a counterexample and smaller absolute error does not always mean a smaller exclusion penalty.

**How did you prevent leakage?** Canonical groups stay together; the original common calibration/test IDs are rejected by the experiment engine. Models and scalers use training only. Paired queries are fixed. Mutating protected labels leaves the engine's inputs, predictions and distances unchanged.

**What caused the Ridge outlier?** A nearly constant training descriptor produced a tiny standardisation denominator and huge linear extrapolation. A fixed training-only scale floor stabilised it; we retained the original failure and identified the remedy as post-discovery.

**What would count as evidence for analogy?** An explicit analogue method improving paired errors over conventional ML and generic nearest neighbours on the same eligible queries, with full-pool fallback results and dependence-aware uncertainty. Easier analogue-available queries alone are insufficient.

**What did you implement personally?** Codex implemented this pipeline and drafted these notes under the researcher's specification. Describe your actual role, understanding and independent checks accurately; do not claim independent implementation or scientific supervision that did not occur. Be able to explain and defend the code and findings before presenting them as your research.
