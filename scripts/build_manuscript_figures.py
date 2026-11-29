"""Manuscript-sized vector panels from immutable aggregates; no outcome recomputation."""

import json
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'research/manuscript/figures'
DEST.mkdir(exist_ok=True)
BLUE, ORANGE, GREEN, GRAY = '#0072B2', '#D55E00', '#009E73', '#777777'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8.5, 'axes.titlesize': 9.5, 'axes.labelsize': 9, 'legend.fontsize': 7.5,
                     'axes.spines.top': False, 'axes.spines.right': False, 'pdf.fonttype': 42, 'svg.fonttype': 'none', 'svg.hashsalt': 'bandgapatlas-manuscript-v1'})


def table(name):
    return pd.read_csv(ROOT / name, float_precision='round_trip')


def sha(path):
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


manifest = {}


def save(fig, key, number, name, sources, caption):
    stem = f'figure_{number:02d}_{name}'
    for suffix in ['pdf', 'svg', 'png']:
        meta = {'CreationDate': None, 'ModDate': None} if suffix == 'pdf' else {'Date': None} if suffix == 'svg' else {}
        path = DEST / (stem + '.' + suffix)
        fig.savefig(path, dpi=300, metadata=meta)
        if suffix == 'svg':
            path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines()) + '\n')
    plt.close(fig)
    manifest[key] = {'number': number, 'stem': stem, 'caption': caption, 'source_sha256': {name: sha(ROOT / name) for name in sources},
                     'output_sha256': {suffix: sha(DEST / (stem + '.' + suffix)) for suffix in ['pdf', 'png', 'svg']}, 'no_new_scientific_outcomes': True}


paired3 = table('results/milestone3/paired.csv')
rows = paired3[(paired3.reference == 'random_composition__system__familiar') & (paired3.subgroup == 'all') & (paired3.weighting == 'record')].copy()
rows = rows.set_index('comparison').loc[['random_composition__system__unfamiliar', *[f'random_composition__system__control_{s}' for s in [20261129, 20261130, 20261131]]]]
fig, ax = plt.subplots(figsize=(6.4, 2.8), layout='constrained')
y = np.arange(4)
for i, row in enumerate(rows.itertuples()):
    ax.errorbar(row.delta_mae_eV, i, xerr=[[row.delta_mae_eV - row.ci_low_eV], [row.ci_high_eV - row.delta_mae_eV]], fmt='o', color=ORANGE if i == 0 else BLUE, capsize=3)
ax.axvline(0, color=GRAY, linewidth=.8)
ax.set(yticks=y, yticklabels=['Remove same-system support', 'Size control 1', 'Size control 2', 'Size control 3'], xlabel='Change from familiar-fit MAE (eV)', title='Exploratory support-removal intervention')
ax.invert_yaxis()
save(fig, 'G', 1, 'chemical_generalisation', ['results/milestone3/paired.csv', 'results/milestone3/metrics.csv'], 'Controlled chemical generalisation on the same 173 development compositions (174 source records). Points are record-MAE changes relative to the familiar fit; bars are saved conditional 95% chemical-system bootstrap intervals. Three composition-count-matched controls preserve familiar-system support. Training chemistry and target distributions are not fully matched; this is exploratory support evidence, not physical causal isolation.')

metrics = table('results/milestone5/metrics.csv')
metrics = metrics[(metrics.regime == 'chemical_system') & (metrics.weighting == 'composition')]
paired = table('results/milestone5/paired.csv')
sub = paired[(paired.regime == 'chemical_system') & (paired.weighting == 'composition') & (paired.subgroup == 'strict_eligible') & (paired.reference == 'base_xgboost') & (paired.comparison == 'strict_selected')]
fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.0), layout='constrained')
methods = ['base_xgboost', 'pure_strict', 'generic_one', 'strict_selected']
values = metrics[metrics.subgroup == 'strict_eligible'].set_index('method').loc[methods]
axes[0].barh(np.arange(4), values.mae_eV, color=[BLUE, GRAY, GRAY, GREEN])
axes[0].set(yticks=np.arange(4), yticklabels=['Base ML', 'Pure strict', 'Generic neighbour', 'Strict correction'], xlabel='Eligible MAE (eV)', title='203 eligible compositions')
axes[0].invert_yaxis()
for i, kind in enumerate(['chemical_system', 'analogue_graph', 'systems_and_anchors']):
    row = sub[sub.block_kind == kind].iloc[0]
    axes[1].errorbar(row.delta_mae_eV, i, xerr=[[row.delta_mae_eV - row.ci_low_eV], [row.ci_high_eV - row.delta_mae_eV]], fmt='o', color=GREEN, capsize=3)
