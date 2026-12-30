"""archive scientific inference integrity, schema, security and transport-independent workflows."""

import json
import shutil
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest
from bandgap_engine import Engine
from bandgap_engine.fixtures import load_synthetic_fixture
from bandgap_engine.formulas import check_feature_compatibility, validate_formula
from bandgap_engine.io import export_csv, read_candidates_csv, safe_cell
from bandgap_engine.schemas import BANDGAP, TC, RequestError
from bandgap_engine.service import ScientificService
from bandgap_engine.visualisation import periodic_table, projection_data

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope='module')
def engine():
    if not (ROOT / 'artifacts/local/m7-reference-v1/manifest.json').is_file():
        pytest.skip('Requires the restricted reference bundle')
    receipt = json.loads((ROOT / 'results/inference_v1/bundle_receipt.json').read_text())
    return Engine(ROOT / 'artifacts/local/m7-reference-v1', expected_manifest_sha256=receipt['manifest_sha256'])


def test_registry_binds_property_specific_methods_and_hashes(engine):
    registry = engine.registry()
    assert len(registry['properties']) == 2 and registry['schema_version'] == '1.0.0'
    bg, tc = [engine.bundle.property(p) for p in [BANDGAP, TC]]
    assert bg['analogue_alpha'] == .5 and len(bg['ensemble_members']) == len(tc['ensemble_members']) == 12
    assert 'intervals' in bg['capabilities'] and not {'intervals', 'ranking', 'analogue', 'classifiers'} & set(tc['capabilities'])
    assert '/Users/' not in json.dumps(registry) and '.pkl' not in json.dumps(registry)
    assert all(len(entry['feature_names']) == 126 and len(entry['native_artifact_hashes']) >= 13 for entry in registry['properties'])


@pytest.mark.parametrize('formula', ['ZnO', 'Zn0.9Mg0.1O', 'FeSe0.5Te0.5', 'Ca(OH)2', '[Ca(OH)2]2', 'Li1.000000000001O'])
def test_supported_formula_syntax_preserves_exact_tc_identity(formula):
    result = validate_formula(formula, TC)
    assert np.isclose(sum(result['parts'].values()), 1)
    assert np.isclose(result['fractions'].sum(), 1)


@pytest.mark.parametrize('formula', ['', 'not a formula', 'Xx2O', 'Zn-1O', 'ZnO0', 'Fe1-xSex', '(ZnO', 'ZnO)', 'Ca()2', 'O' * 2001, '(' * 21 + 'ZnO' + ')' * 21])
def test_invalid_formulas_are_structured(formula):
    with pytest.raises(RequestError):
        validate_formula(formula, BANDGAP)


@pytest.mark.parametrize('formula', ['Zn\uff11O', 'Zn\u0663O', 'Zn\u00b2O', 'Zn0.\u0665O'])
@pytest.mark.parametrize('property_id', [BANDGAP, TC])
def test_non_ascii_digits_are_not_read_as_stoichiometry(formula, property_id):
    with pytest.raises(RequestError) as failure:
        validate_formula(formula, property_id)
    assert failure.value.code == 'unsupported_formula_syntax'


def test_legacy_precision_limit_is_not_silently_merged():
    a, b = validate_formula('Li1.000000000001O', TC), validate_formula('LiO', TC)
    assert a['canonical_id'] != b['canonical_id']
    with pytest.raises(RequestError, match='exact stoichiometry'):
        validate_formula('Li1.000000000001O', BANDGAP)


def test_real_new_formulas_and_equivalent_multiples_are_consistent(engine):
    result = engine.predict(BANDGAP, [{'user_id': 'a', 'formula': 'ZnO'}, {'user_id': 'b', 'formula': 'Zn2O2'}, {'user_id': 'bad', 'formula': 'ZnO0'}])
    assert result['summary'] == {'input_rows': 3, 'valid_rows': 2, 'invalid_rows': 1, 'unique_valid_compositions': 1, 'duplicate_valid_rows': 1}
    assert result['results'][0]['point'] == result['results'][1]['point']
    assert result['results'][0]['identity_status']['new_to_dataset']
    assert result['results'][2]['error'] and result['results'][2]['point'] is None


