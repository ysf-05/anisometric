"""Build checkpoint tables directly from saved verified numerical evidence."""

import json
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import pandas as pd

root = Path(__file__).resolve().parents[1]
out = root / 'results/milestone3'
m = pd.read_csv(out / 'metrics.csv')
p = pd.read_csv(out / 'paired.csv')
s = pd.read_csv(out / 'support.csv')
manifest = json.loads((out / 'manifest.json').read_text())
rep = json.loads((out / 'reproducibility.json').read_text())
freeze = json.loads((out / 'freeze.json').read_text())
all_m = m[(m.subgroup == 'all') & (m.weighting == 'record')].set_index('experiment')
all_p = p[(p.subgroup == 'all') & (p.weighting == 'record')]


def table(frame):
    def value(v):
        if pd.isna(v):
            return '—'
        if isinstance(v, (float, np.floating)):
            return f'{v:.4f}'
        return str(v)
    return '| ' + ' | '.join(frame.columns) + ' |\n| ' + ' | '.join(['---'] * len(frame.columns)) + ' |\n' + '\n'.join('| ' + ' | '.join(value(v) for v in row) + ' |' for row in frame.itertuples(index=False, name=None)) + '\n'


def pair(a, b):
    return all_p[(all_p.reference == a) & (all_p.comparison == b)].iloc[0]


ablation = []
variants = json.loads((out / 'descriptor_variants.json').read_text())
for regime in ['random_composition', 'chemical_system']:
    ref = f'{regime}__ablation__magpie_safe'
    for variant in variants:
        exp = f'{regime}__ablation__{variant}'
        row = all_m.loc[exp]
        ci = pair(ref, exp) if variant != 'magpie_safe' else None
        ablation.append({'workflow': regime, 'variant': variant, 'features': len(variants[variant]['retained']),
                         'MAE/eV': row.mae_eV, 'RMSE/eV': row.rmse_eV, 'R²': row.r2,
                         'Δ MAE/eV': ci.delta_mae_eV if ci is not None else 0,
                         'relative Δ/%': ci.relative_delta_pct if ci is not None else 0,
                         '95% interval/eV': f'[{ci.ci_low_eV:.4f}, {ci.ci_high_eV:.4f}]' if ci is not None else 'reference'})
system = s[s.family == 'system'].merge(all_m.reset_index()[['experiment', 'mae_eV', 'rmse_eV']], on='experiment')
elements = []
for regime in ['random_composition', 'chemical_system']:
    for el in ['O', 'S', 'Se', 'Cu', 'Ga']:
        for representation in ['fractions', 'magpie_safe']:
            prefix = f'{regime}__element_{el}__{representation}__'
            a, b = all_m.loc[prefix + 'inclusive'], all_m.loc[prefix + 'excluded']
            controls = all_m.loc[[prefix + f'control_{seed}' for seed in manifest['configuration']['control_seeds']]]
            ci = pair(prefix + 'inclusive', prefix + 'excluded')
            support = s.set_index('experiment').loc[prefix + 'excluded']
            elements.append({'workflow': regime, 'element': el, 'representation': representation,
                             'n eval': int(b.records), 'n systems': int(b.systems), 'n train excl.': int(support.train_records),
                             'removed comp.': int(support.removed_train_compositions),
                             'inclusive MAE/eV': a.mae_eV, 'excluded MAE/eV': b.mae_eV,
                             'controls mean [range]/eV': f'{controls.mae_eV.mean():.4f} [{controls.mae_eV.min():.4f}, {controls.mae_eV.max():.4f}]',
                             'penalty/eV': ci.delta_mae_eV, 'relative penalty/%': ci.relative_delta_pct,
                             '95% penalty interval/eV': f'[{ci.ci_low_eV:.4f}, {ci.ci_high_eV:.4f}]'})