axes[1].axvline(0, color=GRAY, linewidth=.8)
axes[1].set(yticks=[0, 1, 2], yticklabels=['Systems', 'Analogue graph', 'Combined'], xlabel='Corrected minus base MAE (eV)', title='Dependence sensitivities')
axes[1].invert_yaxis()
save(fig, 'S', 2, 'chemical_analogy', ['results/milestone5/metrics.csv', 'results/milestone5/paired.csv', 'results/milestone5/anchor_coverage.csv'], 'Protected primary band-gap analogy. Left: all methods use the same 203 eligible compositions; pure copying and generic neighbours remain controls. Right: saved 95% system/graph/combined dependence intervals for corrected minus base MAE, conditional on frozen fits. Negative favours correction. Only 203 of 921 queries are eligible; about 35% of eligible corrections harm. Substitution establishes a composition relationship, not shared phase or structure.')

risk = table('results/milestone5/risk_coverage.csv')
contrast = table('results/milestone5/selective_comparisons.csv')
fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.9), layout='constrained')
for ax, subgroup, title in zip(axes, ['all', 'predicted_window'], ['Primary: full pool', 'Secondary: predicted 0.8-2.5 eV'], strict=True):
    part = risk[(risk.regime == 'chemical_system') & (risk.subgroup == subgroup) & (risk.policy == 'ties') & (risk.requested_coverage == .5)].set_index('measure').loc[['ensemble_sd', 'predicted_gap_proxy']]
    ax.bar([0, 1], part.mae_eV, color=[GREEN, ORANGE])
    ax.set(xticks=[0, 1], xticklabels=['Ensemble SD', 'Predicted gap'], ylabel='Retained base MAE (eV)', title=title)
    ax.text(.5, .95, f"{int(part.compositions.iloc[0])} retained each", transform=ax.transAxes, ha='center', va='top', fontsize=8)
    ax.set_ylim(0, part.mae_eV.max() * 1.35)
save(fig, 'U', 3, 'conditional_selection', ['results/milestone5/risk_coverage.csv', 'results/milestone5/selective_comparisons.csv'], 'Target-mixture-aware selective prediction. Both indicators rank errors of the same frozen base model; lower scores are retained. Left: primary full-pool half retention is inconclusive against predicted gap (461 compositions each). Right: prespecified operational predicted-window selection retains 159 of 318 compositions each and favours SD; its saved system interval is -0.4818 to -0.2481 eV. Rejection changes the population. This secondary effect does not replace the primary result; full curves and target mixtures are supplementary.')

conformal = table('results/milestone5/conformal.csv')
conformal = conformal[(conformal.regime == 'chemical_system') & (conformal.level == .9)]
fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.0), layout='constrained')
for offset, measure, label, colour in [(-.18, 'constant_scale', 'Standard', BLUE), (.18, 'secondary_ensemble_scale', 'Secondary adaptive', ORANGE)]:
    values = conformal[conformal.measure == measure].set_index('subgroup').loc[['all', 'predicted_window']]
    axes[0].bar(np.arange(2) + offset, 100 * values.composition_coverage, width=.34, label=label, color=colour)
    row = values.loc['all']
    axes[1].bar(np.arange(2) + offset, [row.mean_width_eV, row.p90_width_eV], width=.34, label=label, color=colour)