def test_dynamic_strict_analogue_new_query_and_fallback(engine):
    rows = engine.predict(BANDGAP, [{'formula': 'GaAs'}, {'formula': 'ZnO'}], requested_outputs=['base', 'analogue', 'network', 'support'])['results']
    assert rows[0]['identity_status']['new_to_dataset']
    assert rows[0]['analogue']['eligible_count'] > 0
    assert rows[0]['network']['edges'][0]['selected']
    assert rows[0]['analogue']['alpha'] == .5
    assert rows[0]['point']['analogue_corrected'] == max(0., rows[0]['point']['base'] + rows[0]['analogue']['residual_contribution'])
    assert rows[1]['analogue']['fallback'] and rows[1]['point']['analogue_corrected'] == rows[1]['point']['base']
    assert all(edge['source'] != edge['target'] for edge in rows[0]['network']['edges'])


def test_known_training_disables_self_residual_and_marks_insample(engine):
    formula = engine.bundle.property(BANDGAP)['training'][0]['formula']
    row = engine.predict(BANDGAP, [{'formula': formula}])['results'][0]
    assert row['identity_status']['known_training'] and row['analogue']['disabled_for_known_training']
    assert row['analogue']['selected_anchor'] is None
    assert row['point']['analogue_corrected'] == row['point']['base']
    assert any(w['code'] == 'known_training' for w in row['warnings'])


def test_unseen_element_and_missing_feature_diagnostics(engine):
    row = engine.predict(BANDGAP, [{'formula': 'He'}])['results'][0]
    assert row['error'] is None
    assert row['identity_status']['unseen_elements'] == ['He']
    assert any(w['code'] == 'unseen_elements' for w in row['warnings'])


def test_ensemble_statistics_and_intervals_stay_with_base(engine):
    row = engine.predict(BANDGAP, [{'formula': 'GaAs'}], requested_outputs=['base', 'ensemble', 'members', 'analogue', 'intervals', 'adaptive_intervals'])['results'][0]
    members = row['uncertainty']['ensemble_members']
    assert row['uncertainty']['ensemble_sd'] == np.std(members, ddof=1)
    assert row['point']['ensemble_mean'] == np.mean(members)
    for interval in row['uncertainty']['intervals']:
        assert interval['compatible_point'] == 'base'
        assert interval['lower'] <= row['point']['base'] <= interval['upper']
    assert row['uncertainty']['intervals'][1]['status'] == 'secondary_diagnostic_original_development_rejection_retained'


def test_tc_unsupported_capabilities_never_manufacture_outputs(engine):
    row = engine.predict(TC, [{'formula': 'MgB2'}], requested_outputs=['base', 'ensemble', 'error_scale', 'intervals', 'analogue', 'classifiers', 'adaptive_intervals'])['results'][0]
    assert row['point']['analogue_corrected'] is None and row['classifiers'] is None
    assert row['uncertainty']['intervals'] == []
    assert set(row['unavailable']) == {'intervals', 'analogue', 'classifiers', 'adaptive_intervals'}
    with pytest.raises(RequestError, match='Tc discovery'):
        engine.rank(TC, [{'formula': 'MgB2'}])


def test_screening_unique_budgets_exact_population_and_classifier_windows(engine):
    candidates = [{'formula': f} for f in ['ZnO', 'Zn2O2', 'GaAs', 'TiO2', 'ZnO0']]
    output = engine.compare(BANDGAP, candidates, budget=2)
    assert len({r['candidate_pool_sha256'] for r in output['rankings']}) == 1
    for ranking in output['rankings']:
        assert ranking['candidate_compositions'] == 3 and ranking['achieved_unique_budget'] == 2
        assert len(ranking['invalid_rows']) == 1
        assert len({r['canonical_id'] for r in ranking['rankings']}) == 3
    with pytest.raises(RequestError, match='target windows'):
        engine.rank(BANDGAP, candidates, target_range=[1.1, 1.7], strategy='classifier')
    exploratory = engine.rank(BANDGAP, candidates, target_range=[1.1, 1.7])
    assert exploratory['scientific_status'].startswith('exploratory')


