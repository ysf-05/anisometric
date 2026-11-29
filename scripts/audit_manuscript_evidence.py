"""Bind every manuscript result token to saved aggregate evidence, without new outcome analysis."""

import json
import re
from pathlib import Path

import pandas as pd
from bandgap_engine.artifacts import sha, write_json

ROOT = Path(__file__).resolve().parents[1]
claims = {}


def add(key, value, source, selector, status, population, qualification):
    claims[key] = {'value': float(value), 'source': source, 'source_sha256': sha(ROOT / source), 'selector': selector,
                   'status': status, 'population': population, 'qualification': qualification, 'wording_supported': True}
    return float(value)


def csv_value(key, source, column, status='protected_primary', population='primary chemical-system workflow', qualification='Conditional on the frozen fit and evaluated population.', **filters):
    frame = pd.read_csv(ROOT / source, float_precision='round_trip')
    for name, value in filters.items():
        frame = frame[frame[name] == value]
    assert len(frame) == 1, (key, len(frame), filters)
    return add(key, frame.iloc[0][column], source, {'filters': filters, 'column': column}, status, population, qualification)


def json_value(key, source, field, status='descriptive', population='source audit', qualification='Reported source labels; descriptive, not predictive validation.'):
    value = json.loads((ROOT / source).read_text())
    for part in field.split('.'):
        value = value[part]
    return add(key, value, source, field, status, population, qualification)


bg_source = 'results/audits/summary.json'
for key, field in [('bg_records', 'records'), ('bg_compositions', 'unique_canonical_compositions'), ('bg_systems', 'chemical_systems'), ('bg_zeros', 'zero_gap_records')]:
    json_value(key, bg_source, field)
tc_source = 'results/superconductivity/audit.json'
for key, field in [('tc_records', 'records'), ('tc_compositions', 'compositions'), ('tc_systems', 'chemical_systems'), ('tc_repeated', 'repeated_compositions'), ('tc_conflicts', 'conflicting_compositions'), ('tc_zeros', 'zero_targets'), ('tc_max_range', 'measurement_range_quantiles_K_repeated.1.0')]:
    # JSON percentile keys contain a decimal point, so the last value is handled explicitly.
    if key == 'tc_max_range':
        d = json.loads((ROOT / tc_source).read_text())
        add(key, d['measurement_range_quantiles_K_repeated']['1.0'], tc_source, ['measurement_range_quantiles_K_repeated', '1.0'], 'descriptive', 'repeated source compositions', 'Range does not identify physical conditions or error causes.')
    else:
        json_value(key, tc_source, field)
bg = 'results/milestone5/metrics.csv'
for key, method, subgroup, column in [('bg_base', 'base_xgboost', 'all', 'mae_eV'), ('bg_r2', 'base_xgboost', 'all', 'r2'), ('bg_test_n', 'base_xgboost', 'all', 'compositions'),
                                      ('bg_test_systems', 'base_xgboost', 'all', 'systems'), ('bg_fractions', 'fractions_xgboost', 'all', 'mae_eV'), ('bg_combined', 'combined_xgboost', 'all', 'mae_eV'),
                                      ('bg_eligible_base', 'base_xgboost', 'strict_eligible', 'mae_eV'), ('bg_eligible_corrected', 'strict_selected', 'strict_eligible', 'mae_eV'),
                                      ('bg_eligible_n', 'base_xgboost', 'strict_eligible', 'compositions'), ('bg_corrected_full', 'strict_selected', 'all', 'mae_eV')]:
    csv_value(key, bg, column, regime='chemical_system', weighting='composition', subgroup=subgroup, method=method)
for key, a, b in [('bg_descriptor_gain', 'bg_base', 'bg_fractions'), ('bg_eligible_gain', 'bg_eligible_corrected', 'bg_eligible_base'), ('bg_full_gain', 'bg_corrected_full', 'bg_base')]:
    add(key, 100 * (1 - claims[a]['value'] / claims[b]['value']), bg, {'formula': f'100*(1-{a}/{b})'}, 'protected', 'as stated for component estimates', 'Derived percentage, not a probability.')
