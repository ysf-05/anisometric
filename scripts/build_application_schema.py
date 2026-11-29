"""Versioned transport contract and matching TypeScript types, independent of frontend design."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / 'inference/schemas/v1.0.0.json'


def ref(name):
    return {'$ref': '#/$defs/' + name}


def array(item):
    return {'type': 'array', 'items': item}


def nullable(item):
    return {'anyOf': [item, {'type': 'null'}]}


def obj(properties, required=None, extra=False):
    return {'type': 'object', 'properties': properties, 'required': list(properties) if required is None else required, 'additionalProperties': extra}


string, number, integer, boolean = {'type': 'string'}, {'type': 'number'}, {'type': 'integer'}, {'type': 'boolean'}
hash_value = {'type': 'string', 'pattern': '^[0-9a-f]{64}$'}
mode = {'enum': ['live', 'synthetic_fixture']}
version = {'const': '1.0.0'}
strings, numbers = array(string), array(number)
free = {'type': 'object'}
issue = obj({'code': string, 'message': string})
point = obj({'base': number, 'ensemble_mean': nullable(number), 'analogue_corrected': nullable(number), 'pure_strict': nullable(number)})
interval = obj({'method': {'enum': ['standard_base', 'secondary_adaptive_base']}, 'level': {'enum': [.8, .9, .95]}, 'lower': number, 'upper': number, 'compatible_point': {'const': 'base'}, 'model_version': string, 'status': string})
uncertainty = obj({'ensemble_sd': nullable(number), 'ensemble_members': nullable(numbers), 'predicted_error_scale': nullable(number), 'predicted_bin': nullable(integer), 'intervals': array(ref('Interval'))})
identity = obj({'known_training': boolean, 'previously_evaluated': boolean, 'cohorts': strings, 'new_to_dataset': boolean, 'familiar_chemical_system': boolean, 'unseen_elements': strings})
provenance = obj({'model_version': string, 'research_freeze_sha256': hash_value, 'serving_manifest_sha256': hash_value, 'dataset_doi': string, 'feature_signature_sha256': hash_value,
                  'canonicalisation': string, 'training_identity_sha256': hash_value, 'scientific_status': string, 'licensing': string})
support = obj({'familiar_system': boolean, 'unseen_elements': strings, 'outside_training_feature_indices': array(integer), 'imputed_feature_indices': array(integer),
               'fraction_L1': number, 'robust_RMS': number, 'eligible_anchor_count': integer, 'outside_training_feature_names': strings})
anchor = obj({'canonical_id': string, 'replaced_element': string, 'replacement_element': string, 'distance': number, 'fraction_L1': number, 'preserved_shared_fractions': free, 'selected': boolean})
analogue = obj({'eligible_count': integer, 'selected_anchor': nullable(ref('Anchor')), 'alpha': number, 'residual_contribution': number, 'applied_point_change': number,
                'fallback': boolean, 'disabled_for_known_training': boolean, 'relationship': string, 'experimental_anchor_values_exposed': boolean, 'anchor_value_policy': string})
projection = obj({'coordinates': {'type': 'array', 'items': number, 'minItems': 2, 'maxItems': 2}, 'method': string, 'display_only': {'const': True}, 'projection_version': string, 'not_a_reliability_score': {'const': True}})
node = obj({'id': string, 'role': {'enum': ['query', 'training_analogue']}, 'formula': string}, ['id', 'role'])
edge = obj({'source': string, 'target': string, 'replaced_element': string, 'replacement_element': string, 'distance': number, 'fraction_L1': number, 'preserved_shared_fractions': free, 'selected': boolean})
graph = obj({'nodes': array(ref('GraphNode')), 'edges': array(ref('GraphEdge')), 'layout': {'type': 'null'}, 'relationship_only': {'const': True}})
candidate = obj({'formula': string, 'user_id': string}, ['formula'])
request = obj({'property_id': {'enum': ['experimental_bandgap_eV', 'critical_temperature_K']}, 'candidates': {'type': 'array', 'items': ref('Candidate'), 'maxItems': 1000},
               'model_version': string, 'requested_outputs': {'type': 'array', 'uniqueItems': True, 'items': {'enum': ['base', 'ensemble', 'members', 'error_scale', 'analogue', 'intervals', 'adaptive_intervals', 'classifiers', 'support', 'projection', 'network']}}, 'interval_level': {'enum': [.8, .9, .95]}}, ['property_id', 'candidates'])
row = obj({'row_index': integer, 'user_id': string, 'original_formula': nullable(string), 'canonical_id': nullable(string), 'chemical_system': nullable(string), 'atomic_fractions': nullable(free),
           'identity_status': nullable(ref('IdentityStatus')), 'point': nullable(ref('PointPrediction')), 'uncertainty': nullable(ref('Uncertainty')), 'chemical_support': nullable(ref('ChemicalSupport')),
           'analogue': nullable(ref('Analogue')), 'classifiers': nullable({'type': 'object', 'additionalProperties': obj({'score': number, 'window': numbers, 'calibrated_probability': {'const': False}})}),
           'projection': nullable(ref('Projection')), 'network': nullable(ref('AnalogueGraph')), 'unavailable': {'type': 'object', 'additionalProperties': string}, 'warnings': array(ref('Issue')), 'error': nullable(ref('Issue'))})
summary = obj({name: integer for name in ['input_rows', 'valid_rows', 'invalid_rows', 'unique_valid_compositions', 'duplicate_valid_rows']})
response = obj({'schema_version': version, 'engine_version': version, 'mode': mode, 'property_id': string, 'model_version': string, 'units': {'enum': ['eV', 'K']}, 'target_estimand': string,
                'requested_outputs': strings, 'results': array(ref('PredictionRow')), 'summary': summary, 'provenance': ref('Provenance')})
rank_request = obj({'property_id': {'const': 'experimental_bandgap_eV'}, 'candidates': {'type': 'array', 'items': ref('Candidate'), 'maxItems': 1000}, 'target_range': {'type': 'array', 'items': number, 'minItems': 2, 'maxItems': 2},
                    'budget': {'type': 'integer', 'minimum': 1, 'maximum': 1000}, 'strategy': {'enum': ['point', 'strict_corrected', 'pure_strict', 'classifier', 'ensemble_penalty', 'random']}, 'model_version': string}, ['property_id', 'candidates', 'target_range', 'budget'])
rank_row = obj({'canonical_id': string, 'user_id': string, 'formula': string, 'chemical_system': string, 'prediction': number, 'base_prediction': number, 'ensemble_sd': number, 'score': number,
                'score_components': obj({'midpoint_distance': nullable(number), 'dispersion_penalty': nullable(number), 'classifier_score': nullable(number), 'random_order': nullable(integer)}),
                'analogue': nullable(ref('Analogue')), 'identity_status': ref('IdentityStatus'), 'atomic_fractions': free, 'warnings': array(ref('Issue')), 'rank': integer, 'selected': boolean})
diversity = obj({'compositions': integer, 'chemical_systems': integer, 'elements': strings, 'mean_pairwise_fraction_L1': nullable(number)})
rank_response = obj({'schema_version': version, 'mode': mode, 'property_id': {'const': 'experimental_bandgap_eV'}, 'model_version': string, 'strategy': string, 'units': {'const': 'eV'}, 'score_units': string,
                     'target_range': numbers, 'inclusive_window': {'const': True}, 'window_id': nullable(string), 'requested_budget': integer, 'achieved_unique_budget': integer, 'candidate_compositions': integer,
                     'candidate_pool_sha256': hash_value, 'scientific_status': string, 'historically_evaluated_budgets': array(integer), 'seed': nullable(integer), 'lambda': nullable(number), 'rankings': array(ref('RankingRow')),
                     'selected_diversity': ref('Diversity'), 'pool_diversity': ref('Diversity'), 'input_summary': summary, 'invalid_rows': array(ref('PredictionRow')), 'input_mapping': array(obj({'row_index': integer, 'user_id': string, 'canonical_id': nullable(string), 'error': nullable(ref('Issue'))})),
                     'provenance': ref('Provenance'), 'warning': string})
comparison = obj({'schema_version': version, 'candidate_pool_sha256': nullable(hash_value), 'requested_budget': integer,
                  'strategies': array(obj({'strategy': string, 'achieved_unique_budget': integer, 'diversity': ref('Diversity')})),
                  'comparisons': array(obj({'first': string, 'second': string, 'intersection': integer, 'union': integer, 'jaccard': nullable(number), 'shared_canonical_ids': strings}))}, ['schema_version', 'candidate_pool_sha256', 'strategies', 'comparisons'])
comparison_response = obj({'schema_version': version, 'mode': mode, 'rankings': array(ref('RankingResponse')), 'comparison': ref('CandidateComparison'), 'provenance': ref('Provenance')})
element = obj({'symbol': string, 'name': string, 'atomic_number': integer, 'group': nullable(integer), 'period': integer, 'block': string, 'training_available': boolean, 'training_compositions': integer,
               'candidate_compositions': integer, 'candidate_frequency': nullable(number), 'memberships': array(obj({'canonical_id': string, 'atomic_fraction': number}))})
periodic = obj({'schema_version': version, 'mode': mode, 'property_id': nullable(string), 'model_version': nullable(string), 'training_identity_sha256': nullable(hash_value), 'elements': array(ref('Element')), 'candidate_compositions': integer, 'metadata_source': string, 'importance_scores': {'type': 'null'}})
projection_data = obj({'schema_version': version, 'mode': mode, 'property_id': string, 'model_version': string, 'provenance': ref('Provenance'), 'units': string, 'display_only': {'const': True}, 'points': array(obj({'canonical_id': string, 'user_id': string, 'chemical_system': string, 'coordinates': numbers,
                                                                                                                                       'base_prediction': number, 'ensemble_sd': nullable(number), 'analogue': nullable(ref('Analogue')), 'selection_status': nullable(boolean)})), 'warning': string})
registry_entry = obj({'property_id': string, 'display_name': string, 'units': string, 'target_estimand': string, 'model_version': string, 'dataset_doi': string, 'canonicalisation': string,
                      'capabilities': strings, 'required_warning': string, 'licensing': string, 'projection': free, 'windows': free})
registry_entry['properties'].update({name: value for name, value in {'feature_names': strings, 'feature_signature_sha256': hash_value, 'serving_manifest_sha256': hash_value, 'research_freeze_sha256': hash_value, 'dataset_provenance': free, 'preprocessing': free, 'ensemble': free, 'calibration': nullable(free), 'training_reference': free, 'native_artifact_hashes': free, 'runtime_versions': free, 'uncertainty_definitions': free}.items()})
registry_entry['required'] = list(registry_entry['properties'])
registry = obj({'schema_version': version, 'engine_version': version, 'properties': array(ref('RegistryEntry')), 'limits': obj({'max_candidates': integer, 'max_formula_chars': integer, 'max_nesting': integer})})
evidence = obj({'schema_version': version, 'mode': {'const': 'saved_research_evidence'}, 'tables': {'type': 'object', 'additionalProperties': obj({'source': string, 'source_sha256': hash_value, 'units': string, 'population': string, 'records': array(free)})},
                'warning': string, 'source_code_revision': hash_value | {'pattern': '^[0-9a-f]{40}$'}})
error_response = obj({'schema_version': version, 'error': ref('Issue')})
export_meta = obj({'schema_version': version, 'media_type': {'enum': ['text/csv', 'application/json']}, 'property_id': string, 'model_version': string, 'dataset_doi': string, 'serving_manifest_sha256': hash_value,
                   'spreadsheet_text_cells_escaped': boolean, 'requested_by_user': {'const': True}})
definitions = {'Candidate': candidate, 'Issue': issue, 'PredictionRequest': request, 'PredictionRow': row, 'PredictionResponse': response, 'IdentityStatus': identity, 'PointPrediction': point,
               'Uncertainty': uncertainty, 'Interval': interval, 'ChemicalSupport': support, 'Anchor': anchor, 'Analogue': analogue, 'Projection': projection, 'GraphNode': node, 'GraphEdge': edge, 'AnalogueGraph': graph,
               'Provenance': provenance, 'RankingRequest': rank_request, 'RankingRow': rank_row, 'RankingResponse': rank_response, 'Diversity': diversity, 'CandidateComparison': comparison,
               'ComparisonResponse': comparison_response, 'Element': element, 'PeriodicTableResponse': periodic, 'ProjectionResponse': projection_data, 'RegistryEntry': registry_entry,
               'RegistryResponse': registry, 'ResearchEvidence': evidence, 'ErrorResponse': error_response, 'ExportMetadata': export_meta}
comparison_request = obj({**{key: value for key, value in rank_request['properties'].items() if key != 'strategy'}, 'strategies': {'type': 'array', 'items': rank_request['properties']['strategy'], 'uniqueItems': True, 'maxItems': 6}}, ['property_id', 'candidates', 'target_range', 'budget'])
definitions['ComparisonRequest'] = comparison_request
schema = {'$schema': 'https://json-schema.org/draft/2020-12/schema', '$id': 'urn:bandgapatlas:application:1.0.0', 'title': 'BandGapAtlas application contract 1.0.0', '$defs': definitions}
SCHEMA.parent.mkdir(parents=True, exist_ok=True)
SCHEMA.write_text(json.dumps(schema, indent=2, sort_keys=True) + '\n')


def ts(value):
    if '$ref' in value:
        return value['$ref'].split('/')[-1]
    if 'const' in value:
        return json.dumps(value['const'])
    if 'enum' in value:
        return ' | '.join(json.dumps(v) for v in value['enum'])
    if 'anyOf' in value:
        return ' | '.join(ts(v) for v in value['anyOf'])
    kind = value.get('type')
    if kind == 'array':
        return 'Array<' + ts(value['items']) + '>'
    if kind == 'object':
        properties = value.get('properties')
        if properties is None:
            return 'Record<string, ' + (ts(value['additionalProperties']) if isinstance(value.get('additionalProperties'), dict) else 'unknown') + '>'
        required = value.get('required', [])
        return '{ ' + '; '.join(json.dumps(k) + ('' if k in required else '?') + ': ' + ts(v) for k, v in properties.items()) + ' }'
    return {'string': 'string', 'number': 'number', 'integer': 'number', 'boolean': 'boolean', 'null': 'null'}.get(kind, 'unknown')


(SCHEMA.parent / 'v1.0.0.d.ts').write_text('// Generated from v1.0.0.json; numerical values are scientific outputs, never UI calculations.\n' + '\n'.join('export type ' + name + ' = ' + ts(value) + ';' for name, value in definitions.items()) + '\n')
print(f'Wrote {len(definitions)} versioned JSON Schema and TypeScript definitions.')
