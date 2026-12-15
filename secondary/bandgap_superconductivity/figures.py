"""Aggregate-only cross-property Y/Z/AA/AB figures; no optional result placeholders."""

import json
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from bandgap_atlas.data import audit_rows, load_official, sha256, write_json

COLOURS = ['#0072B2', '#E69F00', '#009E73', '#CC79A7', '#777777', '#56B4E9']
SC_MEASURES = ['fraction_L1', 'robust_RMS', 'predicted_Tc', 'error_scale', 'ensemble_sd']
BG_MEASURES = ['fraction_distance', 'robust_distance', 'predicted_gap_proxy', 'predicted_gap_scale', 'ensemble_sd']
NAMES = ['Fraction L1', 'Robust Magpie distance', 'Predicted property', 'OOF error-bin scale', 'Ensemble SD']


def create(root):
    out = root / 'results/superconductivity'
    if not (out / 'outcome_receipt.json').exists():
        raise ValueError('Protected secondary outcome receipt required')
    dest = out / 'figures'
    dest.mkdir(exist_ok=True)
    old = root / 'results/heldout'
    bg = {name: pd.read_csv(old / (name + '.csv')) for name in ['metrics', 'reliability_correlations', 'risk_coverage', 'selective_comparisons']}
    sc = {name: pd.read_csv(out / (name + '.csv')) for name in ['metrics', 'correlations', 'risk_coverage', 'selective_comparisons']}
    bm = bg['metrics'].query("regime == 'chemical_system' and weighting == 'composition' and subgroup == 'all'").set_index('method')
    sm = sc['metrics'].query("estimand == 'composition_median_label' and subgroup == 'all'").set_index('method')
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False,
                         'pdf.fonttype': 42, 'svg.fonttype': 'none', 'svg.hashsalt': 'bandgap-atlas-m6'})

    def save(fig, name):
        for suffix in ['png', 'pdf', 'svg']:
            metadata = {'CreationDate': None, 'ModDate': None} if suffix == 'pdf' else {'Date': None} if suffix == 'svg' else {}
            path = dest / (name + '.' + suffix)
            fig.savefig(path, dpi=300, metadata=metadata)
            if suffix == 'svg':
                path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines()) + '\n')
        plt.close(fig)

    raw, _ = load_official(root)
    bandgap = audit_rows(raw)
    tc = pd.read_csv(out / 'local/source_audit.csv')
    data = [('Experimental gap', bandgap, 'gap_eV', [0, .25, .75, 1.5, 2.5, 4, 12], 'eV'),
            ('Reported critical temperature', tc, 'Tc_K', [0, 1, 5, 10, 20, 40, 60, 80, 100, 200], 'K')]
    bins, concentration = [], []
    fig, axes = plt.subplots(2, 2, figsize=(11.6, 8), layout='constrained')
    for col, (title, frame, target, edges, unit) in enumerate(data):
        counts, _ = np.histogram(frame[target], bins=edges)
        assert (counts >= 10).all()
        axes[0, col].bar(np.arange(len(counts)), counts / len(frame), color=COLOURS[col])
        axes[0, col].set(xticks=range(len(counts)), xticklabels=[f'{a:g}–{b:g}' for a, b in zip(edges[:-1], edges[1:], strict=True)],
            ylabel='Fraction of source measurements', xlabel=f'Reported target bin ({unit})', title=f'{title}\nall-source descriptive audit; zero mass {(frame[target] == 0).mean():.1%}')
        axes[0, col].tick_params(axis='x', rotation=30)
        bins.extend({'property': title, 'units': unit, 'lower': edges[i], 'upper': edges[i + 1], 'records': int(count)} for i, count in enumerate(counts))
        systems = frame.drop_duplicates('canonical_id').groupby('chemical_system').size().sort_values(ascending=False).to_numpy()
        fraction = np.arange(len(systems) + 1) / len(systems)
        cumulative = np.r_[0, np.cumsum(systems) / systems.sum()]
        q = np.linspace(0, 1, 21)
        curve = np.interp(q, fraction, cumulative)
        axes[1, 1].plot(q, curve, 'o-', ms=3, label=title, color=COLOURS[col])
        concentration.extend({'property': title, 'fraction_largest_systems': float(a), 'fraction_compositions': float(b)} for a, b in zip(q, curve, strict=True))
    axes[1, 1].plot([0, 1], [0, 1], '--', color='#888888', lw=1)
    axes[1, 1].set(xlabel='Fraction of systems, largest first', ylabel='Cumulative fraction of compositions', title='Chemical-system concentration')
    axes[1, 1].legend(frameon=False, fontsize=8)
    audit = json.loads((out / 'audit.json').read_text())
    group_counts = bandgap.groupby('canonical_id').size()
    labels = ['Gap records', 'Gap compositions', 'Tc records', 'Tc compositions']
    values = [len(bandgap), bandgap.canonical_id.nunique(), len(tc), tc.canonical_id.nunique()]
    axes[1, 0].barh(range(4), values, color=[COLOURS[0], COLOURS[0], COLOURS[1], COLOURS[1]])
    axes[1, 0].set(yticks=range(4), yticklabels=labels, xlabel='Count', title=f'Repeated compositions: gap {(group_counts > 1).sum():,}; Tc {audit["repeated_compositions"]:,}')
    for y, count in enumerate(values):
        axes[1, 0].text(count + 180, y, f'{count:,}', va='center', fontsize=9)
    axes[1, 0].set_xlim(0, max(values) * 1.2)
    fig.suptitle('Y  Cross-property dataset characteristics — descriptive source populations', fontsize=12)
    save(fig, 'Y_dataset_characteristics')
    pd.DataFrame(bins).to_csv(out / 'target_histogram_bins.csv', index=False)
    pd.DataFrame(concentration).to_csv(out / 'system_concentration.csv', index=False)

    bg_models = ['fractions_xgboost', 'base_xgboost', 'historical_knn', 'ensemble_mean']
    sc_models = ['fractions_K', 'base_K', 'knn_K', 'ensemble_mean_K']
    model_names = ['Fractions XGBoost', 'Magpie-safe XGBoost', 'Descriptor KNN', 'Ensemble mean']
    fig, axes = plt.subplots(2, 2, figsize=(11.4, 7.8), layout='constrained')
    for col, (values, full, unit, title) in enumerate([(bm.loc[bg_models, 'mae_eV'].to_numpy(), bm.loc['fractions_xgboost', 'mae_eV'], 'eV', 'Band gap: primary heldout; n=921'),
                                                      (sm.loc[sc_models, 'MAE_K'].to_numpy(), sm.loc['fractions_K', 'MAE_K'], 'K', 'Critical temperature: superconductivity; n=3,033')]):
        axes[0, col].barh(range(4), values, color=COLOURS[:4])
        axes[0, col].set(yticks=range(4), yticklabels=model_names, xlabel=f'Composition MAE ({unit})', title=title)
        axes[0, col].invert_yaxis()
        axes[1, col].barh(range(4), values / full, color=COLOURS[:4])
        axes[1, col].axvline(1, color='#555555', linestyle='--')
        axes[1, col].set(yticks=range(4), yticklabels=model_names, xlabel='MAE / same-property fraction-model MAE')
        axes[1, col].invert_yaxis()
    fig.suptitle('Z  Protected prediction — property-specific units and dimensionless representation controls', fontsize=12)
    save(fig, 'Z_cross_property_prediction')

    fig, axes = plt.subplots(2, 2, figsize=(11.8, 8.2), layout='constrained')
    for col, (rho, measures, subgroup, value, title) in enumerate([(bg['reliability_correlations'].query("regime == 'chemical_system'"), BG_MEASURES, 'subgroup', 'spearman', 'Band-gap primary'),
                                                                (sc['correlations'], SC_MEASURES, 'subgroup', 'rho_error', 'Critical temperature')]):
        block = rho[rho[subgroup] == 'all'].set_index('measure').loc[measures]
        axes[0, col].barh(range(5), block[value], color=COLOURS[:5])
        axes[0, col].axvline(0, color='#555555', lw=1)
        axes[0, col].set(yticks=range(5), yticklabels=NAMES, xlabel='Spearman correlation with base absolute error', title=title, xlim=(-1, 1))
        axes[0, col].invert_yaxis()
        for j, measure in enumerate([measures[4], measures[2]]):
            part = rho[rho[subgroup].str.startswith('predicted_bin_') & rho.measure.eq(measure)].sort_values(subgroup)
            axes[1, col].plot(range(len(part)), part[value], 'o-', color=COLOURS[j], label='Ensemble SD' if j == 0 else 'Predicted property')
        axes[1, col].axhline(0, color='#555555', lw=1)
        axes[1, col].set(xticks=range(5), xticklabels=['1', '2', '3', '4', '5'], ylim=(-1, 1), xlabel='Frozen predicted-property bin (low → high)', ylabel='Within-bin error correlation')
        axes[1, col].legend(frameon=False, fontsize=8)
    fig.suptitle('AA  Protected reliability — same base errors, strong predicted-property controls', fontsize=12)
    save(fig, 'AA_cross_property_reliability')

    fig, axes = plt.subplots(2, 2, figsize=(11.8, 8.5), layout='constrained')
    bg_risk = bg['risk_coverage'].query("regime == 'chemical_system' and subgroup == 'all' and policy == 'exact'")
    sc_risk = sc['risk_coverage'].query("subgroup == 'all'")
    for col, (risk, measures, risk_name, full, title) in enumerate([(bg_risk, BG_MEASURES, 'mae_eV', bm.loc['base_xgboost', 'mae_eV'], 'Band gap: primary heldout'),
                                                                (sc_risk, SC_MEASURES, 'MAE_K', sm.loc['base_K', 'MAE_K'], 'Critical temperature: superconductivity')]):
        for j, measure in enumerate(measures):
            part = risk[risk.measure == measure].sort_values('requested_coverage')
            axes[0, col].plot(part.coverage, part[risk_name] / full, 'o-', ms=3, color=COLOURS[j], label=NAMES[j])
        axes[0, col].axhline(1, color='#555555', lw=1, linestyle=':')
        axes[0, col].set(xlabel='Exact-count retained fraction', ylabel='Retained MAE / full-population MAE', title=title)
    left = bg['selective_comparisons'].query("regime == 'chemical_system' and reference == 'predicted_gap_proxy' and subgroup == 'stratified_all'").iloc[0]
    right = sc['selective_comparisons'].query("subgroup == 'stratified_all' and reference in ['predicted_Tc','error_scale']")
    axes[1, 0].errorbar([left.delta_risk_eV], [0], xerr=[[left.delta_risk_eV - left.ci_low_eV], [left.ci_high_eV - left.delta_risk_eV]], fmt='o', capsize=4, color=COLOURS[0])
    axes[1, 0].set(yticks=[0], yticklabels=['vs predicted gap'], ylim=(-.8, .8), xlabel='Stratified SD − reference MAE (eV)', title='Equal retention within frozen predicted-gap bins')
    for i, row in enumerate(right.itertuples()):
        axes[1, 1].errorbar([row.delta_MAE_K], [i], xerr=[[row.delta_MAE_K - row.ci_low_K], [row.ci_high_K - row.delta_MAE_K]], fmt='o', capsize=4, color=COLOURS[i])
    axes[1, 1].set(yticks=range(len(right)), yticklabels=['vs predicted Tc' if x == 'predicted_Tc' else 'vs OOF error scale' for x in right.reference], xlabel='Stratified SD − reference MAE (K)', title='Equal retention within training-OOF Tc bins')
    for ax in axes[1]:
        ax.axvline(0, color='#555555', lw=1)
    fig.legend(*axes[0, 1].get_legend_handles_labels(), loc='outside lower center', ncols=3, frameon=False, fontsize=9)
    fig.suptitle('AB  Protected selective prediction — normalised curves and secondary stratified contrasts', fontsize=12)
    save(fig, 'AB_cross_property_selection')
    (dest / 'CAPTIONS.md').write_text('''# superconductivity figure captions

Y: All-source descriptive target histograms use different, explicitly labelled property units; heights are fractions of measurements, not a common density scale. Every displayed target bin has at least ten records. Counts/multiplicity and system concentration are composition-aware; cumulative curves are aggregated at fixed system-fraction points. These are source characteristics, not protected predictive outcomes.

Z: Frozen primary band-gap and secondary-property point methods on their own protected populations. Upper panels retain eV/K; lower ratios divide by the same-property fraction-model MAE. No absolute-unit cross-property error comparison. The band-gap representation advantage does not reproduce for Tc; paired-model uncertainty is in the saved tables, not inferred from these point bars. Tc primary labels are composition medians.

AA: All scores rank errors of the same frozen single model within each property. Global negative chemical-distance correlations also occur for positive-only Tc labels. Predicted-property controls remain strong. Lower panels use each property's independently frozen bins (fixed eV bins versus training-OOF Tc quantiles), not matched physical ranges; counts and undefined constant-scale correlations are in the tables.

AB: Exact-count curves, fixed20–100% grid and label-independent canonical ties; rejection changes the evaluated population, not the underlying model. Normalised MAE is dimensionless. Primary full-pool half-retention does not establish ensemble superiority over raw predicted gap in heldout or the stronger OOF Tc scale in superconductivity. Lower panels are prespecified secondary stratified50% comparisons, with2,000-replicate conditional system-bootstrap intervals and correct separate units. A bin error scale is constant within its bin, so its within-bin tie rule is canonical identity; continuous predicted-property and fraction/robust/random controls are also retained. These controls partially address mixture, not causality or universal reliability.

No AC figure is generated: the optional Tc analogue experiment failed its preset pre-outcome family-diversity gate. No candidate identities, individual outcomes or placeholders are published. All figures are300dpi PNG and vector PDF/SVG.
''')
    sources = {'heldout_' + name: sha256(old / (name + '.csv')) for name in bg}
    sources.update({'superconductivity_' + name: sha256(out / (name + '.csv')) for name in sc})
    sources.update({'target_histogram_bins.csv': sha256(out / 'target_histogram_bins.csv'), 'system_concentration.csv': sha256(out / 'system_concentration.csv')})
    write_json(dest / 'manifest.json', {'sources_sha256': sources, 'code_sha256': sha256(Path(__file__)),
        'outcome_receipt_sha256': sha256(out / 'outcome_receipt.json'), 'outputs_sha256': {p.name: sha256(p) for p in sorted(dest.iterdir()) if p.name != 'manifest.json'},
        'conditional_analogue_figure_generated': False})


if __name__ == '__main__':
    create(Path.cwd())
