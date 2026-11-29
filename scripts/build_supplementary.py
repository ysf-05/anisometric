"""Supplementary methods and complete relevant aggregate-table views, without outcome recomputation."""

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = {}


def register(name, title, source, columns, filters=None):
    frame = pd.read_csv(ROOT / source, float_precision='round_trip')
    for field, values in (filters or {}).items():
        frame = frame[frame[field].isin(values if isinstance(values, list) else [values])]
    assert not {'canonical_id', 'sample_id', 'formula', 'original_formula', 'gap_eV', 'Tc_K'} & set(frame)
    TABLES[name] = {'title': title, 'source': source, 'columns': columns, 'filters': filters or {}, 'rows': len(frame)}


register('baselines', 'Development baseline models (record MAE)', 'results/baselines/metrics.csv', ['regime', 'model', 'representation', 'records', 'mae_eV', 'rmse_eV'], {'subgroup': 'all', 'sensitivity': 'primary', 'weighting': 'record'})
register('ablations', 'Fixed descriptor ablations: exploratory development', 'results/milestone3/metrics.csv', ['regime', 'variant', 'records', 'mae_eV', 'rmse_eV', 'r2'], {'family': 'ablation', 'subgroup': 'all', 'weighting': 'record'})
register('support', 'Controlled familiarity and size controls', 'results/milestone3/metrics.csv', ['variant', 'records', 'compositions', 'mae_eV', 'rmse_eV'], {'family': 'system', 'subgroup': 'all', 'weighting': 'record'})
register('ridge', 'Original Ridge failure and numerical-floor sensitivity', 'results/milestone3/metrics.csv', ['regime', 'variant', 'mae_eV', 'rmse_eV', 'max_ae_eV', 'top_1pct_absolute_error_share'], {'family': 'ridge', 'subgroup': 'all', 'weighting': 'record'})
register('bg_metrics', 'Protected band-gap models: full, eligible and fallback', 'results/milestone5/metrics.csv', ['regime', 'method', 'subgroup', 'compositions', 'mae_eV', 'rmse_eV', 'r2'], {'subgroup': ['all', 'strict_eligible', 'fallback'], 'weighting': 'composition'})
register('bg_analogy', 'Protected strict correction: system and graph sensitivities', 'results/milestone5/paired.csv', ['regime', 'subgroup', 'block_kind', 'compositions', 'delta_mae_eV', 'ci_low_eV', 'ci_high_eV', 'harmed_fraction'], {'reference': 'base_xgboost', 'comparison': 'strict_selected', 'subgroup': ['all', 'strict_eligible'], 'weighting': 'composition'})
register('bg_elements', 'Protected elemental extrapolation and every size control', 'results/milestone5/element_metrics.csv', ['regime', 'element', 'representation', 'condition', 'compositions', 'mae_eV', 'rmse_eV'], {'subgroup': 'all', 'weighting': 'composition'})
register('bg_correlations', 'Protected global and within-bin reliability correlations', 'results/milestone5/reliability_correlations.csv', ['regime', 'subgroup', 'measure', 'compositions', 'spearman'], {'subgroup': ['all', *[f'predicted_bin_{i}' for i in range(5)]]})
register('bg_risk', 'Half-retention risk, target mixture and achieved counts', 'results/milestone5/risk_coverage.csv', ['regime', 'subgroup', 'measure', 'policy', 'compositions', 'mae_eV', 'mean_predicted_gap_eV', 'observed_zero_fraction'], {'requested_coverage': .5, 'subgroup': ['all', 'predicted_window', 'stratified_all']})
register('bg_contrasts', 'All prespecified selective contrasts and intervals', 'results/milestone5/selective_comparisons.csv', ['regime', 'subgroup', 'reference', 'retained_ensemble', 'retained_reference', 'delta_risk_eV', 'ci_low_eV', 'ci_high_eV'])
register('bg_conformal', 'All nominal levels: marginal and operational coverage/width', 'results/milestone5/conformal.csv', ['regime', 'measure', 'level', 'subgroup', 'composition_coverage', 'mean_width_eV', 'p90_width_eV'], {'subgroup': ['all', 'predicted_window']})
register('bg_screening', 'Every screening window, strategy and fixed budget', 'results/milestone5/screening.csv', ['regime', 'window', 'method', 'budget', 'hits_low', 'hits_high', 'selected_systems', 'enrichment_low'])
register('tc_metrics', 'Tc median and composition-balanced measurement estimands', 'results/superconductivity/metrics.csv', ['method', 'estimand', 'subgroup', 'compositions', 'MAE_K', 'RMSE_K', 'R2'], {'subgroup': ['all', 'single_measurement', 'repeated_measurement', 'family_Cu_and_O', 'family_Fe_and_pnictogen_or_chalcogen', 'family_other', 'without_top5_systems']})
register('tc_correlations', 'Tc complete global, conditional and dominance correlations', 'results/superconductivity/correlations.csv', ['subgroup', 'measure', 'compositions', 'rho_error', 'rho_predicted_temperature', 'rho_reported_median_temperature'])
register('tc_risk', 'Tc global and stratified exact-half retention', 'results/superconductivity/risk_coverage.csv', ['subgroup', 'measure', 'retained_compositions', 'MAE_K', 'normalised_risk', 'mean_predicted_Tc_K', 'mean_reported_Tc_K'], {'requested_coverage': .5, 'subgroup': ['all', 'stratified_all', 'without_top5_systems']})
register('tc_contrasts', 'Tc all selective controls and conditional system intervals', 'results/superconductivity/selective_comparisons.csv', ['subgroup', 'reference', 'retained_ensemble', 'retained_reference', 'delta_MAE_K', 'ci_low_K', 'ci_high_K'])
register('tc_pairs', 'Tc paired point-model controls', 'results/superconductivity/paired_models.csv', ['reference', 'comparison', 'delta_MAE_K', 'ci_low_K', 'ci_high_K', 'blocks'])
register('tc_bins', 'Training-only OOF temperature-error scales', 'results/superconductivity/error_bin_summary.csv', ['bin', 'compositions', 'scale_K', 'fallback_to_global'])
register('tc_distance', 'Tc distance quintiles and retained target regimes', 'results/superconductivity/distance_quintiles.csv', ['measure', 'quintile', 'compositions', 'MAE_K', 'mean_predicted_Tc_K', 'mean_reported_median_Tc_K'])

