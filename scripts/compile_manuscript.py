"""Reproducible academic PDF typesetting with embedded fonts, native vector figures and references."""

import csv
import hashlib
import html
import json
import re
from pathlib import Path

import pymupdf
from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    CondPageBreak,
    Flowable,
    KeepTogether,
    LongTable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'research/manuscript'
OUTPUT = ROOT / 'output/pdf'
OUTPUT.mkdir(parents=True, exist_ok=True)
CACHE = ROOT / '.cache/manuscript'
CACHE.mkdir(parents=True, exist_ok=True)
fonts = ROOT / '.venv/lib/python3.11/site-packages/matplotlib/mpl-data/fonts/ttf'
for name, file in [('Academic', 'STIXGeneral.ttf'), ('Academic-Bold', 'STIXGeneralBol.ttf'), ('Academic-Italic', 'STIXGeneralItalic.ttf'), ('Academic-BoldItalic', 'STIXGeneralBolIta.ttf')]:
    pdfmetrics.registerFont(TTFont(name, str(fonts / file)))
pdfmetrics.registerFontFamily('Academic', normal='Academic', bold='Academic-Bold', italic='Academic-Italic', boldItalic='Academic-BoldItalic')
WIDTH, HEIGHT = A4
MARGIN = 62
FRAME_WIDTH = WIDTH - 2 * MARGIN
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='PaperTitle', fontName='Academic-Bold', fontSize=18, leading=21, spaceAfter=13))
styles.add(ParagraphStyle(name='PaperBody', fontName='Academic', fontSize=10.6, leading=14.2, alignment=TA_JUSTIFY, spaceAfter=7, allowWidows=0, allowOrphans=0))
styles.add(ParagraphStyle(name='PaperHeading', fontName='Academic-Bold', fontSize=12, leading=15, spaceBefore=12, spaceAfter=6, keepWithNext=True))
styles.add(ParagraphStyle(name='PaperAbstract', parent=styles['PaperBody'], fontSize=10, leading=13.4))
styles.add(ParagraphStyle(name='PaperCaption', fontName='Academic', fontSize=8.7, leading=11.2, alignment=TA_LEFT, spaceAfter=9))
styles.add(ParagraphStyle(name='PaperTableTitle', parent=styles['PaperCaption'], keepWithNext=False))
styles.add(ParagraphStyle(name='PaperNote', fontName='Academic-Italic', fontSize=8.5, leading=10.5, spaceAfter=7))
styles.add(ParagraphStyle(name='PaperReference', fontName='Academic', fontSize=9, leading=11.6, leftIndent=18, firstLineIndent=-18, spaceAfter=6))
styles.add(ParagraphStyle(name='PaperTable', fontName='Academic', fontSize=7.7, leading=9.5, wordWrap='LTR', splitLongWords=True))
styles.add(ParagraphStyle(name='PaperTableHeader', parent=styles['PaperTable'], fontName='Academic-Bold', fontSize=7.6))

bib = {}
for key, body in re.findall(r'@\w+\{([^,]+),(.*?)(?=\n@|\Z)', (SOURCE / 'references.bib').read_text(), re.S):
    bib[key] = dict(re.findall(r'(\w+)\s*=\s*\{(.*?)\}(?:,|\s*\Z)', body, re.S))
figure_manifest = json.loads((SOURCE / 'figure_sources.json').read_text())['figures']
tables = json.loads((SOURCE / 'supplementary_tables.json').read_text())


def clean(text):
    return text.replace('–', '-').replace('—', '-').replace('‑', '-').replace('−', '-').replace('R2', 'R²')


def rich(text, citations):
    text = html.escape(clean(text))
    text = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', text)
    def cite(match):
        keys = [key.strip().lstrip('@') for key in match.group(1).split(';')]
        links = []
        for key in keys:
            if key not in bib:
                raise ValueError('Unknown bibliography key: ' + key)
            if key not in citations:
                citations.append(key)
            links.append(f'<link href="#ref_{key}">{citations.index(key) + 1}</link>')
        return '[' + ', '.join(links) + ']'
    return re.sub(r'\[@([^\]]+)\]', cite, text)


class VectorFigure(Flowable):
    def __init__(self, path, positions):
        super().__init__()
        self.path, self.positions = path, positions
        page = PdfReader(path).pages[0]
        ratio = float(page.mediabox.height) / float(page.mediabox.width)
        self.width, self.height = FRAME_WIDTH, FRAME_WIDTH * ratio

    def draw(self):
        x, y = self.canv.absolutePosition(0, 0)
        self.positions.append({'page': self.canv.getPageNumber() - 1, 'x': x, 'y': y, 'width': self.width, 'height': self.height, 'path': str(self.path.relative_to(ROOT))})