def test_random_and_deterministic_rankings_ignore_input_order(engine):
    candidates = [{'formula': f} for f in ['ZnO', 'GaAs', 'TiO2']]
    for method in ['point', 'random', 'ensemble_penalty']:
        a = engine.rank(BANDGAP, candidates, strategy=method, budget=2)
        b = engine.rank(BANDGAP, candidates[::-1], strategy=method, budget=2)
        assert [r['canonical_id'] for r in a['rankings']] == [r['canonical_id'] for r in b['rankings']]


@pytest.mark.parametrize('cell', ['=SUM(1,2)', '+1', '-1', '@cmd', ' \t=1', '\r1'])
def test_csv_spreadsheet_text_is_escaped(cell):
    assert safe_cell(cell).startswith("'")


def test_csv_alignment_and_export_preserve_invalid_rows(engine):
    candidates = read_candidates_csv('user_id,formula\n=1,ZnO\ninvalid,ZnO0\n')
    result = engine.predict(BANDGAP, candidates)
    content = export_csv(result)
    assert "'=1" in content and 'invalid_formula' in content
    assert content.count('\n') == 3
    assert safe_cell(-1.) == '-1.0'
    with pytest.raises(RequestError, match='Malformed CSV'):
        read_candidates_csv('formula\n"ZnO\n')
    with pytest.raises(RequestError, match='Malformed CSV'):
        read_candidates_csv('"formula\n')
    with pytest.raises(RequestError):
        read_candidates_csv('formula,target\nZnO,3\n')


def test_periodic_training_counts_preserve_identity_membership():
    identities = ['C:1|O:2', 'Ca:1|C:1|O:3', 'C:1|C:2', 'Ca:1', 'Ca:1']
    for population in ([], identities):
        rows = periodic_table(iter(population))['elements']
        assert len(rows) == 118
        for row in rows:
            count = sum(any(part.split(':')[0] == row['symbol'] for part in identity.split('|'))
                        for identity in population)
            assert row['training_compositions'] == count
            assert row['training_available'] == (count > 0)


def test_periodic_graph_and_projection_outputs_are_consistent(engine):
    response = engine.predict(BANDGAP, [{'formula': 'GaAs'}, {'formula': 'ZnO'}], requested_outputs=['base', 'ensemble', 'network', 'projection'])
    periodic = engine.periodic_table(BANDGAP, response)
    assert len(periodic['elements']) == 118 and periodic['candidate_compositions'] == 2
    zinc = next(e for e in periodic['elements'] if e['symbol'] == 'Zn')
    assert zinc['atomic_number'] == 30 and zinc['group'] == 12 and zinc['candidate_compositions'] == 1
    projection = projection_data(response)
    assert len(projection['points']) == 2 and projection['display_only']
    assert projection['points'][0]['coordinates'] == response['results'][0]['projection']['coordinates']


def test_service_unknown_fields_and_malformed_requests_are_structured(engine):
    service = ScientificService(engine)
    with pytest.raises(RequestError, match='contract'):
        service.predict({'property_id': BANDGAP, 'candidates': [], 'model_path': '/tmp/unsafe.pkl'})
    for prop, candidates, outputs in [([], [], None), (BANDGAP, {}, None), (BANDGAP, [], 1), (BANDGAP, [{'formula': 'ZnO'}] * 1001, None)]:
        with pytest.raises(RequestError):
            engine.predict(prop, candidates, requested_outputs=outputs)
    response = service.predict({'property_id': BANDGAP, 'candidates': [{'formula': 'ZnO', 'target': 3.}]})
    assert response['results'][0]['error']['code'] == 'invalid_candidate'


