"""Independent-review application guards, no new outcomes/calibration/fit."""

import importlib.util
import json
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import pytest
from bandgap_engine.schemas import BANDGAP, TC, RequestError
from local_crystallography.candidate_compatibility import compatibility, verify_tables
from local_crystallography.contracts import StructureError
from local_crystallography.discovery import identity
from local_scientific_api.discovery_review import ReviewedApplication, eligibility
from test_local_http import call, running, service  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]


def row(kind, i=0, canonical=None):
    flags = {'known_training': kind == 'fitting', 'previously_evaluated': kind == 'evaluated', 'cohorts': ['development'] if kind == 'other_benchmark' else [], 'new_to_dataset': kind == 'not_identified', 'unseen_elements': [], 'familiar_chemical_system': False}
    return {'row_index': i, 'original_formula': 'GaAs', 'user_id': str(i), 'canonical_id': canonical or 'id'+str(i), 'error': {'code': 'invalid'} if kind == 'invalid' else None, 'identity_status': None if kind == 'unresolved' else flags}


def report(mode='discovery'):
    kinds = ['fitting', 'evaluated', 'other_benchmark', 'not_identified', 'invalid', 'unresolved']
    response = {'property_id': BANDGAP, 'model_version': 'test-model', 'provenance': {'serving_manifest_sha256': 'a'*64}, 'results': [row(kind, i) for i, kind in enumerate(kinds)]}
    candidates = [{'formula': item['original_formula'], 'user_id': item['user_id']} for item in response['results']]
    return eligibility(response, candidates, mode), response, candidates


def test_identity_categories_default_exclusions_and_separate_research_mode():
    value, _, _ = report()
    assert [r['category'] for r in value['rows']] == ['fitting', 'evaluated', 'other_benchmark', 'not_identified', 'invalid', 'unresolved']
    assert value['summary']['eligible_rows'] == value['summary']['eligible_compositions'] == 1
    assert value['summary']['excluded_rows'] == 5
    assert value['eligible_candidates'][0]['user_id'] == '3'
    research, _, _ = report('research')
    assert research['summary']['eligible_rows'] == 4
    assert research['review_sha256'] != value['review_sha256']
    assert 'not novelty' in value['qualification']
    assert all('point' not in row for row in value['rows'])


def test_duplicates_original_ids_inconsistent_flags_and_stale_hash():
    value, response, candidates = report()
    alias = deepcopy(response['results'][3])
    alias['row_index'], alias['user_id'] = 6, '=alias'
    response['results'].append(alias)
    candidates.append({'formula': alias['original_formula'], 'user_id': '=alias'})
    duplicate = eligibility(response, candidates, 'discovery')
    assert duplicate['summary']['eligible_rows'] == 2 and duplicate['summary']['eligible_compositions'] == 1
    assert duplicate['eligible_candidates'][-1]['user_id'] == '=alias'
    assert duplicate['review_sha256'] != value['review_sha256']
    alias['identity_status']['known_training'] = True
    with pytest.raises(RequestError, match='inconsistent'):
        eligibility(response, candidates, 'discovery')
    for mode in [[], 'auto', None]:
        with pytest.raises(RequestError):
            eligibility(response, candidates, mode)