axes[0].axhline(90, color=GRAY, linestyle='--', linewidth=.8)
axes[0].set(xticks=[0, 1], xticklabels=['All', 'Predicted window'], ylabel='Composition coverage (%)', ylim=(0, 105), title='Nominal 90%; compatible base point')
axes[1].set(xticks=[0, 1], xticklabels=['Mean', '90th percentile'], ylabel='Displayed interval width (eV)', title='Width trade-off')
fig.legend(*axes[1].get_legend_handles_labels(), loc='outside lower center', ncols=2, frameon=False)
save(fig, 'V', 4, 'conformal_coverage', ['results/milestone5/conformal.csv'], 'Protected band-gap interval coverage and widths. Primary standard intervals use original reserved-calibration quantiles; the adaptive method is a separately frozen secondary diagnostic whose original development rejection remains. Operational coverage is below marginal coverage, and smaller adaptive mean width accompanies larger upper-tail width. No individual membership probabilities, subgroup guarantees or calibration transfer to corrected/Tc points are implied. Full saved coverage/width intervals are supplementary.')

screening = table('results/milestone5/screening.csv')
rows = screening[(screening.regime == 'chemical_system') & (screening.window == 'primary') & (screening.budget == 20)].set_index('method')
methods = ['point', 'strict_corrected', 'classifier', 'ensemble_penalty', 'random']
labels = ['Midpoint', 'Corrected', 'Classifier', 'SD penalty', 'Random']
fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.0), layout='constrained')
colours = [BLUE, GRAY, ORANGE, GREEN, GRAY]
for ax, column, ylabel in [(axes[0], 'hits_low', 'Reported hits / 20'), (axes[1], 'selected_systems', 'Selected chemical systems')]:
    ax.bar(np.arange(5), rows.loc[methods, column], color=colours)
    ax.set(xticks=np.arange(5), xticklabels=labels, ylabel=ylabel, ylim=(0, 22))
    ax.tick_params(axis='x', labelrotation=35)
    for i, value in enumerate(rows.loc[methods, column]):
        ax.text(i, value + .3, str(int(value)), ha='center', fontsize=8)
axes[0].set_title('Primary 0.8-2.5 eV window; K=20')
axes[1].set_title('Diversity is a separate objective')
save(fig, 'W', 5, 'experimental_prioritisation', ['results/milestone5/screening.csv'], 'Frozen retrospective prioritisation on 921 unique protected compositions. SD penalty selects 18 reported primary-window hits, midpoint 13, strict correction 14 and classification 17. Its classifier advantage is one hit and selected-system diversity is lower. The seeded random list is one realisation; exact expected random hits are 5.2334. Protected memberships are unambiguous. No prospective discovery, experimental success or new-pool precision guarantee follows.')

tc_metrics = table('results/superconductivity/metrics.csv')
fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.9), layout='constrained')
for ax, data, methods, units, title in [(axes[0], metrics[metrics.subgroup == 'all'].set_index('method'), ['fractions_xgboost', 'base_xgboost', 'historical_knn', 'ensemble_mean'], 'eV', 'Band gaps: 921 compositions'),
                                      (axes[1], tc_metrics[(tc_metrics.subgroup == 'all') & (tc_metrics.estimand == 'composition_median_label')].set_index('method'), ['fractions_K', 'base_K', 'knn_K', 'ensemble_mean_K'], 'K', 'Tc: 3,033 composition medians')]:
    column = 'mae_eV' if units == 'eV' else 'MAE_K'
    ax.bar(np.arange(4), data.loc[methods, column], color=[GRAY, BLUE, GRAY, ORANGE])
    ax.set(xticks=np.arange(4), xticklabels=['Fractions', 'Magpie', 'kNN', 'Ensemble\nmean'], ylabel='MAE (' + units + ')', title=title)
    ax.tick_params(axis='x', labelsize=8)
save(fig, 'Z', 6, 'cross_property_accuracy', ['results/milestone5/metrics.csv', 'results/superconductivity/metrics.csv'], 'Protected point prediction across separate properties and system holdouts. Physical units have separate axes. Magpie improves on fractions for band gaps; this advantage does not reproduce for fixed Tc models. Ensemble-mean point prediction does not improve the principal single model in either property. The two target estimands and populations differ; this is not transfer of trained weights or a pooled benchmark.')

