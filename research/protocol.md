# Research protocol v0.1 — awaiting Milestone 1 review

Date: 28 November 2026. No predictive model has been fitted. This protocol was written after descriptive inspection of the public dataset and literature. It is not a prospective preregistration of an unseen dataset. Changes after review must be dated in `DECISIONS.md`; formal results require a frozen protocol, configuration and split hashes.

## Question and hypotheses

How reliably can composition-only ML predict reported experimental gaps outside familiar chemical systems, and do chemical descriptors, measured analogues and calibrated uncertainty improve fixed-budget selection?

- H1: random composition validation gives lower error than chemical-system validation.
- H2: elemental/electronic chemistry descriptors improve generalisation over elemental fractions.
- H3: training-set substitution analogues improve prediction on the same eligible test materials.
- H4: chemical unfamiliarity and model uncertainty relate to errors; calibration can deteriorate under chemistry shift.
- H5: chemistry/uncertainty methods improve target-window selection at fixed budgets.

These hypotheses may fail. An informative negative result is acceptable. Literature already establishes much of the motivation; no new algorithm or novelty claim is prespecified.

## Dataset and inclusion

Use only `matbench_expt_gap`, Matbench v0.1, through Matminer 0.9.3. Pin raw SHA-256 `783e7d1461eb83b00b2f2942da4b95fda5e58a0d1ae26b581c24cf8a82ca75b2`. Preserve all 4,604 original rows and source order. Original index is a benchmark row index, not an experimental measurement identifier. No phase, dimensionality, measurement method, temperature, error bar or per-record literature reference is supplied.

Retain reported zeros. Flag invalid formulas, nonfinite/negative targets and gaps >10 eV for review; the last threshold is a review trigger, not an exclusion rule. No invalid rows were found in this download. Keep the six >10 eV records: fluoride/oxide formulas make large insulating gaps chemically plausible, but no measurement-specific validation is claimed.

Canonical identity uses Pymatgen elemental amounts normalised as rational atomic fractions. Rational denominators are limited to 10^8 and checked against the parsed fractions at 1e-10 tolerance. Preserve the Pymatgen reduced formula as a display field; do not use it alone for fractional-formula identity. Chemical system is the alphabetically sorted unique element set.

**Duplicate policy proposed for review:** retain all six records in the three equivalent-composition conflict groups, keep each group in one role, and report both row-weighted and composition-balanced metrics. Do not choose a preferred gap without phase/measurement evidence. As a sensitivity analysis, exclude the three ambiguous composition groups from all roles and rerun the fixed comparison; label this sensitivity analysis. This is preferable to silently replacing their measurements by a mean. For the Milestone 1 descriptive pair-change plot only, node gaps use the median of each group's reported labels, with source IDs and ranges retained. This aggregation is not an approved training policy.

## Representations and models — next milestones only

A: fixed vocabulary of elements Z=1–118 with atomic fractions (no vocabulary fitting on test data). B: installed Matminer Magpie ElementProperty preset, explicit `impute_nan=False`; 132 feature names verified by compatibility preflight. C: concatenate A+B. The preflight covers five formulas, not full-dataset descriptor completeness. Verify elemental coverage and missing features across the whole dataset in Milestone 2. Imputation/scaling/constant-feature removal must be fitted inside training roles. Add missingness indicators where justified. Never use band-gap-derived elemental features.

Map every feature to its source/definition and category before modelling. Categories: periodic properties, electronic/valence, electronegativity/bonding, size/radius and other thermophysical attributes. Overlapping categories require explicit handling so ablation does not leave equivalent removed information. Composition complexity may be added as a documented separate group. Oxidation states remain out of the core study.

Essential models: training median, Ridge, random forest, XGBoost and chemical nearest neighbour. No neural-network work in the core. Fit the same models to A/B/C where computationally practical. Use one nonlinear model for six prespecified ablations from the master specification. Select that model by development MAE only. Use at most nine configurations per tuned model/representation/regime and identical search budgets across representations. Final parameter grids must be written before inspecting outer-test predictions. Record seed, wall time, code/configuration/data/split hashes and package versions.

## Validation and information boundaries

`configs/audit.json` fixes seed 20261128 and five outer folds. Random composition: shuffle sorted unique canonical IDs with KFold; expand to original rows. Chemical system: GroupKFold on the system IDs; all roles are grouped by system. Within each outer training pool, reserve 20% of groups for calibration, then 20% of remaining groups for development. This leaves approximately 51.2% train, 12.8% development, 16% calibration and 20% test, with grouped record fractions varying. No label stratification is used. Prospective role manifests already exist for feasibility analysis; these are custom folds, not official Matbench benchmarking folds.

Tune on development only, using group-respecting inner folds if internal cross-validation is needed. Keep calibration untouched until parameters and preprocessing are fixed. For the first core comparison, fit on the saved training role only (do not silently refit on train+development), so analogue availability agrees with the audit. Use identical roles across representations, baselines and ablations. Test labels are never passed to fitting or ranking functions. Auditing these public labels does not make subsequent evaluation blinded; state this explicitly.