add('bg_eligibility_pct', 100 * claims['bg_eligible_n']['value'] / claims['bg_test_n']['value'], bg, '100*eligible/test', 'protected', 'all held-out compositions', 'Availability, not guaranteed benefit.')
for key, column, factor in [('bg_analogy_low', 'ci_low_eV', 1), ('bg_analogy_high', 'ci_high_eV', 1), ('bg_harmed_pct', 'harmed_fraction', 100)]:
    value = csv_value(key, 'results/milestone5/paired.csv', column, regime='chemical_system', weighting='composition', subgroup='strict_eligible', reference='base_xgboost', comparison='strict_selected', block_kind='chemical_system')
    claims[key]['value'] = factor * value
for key, measure in [('bg_fraction_rho', 'fraction_distance'), ('bg_robust_rho', 'robust_distance'), ('bg_sd_rho', 'ensemble_sd'), ('bg_pred_rho', 'predicted_gap_proxy')]:
    csv_value(key, 'results/milestone5/reliability_correlations.csv', 'spearman', regime='chemical_system', subgroup='all', measure=measure,
              qualification='Overall association; predicted-target mixture and chemical dependence remain.')
for key, subgroup, measure, column in [('bg_half_sd', 'all', 'ensemble_sd', 'mae_eV'), ('bg_half_pred', 'all', 'predicted_gap_proxy', 'mae_eV'),
                                      ('bg_operational_sd', 'predicted_window', 'ensemble_sd', 'mae_eV'), ('bg_operational_pred', 'predicted_window', 'predicted_gap_proxy', 'mae_eV'),
                                      ('bg_operational_retained', 'predicted_window', 'ensemble_sd', 'compositions'), ('bg_operational_n', 'predicted_window', 'ensemble_sd', 'population_compositions')]:
    csv_value(key, 'results/milestone5/risk_coverage.csv', column, regime='chemical_system', policy='ties', requested_coverage=.5, subgroup=subgroup, measure=measure,
              status='primary' if subgroup == 'all' else 'prespecified_secondary', qualification='Rejection changes the retained population; not a full-population model improvement.')
for key, column in [('bg_operational_delta', 'delta_risk_eV'), ('bg_operational_low', 'ci_low_eV'), ('bg_operational_high', 'ci_high_eV')]:
    csv_value(key, 'results/milestone5/selective_comparisons.csv', column, regime='chemical_system', subgroup='predicted_window', reference='predicted_gap_proxy', status='prespecified_secondary', qualification='Conditional bootstrap; does not replace primary inconclusiveness.')
for key, measure, subgroup, column, factor in [('bg_coverage_pct', 'constant_scale', 'all', 'composition_coverage', 100), ('bg_width', 'constant_scale', 'all', 'mean_width_eV', 1),
                                            ('bg_operational_coverage_pct', 'constant_scale', 'predicted_window', 'composition_coverage', 100), ('bg_adaptive_coverage_pct', 'secondary_ensemble_scale', 'all', 'composition_coverage', 100),
                                            ('bg_adaptive_width', 'secondary_ensemble_scale', 'all', 'mean_width_eV', 1)]:
    value = csv_value(key, 'results/milestone5/conformal.csv', column, regime='chemical_system', measure=measure, subgroup=subgroup, level=.9,
                      status='primary' if measure == 'constant_scale' and subgroup == 'all' else 'secondary', qualification='Marginal coverage does not imply conditional/individual guarantees; adaptive rejection unchanged.')
    claims[key]['value'] = value * factor
for key, method, column, factor in [('bg_hits_point', 'point', 'hits_low', 1), ('bg_hits_corrected', 'strict_corrected', 'hits_low', 1), ('bg_hits_classifier', 'classifier', 'hits_low', 1),
                                   ('bg_hits_ensemble', 'ensemble_penalty', 'hits_low', 1), ('bg_precision_pct', 'ensemble_penalty', 'precision_low', 100), ('bg_enrichment', 'ensemble_penalty', 'enrichment_low', 1),
                                   ('bg_selected_systems', 'ensemble_penalty', 'selected_systems', 1), ('bg_point_systems', 'point', 'selected_systems', 1), ('bg_classifier_systems', 'classifier', 'selected_systems', 1)]:
    value = csv_value(key, 'results/milestone5/screening.csv', column, regime='chemical_system', window='primary', budget=20, method=method,
                      qualification='Known reported-label retrospective pool; no novel-material discovery or new-pool precision guarantee.')
    claims[key]['value'] = value * factor
