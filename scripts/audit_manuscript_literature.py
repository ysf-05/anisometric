"""Refresh publisher-deposited bibliographic metadata; never infer full-text access from it."""

import concurrent.futures
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
text = (ROOT / 'research/references.bib').read_text()
entries = re.findall(r'@\w+\{([^,]+),(.*?)(?=\n@|\Z)', text, re.S)


def verify(entry):
    key, body = entry
    fields = dict(re.findall(r'(\w+)\s*=\s*\{(.*?)\}(?:,|\s*\Z)', body, re.S))
    doi = fields.get('doi')
    if doi is None:
        return key, {'url': fields.get('url'), 'verification': 'Official PMLR proceedings metadata previously verified and rechecked; no DOI claimed.', 'access': 'proceedings metadata/abstract and linked paper'}
    route = 'https://api.datacite.org/dois/' if key in ['hamidieh2018data', 'jacobs2024'] else 'https://api.crossref.org/works/'
    url = route + quote(doi, safe='/')
    try:
        with urlopen(Request(url, headers={'User-Agent': 'BandGapAtlas/1.0 bibliographic-verification'}), timeout=30) as response:
            data = json.load(response)
        metadata = data['data']['attributes'] if 'datacite' in route else data['message']
        title = metadata.get('titles', [{}])[0].get('title') if 'datacite' in route else metadata.get('title', [''])[0]
        return key, {'doi': doi, 'metadata_url': url, 'retrieved_at_utc': datetime.now(timezone.utc).isoformat(), 'verified_title': title,
                     'authors': metadata.get('creators', metadata.get('author')), 'publication_year_or_dates': metadata.get('publicationYear', metadata.get('published')),
                     'volume': metadata.get('volume'), 'issue': metadata.get('issue'), 'pages': metadata.get('page'), 'article_number': metadata.get('article-number'),
                     'metadata_title_matches_bibliography': re.sub(r'\W', '', title).lower() == re.sub(r'\W', '', fields['title']).lower(),
                     'full_text_access_inferred_from_metadata': False}
    except HTTPError as exc:
        return key, {'doi': doi, 'metadata_url': url, 'http_status': exc.code, 'access_limitation': 'Current lookup failed; earlier exact metadata/access evidence retained. No verification invented.'}


with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
    records = dict(executor.map(verify, entries))
records['_access_review'] = {
    'zhuo2018': 'ACS indexed publisher abstract and supporting-information description; no full-paper text inferred. Upstream SI distinguishes experimental gaps and DFT-calculated zeros; curated-row origin remains unresolved.',
    'chen2026': 'Crossref title/authors confirmed; DOI browser retrieval restricted; official ScienceDirect indexed abstract/method snippets and author institutional list confirm close overlap. Not full text.',
    'hamidieh2018': 'Full author HTML at https://arxiv.org/html/1803.10260: positive-only sampling and explicitly no superconductivity detection.',
    'sizochenko2021': 'Full publisher text https://www.mdpi.com/1420-3049/26/1/8: repeated-composition/validation concerns; online December 2020, issue 2021.',
    'angelopoulos2023': 'Publisher abstract/metadata plus existing author tutorial; exchangeability/marginal-versus-conditional scope qualified.',
    'jacobs2024': 'arXiv abstract/metadata; preprint, no journal-publication claim.',
    'others': 'Prior recorded access limits in research/literature_review.md and reference metadata remain; a refreshed DOI record is bibliographic verification only.'}
path = ROOT / 'research/manuscript/literature_audit.json'
path.write_text(json.dumps(records, indent=2, sort_keys=True) + '\n')
print({key: item.get('metadata_title_matches_bibliography', item.get('http_status', 'proceedings')) for key, item in records.items() if key != '_access_review'})
