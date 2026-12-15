"""Publication documents: Version 2 research paper, supplementary information and two-page research brief.

    .cache/paper-venv/bin/python scripts/build_paper_figures.py
    .cache/paper-venv/bin/python scripts/build_papers.py

Primary estimates come from the aggregate evidence registry.
Outputs: output/pdf/Anisometric_V2_Research_Paper.pdf, Anisometric_V2_Supplementary_Information.pdf,
Anisometric_Research_Brief.pdf; page renders for visual QA in .cache/manuscript_v2/.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pymupdf
import paper_evidence as ev
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    CondPageBreak,
    Flowable,
    PageBreak,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / 'research/manuscript_v2/figures'
OUT = ROOT / 'output/pdf'
QA = ROOT / '.cache/manuscript_v2'
C = ev.claims()
R = ev.R
T = {k: re.sub(r'(?<![\w.])-(?=\d)', '−', v['text']) for k, v in C.items()}  # typographic minus
INK, ACCENT, MUTED, LINE, PAPER, WASH, WARN = (colors.HexColor(h) for h in ('#172b3e', '#275e9d', '#586774', '#d4dadd', '#f4f3ef', '#e2ebf5', '#8a6424'))
TITLE = 'Learning beyond familiar chemistry'
SUBTITLE = 'Chemical representation, cross-property generalisation and calibrated uncertainty in composition-based prediction of experimental band gaps and superconducting critical temperatures'
AUTHOR = 'Yusuf Sami'
STATUS = 'Independent research manuscript · Version 2 · December 2026 · not peer reviewed'


def register_fonts():
    import matplotlib

    stix = Path(matplotlib.get_data_path()) / 'fonts/ttf'
    pdfmetrics.registerFont(TTFont('STIX', str(stix / 'STIXGeneral.ttf')))
    pdfmetrics.registerFont(TTFont('STIX-Bold', str(stix / 'STIXGeneralBol.ttf')))
    pdfmetrics.registerFont(TTFont('STIX-Italic', str(stix / 'STIXGeneralItalic.ttf')))
    pdfmetrics.registerFont(TTFont('STIX-BoldItalic', str(stix / 'STIXGeneralBolIta.ttf')))
    from reportlab.pdfbase.pdfmetrics import registerFontFamily

    registerFontFamily('STIX', normal='STIX', bold='STIX-Bold', italic='STIX-Italic', boldItalic='STIX-BoldItalic')
    for name in ('Newsreader', 'Geist', 'GeistMono'):
        pdfmetrics.registerFont(TTFont(name, str(ROOT / f'.cache/fonts/{name}.ttf')))


register_fonts()
MATH = set('→≥≤≈Δαμσ√₂₃×±−')


def brand(text):
    """Route mathematical glyphs missing from the brand fonts to STIX."""
    return ''.join(f'<font name="STIX">{ch}</font>' if ch in MATH else ch for ch in text)


# ------------------------------------------------------------------ styles
S = {
    'title': ParagraphStyle('title', fontName='Newsreader', fontSize=28, leading=33, textColor=INK, spaceAfter=6),
    'subtitle': ParagraphStyle('subtitle', fontName='Newsreader', fontSize=12.5, leading=16.5, textColor=MUTED, spaceAfter=10),
    'meta': ParagraphStyle('meta', fontName='GeistMono', fontSize=7.4, leading=10.5, textColor=MUTED, spaceAfter=2),
    'h1': ParagraphStyle('h1', fontName='Newsreader', fontSize=16, leading=20, textColor=INK, spaceBefore=13, spaceAfter=5, keepWithNext=True),
    'h2': ParagraphStyle('h2', fontName='Geist', fontSize=10.6, leading=14, textColor=ACCENT, spaceBefore=8, spaceAfter=3, keepWithNext=True),
    'body': ParagraphStyle('body', fontName='STIX', fontSize=10.7, leading=14.8, textColor=INK, alignment=TA_LEFT, spaceAfter=6),
    'abstract': ParagraphStyle('abstract', fontName='STIX', fontSize=9.8, leading=13.6, textColor=INK, alignment=TA_LEFT, leftIndent=8, rightIndent=8, spaceAfter=6),
    'caption': ParagraphStyle('caption', fontName='STIX', fontSize=9, leading=12, textColor=MUTED, alignment=TA_LEFT, spaceBefore=3, spaceAfter=10),
    'table': ParagraphStyle('table', fontName='STIX', fontSize=8.2, leading=10.2, textColor=INK),
    'tableh': ParagraphStyle('tableh', fontName='STIX-Bold', fontSize=8.2, leading=10.2, textColor=INK),
    'ref': ParagraphStyle('ref', fontName='STIX', fontSize=8.6, leading=11.4, textColor=INK, leftIndent=14, firstLineIndent=-14, spaceAfter=3, alignment=TA_LEFT),
    'eq': ParagraphStyle('eq', fontName='STIX-Italic', fontSize=10.4, leading=15, textColor=INK, alignment=1, spaceBefore=2, spaceAfter=6),
    'small': ParagraphStyle('small', fontName='STIX', fontSize=8.8, leading=12, textColor=MUTED, alignment=TA_LEFT, spaceAfter=5),
}


def P(text, style='body'):
    return Paragraph(text, S[style])


class VectorFigure(Flowable):
    """Reserve space in the text flow, then embed the original vector page."""

    def __init__(self, name, width):
        super().__init__()
        self.name = name
        self.width = width
        with pymupdf.open(FIG / f'{name}.pdf') as source:
            rect = source[0].rect
            self.height = width * rect.height / rect.width
        self.hAlign = 'CENTER'

    def draw(self):
        x, y = self.canv.absolutePosition(0, 0)
        target = (x, A4[1] - y - self.height, x + self.width, A4[1] - y)
        self.canv.placements.append((self.canv.getPageNumber() - 1, self.name, target))


def embed(path, placements):
    with pymupdf.open(stream=path.read_bytes(), filetype='pdf') as doc:
        for page, name, target in placements:
            with pymupdf.open(FIG / f'{name}.pdf') as source:
                box = pymupdf.Rect(target)
                assert doc[page].rect.contains(box), (page, name)
                doc[page].show_pdf_page(box, source, 0)
        doc.save(path, garbage=4, deflate=True, clean=True, no_new_id=True)


def figure(name, width, caption, number):
    return KeepTogether([Spacer(1, 8), VectorFigure(name, min(width, 165 * mm)),
                         Spacer(1, 4), P(f'<b>Figure {number}.</b> {caption}', 'caption')])


def table(header, body, widths, number, caption):
    data = [[P(h, 'tableh') for h in header]] + [[P(str(c), 'table') for c in row] for row in body]
    scale = 165 * mm / sum(widths)
    t = Table(data, colWidths=[w * scale for w in widths], repeatRows=1, hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), WASH), ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f4f7fa')]),
                           ('LINEABOVE', (0, 0), (-1, 0), 0.8, ACCENT), ('LINEBELOW', (0, 0), (-1, 0), 0.5, LINE), ('LINEBELOW', (0, -1), (-1, -1), 0.8, INK),
                           ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                           ('LEFTPADDING', (0, 0), (-1, -1), 3), ('RIGHTPADDING', (0, 0), (-1, -1), 3)]))
    heading = P(f'<b>Table {number}.</b> {caption}', 'caption')
    if number == 'S9':  # Multi-page registry; repeat the header without forcing a blank page.
        return [heading, t]
    return KeepTogether([heading, t, Spacer(1, 8)])


def page_furniture(running):
    def draw(canvas, doc):
        canvas.saveState()
        if doc.page == 1:
            canvas.placements = []
        x, y = 22 * mm, A4[1] - 14 * mm
        canvas.setFillColor(INK)
        canvas.setFont('Newsreader', 13)
        canvas.drawString(x, y, 'anisometric.')
        canvas.setFont('GeistMono', 7.3)
        canvas.setFillColor(MUTED)
        canvas.drawRightString(A4[0] - x, y, running.upper())
        canvas.setStrokeColor(LINE)
        canvas.setLineWidth(0.6)
        canvas.line(x, y - 7, A4[0] - x, y - 7)
        canvas.line(x, 15 * mm, A4[0] - x, 15 * mm)
        canvas.drawString(x, 10 * mm, 'MATERIALS INFORMATICS   /   DEC 2026')
        canvas.drawRightString(A4[0] - x, 10 * mm, f'{doc.page:02d}')
        canvas.restoreState()
    return draw


# ---------------------------------------------------------------- references
ORDER = ['zhuo2018', 'dunn2020', 'ward2016', 'ward2018', 'meredig2018', 'hamidieh2018', 'hamidieh2018data', 'stanev2018', 'angelopoulos2023',
         'ling2017', 'borg2023', 'chen2026', 'ke2017', 'chen2016', 'yang2013']
# Added after verification against the NeurIPS proceedings record and the ACM DOI / arXiv record.
ADDED = {
    'ke2017': 'Ke, G. et al. LightGBM: a highly efficient gradient boosting decision tree. '
              '<i>Advances in Neural Information Processing Systems</i> 30, 3146–3154 (2017).',
    'chen2016': 'Chen, T. and Guestrin, C. XGBoost: a scalable tree boosting system. <i>Proceedings of the 22nd ACM SIGKDD International Conference on '
                'Knowledge Discovery and Data Mining</i>, 785–794 (2016). doi:10.1145/2939672.2939785.',
}


def bib_entries():
    import re

    text = (ROOT / 'research/manuscript/references.bib').read_text()
    out = {}
    for key, body in re.findall(r'@\w+\{([^,]+),(.*?)\n\}', text, re.S):
        fields = dict((k.strip(), re.sub(r'\s+', ' ', v).strip()) for k, v in re.findall(r'(\w+)\s*=\s*\{(.*?)\}(?:,|$)', body, re.S))
        out[key.strip()] = fields
    return out


def format_ref(f):
    names = [n.strip() for n in f['author'].split(' and ')]

    def short(name):
        last, _, first = name.partition(',')
        initials = ' '.join(part[0] + '.' for part in first.replace('-', ' ').split() if part)
        return f'{last.strip()}, {initials}'.strip(', ')
    authors = short(names[0]) + (' et al.' if len(names) > 4 else ''.join(', ' + short(n) for n in names[1:-1]) + (f' and {short(names[-1])}' if len(names) > 1 else ''))
    venue = f.get('journal') or f.get('publisher', '')
    detail = ', '.join(x for x in [f.get('volume', ''), f.get('pages', f.get('eid', '')).replace('-', '–')] if x)
    doi = f' doi:{f["doi"]}.' if f.get('doi') else ''
    return f'{authors} {f["title"]}. <i>{venue.replace("&amp;", "&amp;")}</i>{" " + detail if detail else ""} ({f["year"]}).{doi}'


_BIB = bib_entries()
REFS = [(key, ADDED[key] if key in ADDED else format_ref(_BIB[key])) for key in ORDER]
REF_NUM = {key: i + 1 for i, (key, _) in enumerate(REFS)}


def cite(*keys):
    return '[' + ', '.join(str(REF_NUM[k]) for k in keys) + ']'


def check_bibliography():
    """Every reference except the two conference papers must exist in the verified bibliography."""
    bib = (ROOT / 'research/manuscript/references.bib').read_text()
    added = {'ke2017', 'chen2016'}
    missing = [k for k, _ in REFS if k not in added and '{' + k + ',' not in bib]
    if missing:
        raise SystemExit(f'Unverified references: {missing}')


def serving_table():
    build = json.loads((ROOT / ev.BUILD).read_text())
    m = build['band_gap']['members']
    rows = [
        ['Band-gap model', 'E1a: mean of individually clipped LightGBM-D3 (134 of 156 columns) and LightGBM-D2 (156 columns)'],
        ['Tc model', f"LightGBM-D3 ({build['tc']['d3_columns']} of {build['tc']['D2_columns']} columns); no interval"],
        ['Training compositions', f"{T['train_bg']} band gap (fit + selection); {T['train_tc']} Tc"],
        ['Band-gap fitting records', f"{m['F1_lgbm_D3']['fit_rows']:,}, of which {m['F1_lgbm_D3']['zero_rows_in_fit']:,} reported zero (retained)"],
        ['U4 calibration', f"{T['cal_n']} held-out compositions; 90% half-widths {T['u4_q90']}"],
        ['Construction diagnostics', f"single calibration split: {T['cal_mae']} eV and {T['cal_tc_mae']} K (sanity checks, not performance claims)"],
        ['Verification', f"{T['build_checks']} construction checks; {T['parity_checks']} native–engine–HTTP parity checks, maximum difference 0.0"],
        ['Local latency', f"{T['perf_single']} new composition; {T['perf_repeat']} repeat; {T['perf_128']} for 128; {T['perf_1000']} for 1,000 (in-process)"],
    ]
    return table(['Component', 'Version 2 serving bundle'], rows, [40 * mm, 130 * mm], 1,
                 'The Version 2 serving models and verification checks. Timings are local measurements on the development hardware.')


def tc_table():
    tp = ev.rows(ev.TC_POINTS)
    n = int(float(ev.pick(tp, pipeline='O0_Tc', population='all')['compositions_per_repeat']))
    body = []
    for key, name in [('O0_Tc', 'Version 1 method'), ('FR_Tc', 'Fractions only'), ('T_lgbm_D2', 'LightGBM-D2'), ('T_lgbm_D3', 'LightGBM-D3 (selected)')]:
        a = ev.pick(tp, pipeline=key, population='all')
        h = ev.pick(tp, pipeline=key, population='high_Tc_ge77')
        body.append([name, f"{float(a['MAE_K']):.2f}", f"{float(a['measurement_weighted_MAE_K']):.2f}", f"{float(a['R2']):.2f}",
                     f"{float(h['MAE_K']):.2f}", f"{float(h['bias_K']):.1f}".replace('-', '−')])
    return table(['Procedure', 'MAE', 'Weighted MAE', 'R²', 'MAE, Tc ≥ 77 K', 'Bias, Tc ≥ 77 K'], body,
                 [46 * mm, 20 * mm, 26 * mm, 16 * mm, 30 * mm, 30 * mm], 3,
                 f'Tc Stage B, repeat-averaged (K); {n:,} compositions from the original Tc test pool. Bias is mean signed error.')


def interval_table():
    iv = ev.rows(ev.BG_INT)
    body = []
    for base, method, name in [('O0', 'U0_constant', 'Version 1 · constant'), ('E1a_mean', 'U0_constant', 'E1a · constant'),
                               ('E1a_mean', 'U2_learned_scale', 'E1a · learned scale'), ('E1a_mean', 'U4_mondrian_zero', 'E1a-U4 (Version 2)')]:
        cells = [name]
        for population in ['all', 'reported_positive', 'O0_predicted_window_fixed', 'reported_gt3']:
            r = ev.pick(iv, base=base, method=method, level='0.9', population=population)
            cells.append(f"{float(r['coverage_mean']) * 100:.1f}% / {float(r['mean_width']):.2f}")
        body.append(cells)
    return table(['Procedure', 'All', 'Reported positive', 'Screening window', 'Gap > 3 eV'], body, [44 * mm, 30 * mm, 32 * mm, 32 * mm, 30 * mm], 4,
                 'Nominal-90% band-gap intervals in Stage B: observed coverage / mean width (eV).')


# ---------------------------------------------------------------------- paper
def paper():
    gt3_bias = abs(C['bg_gt3_bias']['value'])
    story = [
        P(TITLE, 'title'), P(SUBTITLE, 'subtitle'),
        P(f'{AUTHOR} <font color="#586774">· independent researcher</font>', 'meta'),
        P(STATUS, 'meta'), Spacer(1, 10),
        P('<b>Abstract</b>', 'h2'),
        P(f'Composition-based models are widely used to estimate properties of inorganic materials, yet their accuracy is usually reported on data '
          f'resembling the training chemistry, and their uncertainty is rarely calibrated for the decisions it informs. This study evaluates both for '
          f'two experimental properties: reported electronic band gaps ({T["bg_records"]} records, {T["bg_compositions"]} canonical compositions) and '
          f'superconducting critical temperatures ({T["tc_measurements"]} measurements, {T["tc_compositions"]} compositions). Every evaluation holds out '
          f'whole chemical systems. After exploratory development, a pre-registered internal confirmation compared frozen procedures against the '
          f'original method refit on identical data, across five chemical-system folds and three repeats. An ensemble adding chemically informed composition '
          f'descriptors (charge-balance feasibility, valence-orbital occupation and ionic character) to elemental statistics lowered band-gap mean '
          f'absolute error from {T["bg_all_o0"]} to {T["bg_all_e1a"]} eV ({T["bg_all_rel"]}; paired difference {T["bg_delta"]} eV, 95% CI '
          f'{T["bg_delta_ci"]}). It improved in {T["bg_units"]} fold–repeat units, and in the fixed screening window error fell from {T["bg_window_o0"]} '
          f'to {T["bg_window_e1a"]} eV. The same descriptors added little for critical temperature. The confirmed Tc model reduced error from '
          f'{T["tc_O0_Tc_mae"]} to {T["tc_T_lgbm_D3_mae"]} K ({T["tc_rel"]}), but was indistinguishable from a model given only elemental fractions. '
          f'A Mondrian split-conformal procedure that calibrates predicted-zero and positive band gaps separately narrowed nominal-90% intervals from '
          f'{T["iv_v1_all_width"]} to {T["iv_u4_all_width"]} eV at matched coverage ({T["iv_v1_all_cov"]} versus {T["iv_u4_all_cov"]}), and raised '
          f'screening-window coverage from {T["iv_v1_O0_predicted_window_fixed_cov"]} to {T["iv_u4_O0_predicted_window_fixed_cov"]}. Wide gaps remain '
          f'underpredicted by about {gt3_bias:.2f} eV, high critical temperatures by about {abs(C["tc_high_bias"]["value"]):.0f} K, and extrapolation to '
          f'unseen elements is unresolved. The confirmed procedures were rebuilt into hash-verified serving models with exact numerical parity in a '
          f'local research instrument. The evidence supports property-specific representation design and decision-aware calibration, not '
          f'universal descriptor superiority or prospective discovery.', 'abstract'),
        P('<b>Keywords</b>: materials informatics; band gap; superconducting critical temperature; chemical-system-grouped evaluation; composition '
          'descriptors; conformal prediction; reproducibility', 'small'),
        P('1. Introduction', 'h1'),
        P(f'A screening campaign may combine elements that never appeared together in training. A composition-based model that predicts a band '
          f'gap or a superconducting transition temperature must then carry chemical regularities beyond its training chemistry, '
          f'and only if its users can tell how far to trust each estimate. Random train–test splits obscure the first requirement: equivalent and '
          f'closely related compositions land on both sides of the split, so held-out error mostly measures interpolation within familiar chemical '
          f'systems. Leave-cluster-out and extrapolation-aware protocols address this directly {cite("meredig2018")}, and benchmark suites such as '
          f'Matbench make the experimental band-gap task widely comparable {cite("zhuo2018", "dunn2020")}.'),
        P(f'Composition descriptors have a long history. Magpie statistics summarise tabulated elemental properties {cite("ward2016")}, and Matminer makes '
          f'these and further featurisers reusable {cite("ward2018")}. Whether a richer chemical representation improves generalisation to unseen chemical '
          f'systems, and whether any improvement transfers between properties with different physical origins, is less often tested under a fixed '
          f'protocol. Critical temperature is an instructive contrast: its data are dominated by a few chemical families and repeated measurements '
          f'{cite("hamidieh2018", "stanev2018")}, so element identity may matter more than a chemical summary.'),
        P(f'Uncertainty needs equal care. Conformal prediction offers finite-sample marginal coverage under exchangeability {cite("angelopoulos2023")}, but a '
          f'single interval width for every material is a blunt instrument. Uncertainty is valuable for materials decisions {cite("ling2017")}, and '
          f'predictive accuracy is not the same as discovery performance {cite("borg2023")}. This study asks three questions with chemical-system-grouped '
          f'evaluation throughout. (i) Does chemically informed representation improve prediction for unseen chemical systems? (ii) Do representation '
          f'gains transfer from band gaps to critical temperature? (iii) Can prediction intervals be made sharper without losing coverage where '
          f'decisions are made? The work extends an earlier investigation of the same data (Version 1), whose methods and historical results are '
          f'preserved separately. A closely related analysis of chemistry shift on the same benchmark appeared recently {cite("chen2026")}; it was not '
          f'used for tuning. None of the component techniques is claimed as new; the contribution is controlled empirical evidence and its translation '
          f'into a working instrument.'),
        P('2. Data and estimands', 'h1'),
        P(f'<b>Band gaps.</b> The Matbench experimental band-gap task {cite("zhuo2018", "dunn2020")} provides {T["bg_records"]} reported gaps for '
          f'{T["bg_compositions"]} canonical compositions in {T["bg_systems"]} chemical systems. Reported zeros (about half the data) are retained as '
          f'labels; a reported zero is not treated as verified metallicity. Formulas are canonicalised to exact atomic fractions, and equivalent '
          f'compositions never cross a partition. Evaluation is composition-balanced, so each canonical composition carries equal total weight.'),
        P(f'<b>Critical temperatures.</b> The UCI superconductivity dataset {cite("hamidieh2018data")} provides {T["tc_measurements"]} reported '
          f'measurements, grouped into {T["tc_compositions"]} exact canonical compositions in {T["tc_systems"]} chemical systems. The target is each '
          f'composition\'s median reported Tc, conditional on the material being a known superconductor; the model does not predict whether a material '
          f'superconducts. The two datasets together contain {T["total_records"]} source records; their compositions and systems are counted '
          f'separately and are not deduplicated across datasets.'),
        figure('fig2_landscape', 170 * mm, f'Chemical landscape of the Version 2 training compositions in a display projection: the first two principal '
               f'components of 126 robust-scaled elemental descriptors, fitted on training compositions only. Colour is the median reported property in '
               f'each cell; cells describing fewer than {R["k_min"]} compositions are withheld. Band gaps ({T["train_bg"]} training compositions) occupy a '
               f'broad, structured space; superconductors ({T["train_tc"]}) form family-dominated ridges, with the cuprates carrying the highest '
               f'temperatures. Proximity in this projection is a display aid, not a reliability score.', 1),
        P('3. Methods', 'h1'),
        P('3.1 Representations', 'h2'),
        P('Four descriptor sets were compared. <b>D0</b> contains 126 Magpie composition statistics (minimum, maximum, range, mean, mean absolute '
          'deviation and mode of 21 elemental properties), excluding properties that encode computed ground-state band gaps or similar target '
          'information. <b>D1</b> adds the 118 elemental fractions. <b>D2</b> adds 30 Matminer composition descriptors to D0: stoichiometric p-norms; '
          's-, p-, d- and f-valence-electron counts and fractions; ionic properties, including whether any charge-balanced oxidation-state assignment '
          'exists and the maximum and mean ionic character; a band-centre estimate; atomic-orbital HOMO/LUMO characters and an orbital-gap '
          'heuristic; and the transition-metal fraction. The two electronic heuristics are labelled as such and were ablated. <b>D3</b> is D2 after a '
          'greedy, fit-set-only correlation filter that removes any feature with |r| > 0.98 to an earlier retained feature.'),
        P('3.2 Models and search', 'h2'),
        P(f'Gradient-boosted trees (XGBoost {cite("chen2016")}, LightGBM {cite("ke2017")} and CatBoost), random forests, extremely randomised trees and '
          f'stacked or averaged ensembles were compared. Each family received a fixed 40-configuration random search with seeds fixed per fold, scored '
          f'by composition-balanced MAE on an inner selection set that respected chemical systems. The final band-gap procedure, <b>E1a</b>, averages a '
          f'LightGBM model on D3 and one on D2. Each member\'s prediction is clipped at zero before averaging, and reported zeros are retained in '
          f'fitting. Missing descriptors (for elements without tabulated values) are imputed with fit-set medians, with missingness indicators. The '
          f'selected Tc model is a single LightGBM model on D3.'),
        P('3.3 Evaluation design', 'h2'),
        P(f'Development and confirmation used disjoint pools. The design pool (the earlier training and development data) supported exploratory '
          f'Stage A model selection; finalists, thresholds and decision rules were then frozen. Stage B confirmed the finalists on the evaluation pool '
          f'({T["bg_all_n"]} band-gap compositions), re-partitioned into five chemical-system folds and repeated three times. The original Version 1 '
          f'procedure was refit on identical data in every unit, so all comparisons are matched. Promotion required a Holm-adjusted one-sided paired '
          f'bootstrap over chemical systems, non-inferiority on reported zeros, reported positives, the fixed screening window (0.8–2.5 eV, defined by '
          f'the Version 1 predictions) and the farthest descriptor-distance tertile, and a minimum meaningful improvement of 0.010 eV. Every '
          f'prediction file was hashed before scoring. The evaluation pool had been examined in earlier analyses; '
          f'Stage B is therefore a pre-registered internal confirmation, not independent or external validation.'),
        figure('fig1_design', 170 * mm, 'Study design. Whole chemical systems stay together in every partition. Stage A explores representations and '
               'models on the design pool; frozen finalists are confirmed in Stage B against the original procedure refit on identical data; the confirmed '
               'procedures are then rebuilt as serving models and calibrated on a held-out cohort.', 2),
        P('3.4 Prediction intervals', 'h2'),
        P(f'All intervals are split-conformal {cite("angelopoulos2023")}: a held-out calibration set provides absolute residuals, and the interval is '
          f'[max(ŷ − q, 0), ŷ + q] for a residual quantile q. <b>U0</b> uses one quantile for every prediction. <b>U2</b> scales residuals by a learned '
          f'difficulty estimate. <b>U4</b> is Mondrian: compositions predicted below 0.1 eV and those predicted at or above 0.1 eV are calibrated '
          f'separately, using each composition\'s largest absolute residual and counting groups in unique compositions. Because the group is chosen by '
          f'the prediction, not the label, U4 remains valid at inference. Coverage is marginal over compositions under exchangeability; it is not a '
          f'probability for an individual material and is not guaranteed under chemistry shift.'),
        P('3.5 Metrics and statistical inference', 'h2'),
        P('For a population of canonical compositions <i>c</i> = 1,…,<i>N</i>, each with <i>m</i><sub>c</sub> reported records, the '
          'composition-balanced mean absolute error weights every composition equally:'),
        P('MAE<sub>cb</sub> = (1/<i>N</i>) Σ<sub>c</sub> (1/<i>m</i><sub>c</sub>) Σ<sub>r</sub> |ŷ<sub>c</sub> − <i>y</i><sub>cr</sub>|', 'eq'),
        P('For Tc the target is the composition median, giving a composition-median MAE, with a measurement-weighted MAE reported alongside. '
          'Comparisons are paired: both procedures predict identical compositions in every unit, and the uncertainty of the difference Δ = '
          'MAE<sub>new</sub> − MAE<sub>V1</sub> is estimated by a block bootstrap that resamples whole chemical systems (2,000 replicates). One-sided '
          'Holm adjustment controls the family of finalists. Non-inferiority requires the upper 95% bound of Δ on each protected subgroup to lie below a '
          'pre-specified margin (0.020 eV for band gaps). For an interval procedure, coverage is the composition-weighted share of reported values in '
          '[<i>L</i>, <i>U</i>]; for U4 the half-width is the group-specific conformal quantile'),
        P('<i>q</i><sub>g</sub> = Quantile<sub>ceil[(1−α)(<i>n</i><sub>g</sub>+1)]/<i>n</i><sub>g</sub></sub> { max<sub>r</sub> |ŷ<sub>c</sub> − <i>y</i><sub>cr</sub>| : '
          '<i>c</i> in calibration group <i>g</i> },   <i>g</i> = 1[ŷ <font name="STIX">≥</font> 0.1 eV]', 'eq'),
        P('where <i>n</i><sub>g</sub> counts unique calibration compositions in group <i>g</i>. Taking each composition\'s largest residual makes '
          'compositions with conflicting records conservative.'),
        P('3.6 From procedures to serving models', 'h2'),
        P(f'The confirmed procedures were rebuilt once for serving under a protocol frozen before fitting. Roles were assigned from identities alone '
          f'(65% fit, 15% selection, 20% calibration; whole systems together). Configurations were selected on the selection set and refit on fit plus '
          f'selection ({T["train_bg"]} band-gap and {T["train_tc"]} Tc compositions). U4 quantiles were computed on {T["cal_n"]} held-out band-gap '
          f'compositions; at 90% the half-widths are {T["u4_q90"]}. No Tc interval is served, because no confirmed interval procedure is compatible '
          f'with the selected Tc model. Native LightGBM text models, the exported preprocessing state and support arrays form a hash-verified bundle. '
          f'All {T["build_checks"]} construction checks passed, including byte-identical refits. The served predictions reproduce the evaluated '
          f'pipelines with a maximum difference of 0.0 through the inference engine and the local HTTP interface ({T["parity_checks"]} integration '
          f'checks; Table 1). The served models were fitted on more data than any Stage B unit, so Stage B results describe the evaluated procedures, not a '
          f'separately measured accuracy of the serving bundle.'),
        serving_table(),
        P('4. Results', 'h1'),
        P('4.1 Representation decides the band-gap result', 'h2'),
        P(f'In exploratory Stage A development (Figure 3), tuning stronger learners on elemental statistics alone gave modest gains over the Version 1 '
          f'method ({T["stageA_O0"]} to {T["stageA_lgbm_D0"]} eV design-pool MAE), and adding elemental fractions did not help further '
          f'({T["stageA_et_D1"]} eV). Adding the chemistry descriptors (D2) produced the decisive step, to {T["stageA_F1_lgbm_D2"]} eV, and the D3/D2 '
          f'average reached {T["stageA_E1a_mean"]} eV. Removing the single charge-balance indicator from D2 raised error by {T["abl_compound"]} (95% CI), '
          f'whereas removing the two electronic heuristics changed it by {T["abl_gap"]}. Whether a charge-balanced compound can exist at all is thus '
          f'among the most informative pieces of chemistry for a reported gap, consistent with its role in separating insulating ionic compounds from '
          f'metallic and intermetallic phases. These are exploratory development results on the design pool; their purpose was model selection.'),
        figure('fig3_representation', 165 * mm, 'Representation ladders from exploratory Stage A development on the design pool (design-pool MAE). '
               'For band gaps the large step is the chemistry descriptors (D2); for critical temperature it is the elemental fractions (D1), and '
               'chemistry descriptors add little. Diamonds highlight selected contrasts. Dashed lines mark the refitted baseline; lower is better.', 3),
        P('4.2 Confirmation: band gaps beyond familiar chemistry', 'h2'),
        P(f'Stage B confirmed the gain (Figure 4, Table 2). E1a lowered composition-balanced MAE from {T["bg_all_o0"]} to {T["bg_all_e1a"]} eV, a '
          f'{T["bg_all_rel"]} reduction (paired difference {T["bg_delta"]} eV, 95% CI {T["bg_delta_ci"]}), and improved in {T["bg_units"]} fold–repeat '
          f'units (per-unit differences {T["bg_unit_range"]} eV). The gain held for reported positives ({T["bg_positive_o0"]} to {T["bg_positive_e1a"]} '
          f'eV) and reported zeros ({T["bg_zero_o0"]} to {T["bg_zero_e1a"]} eV). It was largest where the Version 1 method struggled most: oxides '
          f'({T["bg_oxide_o0"]} to {T["bg_oxide_e1a"]} eV), halides ({T["bg_halide_o0"]} to {T["bg_halide_e1a"]} eV) and gaps above 3 eV '
          f'({T["bg_gt3_o0"]} to {T["bg_gt3_e1a"]} eV). In the fixed screening window, error fell from {T["bg_window_o0"]} to {T["bg_window_e1a"]} eV '
          f'({T["bg_window_rel"]}). Four D2-based finalists reached similar error; a strict analogue correction added on top of E1a changed overall '
          f'error by only {C["bg_all_e1a"]["value"] - C["bg_a1_all"]["value"]:.3f} eV, below the pre-registered meaningful threshold, and has no '
          f'confirmed interval, so it was not adopted. On the Version 1 test set, consumed in earlier work and reported only as a descriptive anchor, '
          f'the refit Version 1 method reproduced its historical 0.476 eV and E1a reached {T.get("anchor_e1a", "0.388")} eV.'),
        figure('fig4_band_gap', 170 * mm, f'Stage B confirmation for band gaps: composition-balanced MAE for the Version 1 method refit on identical data '
               f'(square) and E1a (circle), repeat-averaged over three repeats of five chemical-system folds; labels give the relative change. The inset shows '
               f'the paired difference for each of five folds in each repeat (R1–R3): all {C["bg_units"]["value"][1]} lie below zero. The farthest descriptor-distance tertile '
               f'has lower error than the nearest because it is rich in reported zeros; distance in descriptor space is not a simple familiarity score.', 4),
        table(['Population', 'Compositions', 'Version 1 method', 'E1a', 'Change'],
              [[name, T[f'bg_{k}_n'], T[f'bg_{k}_o0'], T[f'bg_{k}_e1a'], f'−{T[f"bg_{k}_rel"]}'] for k, name in
               [('all', 'All'), ('positive', 'Reported positive'), ('zero', 'Reported zero'), ('window', 'Fixed screening window'),
                ('oxide', 'Oxides'), ('halide', 'Halides'), ('gt3', 'Wide gap (> 3 eV)')]],
              [55 * mm, 26 * mm, 32 * mm, 22 * mm, 22 * mm], 2,
              'Band-gap Stage B composition-balanced MAE (eV) per repeat, matched comparison against the original method refit on identical data.'),
        P('4.3 Elemental fractions explain much of the gain in Tc', 'h2'),
        P(f'For critical temperature the representation story inverts (Figure 3). Elemental fractions carried the Stage A gain ({T["tcA_T_xgb_D0"]} to '
          f'{T["tcA_T_xgb_D1"]} K), and chemistry descriptors added essentially nothing ({T["tcA_T_lgbm_D2"]} K). In Stage B the selected LightGBM-D3 '
          f'model lowered composition-median MAE from {T["tc_O0_Tc_mae"]} to {T["tc_T_lgbm_D3_mae"]} K (paired {T["tc_delta"]} K, 95% CI '
          f'{T["tc_delta_ci"]}), measurement-weighted MAE from {T["tc_O0_Tc_wmae"]} to {T["tc_T_lgbm_D3_wmae"]} K and raised R² from '
          f'{T["tc_O0_Tc_r2"]} to {T["tc_T_lgbm_D3_r2"]}, improving in {T["tc_units"]} units (Figure 5). It was the only finalist to pass every '
          f'non-inferiority test (Table 3). A fractions-only baseline, however, reached {T["tc_FR_Tc_mae"]} K, and a post hoc comparison found no distinguishable '
          f'difference ({T["tc_vs_fr"]}). In this confirmation regime, where each unit trained on about 1,550 compositions, the gain over Version 1 comes '
          f'mostly from knowing which elements are present. High temperatures remain hard: for compositions at 77 K and above the bias is '
          f'{T["tc_high_bias"]} K (Version 1: {T["tc_high_bias_o0"]} K), and {T["tc_high_gt20"]} are underpredicted by more than 20 K.'),
        tc_table(),
        figure('fig5_tc', 170 * mm, 'Tc Stage B confirmation: composition-median MAE by temperature range and family for the Version 1 method, a '
               'fractions-only baseline and the selected LightGBM-D3 model. Error rises across temperature bands. The last three rows are composition-based family proxies, '
               'not verified structures.', 5),
        P('4.4 Sharper intervals where decisions are made', 'h2'),
        P(f'At nominal 90%, the Version 1 constant-width intervals around the Version 1 method covered {T["iv_v1_all_cov"]} of compositions with mean width '
          f'{T["iv_v1_all_width"]} eV, but only {T["iv_v1_O0_predicted_window_fixed_cov"]} in the screening window (Figure 6, Table 4). Around E1a, U4 kept '
          f'overall coverage at {T["iv_u4_all_cov"]} while narrowing the mean width to {T["iv_u4_all_width"]} eV (difference {T["iv_width_delta"]} eV, '
          f'95% CI {T["iv_width_ci"]}). It restored near-nominal coverage of reported positives ({T["iv_u4_reported_positive_cov"]}) and of the '
          f'screening window ({T["iv_u4_O0_predicted_window_fixed_cov"]}; difference {T["iv_window_delta_ci"]}). The mechanism is simple: compositions '
          f'predicted near zero are overwhelmingly reported zeros with small errors, so separating them lets every other prediction carry a width '
          f'matched to its own errors. A learned-scale procedure (U2) was narrower still ({T["iv_u2_all_width"]} eV) but undercovered positives '
          f'({T["iv_u2_reported_positive_cov"]}) and the window ({T["iv_u2_O0_predicted_window_fixed_cov"]}). At 80% and 95%, U4 covered '
          f'{T["iv_u4_all_cov_0.8"]} and {T["iv_u4_all_cov_0.95"]}. No procedure restored nominal coverage above 3 eV (U4: {T["iv_u4_reported_gt3_cov"]}).'),
        interval_table(),
        figure('fig6_intervals', 170 * mm, 'Nominal 90% band-gap intervals. Left: mean width after clipping at zero. Right: empirical coverage '
               '(Stage B). Squares show the refitted baseline and circles show '
               'E1a-U4; the dashed line is nominal. Coverage is marginal over compositions, not a per-material probability.', 6),
        P('4.5 Screening and analogues', 'h2'),
        P(f'Ranking compositions by the distance of their prediction from the centre of the 0.8–2.5 eV window, the share of reported-window materials among '
          f'the top 50 rose from {T["screen_O0_p50"]} for the Version 1 method to {T["screen_E1a_mean_p50"]} for E1a (repeat range {T["screen_range"]}; '
          f'random expectation {T["screen_random"]}), with fewer reported zeros selected ({T["screen_O0_zeros"]} versus {T["screen_E1a_mean_zeros"]}) '
          f'(Figure 7). The repeat ranges overlap and no paired screening test was pre-specified, so no ranking superiority is claimed. In Version 1, a '
          f'correction from the closest same-group substitution analogue helped where analogues existed but was too sparse to matter for the full '
          f'population; on top of E1a its overall effect fell below the meaningful threshold. Version 2 therefore presents substitution '
          f'relationships {cite("yang2013")} descriptively and applies no correction.'),
        figure('fig7_screening', 95 * mm, 'Retrospective screening of the Stage B pool: precision among the top 50 compositions ranked by '
               'closeness to the 0.8–2.5 eV window centre, mean over repeats with repeat range; the dashed line is random selection. Descriptive.', 7),
        P('4.6 Where prediction still fails', 'h2'),
        P(f'Two failure modes persist. Reported gaps above 3 eV are underpredicted by {gt3_bias:.2f} eV on average and undercovered, and high-Tc '
          f'superconductors are underpredicted. Element shift is the larger problem. In descriptive single-repeat element holdouts, removing oxygen '
          f'from every training role raised error on held-out oxides to 1.55 eV for the Version 1 method and 1.26 eV for E1a, roughly three times the '
          f'confirmation-pool error; with sulfur held out, E1a (0.851 eV) was worse than the Version 1 method (0.827 eV). Chemistry-aware '
          f'descriptors help most when the relevant elements have been seen; they do not make element extrapolation reliable.'),
        figure('fig8_holdouts', 165 * mm, 'Element holdouts. Each row excludes one element from every training role. The right column gives E1a minus baseline MAE in eV; negative values favour E1a. Results are descriptive, from one repeat. The sulfur holdout reverses the overall improvement.', 8),
        P('5. Discussion', 'h1'),
        P('The central result is that representation matters, but not in the same way for every property. For band gaps, explicit chemistry (whether '
          'charge balance is possible, how valence electrons are distributed across orbitals, how ionic bonds would be) improved prediction for unseen '
          'chemical systems by about a fifth. The gain appeared in every test unit and was largest for oxides, halides and wide gaps. These are exactly '
          'the materials where bonding character, rather than mere elemental averages, determines whether a gap opens. For critical temperature, the '
          'same descriptors were redundant once element identity was known. Superconductivity data are organised by family (cuprates, iron-based and '
          'conventional superconductors), and a model that recognises the family from its elements captures most of the learnable signal. The '
          'practical lesson is that descriptor design should be justified per property and confirmed under grouped evaluation, not assumed to '
          'transfer.'),
        P('The uncertainty result is similarly specific. A constant interval width spends its coverage uniformly. Because about half the reported gaps are '
          'zero and predicted well, uniform calibration over-covers easy compositions and under-covers the positive gaps that matter for device '
          'screening. Splitting calibration by the predicted value is a minimal, inference-safe change that moved coverage to where decisions are made. '
          'It does not make intervals conditional guarantees, and it does not fix the wide-gap regime, where the point predictions themselves are '
          'biased.'),
        P(f'Finally, the study treats the research procedures and the instrument as one system. The confirmed procedures were rebuilt under a frozen '
          f'protocol, verified to reproduce the evaluated pipelines exactly, and served locally with explicit provenance. On the development hardware a '
          f'new composition takes about {T["perf_single"]}, a repeated one {T["perf_repeat"]}, a 128-composition batch {T["perf_128"]} and a '
          f'1,000-composition in-process batch {T["perf_1000"]} (local timings, not guarantees). The instrument preserves every Version 1 prediction as a '
          f'labelled historical record and separates live inference from frozen evaluation, so a user cannot mistake one for the other.'),
        P('6. Limitations', 'h1'),
        P('Predictions use composition only: structure, phase, pressure, defects and processing are not inputs, and no phase-specific prediction is made. '
          'Reported zero gaps are labels, not verified metallicity. Tc predictions are conditional on superconductivity and cannot detect it; the served Tc '
          'model has no confirmed interval. All confirmation is internal and on previously examined data; no independent external or temporally '
          'separated validation has been performed. Stage B results describe evaluated procedures, and the accuracy of the serving bundle beyond '
          f'single-split construction diagnostics ({T["cal_mae"]} eV and {T["cal_tc_mae"]} K) is not separately measured. Wide gaps and high Tc are '
          'underpredicted, element extrapolation is unresolved, the Tc model is not distinguishable from a fractions-only baseline, and screening '
          'results are retrospective and descriptive rather than prospective discovery. Upstream data, model and service redistribution rights '
          'remain unresolved; restricted records and models are not distributed.', 'body'),
        P('7. Conclusions', 'h1'),
        P(f'Under chemical-system-grouped, pre-registered internal confirmation, chemically informed composition descriptors reduced band-gap error by about '
          f'a fifth for unseen chemical systems ({T["bg_all_o0"]} to {T["bg_all_e1a"]} eV), consistently across all test units and the hardest '
          f'subgroups. For superconducting critical temperature, the selected model did not clearly outperform elemental fractions alone. Calibrating '
          f'predicted-zero and positive band gaps separately produced intervals about {abs(C["iv_width_delta"]["value"]) / C["iv_v1_all_width"]["value"] * 100:.0f}% '
          f'narrower at matched coverage, with near-nominal coverage in the screening window. The procedures now run as verified serving models in a '
          f'local research instrument. The next steps are independent external data, structure-aware representations where phases are known, and '
          f'methods for unseen elements, wide gaps and high temperatures.'),
        P('Data, code and reproducibility', 'h1'),
        P('Analyses use the Matbench experimental band-gap task and the UCI Superconductivity Data. Code, frozen protocols, configurations, aggregate '
          'result tables, figure sources and verification receipts are maintained in the project repository; record-level data, predictions and fitted '
          'models are kept local because upstream redistribution rights are unresolved. The figures and principal estimates are '
          'generated from aggregate tables. Supplementary Tables S1–S9 link estimates to procedures and source files.'),
        P('Contributions and use of AI assistance', 'h1'),
        P('The researcher defined the scientific questions, scope, safeguards and interpretation goals, and approved each protocol, decision and '
          'stopping point. Version 1 computational workflows were implemented with Codex, with staged ChatGPT-assisted reviews reported by the '
          'researcher. The Version 2 investigation reported here, the serving construction, the application integration and the drafting and '
          'typesetting of this manuscript were carried out with Claude Code (Anthropic) under the researcher\'s direction. These statements do not '
          'establish that the researcher manually implemented every component. Authorship, final wording and responsibility require researcher '
          'review before any submission or dissemination. No supervisor, affiliation, endorsement, peer review or acceptance is claimed.'),
        CondPageBreak(60 * mm),
        P('References', 'h1'),
    ]
    story += [P(f'[{i + 1}] {text}', 'ref') for i, (_, text) in enumerate(REFS)]
    return story


# ------------------------------------------------------------------ supplement
def source_name(path):
    return 'Tc dataset protocol' if path.endswith('.md') else Path(path).name


def population_name(key):
    names = {
        'O0_predicted_window_fixed': 'Fixed baseline window', 'own_predicted_window': 'Model-specific window',
        'n_elements_2': 'Binary', 'n_elements_3': 'Ternary', 'n_elements_4plus': 'Four or more elements',
        'reported_gt3': 'Reported gap > 3 eV', 'strict_available': 'Strict analogue available',
        'strict_unavailable': 'No strict analogue', 'family_Cu_and_O': 'Contains Cu and O',
        'family_Fe_and_pnictogen_or_chalcogen': 'Fe with pnictogen or chalcogen',
        'family_other': 'Other families', 'high_Tc_ge77': 'Tc ≥ 77 K', 'low_Tc_lt10': 'Tc < 10 K',
        'Tc_>=100': 'Tc ≥ 100 K',
    }
    if key.startswith('Tc_') and '-' in key:
        return 'Tc ' + key[3:].replace('-', '–') + ' K'
    plain = key.removeprefix('tag_').replace('_', ' ')
    return names.get(key, plain[0].upper() + plain[1:])


def mean_count(row):
    count = float(row['compositions_per_repeat'])
    return f'{count:,.0f}' if count.is_integer() else f'{count:,.1f}'


def supplement():
    story = [P('Supplementary information', 'title'), P(f'{TITLE}: {SUBTITLE}', 'subtitle'), P(STATUS, 'meta'), Spacer(1, 8),
             P('Tables report aggregate results. Table S9 identifies the source of each estimate. Record-level data, predictions and models are not '
               'included. Stage A values are exploratory development results; Stage B values are pre-registered internal confirmation on '
               'previously examined data; serving diagnostics are not estimates of external performance.', 'small')]
    story.append(P('01   /   Band-gap prediction', 'h1'))
    pts = ev.rows(ev.BG_POINTS)
    cands = [('O0', 'V1'), ('F1_lgbm_D3', 'D3'), ('F1_lgbm_D2', 'D2'), ('E1a_mean', 'E1a'), ('A1_E1a_mean', 'A1'), ('Z1_lgbm_D0', 'Z1'), ('E1b_stack', 'E1b')]
    pops = sorted({r['population'] for r in pts}, key=lambda p: (p != 'all', p))
    body = []
    for population in pops:
        count = mean_count(ev.pick(pts, candidate='O0', population=population))
        row = [population_name(population), 'Varies' if population == 'own_predicted_window' else count]
        row += [f"{float(ev.pick(pts, candidate=c, population=population)['mae_mean']):.3f}" for c, _ in cands]
        body.append(row)
    story.append(table(['Population', 'n', *[c[1] for c in cands]], body, [42 * mm, 12 * mm] + [16 * mm] * 7, 'S1',
                       f'Band-gap Stage B composition-balanced MAE (eV) by population and procedure ({source_name(ev.BG_POINTS)}). V1: Version 1 method refit; D3/D2: '
                       'LightGBM on D3/D2; E1a: their mean; A1: E1a with strict analogue correction; Z1: hurdle model; E1b: stacked ensemble.'))
    story.append(P('The count n is the mean number of compositions per repeat. Tags overlap. The fixed window uses baseline predictions for all methods. The model-specific row uses a different set of compositions for each method and is not a matched comparison.', 'small'))
    story.extend([PageBreak(), P('02   /   Interval calibration and screening', 'h1')])
    iv = ev.rows(ev.BG_INT)
    methods = [('O0', 'U0_constant', 'V1 U0'), ('E1a_mean', 'U0_constant', 'E1a U0'), ('E1a_mean', 'U2_learned_scale', 'E1a U2'), ('E1a_mean', 'U4_mondrian_zero', 'E1a U4')]
    body = []
    for population in ['all', 'reported_positive', 'reported_zero', 'O0_predicted_window_fixed', 'reported_gt3', 'farthest_distance_tertile']:
        for level in ['0.8', '0.9', '0.95']:
            row = [population_name(population), f'{float(level):.0%}']
            for base, method, _ in methods:
                r = ev.pick(iv, base=base, method=method, level=level, population=population)
                row.append(f"{float(r['coverage_mean']):.3f} / {float(r['mean_width']):.2f}")
            body.append(row)
    story.append(table(['Population', 'Level', *[m[2] for m in methods]], body, [44 * mm, 12 * mm] + [28 * mm] * 4, 'S2',
                       f'Band-gap Stage B interval coverage / mean width (eV) ({source_name(ev.BG_INT)}).'))
    sc = ev.rows(ev.BG_SCREEN)
    body = []
    for window in ['narrow', 'primary', 'broad']:
        for K in ['20', '50', '100']:
            row = [window, K]
            for c, _ in cands[:4] + [cands[5]]:
                r = ev.pick(sc, window=window, candidate=c, K=K)
                row.append(f"{float(r['precision_mean']):.2f} ({float(r['precision_min']):.2f}–{float(r['precision_max']):.2f})")
            body.append(row)
    story.append(table(['Window', 'K', 'V1', 'D3', 'D2', 'E1a', 'Z1'], body, [18 * mm, 10 * mm] + [28 * mm] * 5, 'S3',
                       f'Retrospective screening precision (mean and repeat range) for windows narrow 1.0–2.0, primary 0.8–2.5 and broad 0.5–3.0 eV '
                       f'({source_name(ev.BG_SCREEN)}). Descriptive; no paired screening inference was specified.'))
    story.extend([PageBreak(), P('03   /   Critical temperature and element holdouts', 'h1')])
    tp = ev.rows(ev.TC_POINTS)
    tcands = [('O0_Tc', 'V1'), ('FR_Tc', 'FR'), ('T_xgb_D2', 'XGB-D2'), ('T_lgbm_D2', 'LGBM-D2'), ('E1_Tc', 'E1'), ('T_lgbm_D3', 'LGBM-D3')]
    body = []
    for population in sorted({r['population'] for r in tp}, key=lambda p: (p != 'all', p)):
        r0 = ev.pick(tp, pipeline='O0_Tc', population=population)
        if r0['suppressed'] == 'True':
            continue
        body.append([population_name(population), mean_count(r0)] + [f"{float(ev.pick(tp, pipeline=c, population=population)['MAE_K']):.2f}" for c, _ in tcands])
    story.append(table(['Population', 'n', *[c[1] for c in tcands]], body, [48 * mm, 14 * mm] + [18 * mm] * 6, 'S4',
                       f'Tc Stage B composition-median MAE (K) by population ({source_name(ev.TC_POINTS)}).'))
    sec = ev.rows(ev.BG_SECOND)
    body = []
    for element in ['O', 'S', 'Se', 'Cu', 'Ga']:
        row = [element, str(int(float(ev.pick(sec, analysis=f'element_holdout_{element}', candidate='O0')['compositions'])))]
        row += [f"{float(ev.pick(sec, analysis=f'element_holdout_{element}', candidate=c)['cb_mae']):.3f}" for c in ['O0', 'F1_lgbm_D3', 'F1_lgbm_D2', 'E1a_mean', 'A1_E1a_mean']]
        body.append(row)
    story.append(table(['Held-out element', 'n', 'V1', 'D3', 'D2', 'E1a', 'A1'], body, [30 * mm, 14 * mm] + [20 * mm] * 5, 'S5',
                       f'Descriptive element holdouts (repeat 0): each element removed from every inner role; composition-balanced MAE (eV) on held-out '
                       f'compositions containing it ({source_name(ev.BG_SECOND)}).'))
    story.append(P('The critical-temperature test covers known superconductors only. Family labels are composition rules, not phase assignments. Element holdouts are a separate band-gap analysis: each omitted element creates a different test population.', 'small'))
    story.extend([PageBreak(), P('04   /   Local model construction and performance', 'h1')])
    story.append(P('These settings describe the final refit. They do not describe the cross-validation models used to estimate predictive error. Calibration compositions did not participate in fitting or model selection.', 'small'))
    build = json.loads((ROOT / ev.BUILD).read_text())
    body = []
    for name, m in build['band_gap']['members'].items():
        p = m['selected_params']
        body.append([f'band gap · {name}', str(m['selected_config_index']), str(p['num_leaves']), f"{p['learning_rate']:.4f}", str(p['n_estimators']),
                     str(p['min_child_samples']), f"{p['colsample_bytree']:.3f}", f"{p['subsample']:.3f}", f"{p['reg_lambda']:.3f}", p['objective']])
    p = build['tc']['selected_params']
    body.append(['Tc · LightGBM-D3', str(build['tc']['selected_config_index']), str(p['num_leaves']), f"{p['learning_rate']:.4f}", str(p['n_estimators']),
                 str(p['min_child_samples']), f"{p['colsample_bytree']:.3f}", f"{p['subsample']:.3f}", f"{p['reg_lambda']:.3f}", p['objective']])
    story.append(table(['Model', 'cfg', 'leaves', 'rate', 'trees', 'min child', 'colsample', 'subsample', 'λ', 'objective'], body,
                       [34 * mm, 9 * mm, 12 * mm, 14 * mm, 12 * mm, 14 * mm, 16 * mm, 16 * mm, 14 * mm, 22 * mm], 'S6',
                       f'Serving configurations (40-configuration searches; {source_name(ev.BUILD)}).'))
    q = build['band_gap']['calibration']['u4']
    body = [[lvl, f"{v['predicted_zero']:.4f}", f"{v['predicted_positive']:.4f}"] for lvl, v in q['levels'].items()]
    story.append(table(['Level', 'Predicted < 0.1 eV', 'Predicted ≥ 0.1 eV'], body, [24 * mm, 40 * mm, 40 * mm], 'S7',
                       f"Version 2 U4 half-widths (eV) from {q['groups']['predicted_zero']['unique_compositions']} and "
                       f"{q['groups']['predicted_positive']['unique_compositions']} held-out calibration compositions ({source_name(ev.BUILD)})."))
    perf = json.loads((ROOT / ev.PERF).read_text())['results']
    body = [[k.replace('_', ' '), f"{v['median_s']:.4f}", str(v['n'])] for k, v in perf.items()]
    story.append(table(['Workload (local loopback HTTP)', 'median (s)', 'n'], body, [80 * mm, 26 * mm, 14 * mm], 'S8',
                       f'End-to-end latency of the served models on the development hardware, featurisation included ({source_name(ev.PERF)}). Local timings, not guarantees.'))
    story.extend([PageBreak(), P('05   /   Sources and reported estimates', 'h1')])
    story.append(P('The source column names the aggregate file. Stage and property distinguish files with the same name. Keys use spaces in place of underscores from the document data registry. Values retain their reported units and precision.', 'small'))
    body = [[k.replace('_', ' '), T[k], v['evidence'].replace('serving', 'Model').replace('integration', 'Service'), source_name(v['source'])] for k, v in C.items()]
    story.extend(table(['Estimate key', 'Value', 'Evidence', 'Source'], body, [44 * mm, 30 * mm, 40 * mm, 56 * mm], 'S9', 'Aggregate sources for the manuscript and brief.'))
    return story


def build_pdf(path, story, running):
    doc = SimpleDocTemplate(str(path), pagesize=A4, invariant=1, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm, bottomMargin=18 * mm,
                            title=f'{TITLE} — {running}', author=AUTHOR, subject=SUBTITLE, creator='Anisometric Research')
    furniture = page_furniture(running)
    def bookmark(flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name in ('h1', 'h2', 'title'):
            name = flowable.getPlainText()
            doc.canv.bookmarkPage(name)
            doc.canv.addOutlineEntry(name, name, int(flowable.style.name == 'h2'))
    doc.afterFlowable = bookmark
    doc.build(story, onFirstPage=furniture, onLaterPages=furniture)
    embed(path, doc.canv.placements)


# ----------------------------------------------------------------------- brief
def brief(path):
    from reportlab.pdfgen import canvas as rlcanvas

    c = rlcanvas.Canvas(str(path), pagesize=A4, invariant=1)
    c.setTitle(f'{TITLE} — research brief')
    c.setAuthor(AUTHOR)
    c.placements = []
    width, height = A4
    left = 45
    right = width - left
    span = right - left
    half = (span - 22) / 2

    def text(x, top, copy, size=10, face='Geist', ink=INK, align='left'):
        c.setFillColor(ink)
        c.setFont(face, size)
        draw = c.drawString if align == 'left' else c.drawRightString
        draw(x, height - top, copy)

    def rule(top):
        c.setLineWidth(.65)
        c.setStrokeColor(LINE)
        c.line(left, height - top, right, height - top)

    def paragraph(x, top, w, copy, limit, size=10, leading=14, ink=INK):
        style = ParagraphStyle('brief', fontName='Geist', fontSize=size, leading=leading, textColor=ink)
        para = Paragraph(brand(copy), style)
        _, h = para.wrap(w, height)
        assert top + h <= limit, (copy, top + h, limit)
        para.drawOn(c, x, height - top - h)

    def plate(name, top, limit):
        fig = VectorFigure(name, span)
        assert top + fig.height <= limit, (name, top + fig.height, limit)
        fig.drawOn(c, left, height - top - fig.height)

    def page(number, topic):
        c.bookmarkPage(topic)
        c.addOutlineEntry(topic, topic)
        text(left, 43, 'anisometric.', 19, 'Newsreader')
        text(right, 42, f'RESEARCH BRIEF   /   {topic.upper()}   /   DEC 2026', 8, 'GeistMono', MUTED, 'right')
        rule(55)
        rule(790)
        text(left, 809, f'{AUTHOR}    /    Independent research    /    Not peer reviewed', 7.5, 'GeistMono', MUTED)
        text(right, 809, f'0{number}   /   02', 7.5, 'GeistMono', MUTED, 'right')

    page(1, 'Prediction')
    text(left, 105, 'Learning beyond', 40, 'Newsreader')
    text(left, 147, 'familiar chemistry.', 40, 'Newsreader', ACCENT)
    text(right, 113, T['bg_all_rel'], 34, 'Newsreader', INK, 'right')
    text(right, 132, 'LOWER BAND-GAP ERROR', 8.4, 'GeistMono', MUTED, 'right')
    text(right, 146, 'IN GROUPED TESTS', 8.4, 'GeistMono', MUTED, 'right')
    paragraph(left, 168, span,
              'Can a model estimate a material’s band gap from its formula when it has never seen that combination of elements? '
              'We kept entire chemical systems out of training and compared two methods on the same compositions.', 224, 11.3, 16)
    rule(232)
    text(left, 254, '01   /   BAND-GAP ERROR BY POPULATION', 8.5, 'GeistMono', ACCENT)
    text(right, 254, f'{T["bg_all_n"]} COMPOSITIONS   /   5 FOLDS × 3 REPEATS', 8, 'GeistMono', MUTED, 'right')
    plate('fig4_band_gap', 271, 525)
    paragraph(left, 531, span, 'Left: mean absolute error (MAE), weighted equally by composition. Lower is better. Percentages show relative changes. Right: each dot is one fold in one repeat. A negative difference favours E1a. The repeats reuse compositions.', 574, 8.7, 12, MUTED)
    rule(583)
    for i, (title, copy) in enumerate([
            ('Where the gain appears', f'The refitted baseline averaged {T["bg_all_o0"]} eV of error. The E1a ensemble, which adds chemistry descriptors, averaged {T["bg_all_e1a"]} eV. The paired difference was {T["bg_delta"]} eV (95% chemical-system bootstrap interval {T["bg_delta_ci"]} eV).'),
            ('Where it breaks down', f'The improvement did not eliminate bias. For reported gaps above 3 eV, predictions were too low by {abs(C["bg_gt3_bias"]["value"]):.2f} eV on average. Removing an element entirely from training was harder: when sulfur was held out, E1a performed worse than the baseline.')]):
        x = left + i * (half + 22)
        text(x, 612, title, 16, 'Newsreader')
        paragraph(x, 624, half, copy, 733)
    paragraph(left, 742, span, f'Source: Matbench experimental gaps (Zhuo et al., 2018), {T["bg_records"]} records. The evaluation is internal and uses previously examined data. It measures the procedures, not the final refitted models or prospective discovery.', 787, 8.8, 12, MUTED)
    c.showPage()

    page(2, 'Uncertainty')
    text(left, 104, 'Narrower intervals, uneven coverage.', 29, 'Newsreader')
    paragraph(left, 124, span, f'At a nominal 90% level, separating near-zero predictions from the rest narrowed the average band-gap interval from {T["iv_v1_all_width"]} to {T["iv_u4_all_width"]} eV. Overall coverage stayed close to target, but that average hides a shortfall for wide gaps.', 190, 11.2, 16)
    rule(197)
    text(left, 220, '02   /   BAND-GAP INTERVALS', 8.5, 'GeistMono', ACCENT)
    text(right, 220, 'DASHED LINE   /   90% TARGET', 8, 'GeistMono', MUTED, 'right')
    plate('fig6_intervals', 236, 424)
    paragraph(left, 434, span, f'In the fixed 0.8–2.5 eV screening window, coverage rose from {T["iv_v1_O0_predicted_window_fixed_cov"]} to {T["iv_u4_O0_predicted_window_fixed_cov"]}. For gaps above 3 eV it reached only {T["iv_u4_reported_gt3_cov"]}. Coverage describes groups of compositions, not a probability for an individual material.', 492, 9.7, 14)
    rule(502)
    text(left, 526, '03   /   SUPERCONDUCTING CRITICAL TEMPERATURE', 8.5, 'GeistMono', ACCENT)
    for i, (value, label) in enumerate([(T['tc_O0_Tc_mae'], 'Refitted baseline'), (T['tc_T_lgbm_D3_mae'], 'Selected model'), (T['tc_FR_Tc_mae'], 'Element fractions only')]):
        x = left + i * span / 3
        text(x, 567, value + ' K', 26, 'Newsreader')
        text(x, 586, label, 9.2, 'Geist', MUTED)
    n = int(ev.pick(R['tc']['points'], pipeline='O0_Tc', population='all')['compositions'])
    paragraph(left, 603, span, f'Mean absolute error on {n:,} held-out compositions from the UCI Superconductivity Data (Hamidieh, 2018). In a post hoc comparison, the difference from elemental fractions alone was inconclusive ({T["tc_vs_fr"]}, with a 95% interval). The model estimates temperature for known superconductors; it does not identify new ones or supply a calibrated interval.', 684, 10, 14)
    rule(698)
    text(left, 724, 'What the formula leaves out', 15.5, 'Newsreader')
    paragraph(left, 736, span, 'A formula does not specify crystal structure, phase or measurement conditions. Treat a prediction as a screening aid and check the experimental context. The accompanying paper and supplement report the full methods, data sources and sensitivity analyses.', 786, 9, 12.5, MUTED)
    c.showPage()
    c.save()
    embed(path, c.placements)


def render(path, stem):
    QA.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(path)
    assert doc.get_toc(), f'Missing PDF navigation in {stem}'
    for i, page in enumerate(doc):
        text = page.get_text()
        assert len(text.strip()) > 400, f'Sparse page in {stem}: {i + 1}'
        assert not re.search(r'[\x00\ufffd]', text), f'Unreadable glyph in {stem} page {i + 1}'
        page.get_pixmap(dpi=110).save(QA / f'{stem}-{i + 1:02d}.png')
    fonts = sorted({f[3] for page in doc for f in page.get_fonts()})
    n = len(doc)
    doc.close()
    return n, fonts


def main():
    check_bibliography()
    OUT.mkdir(parents=True, exist_ok=True)
    paper_pdf = OUT / 'Anisometric_V2_Research_Paper.pdf'
    supp_pdf = OUT / 'Anisometric_V2_Supplementary_Information.pdf'
    brief_pdf = OUT / 'Anisometric_Research_Brief.pdf'
    build_pdf(paper_pdf, paper(), 'Research paper · Version 2')
    build_pdf(supp_pdf, supplement(), 'Supplementary information · Version 2')
    brief(brief_pdf)
    receipt = {'contract': 'anisometric-publication-documents-1', 'documents': {}}
    for path, stem in [(paper_pdf, 'paper'), (supp_pdf, 'supplement'), (brief_pdf, 'brief')]:
        pages, fonts = render(path, stem)
        receipt['documents'][path.name] = {'pages': pages, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'embedded_fonts': fonts}
        print(path.name, pages, 'pages')
    receipt['claims'] = {k: {'text': v['text'], 'source': v['source'], 'evidence': v['evidence'], 'population': v['population']} for k, v in C.items()}
    receipt['figures_sha256'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(FIG.iterdir()) if p.suffix in ('.pdf', '.png')}
    receipt['references'] = [k for k, _ in REFS]
    (ROOT / 'results/publication').mkdir(parents=True, exist_ok=True)
    (ROOT / 'results/publication/documents_receipt.json').write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + '\n')
    assert receipt['documents'][brief_pdf.name]['pages'] == 2, 'The brief must be exactly two pages.'
    assert 10 <= receipt['documents'][paper_pdf.name]['pages'] <= 15, 'The paper must be 10–15 pages.'


if __name__ == '__main__':
    main()