def header(canvas, doc):
    canvas.saveState()
    canvas.setFont('Academic', 7.3)
    canvas.setFillColor(colors.HexColor('#444444'))
    canvas.drawString(MARGIN, HEIGHT - 35, 'BANDGAPATLAS / MATERIALS INFORMATICS')
    canvas.drawRightString(WIDTH - MARGIN, HEIGHT - 35, 'Independent review version · 29 November 2026')
    canvas.setStrokeColor(colors.HexColor('#888888'))
    canvas.setLineWidth(.35)
    canvas.line(MARGIN, HEIGHT - 42, WIDTH - MARGIN, HEIGHT - 42)
    canvas.drawString(MARGIN, 30, 'Research manuscript; substantial AI assistance disclosed')
    canvas.drawRightString(WIDTH - MARGIN, 30, str(doc.page))
    canvas.restoreState()


ALIASES = {'chemical_system': 'System', 'random_composition': 'Random', 'composition_median_label': 'Median label', 'composition_balanced_measurement': 'Measurement',
           'strict_eligible': 'Eligible', 'fallback': 'Fallback', 'all': 'All', 'base_xgboost': 'Base ML', 'fractions_xgboost': 'Fractions', 'combined_xgboost': 'Combined',
           'historical_knn': 'kNN', 'strict_selected': 'Strict correction', 'generic_selected': 'Generic correction', 'generic_eligible_masked': 'Generic masked',
           'pure_strict': 'Pure strict', 'generic_one': 'Generic neighbour', 'ensemble_mean': 'Ensemble mean', 'systems_and_anchors': 'Combined blocks', 'analogue_graph': 'Graph blocks',
           'predicted_window': 'Predicted window', 'stratified_all': 'Stratified', 'predicted_gap_proxy': 'Predicted gap', 'predicted_gap_scale': 'OOF gap scale',
           'family_Fe_and_pnictogen_or_chalcogen': 'Fe proxy', 'family_Cu_and_O': 'Cu+O proxy', 'family_other': 'Other proxy',
           'single_measurement': 'Single measurement', 'repeated_measurement': 'Repeated measurements', 'without_top5_systems': 'Without top 5', 'constant_scale': 'Standard',
           'secondary_ensemble_scale': 'Secondary adaptive'}
HEADERS = {'regime': 'Workflow', 'method': 'Method', 'subgroup': 'Population', 'compositions': 'n comp.', 'records': 'n records', 'representation': 'Representation', 'condition': 'Fit', 'element': 'Element', 'variant': 'Variant',
           'mae_eV': 'MAE / eV', 'rmse_eV': 'RMSE / eV', 'r2': 'R²', 'max_ae_eV': 'Max AE / eV', 'top_1pct_absolute_error_share': 'Top 1% share', 'delta_mae_eV': 'Δ MAE / eV', 'ci_low_eV': 'CI lower / eV', 'ci_high_eV': 'CI upper / eV',
           'harmed_fraction': 'Harmed fraction', 'block_kind': 'Blocks', 'spearman': 'Spearman ρ', 'measure': 'Indicator', 'policy': 'Retention', 'mean_predicted_gap_eV': 'Mean pred. / eV', 'observed_zero_fraction': 'Zero fraction',
           'retained_ensemble': 'Retained SD', 'retained_reference': 'Retained ref.', 'reference': 'Reference', 'delta_risk_eV': 'Δ risk / eV', 'composition_coverage': 'Coverage', 'mean_width_eV': 'Mean width / eV', 'p90_width_eV': 'P90 width / eV',
           'window': 'Window', 'budget': 'K', 'hits_low': 'Hits lower', 'hits_high': 'Hits upper', 'selected_systems': 'Systems', 'enrichment_low': 'Enrichment', 'estimand': 'Estimand', 'MAE_K': 'MAE / K', 'RMSE_K': 'RMSE / K', 'R2': 'R²',
           'rho_error': 'ρ error', 'rho_predicted_temperature': 'ρ predicted Tc', 'rho_reported_median_temperature': 'ρ reported Tc', 'retained_compositions': 'Retained', 'normalised_risk': 'Relative risk', 'mean_predicted_Tc_K': 'Mean pred. / K',
           'mean_reported_Tc_K': 'Mean label / K', 'delta_MAE_K': 'Δ MAE / K', 'ci_low_K': 'CI lower / K', 'ci_high_K': 'CI upper / K', 'comparison': 'Comparison', 'scale_K': 'Scale / K', 'blocks': 'Blocks', 'fallback_to_global': 'Fallback', 'mean_reported_median_Tc_K': 'Mean label / K'}


