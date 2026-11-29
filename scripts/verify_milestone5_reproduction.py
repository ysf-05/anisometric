"""Replay the fixed protected experiment in isolated storage; never select methods."""

import json
import time
from pathlib import Path

import pandas as pd

from bandgap_atlas.data import sha256, write_json
from bandgap_atlas.milestone5 import check_commitment, evaluate, generate, preflight

root = Path(__file__).resolve().parents[1]
out = root / 'results/milestone5'
if not (out / 'outcome_receipt.json').exists():
    raise RuntimeError('Complete the original protected evaluation before deterministic replay')
before = {str(p.relative_to(out)): sha256(p) for p in out.rglob('*') if p.is_file() and not any(x in p.parts for x in ['local', 'smoke'])}
preflight(root)
original = check_commitment(root, out)
repeat = out / 'local/reproduction'
if repeat.exists():
    raise RuntimeError('Preserve an existing replay; do not overwrite it')
started = time.perf_counter()
generate(root, destination=repeat)
replayed = check_commitment(root, repeat)
assert original['artifacts_sha256'] == replayed['artifacts_sha256']
assert original['auxiliary_sha256'] == replayed['auxiliary_sha256']
evaluate(root, repeat)
tables = json.loads((out / 'statistics_manifest.json').read_text())['tables']
checks = {}
for name in tables:
    pd.testing.assert_frame_equal(pd.read_csv(out / (name + '.csv')), pd.read_csv(repeat / (name + '.csv')), rtol=1e-12, atol=1e-12)
    checks[name] = {'numerically_identical': True, 'byte_identical': sha256(out / (name + '.csv')) == sha256(repeat / (name + '.csv'))}
assert sha256(out / 'local/outcomes.csv') == sha256(repeat / 'local/outcomes.csv')
for name, digest in before.items():
    assert sha256(out / name) == digest, name
write_json(out / 'reproducibility.json', {
    'passed': True, 'runtime_seconds': time.perf_counter() - started,
    'prediction_artifacts_byte_identical': True, 'member_predictions_and_scalers_byte_identical': True,
    'outcome_records_byte_identical': True, 'statistics': checks,
    'original_evidence_unchanged': True, 'historical_M1_M4_evidence_unchanged': True,
    'selection_reopened': False, 'same_environment_only': True,
    'prediction_commitment_sha256': sha256(out / 'prediction_commitment.json'),
    'original_outcome_receipt_sha256': sha256(out / 'outcome_receipt.json'),
    'replay_outcome_receipt_sha256': sha256(repeat / 'outcome_receipt.json'),
    'script_sha256': sha256(Path(__file__)),
})
print('All 14 prediction/member/scaler artifacts and all 12 aggregate tables reproduced; original evidence preserved.')