def test_exact_original_evidence_selectors_and_frozen_bin_convention():
    spec = importlib.util.spec_from_file_location('review_evidence_verifier', ROOT / 'scripts/verify_review1_evidence.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    value = module.build()
    assert value == json.loads(module.DEST.read_text())
    assert value['primary']['values']['compositions'] == 921
    assert value['operational']['values']['compositions'] == 318
    assert value['operational']['values']['mae_eV'] == pytest.approx(.7154920942153571)
    assert value['operational']['values']['r2'] == pytest.approx(.1885998218771503)
    assert value['operational_fractions_same_mask']['values']['mae_eV'] == pytest.approx(.70748366565262)
    assert value['overall_interval']['values']['composition_coverage'] == pytest.approx(.9066232356134636)
    assert value['operational_interval']['values']['composition_coverage'] == pytest.approx(.839622641509434)
    assert [b['values']['compositions'] for b in value['bins']] == [342, 140, 131, 197, 111]
    assert value['bins'][3]['upper'] == value['bins'][4]['lower'] == 2.5


@pytest.mark.parametrize(('seed', 'selected', 'target', 'expected'), [
    ('GaAs', 'Ga', 'Al', True), ('GaAs', 'Ga', 'In', True), ('NaCl', 'Cl', 'F', True),
    ('ClO3', 'Cl', 'F', 'electronegativity_order_reversal'), ('HCl', 'H', 'Li', 'unsupported_hydrogen_substitution')])
def test_compatibility_is_tabulated_heuristic_not_assigned_oxidation(seed, selected, target, expected):
    assessment = compatibility(identity(seed)['parts'], selected, target)
    if expected is True:
        assert assessment['accepted'] and assessment['tabulated_common_state_overlap']
        assert assessment['actual_oxidation_states_assigned'] is False
        assert assessment['charge_balance_or_stability_verified'] is False
    else:
        assert not assessment['accepted'] and assessment['code'] == expected


def test_chemistry_table_drift_fails_without_touching_scientific_models():
    verify_tables()
    with patch('local_crystallography.candidate_compatibility.version', return_value='unknown'), pytest.raises(StructureError, match='Pinned'):
        verify_tables()


def test_reviewed_application_uses_authoritative_query_flags_and_legacy_routes_unchanged(service):  # noqa: F811
    app = ReviewedApplication(service)
    candidates = [{'formula': 'ZnO', 'user_id': '=known'}, {'formula': 'Zn2O2', 'user_id': 'alias'}, {'formula': 'NaGa3O7', 'user_id': 'query'}, {'formula': 'ZnO0', 'user_id': 'bad'}]
    request = {'property_id': BANDGAP, 'candidates': candidates}
    frozen = service.predict({**request, 'requested_outputs': ['base']})
    value = app.dispatch('POST', '/v1/discovery/eligibility', request)[0]
    assert all(item['identity_status'] == original['identity_status'] for item, original in zip(value['rows'], frozen['results'], strict=True))
    assert value['summary']['input_rows'] == 4
    legacy = app.dispatch('POST', '/v1/predictions', request)[0]
    assert legacy == service.predict(request)
    assert all('point' not in item for item in value['rows'])
    research = app.dispatch('POST', '/v1/discovery/eligibility', {**request, 'eligibility_mode': 'research'})[0]
    rank_body = {**request, 'target_range': [.8, 2.5], 'budget': 2, 'strategies': ['point', 'ensemble_penalty', 'random'], 'review_sha256': research['review_sha256'], 'eligibility_mode': 'research'}
    compared = app.dispatch('POST', '/v1/discovery/comparisons', rank_body)[0]
    expected = service.compare({'property_id': BANDGAP, 'candidates': research['eligible_candidates'], 'target_range': [.8, 2.5], 'budget': 2, 'strategies': rank_body['strategies']})
    assert compared['comparison'] == expected
    assert len({r['candidate_pool_sha256'] for r in compared['comparison']['rankings']}) == 1
    with pytest.raises(RequestError, match='acknowledged'):
        app.dispatch('POST', '/v1/discovery/comparisons', {**rank_body, 'review_sha256': value['review_sha256']})
    with pytest.raises(RequestError):
        app.dispatch('POST', '/v1/discovery/eligibility', {**request, 'identity_status': []})
    with pytest.raises(RequestError):
        app.dispatch('POST', '/v1/discovery/eligibility', {**request, 'property_id': TC})
    with pytest.raises(RequestError):
        app.dispatch('POST', '/v1/discovery/eligibility', {**request, 'candidates': candidates*33})
    with running(app) as port:
        assert call(port, '/v1/discovery/eligibility', request)[0] == 200
        assert call(port, '/v1/discovery/eligibility', request, headers={'Origin': 'https://outside.invalid'})[0] == 403
        assert call(port, '/v1/discovery/eligibility', method='GET')[0] == 404
        assert call(port, '/v1/discovery/catalogue')[0] == 404
        assert call(port, '/v1/discovery/comparisons', rank_body)[0] == 200
        app.worker.acquire()
        try:
            assert call(port, '/v1/discovery/eligibility', request)[0] == 429
        finally:
            app.worker.release()


def test_real_fitting_and_evaluated_queries_are_excluded_with_exact_subset_parity(service):  # noqa: F811
    from fractions import Fraction

    from bandgap_engine.formulas import validate_formula
    from bandgap_engine.io import export_rankings_csv
    from local_crystallography.identity import hill_formula
    # Runtime-only single reference examples, never printed/exported as a catalogue.
    spec = service.engine.bundle.property(BANDGAP)
    fitting = spec['training'][0]['formula']
    evaluated_id = next(key for key, roles in spec['cohorts'].items() if any(role != 'train' for role in roles) and key not in service.engine.support[BANDGAP].training_ids)
    parts = {symbol: Fraction(amount) for symbol, amount in (piece.split(':') for piece in evaluated_id.split('|'))}
    evaluated = hill_formula({'parts': parts}).replace(' ', '')
    assert validate_formula(evaluated, BANDGAP)['canonical_id'] == evaluated_id
    candidates = [{'formula': fitting, 'user_id': 'fitting'}, {'formula': evaluated, 'user_id': 'evaluated'},
                  {'formula': 'NaGa3O7', 'user_id': 'query'}, {'formula': 'Na2Ga6O14', 'user_id': '=alias'}, {'formula': 'ZnO0', 'user_id': 'invalid'}]
    app = ReviewedApplication(service)
    request = {'property_id': BANDGAP, 'candidates': candidates}
    report = app.dispatch('POST', '/v1/discovery/eligibility', request)[0]
    assert [row['category'] for row in report['rows']] == ['fitting', 'evaluated', 'not_identified', 'not_identified', 'invalid']
    assert report['summary']['eligible_rows'] == 2 and report['summary']['eligible_compositions'] == 1
    assert [row['original_row_index'] for row in report['eligible_input_mapping']] == [2, 3]
    body = {**request, 'review_sha256': report['review_sha256'], 'target_range': [.8, 2.5], 'budget': 2, 'strategies': ['point', 'ensemble_penalty', 'random']}
    actual = app.dispatch('POST', '/v1/discovery/comparisons', body)[0]
    expected = service.compare({'property_id': BANDGAP, 'candidates': report['eligible_candidates'], 'target_range': [.8, 2.5], 'budget': 2, 'strategies': body['strategies']})
    assert actual['comparison'] == expected
    assert all(result['candidate_compositions'] == 1 and result['input_summary']['input_rows'] == 2 for result in actual['comparison']['rankings'])
    export_request = {k: v for k, v in body.items() if k != 'strategies'} | {'strategy': 'point'}
    exported = app.dispatch('POST', '/v1/discovery/exports/rankings', export_request)
    assert exported == (export_rankings_csv(expected['rankings'][0]), 'text/csv')
    import csv
    import io
    assert [row['user_id'] for row in csv.DictReader(io.StringIO(exported[0]))] == ['query']
    empty_request = {'property_id': BANDGAP, 'candidates': candidates[:2]}
    empty = app.dispatch('POST', '/v1/discovery/eligibility', empty_request)[0]
    with pytest.raises(RequestError, match='No eligible'):
        app.dispatch('POST', '/v1/discovery/comparisons', {**body, **empty_request, 'review_sha256': empty['review_sha256']})
    for update in [{'candidates': candidates[::-1]}, {'eligibility_mode': 'research'}, {'review_sha256': 'wrong'}]:
        with pytest.raises(RequestError, match='acknowledged'):
            app.dispatch('POST', '/v1/discovery/comparisons', {**body, **update})


def test_generator_rejections_are_explicit_empty_populations_with_no_substitute(tmp_path):
    from local_crystallography.cache import Cache
    from local_crystallography.discovery import Discovery
    from local_crystallography.service import Structures
    app = Discovery(Structures(Cache(tmp_path / 'cache')))
    request = {'property_id': BANDGAP, 'seed': 'ClO3', 'replace_element': 'Cl', 'replacements': ['F']}
    pool = app.generate(request)
    assert pool['candidates'] == []
    assert pool['context']['rejected_suggestions'][0]['code'] == 'electronegativity_order_reversal'
    assert pool['context']['compatibility_protocol'] == 'single-main-group-compatibility-v2'
    accepted = app.generate({'property_id': BANDGAP, 'seed': 'GaAs', 'replace_element': 'Ga', 'replacements': ['Al']})
    check = accepted['candidates'][0]['sources'][0]['compatibility']
    assert check['accepted'] and not check['charge_balance_or_stability_verified']


def test_api_errors_do_not_turn_source_or_unknown_identity_failures_into_a_catalogue():
    app = ReviewedApplication(None)
    with running(app) as port:
        status, failure, _ = call(port, '/v1/discovery/eligibility', {'property_id': BANDGAP, 'candidates': [{'formula': 'GaAs'}]})
        assert status == 503 and failure['error']['code'] == 'service_unavailable'
        assert 'results' not in failure and 'rows' not in failure
