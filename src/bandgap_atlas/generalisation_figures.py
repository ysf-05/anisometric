"""Figures F–K from saved aggregate outputs; no individual records displayed."""

from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .baseline_figures import COLOURS, REGIMES, TITLES
from .data import sha256, write_json
from .generalisation import verify

MEASURES = ['fraction_l1_k1', 'fraction_l1_k5', 'magpie_standard_k1',
            'magpie_standard_k5', 'magpie_robust_k1', 'magpie_robust_k5']
MEASURE_LABELS = ['Fraction L1: nearest', 'Fraction L1: mean 5', 'Magpie SD: nearest',
                  'Magpie SD: mean 5', 'Magpie robust: nearest', 'Magpie robust: mean 5']


def create_figures(root):
    out = root / 'results/generalisation'
    verify(root, out)
    dest = out / 'figures'
    dest.mkdir(exist_ok=True)
    m = pd.read_csv(out / 'metrics.csv')
    m = m[(m.subgroup == 'all') & (m.weighting == 'record')].set_index('experiment')
    p = pd.read_csv(out / 'paired.csv')
    p = p[(p.subgroup == 'all') & (p.weighting == 'record')]
    d = pd.read_csv(out / 'distance_quantiles.csv')
    rho = pd.read_csv(out / 'distance_correlations.csv')
    r = pd.read_csv(out / 'risk_coverage.csv')
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'axes.spines.top': False, 'axes.spines.right': False,
                         'pdf.fonttype': 42, 'svg.fonttype': 'none', 'svg.hashsalt': 'bandgap-atlas-m3'})

    def save(fig, name):
        for ext in ('png', 'pdf', 'svg'):
            meta = {'CreationDate': None, 'ModDate': None} if ext == 'pdf' else {'Date': None} if ext == 'svg' else {}
            path = dest / f'{name}.{ext}'
            fig.savefig(path, dpi=300, metadata=meta)
            if ext == 'svg':
                path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines()) + '\n')
        plt.close(fig)

    def delta(reference, comparison):
        row = p[(p.reference == reference) & (p.comparison == comparison)].iloc[0]
        return row.delta_mae_eV, row.delta_mae_eV - row.ci_low_eV, row.ci_high_eV - row.delta_mae_eV

    names = ['without_electronic', 'without_electronegativity', 'without_atomic_size', 'without_periodic',
             'without_other', 'without_valence', 'without_magnetic_moment']
    labels = ['All electronic (66)', 'Electronegativity (6)', 'Atomic size (12)', 'Periodic (24)',
              'Miscellaneous (18)', 'Valence only (60)*', 'Magnetic moment (6)*']
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 5.2), layout='constrained')
    for ax, regime, title in zip(axes, REGIMES, TITLES, strict=True):
        ref = f'{regime}__ablation__magpie_safe'
        values = np.asarray([delta(ref, f'{regime}__ablation__{name}') for name in names])
        ax.errorbar(values[:, 0], np.arange(len(names)), xerr=values[:, 1:].T, fmt='o', color=COLOURS[0], capsize=3)
        ax.axvline(0, color='#666666', lw=1)
        ax.set(yticks=np.arange(len(names)), yticklabels=labels, xlabel='Ablated − full MAE (eV)', title=f'{title}\nn={int(m.loc[ref, "records"])}; full MAE={m.loc[ref, "mae_eV"]:.3f} eV')
        ax.invert_yaxis()
        ax.grid(axis='x', alpha=.15)
    fig.suptitle('F  Chemical descriptor ablation — fixed XGBoost; development', fontsize=13)
    fig.supxlabel('95% paired chemical-system bootstrap intervals; *supplementary electronic decomposition', fontsize=9)
    save(fig, 'F_descriptor_ablation')

    conditions = ['familiar', 'unfamiliar', 'control_20261129', 'control_20261130', 'control_20261131']
    prefix = 'random_composition__system__'
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 5.0), layout='constrained')
    mm = m.loc[[prefix + c for c in conditions]]
    axes[0].bar(np.arange(5), mm.mae_eV, color=[COLOURS[0], COLOURS[1], *([COLOURS[2]] * 3)])
    axes[0].set(xticks=np.arange(5), xticklabels=['Familiar', 'Unfamiliar', 'Control 1', 'Control 2', 'Control 3'], ylabel='Development MAE (eV)', title=f'Identical {int(mm.records.iloc[0])} records / {int(mm.systems.iloc[0])} systems')
    axes[0].tick_params(axis='x', rotation=30)
    values = np.asarray([delta(prefix + 'familiar', prefix + c) for c in conditions[1:]])
    axes[1].errorbar(values[:, 0], np.arange(4), xerr=values[:, 1:].T, fmt='o', color=COLOURS[0], capsize=3)
    axes[1].axvline(0, color='#666666', lw=1)
    axes[1].set(yticks=np.arange(4), yticklabels=['Unfamiliar', 'Control 1', 'Control 2', 'Control 3'], xlabel='MAE change versus familiar (eV)', title='Paired 95% system-block intervals')
    axes[1].invert_yaxis()
    fig.suptitle('G  Controlled chemical-system familiarity — XGBoost / Magpie-safe; development', fontsize=12)
    save(fig, 'G_controlled_generalisation')

    elements = ['O', 'S', 'Se', 'Cu', 'Ga']
    fig, axes = plt.subplots(1, 2, figsize=(10.6, 5.0), layout='constrained')
    for ax, regime, title in zip(axes, REGIMES, TITLES, strict=True):
        for j, (rep, label) in enumerate([('fractions', 'Elemental fractions'), ('magpie_safe', 'Magpie-safe')]):
            values = np.asarray([delta(f'{regime}__element_{el}__{rep}__inclusive', f'{regime}__element_{el}__{rep}__excluded') for el in elements])
            y = np.arange(5) + (j - .5) * .22
            ax.errorbar(values[:, 0], y, xerr=values[:, 1:].T, fmt='o', color=COLOURS[j], label=label, capsize=3)
        for i, el in enumerate(elements):
            n = int(m.loc[f'{regime}__element_{el}__magpie_safe__excluded', 'records'])
            ax.annotate(f'n={n}', (.97, i), xycoords=('axes fraction', 'data'), ha='right', va='center', fontsize=8)
        ax.axvline(0, color='#666666', lw=1)
        ax.set(yticks=np.arange(5), yticklabels=elements, xlabel='Element-excluded − inclusive MAE (eV)', title=title)
        ax.invert_yaxis()
    fig.legend(*axes[-1].get_legend_handles_labels(), loc='outside lower center', ncols=2, frameon=False, fontsize=9)
    fig.suptitle('H  Elemental extrapolation penalties — fixed XGBoost; development', fontsize=13)
    save(fig, 'H_elemental_extrapolation')

    fig, axes = plt.subplots(1, 2, figsize=(11.4, 5.4), layout='constrained')
    for ax, regime, title in zip(axes, REGIMES, TITLES, strict=True):
        ref = f'{regime}__ablation__magpie_safe'
        for i, measure in enumerate(MEASURES):
            sub = d[(d.experiment == ref) & (d.measure == measure)].sort_values('quantile')
            corr = rho[(rho.experiment == ref) & (rho.measure == measure) & (rho.subgroup == 'all')].iloc[0]
            ax.plot(sub['quantile'], sub.mae_eV, marker='o' if i % 2 == 0 else 's', color=COLOURS[i // 2], linestyle='-' if i % 2 == 0 else '--', label=f'{MEASURE_LABELS[i]} (ρ={corr.spearman:.2f})')
        ax.set(xticks=range(1, 6), xlabel='Increasing chemical-distance quintile', ylabel='Composition-balanced MAE (eV)', title=title)
        ax.legend(frameon=False, fontsize=7.5, loc='upper left')
        # Counts and error-tail values for a single clearly identified measure, shared aggregate only.
        sub = d[(d.experiment == ref) & (d.measure == 'magpie_robust_k5')]
        for row in sub.itertuples():
            ax.annotate(f'n={row.compositions}', (row.quantile, row.mae_eV), xytext=(0, -13), textcoords='offset points', fontsize=7, ha='center', color=COLOURS[2])
            ax.plot([row.quantile, row.quantile], [row.median_ae_eV, row.p90_ae_eV], color=COLOURS[2], alpha=.28, lw=3)
    fig.suptitle('I  Applicability indicators — XGBoost / Magpie-safe; development', fontsize=13)
    fig.supxlabel('Green vertical spans: median–90th percentile absolute error for robust mean-5 distance; n=unique compositions', fontsize=8)
    save(fig, 'I_applicability_domain')

    fig, axes = plt.subplots(1, 2, figsize=(11.2, 5.2), layout='constrained')
    for ax, regime, title in zip(axes, REGIMES, TITLES, strict=True):
        ref = f'{regime}__ablation__magpie_safe'
        for i, measure in enumerate(MEASURES):
            sub = r[(r.experiment == ref) & (r.measure == measure)]
            ax.plot(sub.coverage, sub.mae_eV, marker='o' if i % 2 == 0 else 's', ms=3, color=COLOURS[i // 2], linestyle='-' if i % 2 == 0 else '--', label=MEASURE_LABELS[i])
        random = r[(r.experiment == ref) & (r.measure == 'magpie_robust_k5')]
        ax.fill_between(random.coverage, random.random_low_eV, random.random_high_eV, color='#999999', alpha=.2, label='Random: 95% subset range')
        ax.plot(random.coverage, random.random_mean_eV, ':', color='#555555')
        ax.set(xlabel='Retained unique-composition coverage', ylabel='Composition-balanced MAE (eV)', title=title, xlim=(.18, 1.02))
    fig.legend(*axes[-1].get_legend_handles_labels(), loc='outside lower center', ncols=3, frameon=False, fontsize=8)
    fig.suptitle('J  Risk–coverage — retain the chemically closest predictions; development', fontsize=13)
    save(fig, 'J_risk_coverage')

    fig, axes = plt.subplots(2, 2, figsize=(11.2, 7.5), layout='constrained')
    for col, (regime, title) in enumerate(zip(REGIMES, TITLES, strict=True)):
        exps = [f'{regime}__ridge__original', f'{regime}__ridge__support_floor', f'{regime}__ablation__magpie_safe']
        mm = m.loc[exps]
        ax = axes[0, col]
        ax.bar(np.arange(3) - .18, mm.mae_eV, width=.35, color=COLOURS[0], label='MAE')
        ax.bar(np.arange(3) + .18, mm.rmse_eV, width=.35, color=COLOURS[1], label='RMSE')
        ax.set(xticks=range(3), xticklabels=['Original Ridge', 'Support-floor Ridge', 'XGBoost / Magpie'], ylabel='Error (eV; linear ≤1, log >1)', title=title)
        ax.tick_params(axis='x', rotation=15)
        ax.set_yscale('symlog', linthresh=1)
        ax.set_ylim(0, 260)
        ax.set_yticks([0, .5, 1, 5, 25, 125, 250], ['0', '0.5', '1', '5', '25', '125', '250'])
        ax.legend(frameon=False)
        ax = axes[1, col]
        for j, exp in enumerate(exps):
            row = m.loc[exp]
            ax.plot(range(4), row[['p90_ae_eV', 'p95_ae_eV', 'p99_ae_eV', 'max_ae_eV']].to_numpy(float), 'o-', color=COLOURS[j], label=['Original Ridge', 'Support-floor Ridge', 'XGBoost'][j])
        ax.set(xticks=range(4), xticklabels=['90th', '95th', '99th', 'Maximum'], ylabel='Absolute error (eV; log scale)', xlabel='Record-level error-tail statistic')
        ax.set_yscale('log')
        ax.legend(frameon=False, fontsize=8)
    fig.suptitle('K  Ridge robustness — near-constant training scales amplify extrapolation; development', fontsize=12)
    save(fig, 'K_ridge_robustness')
    (dest / 'CAPTIONS.md').write_text(
        '# generalisation development figures\n\n'
        'Exploratory fixed-model comparisons on unlocked development populations; no protected predictive outcomes. '
        'PNG at 300 dpi plus vector PDF/SVG. All values come from saved aggregates, with source hashes in manifest.json. '
        'Intervals use 2,000 paired chemical-system bootstrap replicates, seed 20261203; they condition on fitted models and evaluated populations. '
        'They do not include training/selection uncertainty or correction for repeated comparisons. Figures use no record-level scatter.\n\n'
        'F: Remove all six statistics of each category; positive change means worse MAE. Electronic decomposition is supplementary and overlaps the combined electronic removal. '
        'Feature dimensions appear in labels. Fractions/combined and all subgroup/relative effects appear in numerical tables.\n\n'
        'G: Exactly the same seen-system random-development queries across all conditions. Collective removal of their systems is compared with three canonical-size-matched removals '
        'that preserve same-system support. Controls do not match all chemical or target covariates. Left: full MAE; right: paired change from familiar.\n\n'
        'H: Identical held-element queries across inclusive/excluded fits. Positive penalty means worse MAE after removal. '
        'Parameters were previously selected with element-inclusive development information. Counts label records; size controls and full metrics are in tables.\n\n'
        'I: All six candidate measures, composition-balanced errors by tie-preserving distance quintile. '
        'ρ is composition-level Spearman correlation with absolute error; no p-values. Green spans are error distributions (median to 90th percentile), not confidence intervals. '
        'Counts refer to robust mean-5 quintiles and can differ for other measures; all per-measure counts and 95th percentiles are saved. SD and robust scalings use the explicit training-only floor.\n\n'
        'J: Distance-selected risk against actual retained composition coverage, preserving complete ties and all conflicting measurements. '
        'Gray bands describe 200 random unique-composition subsets for robust mean-5 retained counts; they are random-rejection variation, not confidence intervals. '
        'Indicators do not represent calibrated probabilities or intervals.\n\n'
        'K: Original combined Ridge, post-discovery support-floor combined Ridge, and the principal XGBoost/Magpie-safe reference. '
        'Original failure is preserved. Upper panels show MAE/RMSE on labelled mixed scales; lower panels show aggregate tail errors on log scales. '
        'The fixed training-only scale floor prevents extremely small denominators without feature deletion or upper prediction clipping.\n')
    write_json(dest / 'manifest.json', {'sources': {name: sha256(out / name) for name in ['metrics.csv', 'paired.csv', 'distance_quantiles.csv', 'distance_correlations.csv', 'risk_coverage.csv']},
               'code_sha256': sha256(Path(__file__)), 'partition': 'development', 'record_level_points_shared': False,
               'outputs': {p.name: sha256(p) for p in sorted(dest.iterdir()) if p.name != 'manifest.json'}})


if __name__ == '__main__':
    create_figures(Path.cwd())
