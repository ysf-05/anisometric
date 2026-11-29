"""Six aggregate scientific figure families, development outcomes only."""

from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .baseline_figures import COLOURS, REGIMES, TITLES
from .data import sha256, write_json
from .milestone4 import verify


def create(root):
    out = root / 'results/milestone4'
    verify(root, out)
    dest = out / 'figures'
    dest.mkdir(exist_ok=True)
    m = pd.read_csv(out / 'metrics.csv')
    m = m[(m.sensitivity == 'primary') & (m.weighting == 'composition')]
    paired = pd.read_csv(out / 'paired.csv')
    paired = paired[(paired.sensitivity == 'primary') & (paired.weighting == 'composition')]
    rho = pd.read_csv(out / 'uncertainty_correlations.csv')
    risk = pd.read_csv(out / 'risk_coverage.csv')
    assessment = pd.read_csv(out / 'interval_assessment.csv')
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.spines.top': False,
                         'axes.spines.right': False, 'pdf.fonttype': 42, 'svg.fonttype': 'none', 'svg.hashsalt': 'bandgap-atlas-m4'})

    def save(fig, name):
        for ext in ['png', 'pdf', 'svg']:
            meta = {'CreationDate': None, 'ModDate': None} if ext == 'pdf' else {'Date': None} if ext == 'svg' else {}
            path = dest / f'{name}.{ext}'
            fig.savefig(path, dpi=300, metadata=meta)
            if ext == 'svg':
                path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines()) + '\n')
        plt.close(fig)

    methods = ['base_xgboost', 'pure_strict', 'generic_one', 'historical_knn']
    labels = ['XGBoost / Magpie', 'Strict analogue', 'Robust single NN', 'Historical KNN (k=5)']
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), layout='constrained')
    for ax, regime, title in zip(axes, REGIMES, TITLES, strict=True):
        sub = m[(m.regime == regime) & (m.subgroup == 'strict_eligible')].set_index('method').loc[methods]
        ax.barh(np.arange(4), sub.mae_eV, color=[COLOURS[0], COLOURS[1], COLOURS[2], '#888888'])
        ax.set(yticks=np.arange(4), yticklabels=labels, xlabel='Composition-balanced MAE (eV)', title=f'{title}\nIdentical {int(sub.compositions.iloc[0])} eligible compositions')
        ax.invert_yaxis()
        for y, value in enumerate(sub.mae_eV):
            ax.text(value + .006, y, f'{value:.3f}', va='center', fontsize=9)
        ax.set_xlim(0, sub.mae_eV.max() * 1.18)
    fig.suptitle('L  Strict substitution versus generic neighbours — development', fontsize=13)
    save(fig, 'L_strict_analogue_prediction')

    fig, axes = plt.subplots(2, 2, figsize=(11, 8), layout='constrained')
    for col, (regime, title) in enumerate(zip(REGIMES, TITLES, strict=True)):
        ax = axes[0, col]
        for j, kind in enumerate(['strict', 'generic']):
            for subgroup, style in [('strict_eligible', '-'), ('all', '--')]:
                sub = m[(m.regime == regime) & (m.subgroup == subgroup) & m.method.str.startswith(kind + '_alpha_')].copy()
                sub['alpha'] = sub.method.str.split('_').str[-1].astype(float)
                sub = sub.sort_values('alpha')
                ax.plot(sub.alpha, sub.mae_eV, 'o' + style, color=COLOURS[j], label=f'{kind.capitalize()}: {"eligible" if subgroup == "strict_eligible" else "full pool"}')
        ax.set(title=title, xlabel='Correction strength α', ylabel='Composition-balanced MAE (eV)', xticks=[0, .25, .5, .75, 1])
        ax.legend(frameon=False, fontsize=8)
        ax = axes[1, col]
        sub = paired[(paired.regime == regime) & (paired.reference == 'base_xgboost') & paired.comparison.isin(['strict_selected', 'generic_eligible_masked', 'generic_selected']) & (paired.subgroup == 'strict_eligible') & (paired.block_kind == 'chemical_system')]
        sub = sub.set_index('comparison').loc[['strict_selected', 'generic_eligible_masked', 'generic_selected']]
        values = sub.delta_mae_eV.to_numpy()
        ax.errorbar(values, range(3), xerr=np.array([values - sub.ci_low_eV, sub.ci_high_eV - values]), fmt='o', capsize=3, color=COLOURS[0])
        ax.axvline(0, color='#666666', lw=1)
        ax.set(yticks=range(3), yticklabels=['Strict correction', 'Generic: matched fallback', 'Generic: all queries'], xlabel='Selected method − base MAE (eV)', title='Strict-eligible queries\n95% paired system-block intervals')
        ax.invert_yaxis()
    fig.suptitle('M  OOF-residual correction — selected development results are exploratory', fontsize=12)
    save(fig, 'M_residual_correction')

    residual = pd.read_csv(out / 'residual_structure.csv')
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.2), layout='constrained')
    for ax, regime, title in zip(axes, REGIMES, TITLES, strict=True):
        sub = residual[(residual.regime == regime) & (residual.kind == 'strict') & residual.subgroup.str.startswith('substitution:') & (residual.records >= 10)].copy()
        sub = sub.sort_values('mean_absolute_residual_difference_eV')
        ax.barh(np.arange(len(sub)), sub.mean_absolute_residual_difference_eV, color=COLOURS[0])
        ax.set(yticks=np.arange(len(sub)), yticklabels=[f'{r.subgroup.removeprefix("substitution:")} (n={r.records})' for r in sub.itertuples()], xlabel='Mean |OOF residual difference| (eV)', title=title)
        ax.invert_yaxis()
    fig.suptitle('N  Substitution-dependent residual structure — groups with ≥10 pairs', fontsize=13)
    fig.supxlabel('Training-only OOF pairs share endpoints and fitting labels; edges are not independent observations', fontsize=8)
    save(fig, 'N_substitution_residuals')

    measures = ['fraction_distance', 'robust_distance', 'ensemble_sd', 'predicted_gap_scale', 'predicted_gap_proxy']
    measure_labels = ['Fraction L1', 'Robust descriptor distance', 'Ensemble dispersion', 'OOF predicted-error bins', 'Predicted gap alone']
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.3), layout='constrained')
    for ax, regime, title in zip(axes, REGIMES, TITLES, strict=True):
        for j, (group, label) in enumerate([('all', 'All queries'), ('positive', 'Reported positive gaps'), ('zero', 'Reported zeros')]):
            sub = rho[(rho.regime == regime) & (rho.subgroup == group)].set_index('measure').loc[measures]
            ax.barh(np.arange(5) + (j - 1) * .23, sub.spearman, height=.21, color=COLOURS[j], label=label)
        ax.axvline(0, color='#666666', lw=1)
        ax.set(yticks=range(5), yticklabels=measure_labels, xlabel='Spearman correlation with base absolute error', title=f"{title}\nn={int(m[(m.regime == regime) & (m.subgroup == 'all') & (m.method == 'base_xgboost')].compositions.iloc[0])} compositions", xlim=(-.45, 1.05))
        ax.invert_yaxis()
    fig.legend(*axes[-1].get_legend_handles_labels(), loc='outside lower center', ncols=3, frameon=False, fontsize=9)
    fig.suptitle('O  Prediction-time uncertainty indicators — target strata are diagnostic only', fontsize=12)
    save(fig, 'O_uncertainty_comparison')

    fig, axes = plt.subplots(1, 2, figsize=(11.2, 5.3), layout='constrained')
    colours = [COLOURS[0], COLOURS[0], COLOURS[1], COLOURS[2], '#777777']
    styles = ['--', ':', '-', '-', '--']
    for ax, regime, title in zip(axes, REGIMES, TITLES, strict=True):
        for measure, label, colour, style in zip(measures, measure_labels, colours, styles, strict=True):
            sub = risk[(risk.experiment == regime) & (risk.measure == measure)]
            ax.plot(sub.coverage, sub.mae_eV, marker='o', ms=3, color=colour, linestyle=style, label=label)
        random = risk[(risk.experiment == regime) & (risk.measure == 'ensemble_sd')]
        ax.fill_between(random.coverage, random.random_low_eV, random.random_high_eV, color='#999999', alpha=.18, label='Random 95% subset range')
        ax.plot(random.coverage, random.random_mean_eV, ':', color='#555555')
        ax.set(xlabel='Actual retained unique-composition coverage', ylabel='Base composition-balanced MAE (eV)', title=title, xlim=(.18, 1.02))
    fig.legend(*axes[-1].get_legend_handles_labels(), loc='outside lower center', ncols=3, frameon=False, fontsize=8)
    fig.suptitle('P  Risk–coverage — model-derived uncertainty versus chemical distance; development', fontsize=12)
    save(fig, 'P_risk_coverage')

    fig, axes = plt.subplots(2, 2, figsize=(10.6, 7.6), layout='constrained')
    names = ['constant_scale', 'ensemble_scale', 'predicted_gap_scale']
    labels = ['Constant scale', 'Ensemble dispersion', 'OOF predicted-error bins']
    for col, (regime, title) in enumerate(zip(REGIMES, TITLES, strict=True)):
        for j, (measure, label) in enumerate(zip(names, labels, strict=True)):
            sub = assessment[(assessment.regime == regime) & (assessment.measure == measure) & (assessment.subgroup == 'all')]
            grouped = sub.groupby('level').agg(coverage=('composition_coverage', 'mean'), low=('composition_coverage', 'min'), high=('composition_coverage', 'max'), width=('mean_width_eV', 'mean'))
            axes[0, col].errorbar(grouped.index, grouped.coverage, yerr=[grouped.coverage - grouped.low, grouped.high - grouped.coverage], fmt='o-', color=COLOURS[j], capsize=3, label=label)
            axes[1, col].plot(grouped.index, grouped.width, 'o-', color=COLOURS[j], label=label)
        axes[0, col].plot([.75, 1], [.75, 1], '--', color='#555555', lw=1)
        axes[0, col].set(title=title, xlabel='Nominal composition coverage', ylabel='Separate-evaluation empirical coverage', xlim=(.77, .98), ylim=(.65, 1.02))
        axes[1, col].set(xlabel='Nominal composition coverage', ylabel='Mean clipped interval width (eV)', xticks=[.8, .9, .95])
    fig.legend(*axes[-1, -1].get_legend_handles_labels(), loc='outside lower center', ncols=3, frameon=False, fontsize=9)
    fig.suptitle('Q  Development pseudo-calibration — three overlapping splits; reserved test untouched', fontsize=12)
    save(fig, 'Q_conformal_development')
    (dest / 'CAPTIONS.md').write_text(
        '# Milestone 4 scientific figures\n\n'
        'All figures use saved aggregate development outcomes, existing accessible palette, 300-dpi PNG and vector PDF/SVG. '
        'No individual records or protected empirical test outcomes are displayed. Counts identify unique compositions unless labelled pairs.\n\n'
        'L: All four methods evaluated on exactly the same strict-eligible queries per workflow. Generic single neighbour shares robust metric, scaler, one-anchor count and training labels with strict selection; KNN is a secondary historical control. Full/fallback results are in metrics.csv.\n\n'
        'M: The five predetermined strengths, same strict-eligible and full populations. Selected results use eligible composition-balanced development MAE and are selection-optimistic. Lower panels show conditional 2,000-replicate chemical-system bootstrap intervals. Graph dependence sensitivity, improvement/harm fractions and full-pool effects are in paired.csv; no independent-confirmation claim.\n\n'
        'N: Training-only OOF residual differences by sufficiently represented strict substitution type. Smaller differences do not establish predictive benefit. Endpoint models can differ; shared labels/fitting populations, endpoints, systems and components create dependence. No edge-independent significance test or causal substitution trend.\n\n'
        'O: All indicators rank errors of the same fixed single XGBoost. True positive/zero groups are retrospective diagnostics, never uncertainty inputs. Predicted-gap-alone control and within-bin diagnostics test the target-mixture explanation. For true zero labels, base absolute error equals the nonnegative point prediction, making its perfect rank correlation algebraic.\n\n'
        'P: Smaller uncertainty/distance retained first, complete ties included; error-bin ties may limit requested retention. Random bands are 200 subset ranges, not confidence intervals. All methods use identical initial populations and base errors. Actual retained counts/coverages are saved.\n\n'
        'Q: Each development simulation splits systems into pseudo-calibration and disjoint evaluation, with model/scale training separate from both. Points average three overlapping simulations; coverage bars show their minimum/maximum, not inferential confidence intervals. Composition coverage requires all source labels covered. Width includes lower-bound clipping. Reserved calibration constructs quantiles only and contributes no empirical coverage points.\n')
    sources = ['metrics.csv', 'paired.csv', 'residual_structure.csv', 'uncertainty_correlations.csv', 'risk_coverage.csv', 'interval_assessment.csv']
    write_json(dest / 'manifest.json', {'sources': {name: sha256(out / name) for name in sources}, 'code_sha256': sha256(Path(__file__)),
               'partition': 'development', 'record_level_points_shared': False,
               'outputs': {p.name: sha256(p) for p in sorted(dest.iterdir()) if p.name != 'manifest.json'}})


if __name__ == '__main__':
    create(Path.cwd())
