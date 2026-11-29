"""Explicit toy interface states and separate genuine local-only demonstrations."""

import copy
from pathlib import Path

from bandgap_engine.__main__ import local_engine
from bandgap_engine.artifacts import sha, write_json
from bandgap_engine.io import export_csv, export_rankings_csv
from bandgap_engine.ranking import compare_rankings, rank_response
from bandgap_engine.schemas import BANDGAP, TC
from bandgap_engine.visualisation import periodic_table, projection_data

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / 'inference/fixtures/v1'
LOCAL = ROOT / 'results/milestone7/local/demo'


def synthetic(prop=BANDGAP):
    bg = prop == BANDGAP
    provenance = {'model_version': 'synthetic-interface-v1', 'research_freeze_sha256': '0' * 64, 'serving_manifest_sha256': '0' * 64,
                  'dataset_doi': 'synthetic; no scientific evidence', 'feature_signature_sha256': '0' * 64,
                  'canonicalisation': 'synthetic fixture identity', 'training_identity_sha256': '0' * 64,
                  'scientific_status': 'SYNTHETIC INTERFACE FIXTURE; NEVER SCIENTIFIC EVIDENCE', 'licensing': 'Invented development values, not source measurements.'}
    row = {'row_index': 0, 'user_id': 'toy-0', 'original_formula': 'ZnO' if bg else 'MgB2', 'canonical_id': 'O:1/2|Zn:1/2' if bg else 'B:2/3|Mg:1/3',
           'chemical_system': 'O-Zn' if bg else 'B-Mg', 'atomic_fractions': {'O': .5, 'Zn': .5} if bg else {'B': 2 / 3, 'Mg': 1 / 3},
           'identity_status': {'known_training': False, 'previously_evaluated': False, 'cohorts': [], 'new_to_dataset': True, 'familiar_chemical_system': False, 'unseen_elements': []},
           'point': {'base': 1.25 if bg else 42., 'ensemble_mean': 1.3 if bg else 43., 'analogue_corrected': 1.25 if bg else None, 'pure_strict': 0. if bg else None},
           'uncertainty': {'ensemble_sd': .2 if bg else 3., 'ensemble_members': None, 'predicted_error_scale': .3 if bg else 5., 'predicted_bin': 2,
                           'intervals': [{'method': 'standard_base', 'level': .9, 'lower': .2, 'upper': 2.3, 'compatible_point': 'base', 'model_version': 'synthetic-interface-v1', 'status': 'primary_standard'}] if bg else []},
           'chemical_support': {'familiar_system': False, 'unseen_elements': [], 'outside_training_feature_indices': [], 'imputed_feature_indices': [], 'fraction_L1': .4, 'robust_RMS': .2,
                                'eligible_anchor_count': 0, 'outside_training_feature_names': []},
           'analogue': {'eligible_count': 0, 'selected_anchor': None, 'alpha': .5, 'residual_contribution': 0., 'applied_point_change': 0., 'fallback': True, 'disabled_for_known_training': False,
                       'relationship': 'synthetic single-substitution example', 'experimental_anchor_values_exposed': False, 'anchor_value_policy': 'invented synthetic values only'} if bg else None,
           'classifiers': {window: {'score': .6, 'window': bounds, 'calibrated_probability': False} for window, bounds in {'primary': [.8, 2.5], 'narrow': [1., 2.], 'broad': [.5, 3.]}.items()} if bg else None,
           'projection': {'coordinates': [.1, -.2], 'method': 'synthetic display coordinates', 'display_only': True, 'projection_version': 'synthetic-v1', 'not_a_reliability_score': True},
           'network': None, 'unavailable': {} if bg else {'intervals': 'No Tc calibration exists.'}, 'warnings': [{'code': 'synthetic_fixture', 'message': 'Invented interface-development values; do not interpret scientifically.'}], 'error': None}
    return {'schema_version': '1.0.0', 'engine_version': '1.0.0', 'mode': 'synthetic_fixture', 'property_id': prop, 'model_version': 'synthetic-interface-v1', 'units': 'eV' if bg else 'K',
            'target_estimand': 'Synthetic interface state only', 'requested_outputs': ['base', 'ensemble', 'error_scale', 'analogue', 'intervals', 'support', 'projection'], 'results': [row],
            'summary': {'input_rows': 1, 'valid_rows': 1, 'invalid_rows': 0, 'unique_valid_compositions': 1, 'duplicate_valid_rows': 0}, 'provenance': provenance}


