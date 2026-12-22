"""Publication figures for the Version 2 manuscript and research brief (aggregates only).

Every value comes from apps/anisometric/src/data/researchV2.json (committed aggregates built by
build_research_aggregates.py). Run with the isolated paper toolchain:
    .cache/paper-venv/bin/python scripts/build_paper_figures.py
Outputs vector PDF and PNG figures to research/manuscript_v2/figures/.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.ticker import PercentFormatter  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / 'apps/anisometric/src/data/researchV2.json').read_text())
OUT = ROOT / 'research/manuscript_v2/figures'
FONTS = ROOT / '.cache/fonts'
INK, MUTED, LINE, WASH = '#172b3e', '#445967', '#d4dadd', '#e2ebf5'
ACCENT, BASELINE, FRACTIONS = '#3473bf', '#ba522a', '#008564'


def fonts():
    """Convert the application's OFL brand fonts (woff2) to TTF for matplotlib/ReportLab."""
    from fontTools.ttLib import TTFont

    FONTS.mkdir(parents=True, exist_ok=True)
    sources = {
        'Newsreader': ROOT / 'apps/anisometric/public/fonts/newsreader-latin-wght-normal.woff2',
        'Geist': ROOT / 'apps/anisometric/node_modules/@fontsource-variable/geist/files/geist-latin-wght-normal.woff2',
        'GeistMono': ROOT / 'apps/anisometric/node_modules/@fontsource-variable/geist-mono/files/geist-mono-latin-wght-normal.woff2',
    }
    out = {}
    for name, path in sources.items():
        target = FONTS / f'{name}.ttf'
        if not target.exists():
            font = TTFont(path)
            font.flavor = None
            # Fix variable instances at a readable weight for static embedding.
            if 'fvar' in font:
                from fontTools.varLib.instancer import instantiateVariableFont
                font = instantiateVariableFont(font, {'wght': 420 if name != 'Newsreader' else 400})
            font.save(target)
        font_manager.fontManager.addfont(str(target))
        out[name] = font_manager.FontProperties(fname=str(target)).get_name()
    return out


F = fonts()
plt.rcParams.update({'font.family': [F['Geist'], 'DejaVu Sans'], 'font.size': 8.5, 'axes.edgecolor': LINE, 'axes.labelcolor': MUTED, 'xtick.color': MUTED,
                     'ytick.color': MUTED, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.linewidth': 0.8, 'pdf.fonttype': 42,
                     'svg.fonttype': 'none', 'figure.dpi': 200, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.04})
MONO = {'family': F['GeistMono']}
SERIF = {'family': F['Newsreader']}


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f'{name}.pdf', metadata={'CreationDate': None})
    fig.savefig(OUT / f'{name}.png', dpi=300)
    if name in {'fig4_band_gap', 'fig6_intervals'}:
        assets = ROOT / 'docs/assets/figures'
        assets.mkdir(parents=True, exist_ok=True)
        fig.savefig(assets / f'{name}.png', dpi=200, pad_inches=0.18)
    plt.close(fig)


def pick(rows, **match):
    return next(r for r in rows if all(r.get(k) == v for k, v in match.items()))


# ----------------------------------------------------------------- figure 1
def design():
    fig, ax = plt.subplots(figsize=(7.2, 1.76))
    ax.set(xlim=(0, 5), ylim=(0, 1))
    ax.axis('off')
    d = DATA['dataset']
    steps = [
        ('Group', f"{d['band_gap']['records']:,} gap records\n{d['tc']['measurements']:,} Tc records\nKeep each element\nset in one partition."),
        ('Encode', 'Start with 126 stats.\nCompare fractions,\nchemistry terms and\nfiltered descriptors.'),
        ('Explore', 'Stage A\nCompare models on\nthe design pool. Fix\nthe finalists and rules.'),
        ('Confirm', 'Stage B\n5 folds × 3 repeats.\nRefit the baseline on\nthe same partitions.'),
        ('Calibrate', 'Refit for local use.\nSet interval widths on\n920 held-out band-\ngap compositions.'),
    ]
    ax.hlines(.9, .04, 4.95, color=LINE, lw=1)
    for i, (title, body) in enumerate(steps):
        x = i + .04
        ax.scatter(x, .9, s=42, color=ACCENT, zorder=3, edgecolor='white')
        ax.text(x, .68, f'{i + 1:02d}', fontsize=7, color=MUTED, **MONO)
        ax.text(x, .51, title, fontsize=11, color=INK, **SERIF)
        ax.text(x, .42, body, va='top', fontsize=7.1, linespacing=1.4, color=INK)
    save(fig, 'fig1_design')