rho = pd.read_csv(out / 'distance_correlations.csv')
risk = pd.read_csv(out / 'risk_coverage.csv')
ridge = all_m[all_m.family == 'ridge'][['regime', 'variant', 'records', 'mae_eV', 'rmse_eV', 'p90_ae_eV', 'p95_ae_eV', 'p99_ae_eV', 'max_ae_eV', 'top_1pct_absolute_error_share', 'mae_without_top_1pct_eV']]
electronic = p[(p.weighting == 'record') & p.comparison.str.endswith('without_electronic')][['reference', 'subgroup', 'records', 'delta_mae_eV', 'ci_low_eV', 'ci_high_eV']]
x = ElementTree.parse(root / 'results/manifests/pytest.xml').getroot()
suites = list(x.iter('testsuite'))
test_counts = {key: sum(int(v.attrib[key]) for v in suites) for key in ['tests', 'failures', 'errors', 'skipped']}
text = f'''# Milestone 3 checkpoint — 29 November 2026

**Development experiments complete; stop for independent scientific review before Milestone 4.** No predictive calibration or test outcomes were computed. The authorised private commit/push is reported in the final delivery receipt; this checkpoint does not preclaim publication. Tables are generated from saved experimental outputs by `scripts/build_milestone3_checkpoint.py`. Rounding conveys results, not physical measurement precision.

## 1. Protocol amendments and safeguards

The researcher states M2 passed independent review and authorises M3 only. `research/protocol_milestone3.md` and `configs/milestone3.json` define the new experiments; the original protocol/configuration/freezes and all M2 aggregate outputs remain unchanged by hash. First M3 freeze: `{freeze['frozen_at_utc']}`. Supplement hash: `{freeze['inputs']['protocol_sha256']}`; configuration hash: `{freeze['inputs']['config_sha256']}`. Full hashes and historical inventory: `results/milestone3/freeze.json`.

The original common fold-0 system calibration/test lockbox remains computationally protected. The experiment engine receives unlocked rows/features only and rejects protected IDs. No protected targets determine new populations, scaling, fitting, thresholds or anchors. All predictive outputs are development. Historical full-data descriptive exploration precludes complete researcher blinding. The common outer test has unseen systems in both workflows; it cannot independently establish a complete random-versus-grouped benchmark.

## 2. Descriptor groups and design

Fixed XGBoost depth 6, 200 trees, all M2 fixed settings, no tuning/early stopping. Both original development workflows and identical compositions within each comparison. Magpie-safe: 126 features excluding all six GSbandgap statistics. Five disjoint categories: electronic 66 (60 valence/unfilled, six magnetic moment), electronegativity six, atomic size 12, periodic 24, miscellaneous 18. Every statistic of each removed property is removed; order/retained lists are in `descriptor_variants.json`. Fractions have 118 columns and combined 244. Supplementary electronic decompositions distinguish electron counts from GSmagmom.

Range=max−min, valence totals versus orbital counts, correlated periodic/electronegativity/size information, and fraction identities create redundancy. The historical feature quality audit documents 11 highly correlated safe-feature pairs, no identical Magpie columns. No global statistical filtering was introduced. Imputation is training-only. Ablation assesses predictive contribution conditional on redundant interactions and fixed model capacity; it does not identify physical causation or the best retuned representation.

## 3. Actual ablation results

Record-level outcomes; random n=587 (586 compositions), grouped n=569 (568 compositions). Differences are variant minus full Magpie-safe. Positive differences indicate worse error.

{table(pd.DataFrame(ablation))}
Removing electronic descriptors increases grouped MAE by 0.0315 eV (6.43%; interval 0.0038–0.0602 eV); periodic removal increases it by 0.0219 eV. Random-workflow effects are weaker and intervals include zero. Electronegativity and miscellaneous removal slightly improve point MAE in both workflows, with intervals spanning zero. This does not establish those properties are physically irrelevant: retained descriptors contain correlated chemical information. Combining fractions with Magpie provides no clear additional gain.

## 4. Paired uncertainty and unfamiliar-chemistry subgroups

All reported paired intervals use 2,000 chemical-system block replicates, seed 20261203, resampling entire systems with all canonical groups/measurements intact. Percentile 95% intervals describe evaluated-population uncertainty conditional on fitted models; they exclude retraining, tuning and researcher-selection uncertainty. Repeated exploratory comparisons are not multiplicity-corrected; avoid significance/causal language. Record and composition-balanced estimates, relative intervals and counts are in `paired.csv`. `metrics.csv` includes MAE/RMSE/R², zero/positive/primary-window, seen/unseen-system and analogue strata. Tiny groups retain counts with shared errors null.

{table(electronic)}
The random unseen-system electronic-removal penalty is +0.0216 eV versus −0.0062 eV on familiar systems, but both intervals span zero. This is suggestive population-specific evidence, not proof that electronic descriptors uniquely solve unfamiliar chemistry. Grouped development supplies no familiar-system subgroup.

## 5. Controlled chemical-system methodology and findings

Use exactly 174 records / 173 compositions / 136 seen systems from random development. A: original training. B: collectively remove all training compositions in these 136 systems. C: three label-independent random removals from other systems, preserving all familiar support. Seeds 20261129/30/31; identical XGBoost/Magpie-safe settings and queries. These are collective system removal fits, not 136 independent leave-one-system-out fits.

{table(system[['variant', 'train_records', 'train_compositions', 'train_systems', 'removed_train_records', 'removed_train_compositions', 'train_elements', 'seen_query_compositions', 'train_target_mean_eV', 'train_zero_fraction', 'mae_eV', 'rmse_eV']])}
All controls have 2,061 training compositions, exactly matching B; they have one extra record because the conflicting duplicate group remains intact. B removes 281 records/280 compositions. Same-system removal preserves all 81 elements; one size control loses a non-query element (80 remain). Controls preserve all 173 supported queries. Query mean label is 1.0729 eV; zero fraction 0.3621. Training label/chemical distributions are not exactly matched, even though mean targets are similar. `population_checks.csv` gives actual same-system training support.

Familiar→unfamiliar MAE change: +0.09698 eV (+22.84%), paired interval [0.03311, 0.16428] eV. Unfamiliar exceeds each control by 0.0795–0.0963 eV; paired intervals [0.02284,0.15757], [0.00585,0.15028], [0.03789,0.15499] eV (seed order). Controls themselves increase MAE by only 0.0007–0.0175 eV. Evidence supports a predictive benefit of retaining related systems in this controlled population beyond this size-only removal control. It does not isolate all training-distribution differences or establish a physical causal effect. System-grouped development cannot supply this familiar contrast.

## 6. Elemental extrapolation methodology and findings

O/S/Se/Cu/Ga were fixed in M2. Evaluate only their development records, separately in both workflows. Original inclusive train, remove every occurrence of the held element, and three size-matched canonical controls preserving held-element support. Both representations share all IDs/controls. Element-excluded training has zero held-element compositions and 80 elements; other query elements remain represented. Controls match canonical counts exactly, with at most one record mismatch. Complete held-element support, remaining elements, removal counts and train/query target summaries are in `support.csv`; all three controls and positive/window/RMSE results are retained in `metrics.csv`.

{table(pd.DataFrame(elements))}
Magpie has lower excluded-element MAE than fractions in nine of ten comparisons; random-development Cu is the exception (0.664 versus 0.618 eV). This is not uniformly smaller generalisation loss. Oxygen penalties are large for both representations, and Magpie's penalty is greater than fractions in both workflows. Sulfur/selenium penalties are generally smaller with Magpie. Development support is limited, especially Cu/Ga; the elements overlap in compositions, and workflows reuse unlocked observations. M2 parameter selection used element-inclusive development labels: these are element-excluded fitted models, not element-independent algorithm development.

Supplementary penalty contrasts in `element_penalty_contrasts.csv` compare (Magpie excluded−inclusive error)−(fractions excluded−inclusive error), with paired system intervals. Negative values favour Magpie's penalty. Random S −0.5221 [−0.6794,−0.3618] eV; Se −0.4096 [−0.6053,−0.2155]; Cu +0.1501 [0.0267,0.2724]. Grouped Se −0.3797 [−0.6062,−0.1887]; several other intervals span zero. These exploratory contrasts use the existing predictions, without new fits. Label-independent potential protected-element identities/roles are saved locally in `future_element_identities.csv`; no outcomes evaluated.

## 7. Applicability-domain methodology

Six concise measures: fraction L1 and training-standardised/robust Magpie RMS Euclidean distance, each nearest and mean-five unique training neighbours. Training-only median imputation and scaling. Standard scale=max(SD,floor); robust scale=IQR unless IQR≤floor, then max(SD,floor). Feature floor=0.01×max(1,max absolute training value), in native units. Constant/near-constant columns are retained; unfamiliar values are not clipped or ignored. The floor is explicit and unit dependent, not a universal physical metric or a library default. `scaling_diagnostics.csv` reports support/floor counts; full named scales and provenance remain local. All distances and query populations are persisted locally.

After reviewing all candidates, nearest fraction L1 is selected as the **primary descriptive distance** for interpretability (bounded 0–2, no learned scaling). No candidate is accepted as a validated general error predictor or adaptive uncertainty scale. This post-development decision and target-mixture diagnostics are documented in `milestone3_analysis_notes.md`.

## 8. Distance–error relationships

Composition-level Spearman correlations; no independence-based p-values:

{table(rho[(rho.experiment.str.contains('__ablation__')) & (rho.subgroup == 'all')][['experiment', 'measure', 'compositions', 'spearman']])}
Every overall correlation is negative in both workflows. Chemical distance alone does not supply the expected positive reliability ordering. Target-mixture diagnostics are post-result, not a deployable use of hidden targets: nearest-fraction positive proportions fall from 0.731 to 0.282 across first/last random quintiles and 0.726 to 0.216 grouped. Positive-label correlations are weakly positive (+0.203/+0.150), zero-label correlations negative (−0.203/−0.261). This explains an associated population mixture, without establishing a complete cause. `distance_target_strata.csv` reports all candidates, including the primary window.

`distance_correlations.csv` retains seen/unseen and analogue strata and all five element-excluded populations; `distance_quantiles.csv` reports counts, median/90th/95th errors and analogue/seen proportions. Under held-element fits, nearest-fraction correlations range from about −0.427 to +0.129: no consistent reliability relation. Strict-analogue coverage and proximity are distinct, and neither proves improved analogue prediction.

## 9. Risk–coverage findings

Retain unique compositions nearest to training, include all cutoff distance ties and all measurements. Primary risk is composition-balanced MAE; record MAE is also saved. Actual coverage can differ from requested coverage. Compare 200 seeded random subsets with the same retained counts. Random bands show subset-sampling variation, not confidence intervals.

At requested 50% coverage:

{table(risk[risk.experiment.str.contains('__ablation__') & (risk.requested_coverage == .5)][['experiment', 'measure', 'coverage', 'compositions', 'mae_eV', 'random_mean_eV', 'random_low_eV', 'random_high_eV']])}
Full composition-balanced risks are 0.5020 eV random and 0.4887 eV grouped. Retaining the closest half is worse for all six indicators in both workflows. Some low-coverage random-workflow values improve, but improvement is nonmonotonic and does not replicate in grouped development. Do not select a favourable cutoff or reverse the distance ranking post hoc. Current evidence does **not** justify assuming distance-adaptive conformal scaling will help in M4. No calibration coverage was computed.

## 10. Ridge robustness case study

Original combined Ridge remains unchanged. One post-discovery sensitivity uses the predetermined training-only support-floor scaling and the M2-selected alpha=100 in both workflows. No retuning, feature deletion or arbitrary upper clipping. XGBoost/Magpie-safe remains the nonlinear reference (MAE 0.5031/0.4898 eV).

{table(ridge.reset_index(drop=True))}
The random training SD of minimum elemental GSmagmom is 6.4248×10⁻⁶; the alternative floor for that feature is 0.01. Dividing a new value by a nearly zero SD can generate a huge standardised coordinate, which a linear model multiplies by a learned coefficient. Original maximum error is 5,201.85 eV and the largest 1% of record errors contribute 92.94% of total absolute error. The sensitivity gives MAE 0.7164 eV and max error 5.374 eV, but remains worse than XGBoost. Grouped Ridge changes negligibly. Tail-excluded MAE is descriptive only; it never replaces the original full-population score. The floor is a numerical sensitivity, not a validated universal preprocessing solution.

## 11. Analogue feasibility and preparation

{table(pd.read_csv(out / 'analogue_support.csv'))}
Original development coverage remains 126/586 random and 122/568 grouped. Element exclusion can leave very few strict anchors: grouped Cu has zero eligible queries. The whole training graphs pass the existing numeric feasibility gates, but OOF folds may not and counts alone do not establish power/diversity. Shared anchors/components add dependence beyond the primary chemical-system bootstrap. Local ranked query/anchor links use composition-only robust distance, fraction distance and canonical-ID ties; anchor labels never choose eligibility.

`MILESTONE_4_ANALOGY_DESIGN.md` specifies strict analogue, generic descriptor neighbour, conventional ML, OOF residual correction and conditional delta comparisons on identical eligible queries. Preserve measured training-anchor medians/ranges for conflicts, pure-analogue training-median fallback, conventional-ML hybrid fallback, grouped training-only OOF residual lineage and component sensitivity. No analogue prediction/correction/delta learning is implemented here.

## 12. Scientific figures and output paths

`results/milestone3/figures/`: F_descriptor_ablation, G_controlled_generalisation, H_elemental_extrapolation, I_applicability_domain, J_risk_coverage, K_ridge_robustness. Each has 300-dpi PNG plus vector PDF/SVG, explicit development labels, accessible existing palette and captions in CAPTIONS.md. Figure manifest hashes numerical sources and outputs. Record-level scatter is not shared. Layouts were visually reviewed; H/J legends moved to avoid data overlap, and K's error axis was expanded to retain the original 214.7 eV RMSE.

## 13. Actual runtime and environment

Full run: {manifest['runtime_seconds']:.3f} s, {manifest['fits']} newly fitted models, summed fitting {manifest['fit_seconds']:.3f} s, {manifest['predictions_rows']:,} persisted prediction rows (including original Ridge comparisons). Repeat run: {rep['repeat_runtime_seconds']:.3f} s. Timings are measured warm-machine observations, not portable estimates. Existing Python {manifest['environment']['python']} / XGBoost {manifest['environment']['packages']['xgboost']}; pinned local environment and checksum-verified project OpenMP runtime preserved. No new packages/global installs/paid services.

## 14. Automated tests and actual outcomes

Actual latest JUnit: {test_counts['tests']} tests, {test_counts['failures']} failures, {test_counts['errors']} errors, {test_counts['skipped']} skipped. Existing tests preserved. New tests cover full descriptor group membership/order/completeness; controls/canonical grouping/label-independent removal; training-only floor/scaling and novel constant values; distance arithmetic/neighbour support; tie-preserving composition risk/random reference; block-bootstrap pairing/reproducibility; metric consistency/small-group suppression; actual-engine protected-label mutation invariance and preservation of historical outputs. The explicit upstream Matminer future-default warning remains visible.

Smoke caught non-JSON NaN in XGBoost parameter metadata (recorded as the explicit missing-value sentinel); one new test assertion needed floating-point tolerance. Full test suite then passed. A direct reproduction-script invocation initially omitted the project runtime environment and failed to import XGBoost; the Make target supplies the documented local runtime and the complete repeat then passed. No failed fit was silently replaced or reported as success.

## 15. Reproducibility and integrity

Full repeat: {rep['fits_compared']} fits, identical selected/fixed parameters, feature ordering and training/query IDs; all {rep['predictions_rows']:,} predictions reproduced within 1e-12 (maximum difference {rep['maximum_absolute_prediction_difference_eV']:.3g} eV). Metrics, paired estimates, distances, risk and support numerically reproduced. All metrics originate from persisted predictions; the verifier recomputes them and checks output hashes/development lineage. Complete population audit verifies canonical groups/system/element/control boundaries. Historical protocol/configuration/M2 outputs remain unchanged by SHA-256. Manifests retain actual source/software/configuration/raw/features/partition/output hashes and runtimes. Rights-restricted local records/models/scalers/roles/links remain excluded from Git.

Executed commands: `make milestone3-smoke`, `make milestone3`, `make verify-milestone3`, `make analyse-milestone3`, `make milestone3-figures`, `make repeat-milestone3`, `make lint`, `make test`. The combined `make reproduce-milestone3` entry point runs the smoke/full/verify/analysis/figure chain without overwriting historical baselines. Original `make reproduce` is preserved and was not used to overwrite M2 outputs during M3. Validation and figure manifests record final checks separately from this generated narrative. Runner manifests hash only fit-owned outputs so later validation/reproduction evidence cannot invalidate those fit hashes.

## 16. Unexpected and negative findings

Electronegativity ablation does not worsen point MAE; miscellaneous removal also slightly improves it. Most group effects have intervals spanning zero. Oxygen remains difficult with Magpie despite lower absolute MAE; Cu contradicts universal descriptor-extrapolation improvement. Every overall distance–error correlation is negative, and proximity rejection generally harms 50%-coverage risk. Ridge repair stabilises a catastrophic numerical failure but does not beat nonlinear prediction. Element-excluded strict-analogue availability can collapse.

## 17. Scientific interpretation and strongest contribution

The strongest current result is a controlled empirical demonstration of same-system training support improving prediction beyond the tested size-only controls, combined with chemistry-dependent elemental extrapolation and a clear failure of naive distance-based reliability. Electronic/periodic categories have modest conditional predictive contributions under grouped development; full chemical descriptors outperform pure identities more clearly than individual ablations separate them. This is a coherent investigation of what chemical familiarity buys and where composition-only ML remains unreliable. It is not an established new method or a universal physical descriptor hierarchy.

## 18. Remaining limitations and blockers

Exploratory reused development data, fixed-model conditional intervals, one allocation per workflow, limited control seeds, target/element/system-distribution differences, duplicate record-count mismatch, overlapping element populations, prior element-inclusive parameter selection and graph dependence limit inference. Custom scale floors are unit dependent. Labels lack phase/structure/measurement provenance and zeros are not confirmed metals. Existing audit exposure is acknowledged. Raw redistribution terms and some literature full-text access remain unresolved; none was silently relaxed. Independent-machine reproduction and independent scientific validation remain outstanding. Fresh-clone reconstruction of ignored M2 inputs without replacing historical runtime manifests is not automated; reconcile regenerated inputs with archived evidence rather than bypassing freeze checks. No final-test/calibration outcomes, screening, classifier, extra dataset or application.

## 19. Distinctiveness assessment

Established descriptors, holdouts, bootstrap and applicability analyses are replication/extension. The controlled comparison and negative reliability finding are useful empirical results, not a methodological novelty claim. Analogue assistance remains the leading possible distinctive contribution, but predictive gain has not been established. Preserve the central direction despite negative distance evidence and avoid forcing an industrial application.

## 20. Recommendations for Milestone 4 review

Start with strict-analogue versus conventional ML and generic-neighbour controls, identical eligible queries and explicit fallbacks. Require grouped OOF residuals before any hybrid correction and fold-level support/diversity before delta learning. Treat shared-anchor/component dependence explicitly. Do not assume a distance-derived uncertainty scale; establish a compact independent development justification before adaptive calibration, if revisited. Freeze all rules before protected outcomes. Retain inclusive windows/budgets and direct classifier control; freeze candidate identities/ranking before revealed conflicting memberships, then report pessimistic/optimistic bounds without replacement. Consider external validation/another property only after analogue assistance is evaluated and separately authorised.

## 21. Researcher learning and stop gate

`MILESTONE_3_LEARNING.md` explains descriptors, ablation, unfamiliar systems/elements, controls, numerical scaling, distances, risk, Ridge failure, block intervals, actual findings and interview answers. The researcher should defend both positive and negative findings independently. **Stop here for independent scientific review; no Milestone 4 experiments are authorised by this milestone.**
'''
(root / 'research/MILESTONE_3_CHECKPOINT.md').write_text(text)
print(root / 'research/MILESTONE_3_CHECKPOINT.md')
