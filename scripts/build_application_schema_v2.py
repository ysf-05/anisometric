"""Version 2 transport contract (schema 2.0.0) and matching TypeScript types.

The Version 1 contract (``inference/schemas/v1.0.0.json``) is unchanged and still validates
historical packets. Version 2 keeps the Version 1 row shape so saved projects stay readable side by
side, but fields of removed capabilities are constrained to ``null``.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / 'inference/schemas/v2.0.0.json'


def ref(name):
    return {'$ref': '#/$defs/' + name}


def array(item):
    return {'type': 'array', 'items': item}


def nullable(item):
    return {'anyOf': [item, {'type': 'null'}]}


def obj(properties, required=None, extra=False):
    return {'type': 'object', 'properties': properties, 'required': list(properties) if required is None else required, 'additionalProperties': extra}


string, number, integer, boolean, null = {'type': 'string'}, {'type': 'number'}, {'type': 'integer'}, {'type': 'boolean'}, {'type': 'null'}
hash_value = {'type': 'string', 'pattern': '^[0-9a-f]{64}$'}
mode = {'enum': ['live', 'synthetic_fixture']}
version = {'const': '2.0.0'}
level = {'enum': [.8, .9, .95]}
strings, numbers = array(string), array(number)
free = {'type': 'object'}
properties_enum = {'enum': ['experimental_bandgap_eV', 'critical_temperature_K']}
issue = obj({'code': string, 'message': string})
point = obj({'base': number, 'ensemble_mean': null, 'analogue_corrected': null, 'pure_strict': null})
interval = obj({'method': {'const': 'u4_mondrian_split_conformal'}, 'level': level, 'lower': number, 'upper': number, 'compatible_point': {'const': 'e1a'},
                'model_version': string, 'status': string, 'group': {'enum': ['predicted_below_threshold', 'predicted_at_or_above_threshold']},
                'group_threshold': number, 'quantile': number})
uncertainty = obj({'ensemble_sd': null, 'ensemble_members': null, 'predicted_error_scale': null, 'predicted_bin': null, 'intervals': array(ref('Interval'))})
identity = obj({'known_training': boolean, 'previously_evaluated': boolean, 'cohorts': array({'enum': ['train', 'calibration']}), 'new_to_dataset': boolean,
                'familiar_chemical_system': boolean, 'unseen_elements': strings})
provenance = obj({'model_version': string, 'research_freeze_sha256': hash_value, 'serving_manifest_sha256': hash_value, 'dataset_doi': string, 'feature_signature_sha256': hash_value,
                  'canonicalisation': string, 'training_identity_sha256': hash_value, 'scientific_status': string, 'licensing': string,
                  'bundle_schema_version': {'const': '2.0.0'}, 'application_reference_sha256': hash_value})
caution = {'enum': ['unseen_elements', 'heavily_imputed', 'imputed_descriptors']}
support = obj({'familiar_system': boolean, 'unseen_elements': strings, 'outside_training_feature_indices': array(integer), 'outside_training_feature_names': strings,
               'imputed_feature_indices': array(integer), 'imputed_feature_names': strings, 'imputed_descriptor_count': integer, 'descriptor_count': integer,
               'imputation': {'enum': ['none', 'partial', 'heavy']}, 'cautions': array(caution), 'fraction_L1': number, 'robust_RMS': number,
               'eligible_anchor_count': integer, 'reference': string})
anchor = obj({'canonical_id': string, 'replaced_element': string, 'replacement_element': string, 'distance': number, 'fraction_L1': number, 'preserved_shared_fractions': free, 'selected': boolean})
analogue = obj({'eligible_count': integer, 'selected_anchor': nullable(ref('Anchor')), 'alpha': null, 'residual_contribution': null, 'applied_point_change': null,
                'fallback': boolean, 'disabled_for_known_training': boolean, 'numerical_correction': {'const': False}, 'relationship': string,
                'experimental_anchor_values_exposed': {'const': False}, 'anchor_value_policy': string})
projection = obj({'coordinates': {'type': 'array', 'items': number, 'minItems': 2, 'maxItems': 2}, 'method': string, 'display_only': {'const': True}, 'projection_version': string, 'not_a_reliability_score': {'const': True}})
node = obj({'id': string, 'role': {'enum': ['query', 'training_analogue']}, 'formula': string}, ['id', 'role'])
edge = obj({'source': string, 'target': string, 'replaced_element': string, 'replacement_element': string, 'distance': number, 'fraction_L1': number, 'preserved_shared_fractions': free, 'selected': boolean})
graph = obj({'nodes': array(ref('GraphNode')), 'edges': array(ref('GraphEdge')), 'layout': null, 'relationship_only': {'const': True}})
candidate = obj({'formula': string, 'user_id': string}, ['formula'])
request = obj({'property_id': properties_enum, 'candidates': {'type': 'array', 'items': ref('Candidate'), 'maxItems': 1000}, 'model_version': string,
               'requested_outputs': {'type': 'array', 'uniqueItems': True, 'items': {'enum': ['base', 'intervals', 'support', 'analogue', 'projection', 'network']}},
               'interval_level': level}, ['property_id', 'candidates'])
row = obj({'row_index': integer, 'user_id': string, 'original_formula': nullable(string), 'canonical_id': nullable(string), 'chemical_system': nullable(string), 'atomic_fractions': nullable(free),
           'identity_status': nullable(ref('IdentityStatus')), 'point': nullable(ref('PointPrediction')), 'uncertainty': nullable(ref('Uncertainty')), 'chemical_support': nullable(ref('ChemicalSupport')),
           'analogue': nullable(ref('Analogue')), 'classifiers': null, 'projection': nullable(ref('Projection')), 'network': nullable(ref('AnalogueGraph')),
           'unavailable': {'type': 'object', 'additionalProperties': string}, 'warnings': array(ref('Issue')), 'error': nullable(ref('Issue'))})
summary = obj({name: integer for name in ['input_rows', 'valid_rows', 'invalid_rows', 'unique_valid_compositions', 'duplicate_valid_rows']})
response = obj({'schema_version': version, 'engine_version': version, 'mode': mode, 'property_id': properties_enum, 'model_version': string, 'units': {'enum': ['eV', 'K']},
                'target_estimand': string, 'requested_outputs': strings, 'interval_level': nullable(level), 'results': array(ref('PredictionRow')), 'summary': summary,
                'provenance': ref('Provenance')})
strategy = {'enum': ['point', 'random']}
rank_request = obj({'property_id': {'const': 'experimental_bandgap_eV'}, 'candidates': {'type': 'array', 'items': ref('Candidate'), 'maxItems': 1000},
                    'target_range': {'type': 'array', 'items': number, 'minItems': 2, 'maxItems': 2}, 'budget': {'type': 'integer', 'minimum': 1, 'maximum': 1000},
                    'strategy': strategy, 'model_version': string, 'interval_level': level}, ['property_id', 'candidates', 'target_range', 'budget'])
rank_row = obj({'canonical_id': string, 'user_id': string, 'formula': string, 'chemical_system': string, 'prediction': number, 'base_prediction': number,
                'interval': nullable(ref('Interval')), 'score': number,
                'score_components': obj({'midpoint_distance': nullable(number), 'dispersion_penalty': null, 'classifier_score': null, 'random_order': nullable(integer)}),
                'analogue': nullable(ref('Analogue')), 'identity_status': ref('IdentityStatus'), 'atomic_fractions': free, 'cautions': array(caution),
                'warnings': array(ref('Issue')), 'rank': integer, 'selected': boolean})
diversity = obj({'compositions': integer, 'chemical_systems': integer, 'elements': strings, 'mean_pairwise_fraction_L1': nullable(number)})
rank_response = obj({'schema_version': version, 'mode': mode, 'property_id': {'const': 'experimental_bandgap_eV'}, 'model_version': string, 'strategy': strategy, 'units': {'const': 'eV'},
                     'score_units': string, 'target_range': numbers, 'inclusive_window': {'const': True}, 'window_id': null, 'interval_level': nullable(level),
                     'requested_budget': integer, 'achieved_unique_budget': integer, 'candidate_compositions': integer, 'candidate_pool_sha256': hash_value,
                     'scientific_status': {'enum': ['descriptive_point_prioritisation_no_performance_guarantee', 'seeded_random_reference']},
                     'historically_evaluated_budgets': {'type': 'array', 'maxItems': 0}, 'seed': nullable(integer), 'lambda': null, 'rankings': array(ref('RankingRow')),
                     'selected_diversity': ref('Diversity'), 'pool_diversity': ref('Diversity'), 'input_summary': summary, 'invalid_rows': array(ref('PredictionRow')),
                     'input_mapping': array(obj({'row_index': integer, 'user_id': string, 'canonical_id': nullable(string), 'error': nullable(ref('Issue'))})),
                     'provenance': ref('Provenance'), 'warning': string})
comparison = obj({'schema_version': version, 'candidate_pool_sha256': nullable(hash_value), 'requested_budget': integer,
                  'strategies': array(obj({'strategy': string, 'achieved_unique_budget': integer, 'diversity': ref('Diversity')})),
                  'comparisons': array(obj({'first': string, 'second': string, 'intersection': integer, 'union': integer, 'jaccard': nullable(number), 'shared_canonical_ids': strings}))},
                 ['schema_version', 'candidate_pool_sha256', 'strategies', 'comparisons'])
comparison_response = obj({'schema_version': version, 'mode': mode, 'rankings': array(ref('RankingResponse')), 'comparison': ref('CandidateComparison'), 'provenance': ref('Provenance')})
element = obj({'symbol': string, 'name': string, 'atomic_number': integer, 'group': nullable(integer), 'period': integer, 'block': string, 'training_available': boolean, 'training_compositions': integer,
               'candidate_compositions': integer, 'candidate_frequency': nullable(number), 'memberships': array(obj({'canonical_id': string, 'atomic_fraction': number}))})
periodic = obj({'schema_version': version, 'mode': mode, 'property_id': nullable(string), 'model_version': nullable(string), 'training_identity_sha256': nullable(hash_value),
                'elements': array(ref('Element')), 'candidate_compositions': integer, 'metadata_source': string, 'importance_scores': null})
projection_data = obj({'schema_version': version, 'mode': mode, 'property_id': string, 'model_version': string, 'provenance': ref('Provenance'), 'units': string, 'display_only': {'const': True},
                       'projection_version': string, 'comparable_with_version1': {'const': False},
                       'points': array(obj({'canonical_id': string, 'user_id': string, 'chemical_system': string, 'coordinates': numbers, 'base_prediction': number,
                                            'ensemble_sd': null, 'analogue': nullable(ref('Analogue')), 'selection_status': nullable(boolean)})), 'warning': string})
qualification = obj({'code': string, 'title': string, 'message': string})
registry_entry = obj({'property_id': properties_enum, 'display_name': string, 'units': string, 'target_estimand': string, 'model_version': string, 'dataset_doi': string,
                      'canonicalisation': string, 'capabilities': strings, 'required_warning': string, 'licensing': string, 'projection': free, 'windows': free,
                      'strategies': array(strategy), 'feature_names': strings, 'feature_signature_sha256': hash_value, 'serving_manifest_sha256': hash_value,
                      'research_freeze_sha256': hash_value, 'dataset_provenance': free, 'preprocessing': free, 'point_estimator': string, 'calibration': nullable(free),
                      'training_reference': free, 'native_artifact_hashes': free, 'runtime_versions': free, 'uncertainty_definitions': free,
                      'removed_version1_outputs': strings, 'qualifications': array(ref('Qualification')), 'evidence': free})
registry = obj({'schema_version': version, 'engine_version': version, 'properties': array(ref('RegistryEntry')),
                'limits': obj({'max_candidates': integer, 'max_formula_chars': integer, 'max_nesting': integer})})
error_response = obj({'schema_version': version, 'error': ref('Issue')})
definitions = {'Candidate': candidate, 'Issue': issue, 'PredictionRequest': request, 'PredictionRow': row, 'PredictionResponse': response, 'IdentityStatus': identity,
               'PointPrediction': point, 'Uncertainty': uncertainty, 'Interval': interval, 'ChemicalSupport': support, 'Anchor': anchor, 'Analogue': analogue,
               'Projection': projection, 'GraphNode': node, 'GraphEdge': edge, 'AnalogueGraph': graph, 'Provenance': provenance, 'RankingRequest': rank_request,
               'RankingRow': rank_row, 'RankingResponse': rank_response, 'Diversity': diversity, 'CandidateComparison': comparison, 'ComparisonResponse': comparison_response,
               'Element': element, 'PeriodicTableResponse': periodic, 'ProjectionResponse': projection_data, 'Qualification': qualification, 'RegistryEntry': registry_entry,
               'RegistryResponse': registry, 'ErrorResponse': error_response}
definitions['ComparisonRequest'] = obj({**{key: value for key, value in rank_request['properties'].items() if key != 'strategy'},
                                        'strategies': {'type': 'array', 'items': strategy, 'uniqueItems': True, 'minItems': 1, 'maxItems': 2}},
                                       ['property_id', 'candidates', 'target_range', 'budget'])
schema = {'$schema': 'https://json-schema.org/draft/2020-12/schema', '$id': 'urn:anisometric:application:2.0.0',
          'title': 'Anisometric application contract 2.0.0 (Version 2 serving bundle)', '$defs': definitions}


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
        return 'Array<' + ts(value['items']) + '>' if 'items' in value else 'Array<never>'
    if kind == 'object':
        properties = value.get('properties')
        if properties is None:
            return 'Record<string, ' + (ts(value['additionalProperties']) if isinstance(value.get('additionalProperties'), dict) else 'unknown') + '>'
        required = value.get('required', [])
        return '{ ' + '; '.join(json.dumps(k) + ('' if k in required else '?') + ': ' + ts(v) for k, v in properties.items()) + ' }'
    return {'string': 'string', 'number': 'number', 'integer': 'number', 'boolean': 'boolean', 'null': 'null'}.get(kind, 'unknown')


if __name__ == '__main__':
    SCHEMA.write_text(json.dumps(schema, indent=2, sort_keys=True) + '\n')
    (SCHEMA.parent / 'v2.0.0.d.ts').write_text('// Generated from v2.0.0.json by scripts/build_application_schema_v2.py; numerical values are scientific outputs, never UI calculations.\n'
                                               + '\n'.join('export type ' + name + ' = ' + ts(value) + ';' for name, value in definitions.items()) + '\n')
    print(f'Wrote {len(definitions)} Version 2 JSON Schema and TypeScript definitions.')
