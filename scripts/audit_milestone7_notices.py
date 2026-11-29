"""Evidence inventory for local artifacts/notices; no blanket legal release determination."""

import json
import subprocess
from importlib.metadata import distribution
from pathlib import Path

from bandgap_engine.artifacts import sha, write_json

ROOT = Path(__file__).resolve().parents[1]
installed = {}
for name in ['matminer', 'pymatgen', 'pymatgen-core', 'numpy', 'pandas', 'scipy', 'scikit-learn', 'matplotlib', 'xgboost']:
    dist = distribution(name)
    notices = []
    for entry in dist.files or []:
        path = dist.locate_file(entry)
        if path.is_file() and any(word in path.name.lower() for word in ['license', 'licence', 'notice', 'copyright']):
            notices.append({'distribution_relative_path': str(entry), 'sha256': sha(path), 'bytes': path.stat().st_size})
    installed[name] = {'version': dist.version, 'licence_metadata': dist.metadata.get('License'), 'licence_expression': dist.metadata.get('License-Expression'), 'notice_files': notices}
code = """import json
from importlib.metadata import metadata
print(json.dumps({p:{'version':metadata(p)['Version'],'licence':metadata(p).get('License'),'expression':metadata(p).get('License-Expression')} for p in ['reportlab','pypdf','pymupdf','jsonschema']}))
"""
render = json.loads(subprocess.check_output([str(ROOT / '.cache/paper-venv/bin/python'), '-c', code], text=True))
font = ROOT / '.venv/lib/python3.11/site-packages/matplotlib/mpl-data/fonts/ttf/LICENSE_STIX'
(ROOT / 'research/manuscript/STIX_FONT_NOTICE.txt').write_bytes(font.read_bytes())
llvm = ROOT / '.cache/openmp/libomp/23.1.6/LICENSE.TXT'
receipt = {'scope': 'Local inference packaging and manuscript tooling; not legal advice or a complete public-release compliance certification.',
           'runtime_dependency_notices': installed, 'isolated_document_toolchain_metadata': render,
           'document_toolchain_not_shipped_in_scientific_runtime': True, 'font_notice': {'source': str(font.relative_to(ROOT)), 'sha256': sha(font), 'licence': 'SIL OFL 1.1, Matplotlib-converted STIX fonts; notice copied with manuscript source'},
           'native_runtime_notice': {'source': str(llvm.relative_to(ROOT)), 'sha256': sha(llvm), 'licence': 'Apache 2.0 with LLVM Exceptions; exact extracted notice located and read; complete binary redistribution bundle still requires review',
                                    'official_reference': 'https://github.com/llvm/llvm-project/blob/llvmorg-23.1.6/LICENSE.TXT'},
           'source_access': {'UCI': 'Official dataset licence CC BY 4.0 rechecked with licence legal code', 'bandgap_ACS': 'Direct publication still 403; publisher-indexed abstract/SI description accessible; no separate source-record/model/service permission established',
                             'SuperCon': 'Original source-chain terms not independently settled', 'Magpie_tables': 'Pinned installed table signatures/modified-BSD package notice; no table-by-table legal clearance established'},
           'bundles_and_genuine_examples_publicly_distributed': False, 'external_parties_contacted': False,
           'script_sha256': sha(Path(__file__))}
write_json(ROOT / 'results/milestone7/notice_audit.json', receipt)
print('Recorded runtime/document-tool notices, exact LLVM/STIX evidence and unresolved source/model/service rights.')
