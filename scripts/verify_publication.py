"""Check editable document structure and (optionally) full parity to the preserved edition."""
from argparse import ArgumentParser
from pathlib import Path
import json
from zipfile import ZipFile

import pymupdf
from docx import Document
from lxml import etree
from publication_source import ROOT, RECEIPT, blocks, digest

parser = ArgumentParser()
parser.add_argument('--word', type=Path, default=ROOT / 'paper/editable')
parser.add_argument('--baseline', action='store_true')
args = parser.parse_args()
receipt = json.loads(RECEIPT.read_text())
for name in ('brief', 'manuscript'):
    word = args.word / (name + '.docx')
    source = list(blocks(name))
    document = Document(word)
    with ZipFile(word) as z:
        xml = etree.fromstring(z.read('word/document.xml'))
    math = xml.findall('.//{http://schemas.openxmlformats.org/officeDocument/2006/math}oMath')
    assert len(math) == sum(kind == 'eq' for kind, *_ in source)
    assert len(document.tables) == (4 if name == 'manuscript' else 1)
    assert len(document.inline_shapes) == sum(kind in ('figure', 'plate') for kind, *_ in source)
    assert any(p.style.name == 'Heading 1' for p in document.paragraphs)
    print(name, len(document.paragraphs), 'paragraphs,', len(math), 'equations,',
          len(document.tables), 'tables,', len(document.inline_shapes), 'figures')
for name, meta in receipt['documents'].items():
    original = ROOT / 'output/pdf' / name
    assert digest(original.read_bytes()) == meta['sha256'], name
    with pymupdf.open(original) as base, pymupdf.open(ROOT / '.cache/publication/pdf' / name) as draft:
        if args.baseline:
            assert len(draft) == len(base)
            for index, page in enumerate(draft):
                assert page.get_text() == base[index].get_text(), (name, index, 'text')
                assert page.get_pixmap().samples == base[index].get_pixmap().samples, (name, index, 'pixels')
        print(name, len(draft), 'pages', 'matched' if args.baseline else 'for review')