# ----------------------------------------------------------------- figure 2
def landscapes():
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.05))
    for ax, prop, label, vmax, units in [(axes[0], 'band_gap', 'A    Experimental band gap', 7.0, 'eV'), (axes[1], 'tc', 'B    Critical temperature', 100.0, 'K')]:
        L = DATA['aggregates'][prop]['landscape']
        G = L['grid']
        median = np.full((G, G), np.nan)
        for c in L['cells']:
            assert c['n'] >= DATA['k_min'] and 0 <= c['median'] <= vmax
            median[c['y'], c['x']] = c['median']
        extent = [*L['x_range'], *L['y_range']]
        im = ax.imshow(median, origin='lower', extent=extent, aspect='auto', cmap=matplotlib.colors.LinearSegmentedColormap.from_list('a', [WASH, ACCENT, INK]),
                       vmin=0, vmax=vmax, interpolation='nearest')
        ax.set_title(label, loc='left', fontsize=10, color=INK, fontfamily=F['Newsreader'])
        ax.set_xlabel(f"PC1 ({L['variance_ratio'][0] * 100:.0f}% of variance)", fontsize=8)
        ax.set_ylabel(f"PC2 ({L['variance_ratio'][1] * 100:.0f}%)", fontsize=8)
        ax.tick_params(labelsize=6.5)
        bar = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.02)
        bar.set_label(f'cell median ({units})', fontsize=7)
        bar.ax.tick_params(labelsize=6.5)
        bar.outline.set_visible(False)
    fig.tight_layout()
    save(fig, 'fig2_landscape')


# ----------------------------------------------------------------- figure 3
def ladders():
    a = {p['candidate']: p['mae'] for p in DATA['band_gap_stage_a']['points']}
    t = {p['pipeline']: p['mae'] for p in DATA['tc']['stage_a']}
    sets = [
        ('Band gap (eV)', [('Version 1 method', a['O0']), ('Tuned · D0 statistics', a['lgbm_D0']), ('+ fractions (D1)', a['et_D1']),
                           ('+ chemistry (D2)', a['F1_lgbm_D2']), ('filtered (D3)', a['F1_lgbm_D3']), ('E1a (D3 + D2)', a['E1a_mean'])], {3, 5}),
        ('Critical temperature (K)', [('Version 1 method', t['O0_Tc']), ('Tuned · D0 statistics', t['T_xgb_D0']), ('+ fractions (D1)', t['T_xgb_D1']),
                                      ('+ chemistry (D2)', t['T_lgbm_D2']), ('filtered (D3)', t['T_lgbm_D3']), ('fractions only', t['FR_Tc'])], {2}),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.4))
    for ax, (title, steps, strong) in zip(axes, sets, strict=True):
        labels, values = zip(*steps, strict=True)
        lo, hi = min(values), max(values)
        ax.axvline(values[0], color=MUTED, lw=.9, ls='--')
        for y, value in enumerate(values):
            ax.scatter(value, y, color=ACCENT, marker='D' if y in strong else 'o',
                       facecolors=ACCENT if y in strong else 'white', edgecolors=ACCENT, s=34, zorder=3)
            ax.text(1.04, y, f'{value:.3f}' if 'eV' in title else f'{value:.2f}', va='center',
                    fontsize=7.8, color=INK, transform=ax.get_yaxis_transform(), **MONO)
        ax.set_xlim(lo - .1 * (hi - lo), hi + .12 * (hi - lo))
        ax.set_yticks(range(len(labels)), labels)
        ax.set_ylim(len(labels) - .5, -.5)
        panel(ax, title, 'Design-pool MAE')
    fig.tight_layout(w_pad=2.2)
    save(fig, 'fig3_representation')


def panel(ax, title, xlabel):
    ax.set_title(title, loc='left', fontsize=11, pad=8, color=INK, **SERIF)
    ax.tick_params(labelsize=7.8, length=0, pad=5)
    ax.spines[['bottom', 'left']].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis='x', color=LINE, lw=.55)
    ax.set_xlabel(xlabel, fontsize=8, labelpad=5)