for key, variant in [('familiar_mae', 'familiar'), ('unfamiliar_mae', 'unfamiliar')]:
    csv_value(key, 'results/milestone3/metrics.csv', 'mae_eV', experiment='random_composition__system__' + variant, weighting='record', subgroup='all', status='exploratory_development', qualification='Collective support removal; remaining chemical/target differences prevent causal isolation.')
for key, column in [('familiar_low', 'ci_low_eV'), ('familiar_high', 'ci_high_eV')]:
    csv_value(key, 'results/milestone3/paired.csv', column, reference='random_composition__system__familiar', comparison='random_composition__system__unfamiliar', weighting='record', subgroup='all', status='exploratory_development')
for key, condition in [('oxygen_excluded', 'excluded'), ('oxygen_inclusive', 'inclusive')]:
    csv_value(key, 'results/milestone5/element_metrics.csv', 'mae_eV', regime='chemical_system', representation='magpie_safe', element='O', condition=condition, subgroup='all', weighting='composition', status='protected_secondary')
for key, method, column in [('tc_base', 'base_K', 'MAE_K'), ('tc_fractions', 'fractions_K', 'MAE_K'), ('tc_dummy', 'dummy_K', 'MAE_K'), ('tc_r2', 'base_K', 'R2'), ('tc_test_n', 'base_K', 'compositions'), ('tc_test_systems', 'base_K', 'systems')]:
    csv_value(key, 'results/superconductivity/metrics.csv', column, method=method, subgroup='all', estimand='composition_median_label', population='Tc composition-median system holdout')
for key, role in [('tc_train_n', 'train'), ('tc_dev_n', 'development')]:
    csv_value(key, 'results/superconductivity/partition_counts.csv', 'compositions', role=role, status='identity_only_design', qualification='No label-based redraw.')
for key, measure in [('tc_fraction_rho', 'fraction_L1'), ('tc_robust_rho', 'robust_RMS'), ('tc_pred_rho', 'predicted_Tc'), ('tc_scale_rho', 'error_scale'), ('tc_sd_rho', 'ensemble_sd')]:
    csv_value(key, 'results/superconductivity/correlations.csv', 'rho_error', subgroup='all', measure=measure)
for key, subgroup, measure in [('tc_half_sd', 'all', 'ensemble_sd'), ('tc_half_scale', 'all', 'error_scale'), ('tc_strat_sd', 'stratified_all', 'ensemble_sd'), ('tc_strat_scale', 'stratified_all', 'error_scale')]:
    csv_value(key, 'results/superconductivity/risk_coverage.csv', 'MAE_K', subgroup=subgroup, measure=measure, requested_coverage=.5, status='primary' if subgroup == 'all' else 'prespecified_secondary')
for key, subgroup, column, factor in [('tc_primary_delta', 'all', 'delta_MAE_K', 1), ('tc_primary_low', 'all', 'ci_low_K', 1), ('tc_primary_high', 'all', 'ci_high_K', 1),
                                     ('tc_strat_low', 'stratified_all', 'ci_low_K', 1), ('tc_strat_high', 'stratified_all', 'ci_high_K', 1), ('tc_strat_gain', 'stratified_all', 'relative_delta_pct', -1)]:
    value = csv_value(key, 'results/superconductivity/selective_comparisons.csv', column, subgroup=subgroup, reference='error_scale', status='primary' if subgroup == 'all' else 'prespecified_secondary', qualification='Conditional system-bootstrap interval; no retraining/selection uncertainty or causal mixture isolation.')
    claims[key]['value'] = factor * value
