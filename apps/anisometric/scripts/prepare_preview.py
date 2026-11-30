"""Author explicitly invented M8A fixtures and select existing aggregate evidence. No models."""
import copy
import hashlib
import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / 'apps/anisometric/src/data'
FIX = ROOT / 'inference/fixtures/v1'


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, value):
    (DEST / name).write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n')


specimens = [
    ('ZnO', 'O:1/2|Zn:1/2', {'O': .5, 'Zn': .5}, 1.25, .20, [.1, -.2]),
    ('ZnS', 'S:1/2|Zn:1/2', {'S': .5, 'Zn': .5}, 2.10, .24, [.7, .15]),
    ('CdSe', 'Cd:1/2|Se:1/2', {'Cd': .5, 'Se': .5}, 1.70, .13, [-.65, .4]),
    ('GaAs', 'As:1/2|Ga:1/2', {'As': .5, 'Ga': .5}, 1.50, .16, [-.30, -.48]),
    ('TiO2', 'O:2/3|Ti:1/3', {'O': 2/3, 'Ti': 1/3}, 2.90, .38, [1.15, -.7]),
    ('In2O3', 'In:2/5|O:3/5', {'In': .4, 'O': .6}, 2.40, .31, [1.6, -.3]),
    ('ZnSe', 'Se:1/2|Zn:1/2', {'Se': .5, 'Zn': .5}, 2.20, .18, [.1, .95]),
    ('CdS', 'Cd:1/2|S:1/2', {'Cd': .5, 'S': .5}, 1.90, .27, [-1.1, .9]),
]
base = read(FIX / 'analogue_eligible.json')['payload']
without = read(FIX / 'without_analogue.json')['payload']
predictions = {}
for index, (formula, identity, fractions, point, sd, coords) in enumerate(specimens):
    payload = copy.deepcopy(base if index == 0 else without)
    row = payload['results'][0]
    row.update(original_formula=formula, canonical_id=identity, atomic_fractions=fractions, chemical_system='-'.join(sorted(fractions)), user_id=f'preview-{index}')
    row['point'].update(base=point, analogue_corrected=point + .1 if index == 0 else point, ensemble_mean=point + .05)
    offsets = [-5.5, -4.5, -3.5, -2.5, -1.5, -.5, .5, 1.5, 2.5, 3.5, 4.5, 5.5]
    row['uncertainty'].update(ensemble_sd=sd, predicted_error_scale=.3, ensemble_members=[point + sd * d / statistics.stdev(offsets) for d in offsets])
    row['point']['ensemble_mean'] = point
    row['uncertainty']['intervals'][0].update(lower=max(0, point - 1.05), upper=point + 1.05)
    row['projection']['coordinates'] = coords
    if index == 0:
        row['network'] = copy.deepcopy(read(FIX / 'substitution_network.json')['payload'])
        row['network']['nodes'][0]['formula'] = 'ZnO'
        row['network']['nodes'][1]['formula'] = 'ZnS'
    else:
        row['network'] = {'nodes': [{'id': identity, 'role': 'query', 'formula': formula}], 'edges': [], 'layout': None, 'relationship_only': True}
    predictions[formula] = payload
predictions['MgB2'] = read(FIX / 'conditional_tc_success.json')['payload']
# These orders are authored interface examples, not scientifically computed rankings.
orders = {'ensemble_penalty': ['CdSe','GaAs','ZnO','CdS','ZnS','ZnSe','In2O3','TiO2'],
          'point': ['CdSe','GaAs','CdS','ZnO','ZnS','ZnSe','In2O3','TiO2'],
          'classifier': ['GaAs','CdSe','ZnS','ZnO','CdS','ZnSe','In2O3','TiO2']}
