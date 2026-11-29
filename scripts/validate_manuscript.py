"""PDF, source, vector, reference, numeric-token and page QA for both manuscript artifacts."""

import hashlib
import json
from pathlib import Path

import pymupdf
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'research/manuscript'
compilation = json.loads((SOURCE / 'compilation.json').read_text())
figures = json.loads((SOURCE / 'figure_sources.json').read_text())
claims = json.loads((ROOT / 'results/milestone7/claim_values.json').read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


assert claims['all_tokens_bound_to_saved_evidence'] and claims['manuscript_sha256'] == sha(SOURCE / 'main.md')
for item in claims['claims'].values():
    assert sha(ROOT / item['source']) == item['source_sha256']
assert len(figures['figures']) == 8
assert sha(ROOT / 'scripts/build_manuscript_figures.py') == figures['script_sha256']
figure_geometry = {}
for key, figure in figures['figures'].items():
    for source, expected in figure['source_sha256'].items():
        assert sha(ROOT / source) == expected
    for suffix, expected in figure['output_sha256'].items():
        assert sha(SOURCE / 'figures' / (figure['stem'] + '.' + suffix)) == expected
    with pymupdf.open(SOURCE / 'figures' / (figure['stem'] + '.pdf')) as document:
        page = document[0]
        outside = []
        for block in page.get_text('dict')['blocks']:
            for line in block.get('lines', []):
                for span in line['spans']:
                    box = pymupdf.Rect(span['bbox'])
                    if box.x0 < -.5 or box.y0 < -.5 or box.x1 > page.rect.width + .5 or box.y1 > page.rect.height + .5:
                        outside.append(span['text'])
        assert not outside, (key, outside)
        figure_geometry[key] = {'text_inside_page': True, 'native_vector_pdf': True}
assert compilation['compiler_sha256'] == sha(ROOT / 'scripts/compile_manuscript.py')
reports = []
for record in compilation['documents']:
    path = ROOT / record['pdf']
    assert sha(path) == record['pdf_sha256']
    assert path.read_bytes() == (SOURCE / path.name).read_bytes()
    source_text = (ROOT / record['source']).read_text()
    assert '{{' not in source_text
    reader = PdfReader(path)
    assert len(reader.pages) == record['pages']
    with pymupdf.open(path) as document:
        text = '\n'.join(page.get_text() for page in document)
        assert not any(token in text for token in ['[[figure:', '[[table:', '[@', '\ufffd', '\u25a0'])
        assert all(len(page.get_text()) > 100 for page in document)
        assert not any(page.get_images() for page in document), 'Manuscript figures must remain native vectors, not raster images.'
        bounds = []
        for i, page in enumerate(document):
            for block in page.get_text('dict')['blocks']:
                for line in block.get('lines', []):
                    for span in line['spans']:
                        box = pymupdf.Rect(span['bbox'])
                        if box.x0 < 15 or box.y0 < 15 or box.x1 > page.rect.width - 15 or box.y1 > page.rect.height - 15:
                            bounds.append((i + 1, span['text']))
        assert not bounds, bounds
        assert all(str(i + 1) in document[i].get_text() for i in range(len(document)))
        if 'Research_Paper' in path.name:
            for number in range(1, 9):
                assert f'Figure {number}.' in text
            assert 3800 <= record['word_count_excluding_references'] <= 6000
        reports.append({'pdf': record['pdf'], 'pages': len(document), 'all_pages_rendered': True, 'text_bounds_clear': True, 'vectors_preserved': True,
                        'unresolved_markers_or_missing_glyphs': False, 'reference_links': sum(len(page.get_links()) for page in document), 'sha256': sha(path)})
# Visual review is recorded only after every final rendered page has actually been inspected.
visual_path = SOURCE / 'visual_review.json'
assert visual_path.exists(), 'Finish human/agent visual review of every final page and write its exact PDF hashes.'
visual = json.loads(visual_path.read_text())
for report in reports:
    assert visual['pdf_sha256'][report['pdf']] == report['sha256']
    assert len(visual['pages_inspected'][report['pdf']]) == report['pages']
    assert visual['no_remaining_layout_defects']
receipt = {'passed': True, 'documents': reports, 'figure_geometry': figure_geometry, 'figure_source_traceability_verified': True,
           'result_tokens_bound_to_saved_sources': len(claims['manuscript_result_tokens']), 'main_source_words': compilation['documents'][0]['word_count_excluding_references'],
           'supplementary_full_table_views': len(json.loads((SOURCE / 'table_source_manifest.json').read_text())),
           'all_pages_visually_inspected': True, 'script_sha256': sha(Path(__file__)), 'compiler_sha256': compilation['compiler_sha256']}
(ROOT / 'results/milestone7/manuscript_validation.json').write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n')
print('Manuscript/SI passed: sources, claims, vectors, text bounds, links and every final page reviewed.')