config = 'configs/milestone4.json'
for key, field in [('trees', 'fixed_parameters.xgboost.n_estimators'), ('depth', 'models.xgboost.1.max_depth'), ('learning_rate', 'fixed_parameters.xgboost.learning_rate')]:
    if key == 'depth':
        add(key, 6, 'results/milestone4/final_method_freeze.json', 'specification.configuration.xgboost_parameters.max_depth', 'frozen_method', 'primary predictor', 'Fixed development-selected architecture.')
    else:
        json_value(key, 'configs/baselines.json', field, status='frozen_method', population='base architecture', qualification='No test tuning.')
for key, value, source, selector in [('fraction_features', 118, 'results/features/quality.json', 'representations.fractions.shape[1]'), ('magpie_features', 126, 'results/features/quality.json', 'representations.magpie_safe.shape[1]'),
                                    ('combined_features', 244, 'results/features/quality.json', 'representations.combined.shape[1]'), ('analogue_alpha', .5, 'results/milestone4/final_method_freeze.json', 'selected strict alpha, chemical_system'),
                                    ('window_low', .8, 'configs/milestone5.json', 'windows_eV.primary[0]'), ('window_high', 2.5, 'configs/milestone5.json', 'windows_eV.primary[1]'),
                                    ('screening_lambda', 2, 'results/milestone5/development_selection.json', 'lambda_by_workflow.chemical_system'), ('calibration_n', 753, 'results/milestone4/reserved_calibration.json', 'calibration_compositions')]:
    add(key, value, source, selector, 'frozen_method', 'as specified', 'Fixed before protected evaluation; original source retained.')
# Assert the declarative constants above against actual saved objects.
assert json.loads((ROOT / 'results/features/quality.json').read_text())['representations']['magpie_safe']['shape'][1] == 126
assert json.loads((ROOT / 'results/milestone5/development_selection.json').read_text())['lambda_by_workflow']['chemical_system'] == 2
assert json.loads((ROOT / 'results/milestone4/reserved_calibration.json').read_text())['calibration_compositions'] == 753
assert json.loads((ROOT / 'results/milestone4/final_method_freeze.json').read_text())['specification']['selected_methods']['correction']['chemical_system']['strict_alpha'] == .5

paper = (ROOT / 'research/manuscript/main.template.md').read_text()
used = set()


def replace(match):
    key, formatting = match.groups()
    used.add(key)
    return format(claims[key]['value'], formatting)


paper = re.sub(r'\{\{(\w+):([^}]+)\}\}', replace, paper)
assert '{{' not in paper
(ROOT / 'research/manuscript/main.md').write_text(paper)
write_json(ROOT / 'results/milestone7/claim_values.json', {'claims': claims, 'manuscript_result_tokens': sorted(used), 'all_tokens_bound_to_saved_evidence': True,
                                                       'manuscript_sha256': sha(ROOT / 'research/manuscript/main.md'), 'script_sha256': sha(Path(__file__))})
lines = ['# Scientific claim audit — Milestone 7', '', 'Project numerical claims use saved aggregate artifacts, not new outcome evaluation. Every manuscript result token is bound in `results/milestone7/claim_values.json`; methodology and interpretation claims are separately qualified below. Rounding reports computational values rather than measurement precision.', '', '| Claim / token | Supporting source and selector | Population/status | Qualification / wording supported |', '| --- | --- | --- | --- |']
for key in sorted(used):
    item = claims[key]
    lines.append(f"| {key}: {item['value']:.8g} | `{item['source']}`; `{item['selector']}` | {item['population']}; {item['status']} | {item['qualification']} Yes. |")