rankings = {}
for strategy, order in orders.items():
    for budget in [1, 3, 5]:
        response = copy.deepcopy(read(FIX / 'candidate_ranking.json')['payload'])
        rows = []
        for rank, formula in enumerate(order, 1):
            prediction = predictions[formula]['results'][0]
            row = copy.deepcopy(response['rankings'][0])
            for key in ['canonical_id','chemical_system','atomic_fractions','analogue','identity_status','warnings','user_id']:
                row[key] = copy.deepcopy(prediction[key])
            row.update(formula=formula, rank=rank, selected=rank <= budget, prediction=prediction['point']['base'], base_prediction=prediction['point']['base'], ensemble_sd=prediction['uncertainty']['ensemble_sd'], score=rank/10)
            row['score_components'] = {'midpoint_distance': None, 'dispersion_penalty': None, 'classifier_score': 1-rank/10 if strategy == 'classifier' else None, 'random_order': None}
            rows.append(row)
        response.update(strategy=strategy, rankings=rows, candidate_compositions=8, requested_budget=budget, achieved_unique_budget=budget, scientific_status='SYNTHETIC_AUTHORED_ORDER_NOT_A_CALCULATED_SCREEN', lambda_=None)
        response.pop('lambda_', None)
        response['lambda'] = 2 if strategy == 'ensemble_penalty' else None
        response['warning'] = 'Invented design-preview order and values. Controls select fixed scenarios; no live scoring or experimental success is implied.'
        response['pool_diversity'] = {'compositions': 8, 'chemical_systems': 8, 'elements': ['As','Cd','Ga','In','O','S','Se','Ti','Zn'], 'mean_pairwise_fraction_L1': None}
        response['selected_diversity'] = {'compositions': budget, 'chemical_systems': budget, 'elements': sorted({e for row in rows[:budget] for e in row['atomic_fractions']}), 'mean_pairwise_fraction_L1': None}
        response['input_summary'] = {'input_rows': 8, 'valid_rows': 8, 'invalid_rows': 0, 'unique_valid_compositions': 8, 'duplicate_valid_rows': 0}
        response['input_mapping'] = [{'row_index': i, 'user_id': row['user_id'], 'canonical_id': row['canonical_id'], 'error': None} for i, row in enumerate(rows)]
        response['candidate_pool_sha256'] = hashlib.sha256('|'.join(sorted(predictions[f]['results'][0]['canonical_id'] for f in order)).encode()).hexdigest()
        rankings[f'{strategy}:{budget}'] = response
periodic = read(FIX / 'periodic_table.json')['payload']
write('fixtures.json', {'fixture_mode': 'synthetic_fixture', 'not_scientific_evidence': True, 'predictions': predictions, 'rankings': rankings, 'periodic': periodic,
                        'available_formulas': [row[0] for row in specimens], 'provenance': 'Existing M7 synthetic envelopes plus explicitly invented M8A values and authored orders. No inference/model/reference data used.'})
claims = read(ROOT / 'results/milestone7/claim_values.json')['claims']
keys = ['bg_base','bg_fractions','bg_descriptor_gain','bg_eligible_base','bg_eligible_corrected','bg_eligible_n','bg_harmed_pct','bg_full_gain','bg_coverage_pct','bg_width','bg_hits_point','bg_hits_classifier','bg_hits_ensemble','bg_selected_systems','bg_classifier_systems','tc_base','tc_fractions','tc_primary_delta','tc_primary_low','tc_primary_high','bg_records','tc_records','bg_test_n','tc_test_n']
write('evidence.json', {'mode': 'verified_aggregate_evidence', 'claims': {k: claims[k] for k in keys}, 'M7': {'tests': read(ROOT / 'results/milestone7/tests.json')['tests'], 'schema_definitions': read(ROOT / 'results/milestone7/schema_validation.json')['definitions'], 'models': read(ROOT / 'results/milestone7/bundle_receipt.json')['models_exported'], 'pages': read(ROOT / 'results/milestone7/final_validation.json')['main_and_supplementary_pages']}})
write('source_manifest.json', {'script_sha256': sha(Path(__file__)), 'synthetic_values_are_invented': True, 'no_restricted_inputs': True,
                            'source_sha256': {str(p.relative_to(ROOT)): sha(p) for p in [FIX / 'analogue_eligible.json', FIX / 'without_analogue.json', FIX / 'conditional_tc_success.json', FIX / 'candidate_ranking.json', FIX / 'periodic_table.json', FIX / 'substitution_network.json', ROOT / 'results/milestone7/claim_values.json']},
                            'output_sha256': {name: sha(DEST / name) for name in ['fixtures.json','evidence.json']}})
print('Prepared explicitly invented M8A fixtures and source-bound aggregate evidence, without model/data access.')
