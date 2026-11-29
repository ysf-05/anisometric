"""Exercise ignored-input reconstruction in an empty local destination with archived evidence."""

import json
import shutil
from pathlib import Path

import pandas as pd

from bandgap_atlas.data import sha256, write_json
from bandgap_atlas.milestone4 import historical_hashes
from bandgap_atlas.reconstruction import reconstruct

root = Path(__file__).resolve().parents[1]
destination = root / '.cache/m4_fresh_reconstruction'
if destination.exists():
    raise RuntimeError('Reconstruction audit destination already exists; preserve it and choose a new destination')
destination.mkdir()
for name in ['configs/audit.json', 'configs/baselines.json', 'data/raw/matbench_expt_gap.json.gz', *historical_hashes(root)]:
    source, target = root / name, destination / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
before = historical_hashes(root)
receipt = reconstruct(destination, force_check=True)
assert historical_hashes(root) == before
for path in ['results/baselines/local/active_roles.csv', 'results/features/cache/row_index.csv']:
    assert sha256(destination / path) == sha256(root / path)
pd.testing.assert_frame_equal(pd.read_csv(destination / 'results/baselines/local/development_predictions.csv'),
                              pd.read_csv(root / 'results/baselines/local/development_predictions.csv'), rtol=1e-12, atol=1e-12)
write_json(root / 'results/milestone4/reconstruction.json', {
    'empty_destination_rebuilt': True, 'tracked_historical_bytes_preserved': True,
    'features_byte_identical': True, 'roles_byte_identical': True, 'historical_predictions_numerically_reproduced': True,
    'runtime_seconds': receipt['runtime_seconds'], 'copied_ignored_files': len(receipt['copied_ignored_paths']),
    'script_sha256': sha256(Path(__file__)), 'reconstruction_code_sha256': receipt['code_sha256'],
    'scope': 'same-machine fresh data destination with archived metadata; no independent-environment claim'})
print(json.dumps({'runtime_seconds': receipt['runtime_seconds'], 'files_reconstructed': len(receipt['copied_ignored_paths']), 'success': True}, indent=2))