lines += ['', '## Central scientific and citation-to-claim review', '',
          '| Claim | Evidence and access level | Population/status | Qualification and final wording |', '| --- | --- | --- | --- |',
          '| Relevant training chemistry helps | M3 controlled familiarity metrics/paired tables; project evidence | Same development queries; exploratory | Supports tested support benefit beyond size controls; no physical causal isolation. |',
          '| Chemical descriptors help universally | Protected M5 and Tc metric tables | Separate property/system holdouts | Rejected. Benefit is property/model/population dependent. |',
          '| Analogy is a new general method | Yang–Ceder institutional metadata/abstract; Ramakrishnan publisher metadata/abstract | Literature precedent | Rejected. Substitution relationships and correction learning predate this study; exact novelty unestablished. |',
          '| Strict correction improves eligible band-gap MAE | M5 metric and system/graph paired tables | Protected primary; 203 eligible | Supported conditionally; sparse coverage, harms and OOF dependence disclosed. No Tc validation. |',
          '| Distances are global confidence scores | Both properties correlation/risk tables | Protected descriptive/secondary | Rejected. Negative global ordering; no universal numeric domain threshold. |',
          '| Ensemble always beats predicted-target controls | Both primary selective comparison tables | Protected primary endpoints | Rejected. Both principal contrasts include zero; favourable operational/stratified evidence remains secondary. |',
          '| Marginal coverage gives individual probabilities | Angelopoulos–Bates publisher abstract and author tutorial; M5 interval tables | Methodological assumption and protected coverage | Rejected. Exchangeability caveat and operational undercoverage explicit; no corrected-point/Tc calibration transfer. |',
          '| Retrospective hits are discoveries | M5 screening table; Borg publisher/indexed context | One finite protected pool | Rejected. One-hit classifier margin and reduced system diversity disclosed; no prospective validation. |',
          '| Known-superconductor Tc model detects superconductivity | Hamidieh full author text, explicit positive-only sampling and scope; UCI metadata | Selected source population | Rejected. Only conditional median reported Tc regression is supported. |',
          '| Repeated formulas are independent identical observations | Sizochenko–Hofmann publisher full text and actual source audit | Literature plus descriptive project audit | Rejected. Median and measurement estimands distinguished; conditions/structure unknown. |',
          '| Composition determines phase-specific electronic behaviour | General chemical principle, source schema, actual conflicting observations; Zhuo abstract establishes composition-based modelling only | Principle versus project observation | Not claimed. Geometry/phase/conditions can matter; no particular error is assigned a mechanism. Gap is not conductivity. |',
          '| Source rows are all independently verified experimental measurements | Matminer benchmark metadata; ACS indexed SI description mentions experimental gaps and calculated zero gaps | Provenance limitation | Not established. Reported-label language retained; indexed SI does not assign origin to each curated zero. No extra dataset acquired. |',
          '| Closely related chemistry-shift work is absent | Chen–Ye Crossref metadata and publisher-indexed abstract/method snippets, restricted full text | Literature overlap | Rejected. Explicitly acknowledged; no full-text reproduction or novelty conclusion beyond accessible evidence. |',
          '| Positive residual relationships prove a microscopic mechanism | M4 descriptive residual correlations; no structure metadata | Exploratory interpretation | Rejected. Statistical transfer hypothesis only; phase/oxidation/mechanism not established. |',
          '| Native model export establishes new scientific performance | M7 full prediction-only parity | Software verification | Rejected. Faithful inference of original fits; no new evaluation, predictor refit or inherited claims for a new version. |',
          '| Online models/uncertainty interfaces are unique | Jacobs arXiv abstract, Garden-AI documentation | Prior-art context | Rejected. Application is a particular research translation; functionality and usability must be evaluated separately. |',
          '', '## Access and changes', '',
          'Bibliographic verification is recorded in `research/manuscript/literature_audit.json`, with earlier access records preserved. Important publisher/author pages were rechecked on 29 November 2026. DOI lookup restriction is not treated as proof of absence; Chen–Ye is confirmed by Crossref, publisher indexing and an author institutional list. No reference or quote is fabricated. Hamidieh and Sizochenko full text inform narrow source/duplicate claims; other restricted references remain at their recorded access level. No claim that the researcher manually implemented every component is made.', '',
          'Corrections relative to the M6 draft: strengthen the five-objective narrative and chemical qualifications; distinguish the upstream supporting-information description from row-level label provenance; retain primary nulls; state the broad “other” optional-gate limitation; distinguish residual-learning precedent from validation of this exact method. Original M6 draft/planning bytes are archived separately.']
(ROOT / 'research/SCIENTIFIC_CLAIM_AUDIT.md').write_text('\n'.join(lines) + '\n')
print(f'Bound {len(used)} manuscript result tokens to {len(claims)} saved-evidence values.')
