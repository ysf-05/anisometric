"""Read the two editable texts, checking their frozen evidence before rendering."""
import hashlib
import json
import re
from pathlib import Path

import paper_evidence

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / 'paper'
RECEIPT = ROOT / 'results/publication/documents_receipt.json'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def blocks(name):
    receipt = json.loads(RECEIPT.read_text())
    claims = paper_evidence.claims()
    for key, frozen in receipt['claims'].items():
        if any(claims[key][field] != value for field, value in frozen.items()):
            raise ValueError(f'Changed study evidence: {key}')
    layout = json.loads((PAPER / (name + '.layout.json')).read_text())
    raw = (PAPER / (name + '.md')).read_text().strip()
    parts = re.split(r'(?m)^<!-- (.+?) -->\n', raw)
    if parts[0] or len(parts) != 2 * len(layout) + 1:
        raise ValueError(f'Unexpected section count in {name}')
    for index, spec in enumerate(layout):
        marker, body = parts[2 * index + 1:2 * index + 3]
        kind = spec['kind']
        prefix = {'title': '# ', 'h1': '## ', 'h2': '### '}.get(kind, '')
        if marker != f'{name}-{index + 1:03} {kind}' or not body.startswith(prefix):
            raise ValueError(f'Missing or misplaced block near {marker}')
        body = body[len(prefix):].strip()
        numbers = re.findall(r'[+−-]?\d+(?:[,.]\d+)*%?', body)
        if not body or numbers != spec['numbers'] or ('hash' in spec and digest(body.encode()) != spec['hash']):
            raise ValueError(f'Check numbers or protected content in {marker}')
        for key in spec['claims']:
            display = re.sub(r'(?<![\w.])-(?=\d)', '−', claims[key]['text'])
            if display not in body:
                raise ValueError(f'Missing {key} in {marker}')
        if kind in ('figure', 'plate'):
            for ext in ('.png', '.pdf'):
                filename = spec['args'][0] + ext
                image = ROOT / 'research/manuscript_v2/figures' / filename
                if digest(image.read_bytes()) != receipt['figures_sha256'][filename]:
                    raise ValueError(f'Unverified figure {filename}')
        yield kind, body, spec['args']


def rows(markdown):
    return [[cell.strip() for cell in line.strip('|').split('|')]
            for i, line in enumerate(markdown.splitlines()) if i != 1]