def filter_row(row, filters):
    for key, expected in filters.items():
        allowed = expected if isinstance(expected, list) else [expected]
        if not any(str(value) == row[key] or (isinstance(value, (float, int)) and row[key] and float(row[key]) == value) for value in allowed):
            return False
    return True


def table_flow(name, number):
    spec = tables[name]
    with (ROOT / spec['source']).open() as handle:
        rows = [row for row in csv.DictReader(handle) if filter_row(row, spec['filters'])]
    assert len(rows) == spec['rows'] and rows
    columns = spec['columns']
    data = [[Paragraph(html.escape(HEADERS.get(c, c.replace('_', ' '))), styles['PaperTableHeader']) for c in columns]]
    for row in rows:
        cells = []
        for column in columns:
            value = row[column]
            if value == '':
                value = '-'
            elif column in ['regime', 'method', 'subgroup', 'measure', 'reference', 'comparison', 'representation', 'condition', 'variant', 'block_kind', 'estimand']:
                value = ALIASES.get(value, value.replace('_', ' '))
            else:
                try:
                    numeric = float(value)
                    value = str(int(numeric)) if column in ['records', 'compositions', 'budget', 'hits_low', 'hits_high', 'selected_systems', 'retained_ensemble', 'retained_reference', 'retained_compositions', 'systems', 'bin', 'quintile'] else f'{numeric:.4f}'
                except ValueError:
                    pass
            cells.append(Paragraph(html.escape(clean(value)), styles['PaperTable']))
        data.append(cells)
    weights = []
    for c in columns:
        weights.append(1.65 if c in ['method', 'reference', 'comparison', 'subgroup', 'variant', 'estimand'] else 1.1 if c in ['regime', 'representation', 'measure', 'block_kind'] else .85)
    widths = [FRAME_WIDTH * w / sum(weights) for w in weights]
    result = LongTable(data, colWidths=widths, repeatRows=1, hAlign='LEFT', splitByRow=1)
    result.setStyle(TableStyle([('LINEABOVE', (0, 0), (-1, 0), .6, colors.black), ('LINEBELOW', (0, 0), (-1, 0), .4, colors.black), ('LINEBELOW', (0, -1), (-1, -1), .4, colors.black),
                               ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 3), ('RIGHTPADDING', (0, 0), (-1, -1), 3), ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3)]))
    source_hash = hashlib.sha256((ROOT / spec['source']).read_bytes()).hexdigest()
    flows = [Paragraph(f'<b>Table S{number}.</b> {html.escape(spec["title"])} ({len(rows)} rows).', styles['PaperTableTitle']), result,
            Paragraph(html.escape('Source: ' + spec['source'] + '; SHA-256 ' + source_hash[:16] + '...; complete hash and full columns in supplementary_tables.json / table_source_manifest.json.'), styles['PaperNote']), Spacer(1, 7)]
    if len(rows) <= 12:
        return [KeepTogether(flows)]
    # Reserve caption + header + at least three rows without keeping an entire multipage table together.
    sample = LongTable(data[:4], colWidths=widths, repeatRows=1)
    sample.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3)]))
    needed = sample.wrap(FRAME_WIDTH, HEIGHT)[1] + flows[0].wrap(FRAME_WIDTH, HEIGHT)[1] + 20
    return [CondPageBreak(needed), *flows]


def references(citations):
    result = [Paragraph('References', styles['PaperHeading'])]
    for i, key in enumerate(citations, 1):
        entry = bib[key]
        authors = entry.get('author', 'Source metadata').split(' and ')
        author_text = '; '.join(authors[:6]) + ('; et al.' if len(authors) > 6 else '')
        venue = entry.get('journal', entry.get('publisher', entry.get('booktitle', 'Preprint')))
        fields = [author_text, '(' + entry.get('year', '') + ').', entry['title'] + '.', venue + '.', entry.get('volume', ''), entry.get('pages', entry.get('eid', ''))]
        text = html.escape(clean(' '.join(str(v) for v in fields if v)))
        url = entry.get('url')
        if url:
            label = entry.get('doi', url)
            text += f' <link href="{html.escape(url, quote=True)}" color="#174d78">{html.escape(label)}</link>'
        result.append(KeepTogether([Paragraph(f'<a name="ref_{key}"/>{i}. {text}', styles['PaperReference'])]))
    return result