def test_requests_do_not_read_targets_fit_or_unpickle(engine):
    def forbidden(*args, **kwargs):
        raise AssertionError('Forbidden request-time access')
    with patch('bandgap_atlas.data.load_official', forbidden), patch('bandgap_superconductivity.data.labels', forbidden), patch('pandas.read_csv', forbidden), patch('pickle.loads', forbidden), patch('sklearn.impute.SimpleImputer.fit', forbidden), patch('xgboost.XGBRegressor.fit', forbidden):
        fresh = Engine(engine.bundle.directory, expected_manifest_sha256=engine.bundle.manifest_hash)
        result = fresh.predict(BANDGAP, [{'formula': 'GaAs'}])
        assert result['results'][0]['error'] is None


def test_malformed_requests_preserve_model_and_reference_state(engine):
    before = {key: bytes(model.booster.save_raw()) for key, model in engine.bundle.models[BANDGAP].items()}
    array_hashes = {key: array.tobytes() for key, array in engine.bundle.arrays[BANDGAP].items()}
    engine.predict(BANDGAP, [{'formula': 'ZnO0'}, {'formula': 'Xx2O'}, {'formula': 'Fe1-xO'}])
    assert before == {key: bytes(model.booster.save_raw()) for key, model in engine.bundle.models[BANDGAP].items()}
    assert array_hashes == {key: array.tobytes() for key, array in engine.bundle.arrays[BANDGAP].items()}


def test_artifact_tampering_fails_before_model_loading(engine, tmp_path):
    directory = tmp_path / 'bundle'
    shutil.copytree(engine.bundle.directory, directory)
    copied = Engine(directory, expected_manifest_sha256=engine.bundle.manifest_hash)
    (directory / 'evidence.json').write_text('{}')
    with pytest.raises(RequestError, match='changed after startup'):
        copied.evidence()
    model_file = engine.bundle.property(BANDGAP)['models']['base']['file']
    (directory / model_file).write_bytes(b'corrupted')
    with pytest.raises(RequestError, match='verification failed'):
        Engine(directory, expected_manifest_sha256=engine.bundle.manifest_hash)
    (directory / 'manifest.json').write_text('{}')
    with pytest.raises(RequestError, match='independently trusted'):
        Engine(directory, expected_manifest_sha256=engine.bundle.manifest_hash)


def test_explicit_fixtures_never_represent_live_inference(engine):
    fixture = load_synthetic_fixture('bandgap_success')
    assert fixture['fixture_mode'] == fixture['payload']['mode'] == 'synthetic_fixture'
    assert fixture['not_scientific_evidence']
    live = engine.predict(BANDGAP, [{'formula': 'ZnO'}])
    assert live['mode'] == 'live' and live['results'][0]['point'] != fixture['payload']['results'][0]['point']


@pytest.mark.skipif(not Path('artifacts/local/m7-reference-v1/manifest.json').is_file(), reason='Requires a local research input or original freeze')
def test_runtime_has_no_experiment_runner_import():
    code = "from bandgap_engine.__main__ import local_engine; e=local_engine(); import sys; assert not any(n in {'bandgap_atlas.generalisation', 'bandgap_atlas.analogy', 'bandgap_atlas.heldout'} or n == 'bandgap_superconductivity.experiment' for n in sys.modules)"
    subprocess.run([sys.executable, '-c', code], cwd=ROOT, check=True)


def test_full_reference_parity_receipt_covers_all_enabled_methods():
    receipt = json.loads((ROOT / 'results/inference_v1/parity.json').read_text())
    assert receipt['passed'] and receipt['target_CSV_loaders_pickle_and_fit_methods_blocked']
    assert receipt['bundle_manifest_sha256'] == json.loads((ROOT / 'results/inference_v1/bundle_receipt.json').read_text())['manifest_sha256']
    assert receipt['native_classifier_scores_exact_to_trusted_original']
    assert receipt['properties'][BANDGAP]['compositions'] == 921
    assert receipt['properties'][TC]['compositions'] == 3033
    assert all(p['all_enabled_frozen_capabilities_passed'] for p in receipt['properties'].values())


def test_feature_order_or_table_change_is_rejected(engine):
    wrong = [list(x) for x in engine.bundle.manifest['feature_signature']]
    wrong[0][1] = '0' * 64
    with pytest.raises(RequestError, match='feature order'):
        check_feature_compatibility(wrong)
