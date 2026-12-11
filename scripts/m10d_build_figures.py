"""M10D figures for the Version 2 manuscript and research brief (aggregates only).

Every value comes from apps/anisometric/src/data/researchV2.json (committed aggregates built by
m10d_build_research_aggregates.py). Run with the isolated paper toolchain:
    .cache/paper-venv/bin/python scripts/m10d_build_figures.py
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
from matplotlib.patches import FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / 'apps/anisometric/src/data/researchV2.json').read_text())
OUT = ROOT / 'research/manuscript_v2/figures'
FONTS = ROOT / '.cache/fonts'
INK, ACCENT, MUTED, WARN, LINE, PAPER, WASH = '#172b3e', '#275e9d', '#586774', '#8a6424', '#d4dadd', '#f4f3ef', '#e2ebf5'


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
    fig.savefig(OUT / f'{name}.pdf')
    fig.savefig(OUT / f'{name}.png', dpi=300)
    plt.close(fig)


def pick(rows, **match):
    return next(r for r in rows if all(r.get(k) == v for k, v in match.items()))


# ----------------------------------------------------------------- figure 1
def design():
    fig, ax = plt.subplots(figsize=(7.2, 2.7))
    ax.set_xlim(0, 101.5)
    ax.set_ylim(0, 34)
    ax.axis('off')
    d = DATA['dataset']
    boxes = [
        ('01', 'Data', [f"{d['band_gap']['records']:,} band gaps", f"{d['tc']['measurements']:,} Tc values", 'canonical', 'compositions; whole', 'systems kept together']),
        ('02', 'Representation', ['D0  126 Magpie stats', 'D1  + 118 fractions', 'D2  D0 + 30', '      chemistry terms', 'D3  D2, filtered']),
        ('03', 'Stage A', ['design pool;', 'exploratory search', 'over families and', 'representations;', 'finalists frozen']),
        ('04', 'Stage B', ['5 system folds × 3', 'repeats; Version 1', 'method refit on the', 'same data; paired', 'system bootstrap']),
        ('05', 'Serving', ['refit on fit +', 'selection; U4 on', '920 held-out', 'compositions; hash-', 'verified, exact parity']),
    ]
    width, gap = 17.6, 2.9
    for i, (num, title, lines) in enumerate(boxes):
        x = 0.5 + i * (width + gap)
        ax.add_patch(FancyBboxPatch((x, 1.5), width, 30, boxstyle='round,pad=0,rounding_size=1.1', fc='white', ec=LINE, lw=0.8))
        ax.text(x + 1.3, 28.2, num, fontsize=6.6, color=MUTED, fontfamily=F['GeistMono'])
        ax.text(x + 1.3, 24.6, title, fontsize=8.6, color=ACCENT, fontweight='bold')
        for k, line in enumerate(lines):
            ax.text(x + 1.3, 20.2 - k * 3.6, line, fontsize=6.2, color=INK)
        if i < len(boxes) - 1:
            ax.annotate('', xy=(x + width + gap - 0.3, 16.5), xytext=(x + width + 0.3, 16.5), arrowprops=dict(arrowstyle='->', color=MUTED, lw=0.8))
    save(fig, 'fig1_design')


# ----------------------------------------------------------------- figure 2
def landscapes():
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.05))
    for ax, prop, label, vmax, units in [(axes[0], 'band_gap', 'Band gaps', 4.0, 'eV'), (axes[1], 'tc', 'Superconductors', 90.0, 'K')]:
        L = DATA['aggregates'][prop]['landscape']
        G = L['grid']
        density = np.full((G, G), np.nan)
        median = np.full((G, G), np.nan)
        for c in L['cells']:
            density[c['y'], c['x']] = c['n']
            median[c['y'], c['x']] = c['median']
        extent = [*L['x_range'], *L['y_range']]
        im = ax.imshow(median, origin='lower', extent=extent, aspect='auto', cmap=matplotlib.colors.LinearSegmentedColormap.from_list('a', [WASH, ACCENT, INK]),
                       vmin=0, vmax=vmax, interpolation='nearest')
        ax.set_title(label, loc='left', fontsize=10, color=INK, fontfamily=F['Newsreader'])
        ax.set_xlabel(f"PC1 ({L['variance_ratio'][0] * 100:.0f}% of variance)", fontsize=7.5)
        ax.set_ylabel(f"PC2 ({L['variance_ratio'][1] * 100:.0f}%)", fontsize=7.5)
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
        labels = [s[0] for s in steps][::-1]
        values = [s[1] for s in steps][::-1]
        base = steps[0][1]
        colors = [ACCENT if (len(steps) - 1 - i) in strong else '#b9c7d6' for i in range(len(steps))]
        ax.barh(labels, values, color=colors, height=0.55)
        lo = min(values) * 0.95
        ax.set_xlim(lo, base * 1.02)
        for y, v in enumerate(values):
            ax.text(v + (base - lo) * 0.01, y, f'{v:.3f}' if 'eV' in title else f'{v:.2f}', va='center', fontsize=6.8, color=INK, fontfamily=F['GeistMono'])
        ax.set_title(title, loc='left', fontsize=10, color=INK, fontfamily=F['Newsreader'])
        ax.tick_params(labelsize=7)
        ax.set_xlabel('design-pool MAE (exploratory)', fontsize=7)
    fig.tight_layout()
    save(fig, 'fig3_representation')


# ----------------------------------------------------------------- figure 4
POP = [('all', 'All'), ('reported_positive', 'Reported positive'), ('reported_zero', 'Reported zero'), ('O0_predicted_window_fixed', 'Screening window'),
       ('reported_gt3', 'Wide gap > 3 eV'), ('tag_oxide', 'Oxides'), ('tag_halide', 'Halides'), ('tag_chalcogenide', 'Chalcogenides'),
       ('tag_pnictide', 'Pnictides'), ('n_elements_4plus', 'Quaternary +'), ('farthest_distance_tertile', 'Farthest-distance third')]


def band_gap_results():
    pts = DATA['band_gap_stage_b']['points']
    fig = plt.figure(figsize=(7.2, 3.3))
    ax = fig.add_axes([0.2, 0.12, 0.47, 0.82])
    for i, (key, _label) in enumerate(POP[::-1]):
        o, e = pick(pts, candidate='O0', population=key), pick(pts, candidate='E1a_mean', population=key)
        ax.plot([o['mae'], e['mae']], [i, i], color=LINE, lw=2.2, solid_capstyle='round', zorder=1)
        ax.scatter(o['mae'], i, s=26, color=MUTED, zorder=2)
        ax.scatter(e['mae'], i, s=34, color=ACCENT, zorder=3)
        ax.text(max(o['mae'], e['mae']) + 0.03, i, f"{(e['mae'] - o['mae']) / o['mae'] * 100:+.0f}%", va='center', fontsize=6.6, color=ACCENT,
                fontfamily=F['GeistMono'])
    ax.set_yticks(range(len(POP)), [p[1] for p in POP[::-1]], fontsize=7.4)
    ax.set_xlabel('composition-balanced MAE (eV)', fontsize=7.4)
    ax.tick_params(axis='x', labelsize=7)
    ax.scatter([], [], color=MUTED, s=20, label='Version 1 method (refit)')
    ax.scatter([], [], color=ACCENT, s=26, label='E1a (Version 2 procedure)')
    ax.legend(frameon=False, fontsize=6.8, loc='lower right')
    ax2 = fig.add_axes([0.76, 0.18, 0.22, 0.7])
    units = DATA['band_gap_stage_b']['units']
    deltas = [u['delta']['E1a_mean'] for u in units]
    ax2.scatter(deltas, np.arange(len(deltas)), s=14, color=ACCENT)
    ax2.axvline(0, color=MUTED, lw=0.7, ls='--')
    ax2.set_yticks([])
    ax2.set_xlabel('E1a − Version 1 (eV)', fontsize=7)
    ax2.tick_params(labelsize=6.5)
    ax2.set_title(f"{sum(d < 0 for d in deltas)} of {len(deltas)} units improve", loc='left', fontsize=7.6, color=INK)
    save(fig, 'fig4_band_gap')


# ----------------------------------------------------------------- figure 5
def tc_results():
    pts = DATA['tc']['points']
    pops = [('all', 'All'), ('Tc_0-10', '0–10 K'), ('Tc_10-30', '10–30 K'), ('Tc_30-60', '30–60 K'), ('Tc_60-100', '60–100 K'), ('Tc_>=100', '≥ 100 K'),
            ('family_Cu_and_O', 'Cuprates'), ('family_Fe_and_pnictogen_or_chalcogen', 'Iron-based'), ('family_other', 'Other')]
    fig, ax = plt.subplots(figsize=(7.2, 2.5))
    width = 0.26
    for j, (pipe, label, color) in enumerate([('O0_Tc', 'Version 1 method', '#aebbc8'), ('FR_Tc', 'Fractions only', WARN), ('T_lgbm_D3', 'LightGBM-D3 (Version 2)', ACCENT)]):
        vals = [pick(pts, pipeline=pipe, population=p)['mae'] for p, _ in pops]
        ax.bar(np.arange(len(pops)) + (j - 1) * width, vals, width=width * 0.92, color=color, label=label)
    ax.set_xticks(range(len(pops)), [p[1] for p in pops], fontsize=7.2)
    ax.set_ylabel('composition-median MAE (K)', fontsize=7.4)
    ax.tick_params(axis='y', labelsize=7)
    ax.set_ylim(0, 30)
    ax.legend(frameon=False, fontsize=6.8, ncols=3, loc='upper left')
    save(fig, 'fig5_tc')


# ----------------------------------------------------------------- figure 6
def intervals():
    rows = DATA['band_gap_stage_b']['intervals']
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.8), gridspec_kw={'width_ratios': [1.25, 1]})
    ax = axes[0]
    style = {('O0', 'U0_constant'): ('Version 1 · constant', '#aebbc8', 'o'), ('E1a_mean', 'U0_constant'): ('E1a · constant', '#8fa7c0', 's'),
             ('E1a_mean', 'U2_learned_scale'): ('E1a · learned scale', '#6f8fb0', 'D'), ('E1a_mean', 'U4_mondrian_zero'): ('E1a-U4 (Version 2)', ACCENT, 'o')}
    for (base, method), (label, color, marker) in style.items():
        pts = sorted([r for r in rows if r['base'] == base and r['method'] == method and r['population'] == 'all'], key=lambda r: r['level'])
        ax.plot([p['mean_width'] for p in pts], [p['coverage'] for p in pts], marker=marker, color=color, lw=1.6 if 'U4' in method else 1, ms=4.5, label=label)
    for level in (0.8, 0.9, 0.95):
        ax.axhline(level, color=LINE, lw=0.7, ls=':')
    ax.set_xlabel('mean interval width (eV)', fontsize=7.4)
    ax.set_ylabel('observed coverage (all)', fontsize=7.4)
    ax.tick_params(labelsize=7)
    ax.legend(frameon=False, fontsize=6.5, loc='lower right')
    ax.set_title('Coverage against width, three nominal levels', loc='left', fontsize=9, color=INK, fontfamily=F['Newsreader'])
    ax = axes[1]
    pops = [('all', 'All'), ('reported_positive', 'Positive'), ('reported_zero', 'Zero'), ('O0_predicted_window_fixed', 'Window'), ('reported_gt3', '> 3 eV')]
    v1 = [pick(rows, base='O0', method='U0_constant', level=0.9, population=p)['coverage'] for p, _ in pops]
    v2 = [pick(rows, base='E1a_mean', method='U4_mondrian_zero', level=0.9, population=p)['coverage'] for p, _ in pops]
    x = np.arange(len(pops))
    ax.bar(x - 0.18, v1, width=0.34, color='#aebbc8', label='Version 1')
    ax.bar(x + 0.18, v2, width=0.34, color=ACCENT, label='E1a-U4')
    ax.axhline(0.9, color=WARN, lw=0.8, ls='--')
    ax.set_ylim(0.5, 1.0)
    ax.set_xticks(x, [p[1] for p in pops], fontsize=7.2)
    ax.tick_params(axis='y', labelsize=7)
    ax.set_title('Nominal 90% coverage by population', loc='left', fontsize=9, color=INK, fontfamily=F['Newsreader'])
    ax.legend(frameon=False, fontsize=6.5, loc='upper center', bbox_to_anchor=(0.5, -0.12), ncols=2)
    fig.tight_layout()
    save(fig, 'fig6_intervals')


# ----------------------------------------------------------------- figure 7
def screening():
    rows = [r for r in DATA['band_gap_stage_b']['screening'] if r['window'] == 'primary' and r['K'] == 50]
    order = [('O0', 'Version 1 method'), ('E1b_stack', 'Stacked ensemble'), ('F1_lgbm_D2', 'LightGBM-D2'), ('F1_lgbm_D3', 'LightGBM-D3'),
             ('E1a_mean', 'E1a'), ('A1_E1a_mean', 'E1a + analogue'), ('Z1_lgbm_D0', 'Hurdle')]
    fig, ax = plt.subplots(figsize=(3.5, 2.3))
    for i, (key, _label) in enumerate(order[::-1]):
        r = pick(rows, candidate=key)
        color = ACCENT if key == 'E1a_mean' else MUTED if key == 'O0' else '#9fb3c8'
        ax.plot([r['precision_min'], r['precision_max']], [i, i], color=LINE, lw=2)
        ax.scatter(r['precision'], i, s=24, color=color, zorder=3)
    ax.axvline(rows[0]['random_expected_hits'] / 50, color=WARN, lw=0.8, ls='--')
    ax.set_yticks(range(len(order)), [o[1] for o in order[::-1]], fontsize=7)
    ax.set_xlim(0, 1)
    ax.set_xlabel('precision@50, 0.8–2.5 eV window', fontsize=7)
    ax.tick_params(axis='x', labelsize=6.8)
    save(fig, 'fig7_screening')


if __name__ == '__main__':
    for build in (design, landscapes, ladders, band_gap_results, tc_results, intervals, screening):
        build()
    print('figures:', sorted(p.name for p in OUT.glob('*.pdf')))