bg_rho = table('results/milestone5/reliability_correlations.csv')
tc_rho = table('results/superconductivity/correlations.csv')
fig, ax = plt.subplots(figsize=(6.4, 3.0), layout='constrained')
measures_bg = ['fraction_distance', 'robust_distance', 'predicted_gap_proxy', 'predicted_gap_scale', 'ensemble_sd']
measures_tc = ['fraction_L1', 'robust_RMS', 'predicted_Tc', 'error_scale', 'ensemble_sd']
for offset, data, measure, column, label, colour in [(-.18, bg_rho[(bg_rho.regime == 'chemical_system') & (bg_rho.subgroup == 'all')], measures_bg, 'spearman', 'Band gap', BLUE),
                                                  (.18, tc_rho[tc_rho.subgroup == 'all'], measures_tc, 'rho_error', 'Tc', ORANGE)]:
    ax.bar(np.arange(5) + offset, data.set_index('measure').loc[measure, column], width=.34, label=label, color=colour)
ax.axhline(0, color=GRAY, linewidth=.8)
ax.set(xticks=np.arange(5), xticklabels=['Fraction\ndistance', 'Descriptor\ndistance', 'Predicted\nproperty', 'OOF error\nscale', 'Ensemble\nSD'], ylabel='Spearman correlation with error', ylim=(-.5, .9), title='Global reliability associations: strong target controls')
ax.legend(frameon=False)
save(fig, 'AA', 7, 'cross_property_reliability', ['results/milestone5/reliability_correlations.csv', 'results/superconductivity/correlations.csv'], 'Overall prediction-error associations on separate protected populations. Both distances are negatively correlated with base absolute error, including Tc without exact-zero temperatures. Predicted property and its training-OOF error scale are strong controls. Positive ensemble correlation alone does not establish additional utility beyond these controls or a calibrated error bound. Within-bin associations and saved counts remain supplementary.')

contrast_tc = table('results/superconductivity/selective_comparisons.csv')
fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.0), layout='constrained')
for ax, data, ref, delta, low, high, title in [(axes[0], contrast[contrast.regime == 'chemical_system'], 'predicted_gap_proxy', 'delta_risk_eV', 'ci_low_eV', 'ci_high_eV', 'Band gap (eV)'),
                                              (axes[1], contrast_tc, 'error_scale', 'delta_MAE_K', 'ci_low_K', 'ci_high_K', 'Tc (K)')]:
    for i, subgroup in enumerate(['all', 'stratified_all']):
        row = data[(data.subgroup == subgroup) & (data.reference == ref)].iloc[0]
        ax.errorbar(row[delta], i, xerr=[[row[delta] - row[low]], [row[high] - row[delta]]], fmt='o', color=GRAY if i == 0 else GREEN, capsize=3)
    ax.axvline(0, color=GRAY, linewidth=.8)
    ax.set(yticks=[0, 1], yticklabels=['Primary full pool', 'Secondary stratified'], xlabel='Δ retained MAE', title=title)
    ax.invert_yaxis()
save(fig, 'AB', 8, 'primary_and_conditional_selection', ['results/milestone5/selective_comparisons.csv', 'results/superconductivity/selective_comparisons.csv'], 'Primary versus prespecified conditional selective effects. Negative favours ensemble-SD ordering. Bars are saved conditional 95% system-bootstrap intervals, not retraining/selection uncertainty. Neither primary full-pool interval excludes zero. Stratified half retention favours SD in both properties, but changes counts (band gap 462; Tc 1,518) and only partly controls target mixture. The Tc scale is tied within bins; continuous predicted-temperature controls remain in the supplementary tables. Physical units differ between panels.')

(ROOT / 'research/manuscript/figure_sources.json').write_text(json.dumps({'figures': manifest, 'script_sha256': sha(Path(__file__)), 'historical_figures_modified': False}, indent=2, sort_keys=True) + '\n')
print('Wrote eight manuscript-sized vector figure families from saved aggregate sources.')