def paired(ax, labels, rows, legend, offsets=None):
    y = np.arange(len(labels))
    ax.set_yticks(y, labels)
    ax.set_ylim(len(labels) - .5, -.5)
    ax.hlines(y, np.min(rows, axis=0), np.max(rows, axis=0), color=LINE, lw=2.3)
    for j, (values, label, color, shape) in enumerate(zip(rows, legend, (BASELINE, ACCENT, FRACTIONS), ('s', 'o', 'D'), strict=False)):
        ax.scatter(values, y + (offsets[j] if offsets else 0), color=color, marker=shape,
                   edgecolors='white', lw=.65, s=42, zorder=3, label=label)
    ax.legend(frameon=False, fontsize=7.8, ncols=len(rows), labelcolor=INK,
              loc='lower left', bbox_to_anchor=(0, 1.012), borderaxespad=0, handletextpad=.25, columnspacing=1)


# ----------------------------------------------------------------- figure 4
POP = [('all', 'All'), ('reported_positive', 'Reported positive'), ('reported_zero', 'Reported zero'), ('O0_predicted_window_fixed', 'Screening window'),
       ('reported_gt3', 'Wide gap > 3 eV'), ('tag_oxide', 'Oxides'), ('tag_halide', 'Halides'), ('tag_chalcogenide', 'Chalcogenides'),
       ('tag_pnictide', 'Pnictides'), ('n_elements_4plus', 'Quaternary +'), ('farthest_distance_tertile', 'Farthest-distance third')]


def band_gap_results():
    pts = DATA['band_gap_stage_b']['points']
    fig = plt.figure(figsize=(7.2, 3.42))
    ax = fig.add_axes([.21, .15, .42, .74])
    rows = [[pick(pts, candidate=model, population=key)['mae'] for key, _ in POP] for model in ('O0', 'E1a_mean')]
    paired(ax, [label for _, label in POP], rows, ['Baseline refit', 'E1a ensemble'])
    panel(ax, '', 'Composition-balanced MAE (eV)')
    ax.set_xlim(0, 1.45)
    for i, (old, new) in enumerate(zip(*rows, strict=True)):
        ax.text(1.02, i, f'{new / old - 1:+.0%}', transform=ax.get_yaxis_transform(), va='center', fontsize=7.5, color=INK, **MONO)
    ax2 = fig.add_axes([.765, .15, .22, .74])
    units = sorted(DATA['band_gap_stage_b']['units'], key=lambda u: (u['repeat'], u['fold']))
    deltas = [u['delta']['E1a_mean'] for u in units]
    assert len(deltas) == 15
    y = np.arange(15)
    ax2.axhspan(4.5, 9.5, color=WASH, alpha=.6)
    ax2.axvline(0, color=MUTED, lw=1)
    ax2.hlines(y, deltas, 0, color=ACCENT, lw=1.1)
    ax2.scatter(deltas, y, s=27, color=ACCENT, zorder=3)
    ax2.set_yticks([2, 7, 12], ['R1', 'R2', 'R3'])
    ax2.set_ylim(14.5, -.5)
    ax2.set_xticks([-.12, -.08, -.04, 0])
    panel(ax2, f'{sum(d < 0 for d in deltas)} of 15 improve', 'E1a − baseline (eV)')
    save(fig, 'fig4_band_gap')


# ----------------------------------------------------------------- figure 5
def tc_results():
    pts = DATA['tc']['points']
    pops = [('all', 'All'), ('Tc_0-10', '0–10 K'), ('Tc_10-30', '10–30 K'), ('Tc_30-60', '30–60 K'), ('Tc_60-100', '60–100 K'), ('Tc_>=100', '≥ 100 K'),
            ('family_Cu_and_O', 'Cuprates'), ('family_Fe_and_pnictogen_or_chalcogen', 'Iron-based'), ('family_other', 'Other')]
    fig, ax = plt.subplots(figsize=(7.2, 3.5))
    rows = [[pick(pts, pipeline=model, population=key)['mae'] for key, _ in pops]
            for model in ('O0_Tc', 'T_lgbm_D3', 'FR_Tc')]
    paired(ax, [label for _, label in pops], rows, ['Baseline refit', 'LightGBM-D3', 'Fractions only'], [-.23, 0, .23])
    panel(ax, '', 'Composition-median MAE (K)')
    ax.set_xlim(left=0)
    for edge in (.5, 5.5):
        ax.axhline(edge, color=LINE, lw=.75)
    fig.tight_layout()
    save(fig, 'fig5_tc')


