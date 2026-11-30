"""Validate local invented DTOs against unchanged M7 schemas and audit historical bytes."""
import hashlib
import json
import subprocess
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[3]
APP = ROOT / 'apps/anisometric'


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


source = read(APP / 'src/data/source_manifest.json')
assert source['script_sha256'] == sha(APP / 'scripts/prepare_preview.py')
for name, expected in source['source_sha256'].items():
    assert sha(ROOT / name) == expected
for name, expected in source['output_sha256'].items():
    assert sha(APP / 'src/data' / name) == expected
schema = read(ROOT / 'inference/schemas/v1.0.0.json')
Draft202012Validator.check_schema(schema)
fixtures = read(APP / 'src/data/fixtures.json')
assert fixtures['fixture_mode'] == 'synthetic_fixture' and fixtures['not_scientific_evidence']
count = 0
for definition, values in [('PredictionResponse', fixtures['predictions'].values()), ('RankingResponse', fixtures['rankings'].values()), ('PeriodicTableResponse', [fixtures['periodic']])]:
    validator = Draft202012Validator({**schema, '$ref': '#/$defs/' + definition})
    for value in values:
        validator.validate(value)
        assert value['mode'] == 'synthetic_fixture'
        count += 1
claims = read(ROOT / 'results/milestone7/claim_values.json')['claims']
evidence = read(APP / 'src/data/evidence.json')
for key, value in evidence['claims'].items():
    assert claims[key] == value
    assert sha(ROOT / value['source']) == value['source_sha256']
inventory = read(ROOT / 'results/milestone8a/historical_inventory.json')
for name, expected in inventory['sha256'].items():
    if name == '.gitignore':
        original = subprocess.check_output(['git', 'show', inventory['parent_revision'] + ':.gitignore'], cwd=ROOT)
        assert hashlib.sha256(original).hexdigest() == expected
        authorised_append = b'# Anisometric local application\napps/anisometric/node_modules/\napps/anisometric/dist/\napps/anisometric/.vite/\nresults/milestone8a/local/\n'
        assert (ROOT / name).read_bytes() == original + authorised_append
    else:
        assert sha(ROOT / name) == expected, name
receipt = {'passed': True, 'schema_compatible_synthetic_DTOs': count, 'source_bound_aggregate_claims': len(evidence['claims']),
           'historical_paths_unchanged': len(inventory['sha256']) - 1, 'ignore_configuration_only_authorised_append': True, 'frozen_engine_schemas_models_research_unchanged': True,
           'no_new_predictive_experiment': True, 'schema_sha256': sha(ROOT / 'inference/schemas/v1.0.0.json'),
           'fixture_sha256': sha(APP / 'src/data/fixtures.json'), 'evidence_sha256': sha(APP / 'src/data/evidence.json'), 'script_sha256': sha(Path(__file__))}
(ROOT / 'results/milestone8a/fixture_validation.json').write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n')
print(f'Passed {count} synthetic DTOs, {len(evidence["claims"])} aggregate evidence bindings and {len(inventory["sha256"]) - 1} unchanged historical paths plus append-only ignore configuration.')
