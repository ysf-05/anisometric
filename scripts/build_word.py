"""Create new Word working copies without modifying existing documents."""
import re
from argparse import ArgumentParser
from html import unescape
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement as el
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from publication_source import ROOT, blocks, rows

INK = '172B3E'
BLUE = '275E9D'
MUTED = '586774'


def rich(p, value, size=None):
    bold = italic = False
    sub = 0
    for text in re.split(r'(<[^>]+>)', value):
        if text.startswith('<'):
            if text in ('<b>', '</b>'):
                bold = text == '<b>'
            if text in ('<i>', '</i>'):
                italic = text == '<i>'
            sub += int(text == '<sub>') - int(text == '</sub>')
        elif text:
            r = p.add_run(unescape(text))
            if bold:
                r.bold = True
            if italic:
                r.italic = True
            if sub:
                r.font.subscript = True
            if size:
                r.font.size = Pt(size)


def equation(p, text):
    """Convert the paper's nested subscript notation into Word math objects."""
    root = el('m:oMath')
    p._p.append(root)
    stack = [root]
    for token in re.split(r'(</?sub>)', re.sub(r'</?(?:font|i)\b[^>]*>', '', text)):
        parent = stack[-1]
        if token == '<sub>':
            obj = el('m:sSub')
            base = el('m:e')
            base.append(parent[-1])
            obj.append(base)
            stack.append(el('m:sub'))
            obj.append(stack[-1])
            parent.append(obj)
        elif token == '</sub>':
            stack.pop()
        else:
            for chunk in re.findall(r'[a-zA-Z]+|.', token):
                r = el('m:r')
                t = el('m:t')
                t.set(qn('xml:space'), 'preserve')
                t.text = chunk
                r.append(t)
                parent.append(r)
    assert len(stack) == 1
    p.alignment = 1


def table(doc, data, widths):
    tbl = doc.add_table(rows=0, cols=len(widths))
    tbl.autofit = False
    for col, w in zip(tbl.columns, widths, strict=True):
        col.width = Mm(168*w/sum(widths))
    for i, values in enumerate(data):
        row = tbl.add_row()
        if not i:
            row._tr.get_or_add_trPr().append(el('w:tblHeader'))
        row._tr.get_or_add_trPr().append(el('w:cantSplit'))
        for cell, v, w in zip(row.cells, values, widths, strict=True):
            cell.width = Mm(168*w/sum(widths))
            shade = el('w:shd')
            shade.set(qn('w:fill'), 'DFEAF6' if not i else 'F1F5FA' if i % 2 else 'FFFFFF')
            cell._tc.get_or_add_tcPr().append(shade)
            p = cell.paragraphs[0]
            p.paragraph_format.keep_with_next = i < len(data) - 1
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.0
            rich(p, v if i else '<b>'+v+'</b>', 8.8)


def build(name, target):
    doc = Document()
    doc.core_properties.author = 'Yusuf Sami'
    doc.core_properties.title = 'Learning beyond familiar chemistry'
    brief = name == 'brief'
    section = doc.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    section.left_margin = section.right_margin = Mm(21)
    section.top_margin = section.bottom_margin = Mm(18)
    section.header_distance = section.footer_distance = Mm(9)
    for style, size, colour in [('Normal', 11.5, INK), ('Title', 29, INK), ('Subtitle', 14, MUTED),
                                ('Heading 1', 18, INK), ('Heading 2', 13, BLUE), ('Caption', 10, MUTED)]:
        font = doc.styles[style].font
        font.name = 'Times New Roman'
        font.size = Pt(size)
        font.color.rgb = RGBColor.from_string(colour)
        for attr in ('asciiTheme', 'hAnsiTheme'):
            doc.styles[style].element.get_or_add_rPr().rFonts.attrib.pop(qn('w:'+attr), None)
    normal = doc.styles['Normal'].paragraph_format
    normal.line_spacing = 1.12
    normal.space_after = Pt(6)
    rich(section.header.paragraphs[0], '<b>anisometric.</b>     '+('RESEARCH BRIEF' if brief else 'RESEARCH PAPER     /     VERSION 2'), 9)
    footer = section.footer.paragraphs[0]
    rich(footer, 'Yusuf Sami    /    Independent research    /    Not peer reviewed                             ', 9)
    page = el('w:fldSimple')
    page.set(qn('w:instr'), 'PAGE')
    footer._p.append(page)
    items = list(blocks(name))
    for i, (kind, value, args) in enumerate(items):
        if kind == 'rule':
            continue
        if kind == 'table':
            table(doc, rows(value), args[0])
            continue
        if brief and 28 <= i <= 33:
            if i == 28:
                table(doc, [[items[j][1] for j in (29,31,33)], [items[j][1] for j in (28,30,32)]], [1,1,1])
            continue
        style = {'title':'Title', 'subtitle':'Subtitle', 'h1':'Heading 1',
                 'h2':'Heading 2', 'caption':'Caption'}.get(kind, 'Normal')
        p = doc.add_paragraph(style=style)
        fmt = p.paragraph_format
        if brief:
            fmt.space_before = Pt(0)
            fmt.space_after = Pt(5)
            fmt.line_spacing = 1.05
        if kind in ('plate','figure'):
            p.alignment = 1
            fmt.keep_with_next = True
            width = 163 if brief else min(165, args[1]*25.4/72)
            p.add_run().add_picture(str(ROOT/'research/manuscript_v2/figures'/(args[0]+'.png')), width=Mm(width))
        elif kind == 'eq':
            equation(p, value)
        else:
            size = {'ref':10, 'meta':9, 'small':10, 'abstract':10.5}.get(kind)
            if kind == 'caption':
                fmt.keep_with_next = value.startswith('<b>Table')
            if value == 'References':
                fmt.page_break_before = True
            if kind == 'ref':
                fmt.keep_together = True
            if brief:
                if kind == 'h1':
                    fmt.page_break_before = args[0] == 2
                    size = 14
                elif kind == 'text':
                    size = 21 if args[2] >= 25 else 12 if args[2] >= 15 else 9
                    value = '<b>'+value+'</b>'
                    fmt.keep_with_next = True
                else:
                    size = 11.5
            rich(p, value, size)
    with target.open('xb') as stream:
        doc.save(stream)


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('directory', type=Path)
    out = parser.parse_args().directory
    out.mkdir(parents=True, exist_ok=True)
    for name in ('manuscript','brief'):
        build(name, out / (name+'.docx'))