text = '''# Supplementary information

Learning Beyond Familiar Chemistry: Generalisation, Chemical Analogy and Predictive Reliability in Materials Informatics

Independent review version. All tables below are views of saved aggregate outputs. No protected outcome was re-evaluated for manuscript preparation. Full machine-readable source tables, including columns and subgroups not typeset here, are identified by relative path and SHA-256 in the table-source manifest. Raw records, candidate lists and measurement-level derivatives are excluded.

## S1. Provenance, identity and estimands

The band-gap task is the Matbench v0.1 experimental-gap benchmark distributed through Matminer. Compressed SHA-256 is 783e7d1461eb83b00b2f2942da4b95fda5e58a0d1ae26b581c24cf8a82ca75b2. Every source position/index and original byte is preserved. The three conflicting canonical groups, reported zeros and unusual observations remain. The original publication's indexed supporting-information description mentions experimental gaps and calculated zero gaps; the curated task does not settle the provenance of each zero. No zero is independently classified as a metal by this study.

Canonical band-gap identity uses the original Pymatgen-derived rational atomic fractions, denominator limit 10^8 and 1e-10 agreement check. Scale multiples and element order stay together. Tc uses the frozen exact decimal rational wrapper, separately checked against formula parsing and elemental amount columns. Mathematical identity is distinct from floating feature resolution. Neither policy is silently substituted for the other. Source/role/model/input hashes remain in the historical protocols and manifests.

UCI464 archive SHA-256 is 87f4490d73390ff94ee01dbf0d7d32abc80b22f2c803d471765cfc46a9f6371e. All 21,263 source rows are positive, finite and parseable; 15,164 exact compositions, 3,365 systems and 77 elements remain. Precomputed descriptors are not model inputs. The 2,422 repeated compositions include 2,375 conflicts, up to 110 measurements per composition; maximum repeated range is 125 K. Fit one median label per composition. Composition-balanced measurement scoring gives each source record weight one divided by that composition's measurement count; it is not the median-label estimand. Weighted source-error quantiles use an inverse weighted empirical CDF, whereas unweighted median-label error quantiles use ordinary NumPy quantiles.

The known-superconductor sampling condition and missing pressure/phase/reference metadata prevent arbitrary-compound superconductivity detection or mechanistic assignment of disagreements. See the source and duplicate-data literature [@hamidieh2018;@hamidieh2018data;@sizochenko2021].

## S2. Experimental roles, representations and fixed estimators

The common band-gap test has 921 compositions/740 systems. System-trained fitting uses 2,360 records/2,359 compositions/1,897 systems; development 569/568/475; calibration 754/753/593. The random-development workflow uses only the same unlocked pool, fitting 2,342 records/2,341 compositions and evaluating 587/586. Both later share the same protected test. Other prospective outer folds were descriptive, not pooled for tuning. Previous descriptive label exposure is disclosed.

The Tc identity-only decreasing-system-size greedy allocation gives 9,098/3,033/3,033 train/development/test compositions, with 2,021/672/672 systems. Relative target role fill balances composition counts, with seed 20261128 ties and fixed role order. There is no target-based redraw or calibration population. Source-record counts differ because repeated measurements stay together.

Fixed representations are 118 elemental fractions, 126 safe Magpie statistics and their 244-feature combination. Six GSbandgap statistics are excluded. Training-only median imputation retains empty columns and model-specific missing indicators. The principal XGBoost uses depth 6, 200 trees, learning rate 0.05, full subsampling, squared-error loss, histogram CPU fitting, two threads and seed 20261128. Outputs are clipped below zero only. Development baseline grids and all failed/unfavourable models remain in the source configuration and tables. No M7 predictor fit or optimisation occurred.

[[table:baselines]]

## S3. Generalisation, ablation and numerical conditioning

Descriptor ablation removes every statistic in its named property group while retaining fixed model settings and identical query identities. Categories are electronic, periodic, electronegativity, atomic size and miscellaneous; electronic decomposition distinguishes valence/unfilled statistics from magnetic moment. Shared chemical information and interactions prevent a physical-causation interpretation.

[[table:ablations]]

The familiarity intervention collectively removes training compositions in the same systems as 173 fixed development compositions (174 records). Three controls remove the same canonical count from other systems while preserving familiar support. These are not 136 independent leave-one-system-out experiments. Remaining training chemistry/target differences and one-record mismatches in controls remain.

[[table:support]]

Element exclusions O/S/Se/Cu/Ga were selected before fitting. Every held element is absent from the corresponding excluded training fit. Three canonical-size controls preserve it. Earlier algorithm development included these elements, and overlapping element populations are not independent tests. The complete protected fits/controls below retain the oxygen failure and representation exceptions.

[[table:bg_elements]]

Ridge's low-variance standardisation failure and the separately documented native-unit support floor remain distinct. The original extreme error is not clipped away or replaced by a sensitivity estimate.

[[table:ridge]]

## S4. Chemical analogues, OOF residuals and dependence

A strict match preserves shared elemental fractions and replaces exactly one non-f-block element by another in the same periodic group. Choose minimum robust descriptor RMS distance, then fraction L1, then canonical identity, without query labels. Conflicting training-anchor measurements use their median with lineage retained. The residual is the training-record median of reported value minus its chemical-system-excluding OOF prediction. Five shuffled GroupKFold fits use seed 20261205. No in-sample residual or query outcome supplies correction information.

Correction is max(0,base + alpha*anchor residual), with alpha 0.5 in the primary workflow and 0.25 in the secondary workflow. Generic correction selects alpha zero. Missing strict anchor gives unchanged base; pure copying uses training-record-median fallback. The two workflows are evaluated separately. OOF residuals come from smaller fitting populations with cross-model dependence; they do not validate arbitrary nested simulated-query constructions.

[[table:bg_metrics]]

[[table:bg_analogy]]

Paired intervals use 2,000 chemical-system replicates, seed 20261203, keeping complete canonical groups/source measurements. Analogue/shared-anchor and combined-system graph blocks are sensitivity analyses. Unsupported graph intervals are suppressed for fewer than 20 blocks or a largest block over 25%, while preserving point effects. Fixed-model intervals exclude model selection, retraining, multiplicity and much experimental/literature dependence. No graph establishes independent experiments.

Delta-learning pair gates failed inside original OOF fitting populations and were not relaxed. The later optional Tc analogue gate also failed one fitting population's 85% composition-proxy cap: heterogeneous “other”, not Cu-O, accounts for 560/656 matched nodes. That catch-all category is not a physical family. No Tc correction selection/performance or cross-property validation of analogy exists.

## S5. Reliability scores and selective prediction

Distance references use unique training compositions. Robust scaling takes training medians and IQR, falling back to standard deviation when needed, with floor 0.01*max(1,maximum absolute training value) in each native coordinate. No unfamiliar value is clipped or ignored. This scale is numerical and unit dependent; no distance cutoff is validated as a universal domain classifier.

Twelve system-bootstrap members use seeds 20261210 through 20261221, complete-system replacement sampling and fresh original fitting preprocessing. The estimator seed stays 20261128. Dispersion uses sample SD, ddof 1, of nonnegative member predictions; all indicators rank errors of the frozen single base. Ensemble mean is a separate point control, not a retrospectively selected replacement.

Band-gap training OOF error bins have edges 0, 0.25, 0.75, 1.5, 2.5 eV, minimum 50 compositions, global OOF median fallback and 0.05 eV floor. Query input is predicted gap only. Primary band-gap retention preserves complete score ties; exact-count sensitivity sorts score/canonical identity. Bootstrap reselects within each resampled population. Operational subsets use prediction-time quantities; true-zero/positive/window strata are retrospective diagnostics. Stratified retention selects ceil(f*n_bin) within each frozen predicted bin and only partly controls target mixture.

[[table:bg_correlations]]

[[table:bg_risk]]

[[table:bg_contrasts]]

Random equal-count subsets describe subset variation, not a calibrated uncertainty interval. Full curves and normalised/integrated risk remain in complete machine-readable source tables. Neither principal full-pool ensemble contrast establishes superiority over its prespecified predicted-property control.

## S6. Composition-unit conformal intervals

Standard calibration scores are maximum source absolute errors per composition for the frozen base. The quantile rank is ceil((n+1)*level); an unsupported rank gives an infinite interval. Lower endpoints are clipped to zero, without upper clipping. Reserved calibration constructs quantiles and does not select methods. Three development pseudo-calibration splits used complementary evaluation systems but overlap; the original adaptive utility rejection is preserved.

M5's separately frozen secondary adaptive scale is max(0.05 eV,raw SD), attached to the same base point. Its smaller mean width and larger tail width do not reverse the original decision. Intervals do not transfer to corrected points, ensemble means or Tc. Exchangeability is challenged by dependence and intentional chemistry shift; marginal coverage does not guarantee subgroup or individual validity [@angelopoulos2023].

[[table:bg_conformal]]

## S7. Retrospective screening and ambiguity

Inclusive windows are 0.8-2.5, 1-2 and 0.5-3 eV; unique-composition budgets are 10/20/50. The penalty score is abs(base-midpoint)+2*raw SD; lambda was selected on development from 0,0.25,0.5,1,2 for primary K20 and transferred unchanged to other windows. Direct classifiers are fixed unique-training-composition XGBoost classifiers for each window; ambiguous fitting memberships are excluded only as prespecified. Scores are uncalibrated rankings.

Every strategy receives identical candidate identities before outcome reveal. Definite hit means all source measurements in range, possible hit means any. Ambiguous selections remain, without replacement; recall/enrichment bounds use consistent joint assignments. Actual protected memberships are unambiguous. Exact random expectation and hypergeometric list variation are finite-pool controls, not generalisation uncertainty for a learned strategy. Diversity is measured separately and never silently changes ranking.

[[table:bg_screening]]

## S8. Tc replication, target mixture and optional-gate limits

Fixed median-target fits and composition-balanced measurement errors are distinct below. The descriptor representation does not beat fractions. This study does not optimise a new best Tc model.

[[table:tc_metrics]]

[[table:tc_pairs]]

Five grouped OOF training folds define predicted-temperature quantile edges, median absolute residual scales, minimum support 50, global fallback and 1 K floor. All five bins are supported. Exact half retention sorts score then exact canonical identity, retaining ceil(0.5*n). In a system-bootstrap replicate, integer occurrence weights retain precisely the prescribed count, including only the necessary copies of the final identity. A retained occurrence includes its full underlying measurement group. Stratified counts match across indicators within each bin. Interval suppression uses fewer than 30 systems or largest block above 25%. Both primary and secondary comparisons remain labelled.

[[table:tc_bins]]

[[table:tc_correlations]]

[[table:tc_distance]]

[[table:tc_risk]]

[[table:tc_contrasts]]

Cu+O, Fe+pnictogen/chalcogen and “other” are composition proxies, not structures/mechanisms. Cu+O has priority where both tests match. The five-largest-system sensitivity uses identities/counts, not outcomes. Negative global distance associations without zeros do not isolate zero-mass causality; the two datasets differ in chemistry, provenance, curation and estimands.

## S9. Numerical protection, reproducibility and software translation

Before Tc outcome extraction, default CSV parsing was found to merge near-equal L1 scores. Original protocol/code/freezes/commitment were archived, round-trip loading and a regression test added, and identical preparation repeated before first outcome evaluation. All fitted artifacts and five committed prediction artifacts were byte-identical, and all half-selected identities unchanged. This is a disclosed pre-outcome implementation amendment, not post-test optimisation.

Original prediction/outcome/statistics replay is exact on the recorded environment. Training-only native numerical states can agree despite differing Python pickle serialisation. Original artifacts are never replaced to force a checksum. M7 exports allowlisted trusted models to native files and separately preserves preprocessing/arrays/JSON. Full-population prediction-only parity covers 921 band-gap and 3,033 Tc compositions, every enabled compatible uncertainty output, dynamic anchors, complete six-strategy rankings and top-K identities. Classifier CSV differences arise from float32 decimal formatting; complete ranks must still match exactly. No outcome labels, training fit or pickle load occurs in ordinary requests.

The versioned engine and schemas are interface independent. PCA is a separate training-only display projection, never a confidence score or predictor input. User lists are transient unless explicitly exported. Synthetic UI fixtures are clearly marked and separate from genuine local saved model outputs. A future frontend must not silently fall back to fixtures. No new dataset, production API, frontend, external candidate pool or public release is implemented by M7.

## S10. Complete source tables and historical figures

The table-source manifest lists complete aggregate CSV sources and SHA-256 values. A displayed table is a labelled view, not a replacement scientific artifact. Complete additional columns, subgroup estimates, risk curves, statistical support and historical audit evidence remain available in the private repository. The figure-source manifest binds all main figures to exact saved inputs and archived historical families remain unchanged. Original aggregate figures A-AB, excluding unperformed AC, are supplementary source artifacts rather than restricted per-record plots. This supplement includes complete relevant numerical views while avoiding repeated typesetting of identical audit metadata.

Data/model/reference rights, missing experimental metadata and independent-platform/complete clean-clone limitations remain in the release assessment. No public data or serving-bundle grant is inferred from a code licence. Accurate contributions and substantial AI assistance are disclosed in the main paper.
'''
(ROOT / 'research/manuscript/supplementary.md').write_text(text)
(ROOT / 'research/manuscript/supplementary_tables.json').write_text(json.dumps(TABLES, indent=2, sort_keys=True) + '\n')
print(f'Prepared supplementary methods and {len(TABLES)} full relevant aggregate-table views ({sum(t["rows"] for t in TABLES.values())} rows).')