def intervals():
    rows = DATA['band_gap_stage_b']['intervals']
    pops = [('all', 'All'), ('reported_positive', 'Positive'), ('reported_zero', 'Zero'),
            ('O0_predicted_window_fixed', 'Window'), ('reported_gt3', '> 3 eV')]
    models = [('O0', 'U0_constant'), ('E1a_mean', 'U4_mondrian_zero')]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.59))
    for ax, field, title in zip(axes, ('mean_width', 'coverage'), ('Mean interval width (eV)', 'Observed coverage'), strict=True):
        values = [[pick(rows, base=base, method=method, level=.9, population=p)[field] for p, _ in pops]
                  for base, method in models]
        paired(ax, [label for _, label in pops], values, ['Baseline', 'E1a-U4'], [-.1, .1])
        panel(ax, '', title)
    axes[0].set_xlim(0, 2.75)
    axes[1].set_xlim(.53, 1.025)
    axes[1].axvline(.9, color=INK, lw=1, ls='--')
    axes[1].xaxis.set_major_formatter(PercentFormatter(1))
    fig.tight_layout(w_pad=2.4)
    save(fig, 'fig6_intervals')


def holdouts():
    rows = DATA['band_gap_stage_b']['secondary']
    elements = ['O', 'S', 'Se', 'Cu', 'Ga']
    def held(element, candidate):
        return pick(rows, analysis=f'element_holdout_{element}', candidate=candidate)
    labels = [f"{e}   n = {held(e, 'O0')['compositions']:.0f}" for e in elements]
    values = [[held(e, model)['cb_mae'] for e in elements] for model in ('O0', 'E1a_mean')]
    fig, ax = plt.subplots(figsize=(7.2, 2.36))
    paired(ax, labels, values, ['Baseline refit', 'E1a ensemble'], [-.10, .10])
    panel(ax, '', 'Composition-balanced MAE after removing each element from training (eV)')
    ax.set_xlim(0, 1.62)
    for i, (old, new) in enumerate(zip(*values, strict=True)):
        ax.text(1.02, i, f'{new - old:+.3f}', transform=ax.get_yaxis_transform(), va='center', color=INK, **MONO)
    fig.tight_layout()
    save(fig, 'fig8_holdouts')


# ----------------------------------------------------------------- figure 7
def screening():
    rows = [r for r in DATA['band_gap_stage_b']['screening'] if r['window'] == 'primary' and r['K'] == 50]
    order = [('O0', 'Version 1 method'), ('E1b_stack', 'Stacked ensemble'), ('F1_lgbm_D2', 'LightGBM-D2'), ('F1_lgbm_D3', 'LightGBM-D3'),
             ('E1a_mean', 'E1a'), ('A1_E1a_mean', 'E1a + analogue'), ('Z1_lgbm_D0', 'Hurdle')]
    fig, ax = plt.subplots(figsize=(3.5, 2.3))
    for i, (key, _label) in enumerate(order[::-1]):
        r = pick(rows, candidate=key)
        color = ACCENT
        ax.plot([r['precision_min'], r['precision_max']], [i, i], color=LINE, lw=2)
        ax.scatter(r['precision'], i, s=36, color=color, zorder=3)
    ax.axvline(rows[0]['random_expected_hits'] / 50, color=MUTED, lw=0.8, ls='--')
    ax.set_yticks(range(len(order)), [o[1] for o in order[::-1]], fontsize=7)
    ax.set_xlim(0, 1)
    panel(ax, '', 'Precision at 50 · 0.8–2.5 eV')
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.tick_params(axis='x', labelsize=6.8)
    save(fig, 'fig7_screening')


if __name__ == '__main__':
    for build in (design, landscapes, ladders, band_gap_results, tc_results, intervals, screening, holdouts):
        build()
    print('figures:', sorted(p.name for p in OUT.glob('*.pdf')))
