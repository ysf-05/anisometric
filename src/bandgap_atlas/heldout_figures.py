"""R–X scientific aggregates; development smoke and protected output directories are separate."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .data import sha256, write_json

REGIMES = ['chemical_system', 'random_composition']
TITLES = ['Primary: system-trained workflow', 'Secondary: random-development workflow']
COLOURS = ['#0072B2', '#E69F00', '#009E73', '#CC79A7', '#777777', '#56B4E9']


def create(out, smoke=False):
    if not (out / 'outcome_receipt.json').exists():
        raise ValueError('Evaluated committed outputs required for figures')
    dest = out / 'figures'
    dest.mkdir(exist_ok=True)
    metrics = pd.read_csv(out / 'metrics.csv')
    metrics = metrics[metrics.weighting == 'composition']
    paired = pd.read_csv(out / 'paired.csv')
    paired = paired[(paired.weighting == 'composition') & (paired.reference == 'base_xgboost') & (paired.comparison == 'strict_selected')]
    rho = pd.read_csv(out / 'reliability_correlations.csv')
    risk = pd.read_csv(out / 'risk_coverage.csv')
    conformal = pd.read_csv(out / 'conformal.csv')
    screening = pd.read_csv(out / 'screening.csv')
    anchors = pd.read_csv(out / 'anchor_coverage.csv')
    prefix = 'DEVELOPMENT SMOKE — ' if smoke else 'Protected held-out evaluation — '
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'axes.spines.top': False, 'axes.spines.right': False, 'pdf.fonttype': 42,
                         'svg.fonttype': 'none', 'svg.hashsalt': 'bandgap-atlas-m5'})

    def save(fig, name):
        for ext in ['png', 'pdf', 'svg']:
            metadata = {'CreationDate': None, 'ModDate': None} if ext == 'pdf' else {'Date': None} if ext == 'svg' else {}
            path = dest / f'{name}.{ext}'
            fig.savefig(path, dpi=300, metadata=metadata)
            if ext == 'svg':
                path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines()) + '\n')
        plt.close(fig)

    methods = ['fractions_xgboost', 'base_xgboost', 'combined_xgboost', 'without_electronic', 'without_periodic', 'historical_knn', 'ensemble_mean']
    labels = ['Fractions / XGBoost', 'Magpie-safe / XGBoost', 'Combined / XGBoost', 'Without electronic', 'Without periodic', 'Historical KNN', 'Ensemble mean']
    fig, axes = plt.subplots(1, 2, figsize=(11.6, 5.2), layout='constrained')
    for ax, regime, title in zip(axes, REGIMES, TITLES, strict=True):
        sub = metrics[(metrics.regime == regime) & (metrics.subgroup == 'all')].set_index('method').loc[methods]
        y = np.arange(len(methods))
        ax.barh(y - .17, sub.mae_eV, height=.32, label='MAE', color=COLOURS[0])
        ax.barh(y + .17, sub.rmse_eV, height=.32, label='RMSE', color=COLOURS[1])
        ax.set(yticks=y, yticklabels=labels, xlabel='Error (eV)', title=f'{title}\nn={int(sub.compositions.iloc[0])} compositions; unseen systems')
        ax.invert_yaxis()
    fig.legend(*axes[-1].get_legend_handles_labels(), loc='outside lower center', ncols=2, frameon=False)
    fig.suptitle('R  ' + prefix + 'chemical representations and controls', fontsize=12)
    save(fig, 'R_prediction_generalisation')

    fig, axes = plt.subplots(2, 2, figsize=(11.8, 8), layout='constrained')
    for col, (regime, title) in enumerate(zip(REGIMES, TITLES, strict=True)):
        ax = axes[0, col]
        sub = paired[(paired.regime == regime) & paired.subgroup.isin(['all', 'strict_eligible'])].copy()
        sub['order'] = sub.subgroup.map({'strict_eligible': 0, 'all': 1}) * 3 + sub.block_kind.map({'chemical_system': 0, 'analogue_graph': 1, 'systems_and_anchors': 2})
        sub = sub.sort_values('order')
        for y, row in enumerate(sub.itertuples()):
            ax.plot(row.delta_mae_eV, y, 'o', color=COLOURS[0])
            if np.isfinite(row.ci_low_eV) and np.isfinite(row.ci_high_eV):
                ax.plot([row.ci_low_eV, row.ci_high_eV], [y, y], color=COLOURS[0])
        ax.axvline(0, color='#555555', lw=1)
        ax.set(yticks=range(len(sub)), yticklabels=[f'{r.subgroup.replace("strict_eligible", "Eligible").replace("all", "Full")} / {r.block_kind.replace("chemical_system", "system").replace("analogue_graph", "graph").replace("systems_and_anchors", "combined")}' for r in sub.itertuples()],
               xlabel='Strict corrected − conventional MAE (eV)', title=title)
        ax.invert_yaxis()
        ax = axes[1, col]
        order = ['base_xgboost', 'pure_strict', 'generic_one', 'strict_selected']
        sub = metrics[(metrics.regime == regime) & (metrics.subgroup == 'strict_eligible')].set_index('method').loc[order]
        ax.bar(range(4), sub.mae_eV, color=COLOURS[:4])
        coverage = anchors[anchors.regime == regime].iloc[0]
        ax.set(xticks=range(4), xticklabels=['Conventional', 'Pure strict', 'Generic NN', 'Strict corrected'], ylabel='Eligible composition-balanced MAE (eV)',
               title=f'{int(coverage.eligible_compositions)}/{int(coverage.query_compositions)} eligible; {int(coverage.distinct_anchors)} anchors')
        ax.tick_params(axis='x', rotation=20)
    fig.suptitle('S  ' + prefix + 'strict analogy and paired block intervals', fontsize=12)
    save(fig, 'S_chemical_analogy')

    measures = ['fraction_distance', 'robust_distance', 'ensemble_sd', 'predicted_gap_scale', 'predicted_gap_proxy']
    names = ['Fraction L1', 'Robust Magpie distance', 'Ensemble SD', 'OOF error-bin scale', 'Predicted gap alone']
    fig, axes = plt.subplots(2, 2, figsize=(11.8, 8), layout='constrained')
    for col, (regime, title) in enumerate(zip(REGIMES, TITLES, strict=True)):
        ax = axes[0, col]
        for j, (group, label) in enumerate([('all', 'All'), ('predicted_window', 'Predicted target window'), ('positive', 'Reported positives')]):
            sub = rho[(rho.regime == regime) & (rho.subgroup == group)].set_index('measure').reindex(measures)
            ax.barh(np.arange(5) + (j - 1) * .23, sub.spearman, height=.21, color=COLOURS[j], label=label)
        ax.axvline(0, color='#555555', lw=1)
        ax.set(yticks=range(5), yticklabels=names, xlabel='Spearman correlation with base absolute error', title=title, xlim=(-1, 1))
        ax.invert_yaxis()
        ax = axes[1, col]
        for j, measure in enumerate(['ensemble_sd', 'predicted_gap_proxy']):
            sub = rho[(rho.regime == regime) & rho.subgroup.str.startswith('predicted_bin_') & (rho.measure == measure)].sort_values('subgroup')
            ax.plot(range(len(sub)), sub.spearman, 'o-', color=COLOURS[j], label='Ensemble SD' if j == 0 else 'Predicted gap')
        ax.axhline(0, color='#555555', lw=1)
        ax.set(xticks=range(5), xticklabels=['<0.25', '0.25–0.75', '0.75–1.5', '1.5–2.5', '≥2.5'], xlabel='Base predicted-gap bin (eV)', ylabel='Within-bin error rank correlation', ylim=(-1, 1))
        ax.legend(frameon=False, fontsize=8)
    fig.legend(*axes[0, -1].get_legend_handles_labels(), loc='outside lower center', ncols=3, frameon=False, fontsize=9)
    fig.suptitle('T  ' + prefix + 'reliability beyond predicted gap', fontsize=12)
    save(fig, 'T_reliability_comparison')

    fig, axes = plt.subplots(3, 2, figsize=(11.8, 10.2), layout='constrained')
    for col, (regime, title) in enumerate(zip(REGIMES, TITLES, strict=True)):
        for j, measure in enumerate(measures):
            for row, subgroup in enumerate(['all', 'predicted_window']):
                sub = risk[(risk.regime == regime) & (risk.subgroup == subgroup) & (risk.measure == measure) & (risk.policy == 'ties')].sort_values('requested_coverage')
                axes[row, col].plot(sub.coverage, sub.mae_eV, 'o-', ms=3, color=COLOURS[j], label=names[j])
            sub = risk[(risk.regime == regime) & (risk.subgroup == 'all') & (risk.measure == measure) & (risk.policy == 'ties')].sort_values('requested_coverage')
            axes[2, col].plot(sub.coverage, sub.observed_positive_fraction, 'o-', ms=3, color=COLOURS[j], label=names[j])
        random = risk[(risk.regime == regime) & (risk.subgroup == 'all') & (risk.measure == 'ensemble_sd') & (risk.policy == 'ties')]
        axes[0, col].fill_between(random.coverage, random.random_p025_eV, random.random_p975_eV, alpha=.15, color='#777777')
        axes[0, col].plot(random.coverage, random.random_mean_eV, ':', color='#333333')
        axes[0, col].set(title=title, ylabel='All-query base MAE (eV)')
        axes[1, col].set(ylabel='Predicted-window base MAE (eV)')
        axes[2, col].set(ylabel='Revealed positive-label fraction', xlabel='Actual retained-composition coverage', ylim=(0, 1.02))
    fig.legend(*axes[0, -1].get_legend_handles_labels(), loc='outside lower center', ncols=3, frameon=False, fontsize=8)
    fig.suptitle('U  ' + prefix + 'selective risk and retained target mixture', fontsize=12)
    save(fig, 'U_target_mixture_selection')

    fig, axes = plt.subplots(2, 2, figsize=(10.8, 7.8), layout='constrained')
    for col, (regime, title) in enumerate(zip(REGIMES, TITLES, strict=True)):
        for j, (measure, label) in enumerate([('constant_scale', 'Primary standard'), ('secondary_ensemble_scale', 'Secondary ensemble-adaptive')]):
            sub = conformal[(conformal.regime == regime) & (conformal.subgroup == 'all') & (conformal.measure == measure)].sort_values('level')
            axes[0, col].plot(sub.level, sub.composition_coverage, 'o-', color=COLOURS[j], label=label)
            row = sub[sub.level == .9].iloc[0]
            axes[0, col].errorbar([.9], [row.composition_coverage], yerr=[[row.composition_coverage - row.coverage_ci_low], [row.coverage_ci_high - row.composition_coverage]], fmt='none', capsize=4, color=COLOURS[j])
            axes[1, col].plot(sub.level, sub.mean_width_eV, 'o-', color=COLOURS[j], label=label)
        axes[0, col].plot([.75, 1], [.75, 1], '--', color='#555555', lw=1)
        axes[0, col].set(title=title, xlabel='Nominal composition coverage', ylabel='Empirical composition coverage', ylim=(.6, 1.02), xlim=(.77, .98))
        axes[1, col].set(xlabel='Nominal composition coverage', ylabel='Mean clipped interval width (eV)', xticks=[.8, .9, .95])
    fig.legend(*axes[-1, -1].get_legend_handles_labels(), loc='outside lower center', ncols=2, frameon=False, fontsize=9)
    fig.suptitle('V  ' + prefix + 'fixed-calibration conformal assessment', fontsize=12)
    save(fig, 'V_conformal_coverage')

    screening_methods = ['random', 'point', 'pure_strict', 'strict_corrected', 'classifier', 'ensemble_penalty']
    screening_names = ['Seeded random', 'Base midpoint', 'Pure strict', 'Strict corrected', 'Direct classifier', 'Ensemble penalty']
    fig, axes = plt.subplots(3, 2, figsize=(11.8, 10.2), layout='constrained')
    for col, (regime, title) in enumerate(zip(REGIMES, TITLES, strict=True)):
        for j, (method, label) in enumerate(zip(screening_methods, screening_names, strict=True)):
            sub = screening[(screening.regime == regime) & (screening.window == 'primary') & (screening.method == method)].sort_values('budget')
            for row, (low, high, ylabel) in enumerate([('hits_low', 'hits_high', 'Successful hits'), ('precision_low', 'precision_high', 'Precision@K'), ('enrichment_low', 'enrichment_high', 'Enrichment over pool prevalence')]):
                axes[row, col].plot(sub.budget, sub[low], 'o-', color=COLOURS[j], label=label)
                axes[row, col].fill_between(sub.budget, sub[low], sub[high], color=COLOURS[j], alpha=.12)
                axes[row, col].set(ylabel=ylabel, xticks=[10, 20, 50])
        baseline = screening[(screening.regime == regime) & (screening.window == 'primary') & (screening.method == 'random')].sort_values('budget')
        axes[0, col].plot(baseline.budget, baseline.expected_random_hits_low, '--', color='#333333', label='Exact random expectation')
        axes[0, col].set_title(title)
        axes[2, col].set_xlabel('Unique-composition characterisation budget K')
    fig.legend(*axes[0, -1].get_legend_handles_labels(), loc='outside lower center', ncols=4, frameon=False, fontsize=8)
    fig.suptitle('W  ' + prefix + 'retrospective discovery, inclusive 0.8–2.5 eV', fontsize=12)
    save(fig, 'W_fixed_budget_discovery')

    fig, axes = plt.subplots(1, 2, figsize=(11.8, 5.4), layout='constrained')
    for ax, regime, title in zip(axes, REGIMES, TITLES, strict=True):
        sub = screening[(screening.regime == regime) & (screening.window == 'primary') & (screening.budget == 20)].set_index('method').loc[screening_methods]
        for j, (values, label) in enumerate([(sub.precision_low, 'Precision@20 (pessimistic)'), (sub.selected_systems / sub.selected_compositions, 'Distinct systems / selected count'), (sub.analogue_coverage, 'Strict-analogue coverage')]):
            ax.barh(np.arange(6) + (j - 1) * .24, values, height=.22, color=COLOURS[j], label=label)
        ax.set(yticks=range(6), yticklabels=screening_names, xlabel='Fraction', xlim=(0, 1.05), title=title)
        ax.invert_yaxis()
    fig.legend(*axes[-1].get_legend_handles_labels(), loc='outside lower center', ncols=3, frameon=False, fontsize=8)
    fig.suptitle('X  ' + prefix + 'screening success, chemical diversity and anchors', fontsize=12)
    save(fig, 'X_discovery_diversity')
    (dest / 'CAPTIONS.md').write_text(
        '# heldout figures R–X\n\n' + prefix + 'all values from persisted aggregate outputs. Both workflows use the common system-held-out test population; left is primary and right is a secondary fit, not independent replication. 300-dpi PNG and vector PDF/SVG. No record-level scatter or candidate identities shared.\n\n'
        'R: Frozen representations, historical KNN/ensemble point controls and prespecified electronic/periodic ablations; composition-balanced metrics.\n\n'
        'S: Strict-corrected minus conventional MAE, conditional 2,000-replicate system/graph/combined-system block intervals (smoke uses reduced replicates). Negative favours correction. Unsupported graph intervals omitted while point effects remain. Eligible-only comparisons share identical queries; coverage/anchor counts explicit.\n\n'
        'T: All-query, operational predicted-window and retrospective true-positive correlations; target-defined subsets never drive deployment. Lower panels compare ensemble and predicted-gap correlations within fixed bins. Bin counts and tiny-group suppression are in the numerical tables.\n\n'
        'U: Retain lower indicator scores first, complete ties included; achieved coverage can differ. Gray all-query band is random equal-count subset variation, not a confidence interval. Positive proportions are revealed after ranking and are composition-balanced source proportions. Within-bin equal-count and stratified controls are separately saved. Rejection changes the evaluated population, not full-pool model predictions.\n\n'
        'V: Primary standard quantiles are reused from analogy. Secondary ensemble-adaptive comparison was frozen before additional calibration and is not acceptance under the rejected analogy rule. Empirical test coverage is separate from calibration construction. Bars at 90% are conditional chemical-system bootstrap intervals; no unconditional exchangeability or individual membership-probability claim.\n\n'
        'W: Common frozen candidate pool, primary inclusive window, three fixed budgets; shaded spans are pessimistic/optimistic outcome-membership bounds, not statistical confidence intervals. Exact random expectation is a fixed-pool baseline. All windows/strategies and paired hit differences appear in screening.csv.\n\n'
        'X: Primary-window K20 screening precision, selected-system diversity and analogue availability. All protected systems are unseen in training; strict anchors do not establish shared phase/structure. Additional distance, elemental diversity, dispersion and target-mixture summaries are saved.\n')
    sources = ['metrics.csv', 'paired.csv', 'reliability_correlations.csv', 'risk_coverage.csv', 'conformal.csv', 'screening.csv', 'anchor_coverage.csv']
    write_json(dest / 'manifest.json', {'sources': {name: sha256(out / name) for name in sources},
               'prediction_commitment_sha256': sha256(out / 'prediction_commitment.json'), 'outcome_receipt_sha256': sha256(out / 'outcome_receipt.json'),
               'code_sha256': sha256(Path(__file__)), 'partition': 'development_smoke' if smoke else 'protected_test',
               'outputs': {path.name: sha256(path) for path in sorted(dest.iterdir()) if path.name != 'manifest.json'}})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--smoke', action='store_true')
    args = parser.parse_args()
    create(Path.cwd() / 'results/heldout' / ('smoke' if args.smoke else ''), smoke=args.smoke)
