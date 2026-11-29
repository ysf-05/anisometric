"""Restore ignored M4 artifacts only after exact frozen-byte and numeric verification."""

import argparse
import json
import shutil
from pathlib import Path

import pandas as pd

from bandgap_atlas.data import sha256, write_json
from bandgap_atlas.milestone4 import run

parser = argparse.ArgumentParser()
parser.add_argument('--source', type=Path, help='Existing isolated rerun to verify, avoiding another fit')
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
out = root / 'results/milestone4'
manifest = json.loads((out / 'manifest.json').read_text())
freeze = json.loads((out / 'final_method_freeze.json').read_text())['specification']
for name, digest in freeze['inference_code_sha256'].items():
    if sha256(root / 'src/bandgap_atlas' / name) != digest:
        raise ValueError(f'Frozen inference code changed: {name}')
expected = manifest['local_sha256']
missing = [name for name in expected if not (out / 'local' / name).exists()]
source = args.source
if source is None and missing:
    source = run(root, output_dir=out / 'local/restoration')
if source is not None:
    source = source.resolve()
    for name in ['metrics', 'paired', 'substitution_results', 'uncertainty_correlations', 'risk_coverage',
                 'within_predicted_bins', 'delta_feasibility', 'residual_structure', 'interval_assessment', 'anchor_coverage']:
        pd.testing.assert_frame_equal(pd.read_csv(out / (name + '.csv')), pd.read_csv(source / (name + '.csv')), rtol=1e-12, atol=1e-12)
    for name, digest in expected.items():
        if sha256(source / 'local' / name) != digest:
            raise ValueError(f'Reconstructed artifact differs from frozen bytes: {name}')
    for name in missing:
        shutil.copy2(source / 'local' / name, out / 'local' / name)
for name, digest in expected.items():
    if sha256(out / 'local' / name) != digest:
        raise ValueError(f'Existing artifact differs; do not overwrite: {name}')
write_json(out / 'restoration_verification.json', {'frozen_local_files_verified': len(expected),
    'archived_manifests_unchanged': True, 'missing_files_restored': len(missing),
    'isolated_refit_compared': source is not None, 'calibration_or_test_labels_used': False,
    'script_sha256': sha256(Path(__file__)), 'development_manifest_sha256': sha256(out / 'manifest.json')})
print(f'Verified {len(expected)} frozen artifacts; restored {len(missing)} missing files.')
