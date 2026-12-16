"""Publication documents: Version 2 research paper, supplementary information and two-page research brief.

    .cache/paper-venv/bin/python -c "import sys; sys.path.insert(0, 'scripts'); import build_paper_figures"
    .cache/paper-venv/bin/python scripts/build_papers.py

Primary estimates come from the aggregate evidence registry.
Outputs: .cache/publication/pdf/Anisometric_V2_Research_Paper.pdf, Anisometric_V2_Supplementary_Information.pdf,
Anisometric_Research_Brief.pdf; page renders for visual QA in .cache/manuscript_v2/.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import paper_evidence as ev
import pymupdf
from publication_source import blocks, rows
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
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / 'research/manuscript_v2/figures'
OUT = ROOT / '.cache/publication/pdf'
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


def paper():
    story = []
    items = list(blocks('manuscript'))
    for i, (kind, body, args) in enumerate(items):
        if kind == 'figure':
            name, width, number = args
            caption = items[i+1][1].removeprefix(f'<b>Figure {number}.</b> ')
            story.append(figure(name, width, caption, number))
        elif kind == 'table':
            widths, number = args
            data = rows(body)
            caption = items[i-1][1].removeprefix(f'<b>Table {number}.</b> ')
            story.append(table(data[0], data[1:], widths, number, caption))
        elif kind != 'caption':
            if kind == 'h1' and items[i+1][0] == 'ref':
                story.append(CondPageBreak(60 * mm))
            story.append(P(body, kind))
            if kind == 'meta' and items[i+1][0] != 'meta':
                story.append(Spacer(1, 10))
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

    for kind, copy, args in blocks('brief'):
        if kind == 'h1':
            if args[0] > 1:
                c.showPage()
            page(args[0], copy)
        elif kind == 'rule':
            rule(*args)
        elif kind == 'plate':
            plate(*args)
        elif kind == 'text':
            x, y, size, face, colour, align = args
            available = (span * .72 if size == 40 else span / 3 if y in (567, 586) else half if y == 612 else span)
            if pdfmetrics.stringWidth(copy, face, size) > available:
                raise ValueError(f'Brief heading too long: {copy}')
            text(x, y, copy, size, face, colors.HexColor(colour), align)
        elif kind == 'paragraph':
            x, y, width, limit, size, leading, colour = args
            paragraph(x, y, width, copy, limit, size, leading, colors.HexColor(colour))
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
    reference_blocks = [body for kind, body, _ in blocks('manuscript') if kind == 'ref']
    if reference_blocks != [f'[{i+1}] {text}' for i, (_, text) in enumerate(REFS)]:
        raise ValueError('Manuscript references differ from the verified bibliography')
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
    (OUT / 'documents_receipt.json').write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + '\n')
    assert receipt['documents'][brief_pdf.name]['pages'] == 2, 'The brief must be exactly two pages.'
    assert 10 <= receipt['documents'][paper_pdf.name]['pages'] <= 15, 'The paper must be 10–15 pages.'


if __name__ == '__main__':
    main()
