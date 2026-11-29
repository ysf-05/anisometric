"""Apply small-population sharing suppression to existing fits; no numerical refit."""

import json
from pathlib import Path

import pandas as pd

from bandgap_atlas.data import sha256, write_json
from bandgap_atlas.domains import risk_coverage
from bandgap_atlas.m3_statistics import shareable

root = Path(__file__).resolve().parents[1]
out = root / 'results/milestone3'
for location in [out, out / 'local/reproduction']:
    config = json.loads((location / 'manifest.json').read_text())['configuration']
    d = pd.read_csv(location / 'local/distances.csv')
    risk = risk_coverage(d, config['risk_coverages'], config['random_rejection_seed'], config['random_rejection_replicates'])
    shareable(risk).to_csv(location / 'risk_coverage.csv', index=False)
    manifest_path = location / 'manifest.json'
    original = manifest_path.read_bytes()
    archive = location / 'local/manifest_before_sharing_fix.json'
    if not archive.exists():
        archive.write_bytes(original)
    manifest = json.loads(original)
    manifest['aggregate_sha256']['risk_coverage.csv'] = sha256(location / 'risk_coverage.csv')
    manifest['postfit_sharing_amendment'] = {
        'change': 'Suppress record-risk/random-risk/threshold fields as well as MAE where fewer than 10 records; no fit or scientific metric changed',
        'script_sha256': sha256(Path(__file__)),
        'sharing_code_sha256': sha256(root / 'src/bandgap_atlas/m3_statistics.py'),
        'prefinalisation_manifest_sha256': sha256(archive)}
    write_json(manifest_path, manifest)
pd.testing.assert_frame_equal(pd.read_csv(out / 'risk_coverage.csv'), pd.read_csv(out / 'local/reproduction/risk_coverage.csv'), rtol=1e-12, atol=1e-12)
path = out / 'reproducibility.json'
result = json.loads(path.read_text())
result.setdefault('source_manifest_at_rerun_sha256', result['source_manifest_sha256'])
result['source_manifest_sha256'] = sha256(out / 'manifest.json')
result['postfit_sharing_suppression_reproduced'] = True
write_json(path, result)
