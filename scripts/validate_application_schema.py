"""Validate every synthetic state and genuine local response against Draft 2020-12 schemas."""

import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
schema_path = ROOT / 'inference/schemas/v1.0.0.json'
schema = json.loads(schema_path.read_text())
Draft202012Validator.check_schema(schema)


def check(document, definition):
    specification = {'$schema': schema['$schema'], '$defs': schema['$defs'], '$ref': '#/$defs/' + definition}
    Draft202012Validator(specification).validate(document)


manifest = json.loads((ROOT / 'inference/fixtures/v1/manifest.json').read_text())
for item in manifest['fixtures'].values():
    path = ROOT / 'inference/fixtures/v1' / item['file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256']
    envelope = json.loads(path.read_text())
    assert envelope['fixture_mode'] == 'synthetic_fixture' and envelope['not_scientific_evidence']
    check(envelope['payload'], item['schema_definition'])
local = ROOT / 'results/inference_v1/local/demo'
for name, definition in [('bandgap', 'PredictionResponse'), ('conditional_tc', 'PredictionResponse'), ('ranking', 'RankingResponse'), ('comparison', 'ComparisonResponse'), ('projection', 'ProjectionResponse'), ('periodic', 'PeriodicTableResponse'), ('registry', 'RegistryResponse')]:
    check(json.loads((local / (name + '.json')).read_text()), definition)
check(json.loads((ROOT / 'results/inference_v1/research_evidence.json').read_text()), 'ResearchEvidence')
requests = [('PredictionRequest', {'property_id': 'experimental_bandgap_eV', 'candidates': [{'formula': 'ZnO'}]}),
            ('RankingRequest', {'property_id': 'experimental_bandgap_eV', 'candidates': [{'formula': 'ZnO'}], 'target_range': [.8, 2.5], 'budget': 20})]
for definition, document in requests:
    check(document, definition)
(ROOT / 'results/inference_v1/schema_validation.json').write_text(json.dumps({'passed': True, 'draft': '2020-12', 'definitions': len(schema['$defs']),
 'synthetic_payloads_validated': len(manifest['fixtures']), 'genuine_response_kinds_validated': 7, 'aggregate_evidence_validated': True, 'request_examples_validated': 2,
 'schema_sha256': hashlib.sha256(schema_path.read_bytes()).hexdigest(), 'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},indent=2,sort_keys=True)+'\n')
print('Application schema passed: all synthetic payloads, genuine response kinds, requests and saved evidence.')