def build():
    FIXTURES.mkdir(parents=True, exist_ok=True)
    catalog = {}

    def save(name, definition, payload):
        document = {'fixture_mode': 'synthetic_fixture', 'not_scientific_evidence': True, 'schema_definition': definition, 'payload': payload}
        path = FIXTURES / (name + '.json')
        write_json(path, document)
        catalog[name] = {'file': path.name, 'sha256': sha(path), 'schema_definition': definition, 'source': 'explicitly invented interface-development data'}

    bg, tc = synthetic(), synthetic(TC)
    save('bandgap_success', 'PredictionResponse', bg)
    save('conditional_tc_success', 'PredictionResponse', tc)
    save('without_analogue', 'PredictionResponse', bg)
    save('unsupported_tc_interval', 'PredictionResponse', tc)
    analogue = copy.deepcopy(bg)
    anchor = {'canonical_id': 'S:1/2|Zn:1/2', 'replaced_element': 'S', 'replacement_element': 'O', 'distance': .2, 'fraction_L1': 1., 'preserved_shared_fractions': {'Zn': '1/2'}, 'selected': True}
    analogue['results'][0]['analogue'].update(eligible_count=1, selected_anchor=anchor, residual_contribution=.1, applied_point_change=.1, fallback=False)
    analogue['results'][0]['point'].update(analogue_corrected=1.35, pure_strict=2.4)
    analogue['results'][0]['chemical_support']['eligible_anchor_count'] = 1
    graph = {'nodes': [{'id': 'O:1/2|Zn:1/2', 'role': 'query'}, {'id': 'S:1/2|Zn:1/2', 'role': 'training_analogue'}],
             'edges': [{'source': 'O:1/2|Zn:1/2', 'target': 'S:1/2|Zn:1/2', **{key: value for key, value in anchor.items() if key != 'canonical_id'}}], 'layout': None, 'relationship_only': True}
    analogue['results'][0]['network'] = graph
    save('analogue_eligible', 'PredictionResponse', analogue)
    save('substitution_network', 'AnalogueGraph', graph)
    known = copy.deepcopy(bg)
    known['results'][0]['identity_status'].update(known_training=True, new_to_dataset=False, cohorts=['train'])
    known['results'][0]['analogue']['disabled_for_known_training'] = True
    known['results'][0]['warnings'].append({'code': 'known_training', 'message': 'Synthetic in-sample warning; correction disabled.'})
    save('known_training', 'PredictionResponse', known)
    unseen = copy.deepcopy(bg)
    unseen['results'][0]['identity_status']['unseen_elements'] = ['Zn']
    unseen['results'][0]['chemical_support']['unseen_elements'] = ['Zn']
    unseen['results'][0]['warnings'].append({'code': 'unseen_elements', 'message': 'Fictional missing-training-element interface state.'})
    save('unseen_element', 'PredictionResponse', unseen)
    invalid = copy.deepcopy(bg)
    row = invalid['results'][0]
    for key in ['canonical_id', 'chemical_system', 'atomic_fractions', 'identity_status', 'point', 'uncertainty', 'chemical_support', 'analogue', 'classifiers', 'projection', 'network']:
        row[key] = None
    row.update(original_formula='Fe-xO', error={'code': 'unsupported_formula_syntax', 'message': 'Explicit stoichiometry required.'})
    invalid['summary'].update(valid_rows=0, invalid_rows=1, unique_valid_compositions=0)
    save('invalid_formula', 'PredictionResponse', invalid)
    mixed = copy.deepcopy(bg)
    bad = copy.deepcopy(row)
    bad['row_index'], bad['user_id'] = 1, 'toy-1'
    mixed['results'].append(bad)
    mixed['summary'].update(input_rows=2, invalid_rows=1)
    save('mixed_validity_batch', 'PredictionResponse', mixed)
    empty = copy.deepcopy(bg)
    empty['results'] = []
    empty['summary'] = dict.fromkeys(empty['summary'], 0)
    save('empty_prediction', 'PredictionResponse', empty)
    for name, code in [('structured_error', 'unsupported_property'), ('unsupported_classifier_window', 'incompatible_target_window'), ('batch_limit', 'batch_limit')]:
        save(name, 'ErrorResponse', {'schema_version': '1.0.0', 'error': {'code': code, 'message': 'Synthetic request-error state.'}})
    spec = {'windows': {'primary': [.8, 2.5], 'narrow': [1., 2.], 'broad': [.5, 3.]}, 'screening_lambda': 2.}
    ranks = [rank_response(bg, spec, [.8, 2.5], 20, name) for name in ['point', 'ensemble_penalty']]
    save('candidate_ranking', 'RankingResponse', ranks[1])
    save('ranking_comparison', 'ComparisonResponse', {'schema_version': '1.0.0', 'mode': 'synthetic_fixture', 'rankings': ranks, 'comparison': compare_rankings(ranks), 'provenance': bg['provenance']})
    save('chemical_space', 'ProjectionResponse', projection_data(bg))
    save('periodic_table', 'PeriodicTableResponse', periodic_table([], bg))
    save('empty_network', 'AnalogueGraph', {'nodes': [], 'edges': [], 'layout': None, 'relationship_only': True})
    write_json(FIXTURES / 'manifest.json', {'schema_version': '1.0.0', 'fixture_mode': 'synthetic_fixture', 'never_default_live_fallback': True, 'fixtures': catalog,
                                        'warning': 'Every payload is a synthetic interface state. Actual saved inference examples are separate ignored local outputs.'})
    # Genuine outputs are private local derivatives; they are never copied into the synthetic fixture directory.
    engine = local_engine()
    LOCAL.mkdir(parents=True, exist_ok=True)
    examples = [{'user_id': 'zno', 'formula': 'ZnO'}, {'user_id': 'gaas', 'formula': 'GaAs'}, {'user_id': 'multiple', 'formula': 'Zn2O2'},
                {'user_id': 'tio2', 'formula': 'TiO2'}, {'user_id': '=SUM(1,2)', 'formula': 'ZnS'}, {'user_id': 'invalid', 'formula': 'ZnO0'},
                {'user_id': 'known', 'formula': engine.bundle.property(BANDGAP)['training'][0]['formula']}]
    genuine = engine.predict(BANDGAP, examples, requested_outputs=['base', 'ensemble', 'members', 'error_scale', 'analogue', 'intervals', 'adaptive_intervals', 'classifiers', 'support', 'projection', 'network'])
    assert genuine['results'][0]['identity_status']['new_to_dataset']
    assert genuine['results'][1]['analogue']['eligible_count'] > 0
    assert genuine['results'][0]['point'] == genuine['results'][2]['point']
    assert genuine['results'][-1]['identity_status']['known_training']
    assert genuine['results'][0]['analogue']['eligible_count'] == 0
    write_json(LOCAL / 'bandgap.json', genuine)
    write_json(LOCAL / 'conditional_tc.json', engine.predict(TC, [{'formula': f} for f in ['MgB2', 'YBa2Cu3O7', 'Bi2Sr2CaCu2O8']], requested_outputs=['base', 'ensemble', 'members', 'error_scale', 'support', 'projection', 'intervals']))
    ranking = engine.rank(BANDGAP, examples, budget=3)
    comparison = engine.compare(BANDGAP, examples, budget=3)
    write_json(LOCAL / 'ranking.json', ranking)
    write_json(LOCAL / 'comparison.json', comparison)
    write_json(LOCAL / 'projection.json', projection_data(genuine))
    write_json(LOCAL / 'periodic.json', engine.periodic_table(BANDGAP, genuine))
    write_json(LOCAL / 'registry.json', engine.registry())
    write_json(ROOT / 'inference/property_registry.json', engine.registry())
    (LOCAL / 'predictions.csv').write_text(export_csv(genuine))
    (LOCAL / 'shortlist.csv').write_text(export_rankings_csv(ranking))
    (LOCAL / 'candidates.csv').write_text('user_id,formula\nzno,ZnO\ngaas,GaAs\nmultiple,Zn2O2\ninvalid,ZnO0\n')
    write_json(ROOT / 'results/milestone7/demonstration_receipt.json', {'genuine_live_examples_generated': True, 'synthetic_fixture_count': len(catalog), 'model_fallback_to_fixture': False,
                                                                  'local_outputs_sha256': {p.name: sha(p) for p in LOCAL.iterdir()}, 'serving_manifest_sha256': engine.bundle.manifest_hash,
                                                                  'demonstrations': ['individual bandgap', 'conditional Tc', 'new-to-dataset input', 'dynamic analogue', 'no analogue', 'known training', 'invalid formula', 'mixed batch', 'deduplicated ranking', 'comparison', 'safe CSV', 'PCA', 'network', 'periodic metadata'],
                                                                  'script_sha256': sha(Path(__file__))})
    print(f'Wrote {len(catalog)} explicit synthetic states and separate genuine local model demonstrations.')


if __name__ == '__main__':
    build()