Build pairs only from permitted material roles. Label-independent full-graph matching is allowed for this feasibility audit; actual model training must construct/restrict pairs after material partitioning and verify both endpoints. Do not split pair rows randomly. Calibration/test materials cannot serve as anchors or residual sources. OOF residual correction requires group-respecting training-only OOF predictions, not fitted residuals.

Random and system outer-test sets each cover every row once, enabling paired OOF comparisons at sample level. Compare training size, target distribution, unseen elements, systems and chemical distance. Include training-size-matched random controls when the role sizes differ; size matching does not eliminate target or chemistry confounding. No strong causal attribution of an MAE difference solely to chemistry shift.

Element-holdout extension: all elements with at least 100 records and at least 1,000 remaining records are size-eligible (list generated in audit). Before any such models, select the entire eligible set or a chemically justified subset without using performance. Exclude every occurrence of a held element from training, development and calibration. No element-holdout models or splits are claimed complete here.

Official Matbench folds, if used, are a separate experiment. Preserve raw order, implement the official protocol and report any equivalent-composition overlap discovered there; custom grouped results are not leaderboard scores.

## Analogue criteria and feasibility

A valid core analogue differs by exactly one element, preserves all shared elements and their atomic fractions, and replaces the departing element by an element in the same IUPAC group with the same fraction. Require at least two constituent elements. Exclude lanthanoid/actinoid substitutions from this heuristic. Same-group membership is an eligibility heuristic, not proof of common bonding or crystal structure. No relaxation to inflate pair counts.

Core analogue baseline: closest valid training analogue in training-standardised Magpie distance, deterministic canonical-ID tie break; use its reported gap. On conflicting training anchors, define the policy before use. Report coverage and comparison on identical eligible test materials. Use the training median as the predefined fallback and report full-test and eligible-only results separately. No anchor gaps may inform neighbour selection.

Residual correction remains conditional on valid OOF residuals and development-only alpha selection. Delta learning remains an extension. Proposed feasibility gate: each training fold has >=200 strict pairs, >=250 distinct endpoints, >=100 systems and >=100 pair-graph components; also inspect substitution imbalance and positive-gap pair counts. Passing is only a sample-availability screen, not evidence of predictive benefit or statistical power. Do not count reversed pairs as independent evidence. Below the gate, keep descriptive analysis and the simple analogue baseline.

## Metrics, inference and uncertainty

Primary metric: MAE in eV, without post hoc objective changes. Secondary: RMSE, R², median absolute error, signed error; MAE for zeros, positives and primary-window records; absolute and relative random-to-system error changes. Report counts and undefined values explicitly. Clip all point predictions to >=0 consistently, with unclipped values retained for sensitivity inspection. Save row predictions and derive metrics from them.

Use paired differences for shared test observations and chemical-system block bootstrap (2,000 replicates, fixed seed) for uncertainty on core comparisons. Shared training sets and chemically related systems limit independence; bootstrap intervals are descriptive uncertainty estimates, not proof of population causality. Family metrics with <30 test records remain descriptive; never infer structure from a family tag. Full-dataset III–V and II–VI counts already fall below this threshold.

Split conformal: absolute calibration residuals, k=ceil((n+1)(1-alpha)); use the kth order statistic, infinity if k>n. Coverage levels 80/90/95%. Intersect intervals with nonnegative support. Report coverage/width by regime, target subset and distance bin. Exchangeability gives marginal coverage under its assumptions, not subgroup or OOD guarantees. Constant-width intervals cannot on their own provide useful within-pool uncertainty ranking. An adaptive scale is conditional on development validation and separate calibration; do not convert conformal coverage into individual membership probability.

## Retrospective screening

Primary inclusive window: 0.8–2.5 eV. Sensitivity windows: 1.0–2.0 and 0.5–3.0 eV. Budgets K=10,20,50 for the same outer-test candidate pool; no outcome-driven adjustment. Compare exact analytical random expectation (and repeated selection for dispersion), conventional point ranking, valid analogue/fallback ranking and uncertainty-aware ranking. Define point ranking by absolute distance from window midpoint. Define any uncertainty penalty grid and select it on development only before test evaluation. Include the point baseline in the grid so a null uncertainty benefit is reportable.

Report hits, precision@K, recall@K, prevalence-based enrichment and selected unique chemical systems. Freeze ranking rules before model evaluation; hidden measured gaps are available only to the evaluation function. This is a retrospective budget experiment, not discovery of a new material. No external screening or app work before the core investigation is complete.

## Application limits and review gate

The windows are operational criteria, not universal transistor specifications. A gap does not establish mobility, effective mass, contacts, defects, stability, interfaces, manufacturability or synthesis feasibility. Composition cannot distinguish bulk/monolayer/few-layer forms or polymorphs. Restrict claims to first-stage composition screening.

Before Milestone 2 the researcher must review: the conflict policy, sparse-family scope, split/role allocation and framing as replication plus an analogue-focused empirical extension. Licensing remains unresolved for redistribution; keep raw and record-level derivatives local. No public repository or report release is authorised. Milestone 1 concludes at this checkpoint.