def compile_one(source_name, filename):
    citations, positions, story = [], [], []
    source = (SOURCE / source_name).read_text()
    in_abstract = False
    table_number = 0
    for block in re.split(r'\n\s*\n', source):
        block = block.strip()
        if not block:
            continue
        if block.startswith('# '):
            story.append(Paragraph(rich(block[2:], citations), styles['PaperTitle']))
        elif block.startswith('## '):
            title = block[3:]
            in_abstract = title == 'Abstract'
            story.append(Paragraph(rich(title, citations), styles['PaperHeading']))
        elif block.startswith('[[figure:'):
            key = block.removeprefix('[[figure:').removesuffix(']]')
            figure = figure_manifest[key]
            vector = VectorFigure(SOURCE / 'figures' / (figure['stem'] + '.pdf'), positions)
            caption = Paragraph('<b>Figure ' + str(figure['number']) + '.</b> ' + html.escape(clean(figure['caption'])), styles['PaperCaption'])
            story.append(KeepTogether([Spacer(1, 5), vector, Spacer(1, 5), caption]))
        elif block.startswith('[[table:'):
            name = block.removeprefix('[[table:').removesuffix(']]')
            table_number += 1
            story.extend(table_flow(name, table_number))
        else:
            style = styles['PaperAbstract'] if in_abstract else styles['PaperBody']
            if block.startswith('Research manuscript for independent review.'):
                style = styles['PaperNote']
            story.append(Paragraph(rich(block.replace('\n', ' '), citations), style))
    story.extend(references(citations))
    intermediate = CACHE / filename
    document = SimpleDocTemplate(str(intermediate), pagesize=A4, rightMargin=MARGIN, leftMargin=MARGIN, topMargin=57, bottomMargin=49,
                                 title='BandGapAtlas Research Paper' if source_name == 'main.md' else 'BandGapAtlas Supplementary Information', author='Author metadata pending researcher confirmation',
                                 subject='Reported-label materials prediction, chemical generalisation and reliability', pageCompression=1, invariant=1)
    document.build(story, onFirstPage=header, onLaterPages=header)
    reader = PdfReader(intermediate)
    writer = PdfWriter()
    writer.clone_document_from_reader(reader)
    for placement in positions:
        figure_page = PdfReader(ROOT / placement['path']).pages[0]
        factor = placement['width'] / float(figure_page.mediabox.width)
        transform = Transformation().scale(factor, factor).translate(placement['x'], placement['y'])
        writer.pages[placement['page']].merge_transformed_page(figure_page, transform, over=True)
    destination = OUTPUT / filename
    with destination.open('wb') as handle:
        writer.write(handle)
    return {'source': str((SOURCE / source_name).relative_to(ROOT)), 'pdf': str(destination.relative_to(ROOT)), 'pages': len(writer.pages),
            'figure_placements': positions, 'citation_keys': citations, 'word_count_excluding_references': len(re.findall(r'\b[\w.-]+\b', re.sub(r'\[\[figure:.*?\]\]', '', source))),
            'pdf_sha256': hashlib.sha256(destination.read_bytes()).hexdigest()}


reports = [compile_one('main.md', 'BandGapAtlas_Research_Paper.pdf'), compile_one('supplementary.md', 'BandGapAtlas_Supplementary_Information.pdf')]
table_manifest = {name: {**spec, 'source_sha256': hashlib.sha256((ROOT / spec['source']).read_bytes()).hexdigest()} for name, spec in tables.items()}
(SOURCE / 'table_source_manifest.json').write_text(json.dumps(table_manifest, indent=2, sort_keys=True) + '\n')
report = {'documents': reports, 'vector_figures_preserved': True, 'toolchain': 'ReportLab paragraphs/tables + embedded STIX fonts + pypdf vector overlays; PyMuPDF render/extraction QA',
          'toolchain_lock_sha256': hashlib.sha256((ROOT / 'paper/requirements.lock').read_bytes()).hexdigest(), 'compiler_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
(SOURCE / 'compilation.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
for result in reports:
    print(result['pdf'], result['pages'], 'pages;', result['word_count_excluding_references'], 'source words')
# Stable suggested-path copies are byte-identical deliverables, not separate renderings.
for report in reports:
    (SOURCE / Path(report['pdf']).name).write_bytes((ROOT / report['pdf']).read_bytes())
# Render every page to the ignored QA directory; output filenames are deterministic.
for result in reports:
    with pymupdf.open(ROOT / result['pdf']) as pdf:
        dest = CACHE / Path(result['pdf']).stem
        dest.mkdir(exist_ok=True)
        for old_page in dest.glob('page-*.png'):
            old_page.unlink()
        for i, page in enumerate(pdf):
            page.get_pixmap(matrix=pymupdf.Matrix(1.2, 1.2), alpha=False).save(dest / f'page-{i + 1:03d}.png')
