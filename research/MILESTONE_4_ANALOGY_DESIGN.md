# Chemical analogy preparation for Milestone 4 — review required

This document prepares a fair comparison; it does not report an implemented analogue predictor, residual correction or delta model. Existing M1 relationships and M3 query/anchor manifests establish availability only. Any M4 implementation requires independent M3 review and authorisation.

## Eligible identities and anchors

`results/milestone3/analogue_support.csv` reports coverage, distinct anchors, shared anchors, substitution types and training-only graph support for both original development workflows, every element-excluded Magpie population and every controlled-system population. Local `analogue_links.csv` records every eligible query–training-anchor edge, substitution type, fraction L1 distance, robust RMS distance and deterministic selection rank. Local `*_training_edges.csv` files require both endpoints in the relevant training population. Do not borrow anchors from the other workflow's development partition. Strict relationships remain same-group/non-f-block, single-element equal-fraction substitutions; generic descriptor neighbours need not satisfy them.

Candidate anchor ordering is label independent: ascending training-scaled robust Magpie RMS distance, then fraction L1, then canonical identity. Distance scaling uses only that condition's unique training compositions. This is a prepared rule for review, not a claim of optimal analogue selection. Report availability and anchor-count distributions before results. A selected conflicting training anchor supplies its median reported training gap, preserving all source IDs and range; compare a separately labelled exclusion sensitivity. Query conflicts retain all measurements and composition-balanced evaluation; outcomes do not affect eligibility.

## Fair comparisons

For each fixed workflow/population, persist an identical query set and an identical eligible-only subset for every method:

| Method | Prediction information | Full-pool behaviour |
|---|---|---|
| Conventional ML | Training compositions/labels and permitted descriptors | Predict all queries |
| Pure strict analogue | Label-independent strict anchor; training measured anchor gap | Training-median fallback; report fallback subset separately |
| Descriptor-space neighbour | Same training data, conventional descriptor proximity | Predict all queries; evaluate same strict-eligible subset too |
| Analogue-assisted residual correction | Conventional ML plus eligible anchor OOF residuals | Conventional ML fallback |
| Conditional substitution delta | Training-only pairs, query–anchor descriptors and measured anchor gap | Conventional ML fallback; run only after support/diversity gate |

Report eligible-only paired gains, full-pool paired gains, pure fallback performance and coverage. Better conventional errors on analogue-available queries cannot establish analogue benefit. Compare nearest strict anchor with generic neighbours using identical eligible queries, model budgets and training availability. Avoid choosing a favourable query subset after outcomes.

## Required grouped out-of-fold methodology

Split training compositions before constructing fold-specific pairs. For each chemical-system grouped training fold, fit preprocessing/base ML on its fitting portion only; predict its OOF portion. Every residual used as a training target must be from a model that did not fit that observation or its equivalent composition. For any simulated query, exclude its entire system from anchor/base fitting support for the unfamiliar-system variant. Anchor residuals must also be out-of-fold, never in-sample fitted residuals. Persist model-training, anchor and residual lineage separately; reject overlap with protected outcomes. Tune correction strengths only on development; never calibration/test. Nested out-of-fold generation may be needed where the residual learner itself is assessed on training folds. State which dependence remains across folds.

Pairs share endpoints, anchors and connected components. Report connected-component membership, distinct systems and substitution-type support, including largest components. Evaluate dependence sensitivity using connected-component blocks or a union of system/analogue-component constraints where support allows, alongside the primary system-block bootstrap. Do not treat every edge as an independent experimental observation. Splitting entire substitution components is a stringent additional population shift and may reduce coverage; report that loss explicitly.

Delta-learning feasibility remains conditional on >=200 eligible training pairs, >=250 distinct endpoints, >=100 systems and >=100 connected components, plus substitution diversity and positive/mixed-label support. These gates are feasibility heuristics, not power calculations. Aggregate M3 support may fail after OOF fold removal; recheck inside every fit fold. Consider a compact, regularised delta learner only after that audit. Do not add an external dataset until analogue assistance has been evaluated.

## Screening and uncertainty boundary

Freeze candidate identities/ranking before outcome inspection. Revealed conflicting memberships produce pessimistic/optimistic hit bounds without dropping/replacing selected candidates. Keep inclusive windows 0.8–2.5, 1–2 and 0.5–3 eV, unique-composition K=10/20/50, and a future direct-window classifier control. Chemical distance may inform a development-validated adaptive uncertainty scale, but it supplies neither probability nor calibrated coverage. Separate calibration labels remain reserved; no M3 screening or conformal outcomes exist.
