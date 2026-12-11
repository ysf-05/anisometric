"""M10C.2 Version 2 application integration: trust, parity, corrections, capabilities, transport, projects.

Uses the trusted local M10C.1 bundle and identity-only application reference (ignored artifacts);
no fitting, recalibration or bundle modification.
"""

import copy
import csv
import io
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / 'results/milestone10c/local/v2_bundle'
REFERENCE = ROOT / 'results/milestone10c/local/v2_application/application_reference.json'
pytestmark = pytest.mark.skipif(not (BUNDLE / 'manifest.json').is_file() or not REFERENCE.is_file(),
                                reason='Trusted local Version 2 bundle/reference are restricted local artifacts')
BG, TC = 'experimental_bandgap_eV', 'critical_temperature_K'
REPRESENTATIVE = ['MgO', 'ZnO', 'CdSe', 'GaAs', 'TiO2', 'MgB2', 'YBa2Cu3O7', 'La1.85Sr0.15CuO4', 'HgBa2Ca2Cu3O8',
                  'He', 'Ne', 'Xe', 'Kr2', 'Og', 'Es2O3', 'Cu', 'Al', 'Fe', 'TiN', 'Zn0.9Mg0.1O', 'AlCoCrFeNiTiVZr', 'Bi2Se2.999Te0.001']
INVALID = ['', 'not a formula', 'Xx2O', 'Zn-1O', 'ZnO0', 'Fe1-xSex', '(ZnO', 'O' * 2001]


def digests():
    build = json.loads((ROOT / 'results/milestone10c/receipt_build.json').read_text())
    reference = json.loads((ROOT / 'results/milestone10c/application_reference_receipt.json').read_text())
    return build['bundle_manifest_sha256'], reference['application_reference_sha256']


@pytest.fixture(scope='module')
def engine():
    from bandgap_engine.engine_v2 import EngineV2

    manifest, reference = digests()
    return EngineV2(BUNDLE, expected_manifest_sha256=manifest, application_reference=REFERENCE, expected_reference_sha256=reference)


@pytest.fixture(scope='module')
def native():
    from bandgap_atlas.v2_runtime import BundleV2

    return BundleV2(BUNDLE, digests()[0])


@pytest.fixture(scope='module')
def schema():
    return json.loads((ROOT / 'inference/schemas/v2.0.0.json').read_text())


def valid(schema, value, definition):
    errors = list(Draft202012Validator({'$defs': schema['$defs'], '$ref': '#/$defs/' + definition}).iter_errors(value))
    assert not errors, [(list(e.path), e.message[:200]) for e in errors[:3]]


def rows(engine, prop, formulas, **kwargs):
    return engine.predict(prop, [{'formula': f, 'user_id': str(i)} for i, f in enumerate(formulas)], **kwargs)


# ------------------------------------------------------------------ trust
def test_trusted_digests_are_the_committed_m10c1_receipts():
    manifest, reference = digests()
    assert manifest == '38c760c30ec4b5453ad7608758abc9c232c475734ccdb5e404df6c8880513481'
    assert json.loads((ROOT / 'results/milestone10c/receipt_check.json').read_text())['all_passed'] is True
    config = json.loads((ROOT / 'configs/m10c_application_v2.json').read_text())
    assert config['trusted_bundle_manifest_sha256'] == manifest and config['trusted_application_reference_sha256'] == reference


def test_engine_refuses_untrusted_bundle_reference_or_tampering(tmp_path):
    from bandgap_engine.engine_v2 import EngineV2
    from bandgap_engine.schemas import RequestError

    manifest, reference = digests()
    with pytest.raises(RequestError, match='trusted'):
        EngineV2(BUNDLE, expected_manifest_sha256='0' * 64, application_reference=REFERENCE, expected_reference_sha256=reference)
    with pytest.raises(RequestError):
        EngineV2(BUNDLE, expected_manifest_sha256=manifest, application_reference=REFERENCE, expected_reference_sha256='0' * 64)
    tampered = tmp_path / 'reference.json'
    value = json.loads(REFERENCE.read_text())
    value['properties']['band_gap']['calibration'] = value['properties']['band_gap']['calibration'][1:]
    tampered.write_text(json.dumps(value))
    with pytest.raises(RequestError, match='trusted receipt'):
        EngineV2(BUNDLE, expected_manifest_sha256=manifest, application_reference=tampered, expected_reference_sha256=reference)
    copy_dir = tmp_path / 'bundle'
    shutil.copytree(BUNDLE, copy_dir)
    with open(copy_dir / 'band_gap_F1_lgbm_D3.txt', 'a') as handle:
        handle.write('\n')
    with pytest.raises(RequestError):
        EngineV2(copy_dir, expected_manifest_sha256=manifest, application_reference=REFERENCE, expected_reference_sha256=reference)


def test_no_pickle_or_request_time_deserialisation_in_v2_serving_code():
    for path in ['inference/bandgap_engine/engine_v2.py', 'inference/bandgap_engine/ranking_v2.py', 'src/bandgap_atlas/v2_runtime.py']:
        text = (ROOT / path).read_text()
        assert 'import pickle' not in text and 'pickle.load' not in text and 'joblib' not in text and 'cloudpickle' not in text
        assert text.count('np.load(') == text.count('allow_pickle=False')
    allowed = {Path(name).suffix for name in json.loads((BUNDLE / 'manifest.json').read_text())['files_sha256']}
    assert allowed <= {'.json', '.npz', '.txt'}


# --------------------------------------------------------------- registry
def test_registry_registers_version2_models_and_removed_capabilities(engine, schema):
    registry = engine.registry()
    valid(schema, registry, 'RegistryResponse')
    bg, tc = (next(e for e in registry['properties'] if e['property_id'] == p) for p in [BG, TC])
    assert bg['model_version'] == 'bandgap-m10c-e1a-v2' and tc['model_version'] == 'tc-m10c-lgbm-d3-v2'
    assert not {'ensemble', 'members', 'error_scale', 'classifiers', 'adaptive_intervals'} & set(bg['capabilities'] + tc['capabilities'])
    assert 'intervals' in bg['capabilities'] and 'intervals' not in tc['capabilities'] and tc['calibration'] is None
    assert bg['strategies'] == ['point', 'random'] and tc['strategies'] == [] and 'ranking' not in tc['capabilities']
    assert bg['calibration']['levels'] == [.8, .9, .95] and bg['calibration']['compatible_point'] == 'e1a'
    assert bg['training_reference']['compositions'] == 3681 and bg['training_reference']['calibration_compositions'] == 920
    assert tc['training_reference']['compositions'] == 12132 and tc['training_reference']['calibration_compositions'] == 3032
    text = json.dumps(registry)
    assert '/Users/' not in text and '.pkl' not in text
    assert 'not measured accuracy of this serving bundle' in bg['evidence']['label']


# ------------------------------------------------------------------ parity
@pytest.mark.parametrize('prop', [BG, TC])
def test_engine_equals_native_research_runtime_exactly(engine, native, prop):
    """Native research runtime (v2_runtime.featurise + BundleV2.predict) == engine, to 0.0."""
    from bandgap_engine.formulas import validate_formula

    from bandgap_atlas.v2_runtime import featurise

    response = rows(engine, prop, REPRESENTATIVE, requested_outputs=['base', 'intervals'])
    descriptor = 'band_gap' if prop == BG else 'tc'
    for formula, row in zip(REPRESENTATIVE, response['results'], strict=True):
        meta = validate_formula(formula, prop)
        x = featurise(formula, meta['parts'], meta['canonical_id'], descriptor)
        assert row['canonical_id'] == meta['canonical_id']
        out = native.predict(descriptor, x[None, :])
        assert row['point']['base'] == float(out['point'][0])
        if prop == BG:
            interval = row['uncertainty']['intervals'][0]
            assert interval['lower'] == float(out['intervals']['0.9'][0][0]) and interval['upper'] == float(out['intervals']['0.9'][1][0])


def test_engine_equals_evaluated_pipeline_values_recorded_in_m10c1_parity():
    """M10C.1 parity.csv holds the evaluated sklearn-pipeline outputs for the parity formulas."""
    from bandgap_engine.engine_v2 import EngineV2

    path = ROOT / 'results/milestone10c/local/parity.csv'
    if not path.is_file():
        pytest.skip('local M10C.1 parity table absent')
    manifest, reference = digests()
    engine = EngineV2(BUNDLE, expected_manifest_sha256=manifest, application_reference=REFERENCE, expected_reference_sha256=reference)
    table = pd.read_csv(path)
    table = table[table.formula.notna() & (table.status == 'predicted')]
    assert len(table) >= 40
    for prop, pid in [('band_gap', BG), ('tc', TC)]:
        part = table[table.property == prop]
        response = rows(engine, pid, part.formula.tolist(), requested_outputs=['base', 'intervals'])
        got = np.array([r['point']['base'] for r in response['results']])
        assert np.max(np.abs(got - part.pipeline.to_numpy())) <= 1e-9
        if prop == 'band_gap':
            lower = np.array([r['uncertainty']['intervals'][0]['lower'] for r in response['results']])
            assert np.max(np.abs(lower - part.u4_90_lower.to_numpy())) <= 1e-12


def test_batch_cache_and_order_do_not_change_values(engine):
    from bandgap_engine.engine_v2 import featurise_batch
    from bandgap_engine.formulas import validate_formula

    from bandgap_atlas.v2_runtime import featurise

    manifest = json.loads((BUNDLE / 'manifest.json').read_text())
    items = [(f, validate_formula(f, BG)['parts'], validate_formula(f, BG)['canonical_id']) for f in REPRESENTATIVE]
    batch = featurise_batch(items, 'band_gap', manifest['magpie_feature_signature'], manifest['d2_block_names'])
    single = np.vstack([featurise(f, parts, cid, 'band_gap') for f, parts, cid in items])
    assert np.array_equal(np.isnan(batch), np.isnan(single)) and np.array_equal(np.nan_to_num(batch), np.nan_to_num(single))
    first = [r['point']['base'] for r in rows(engine, BG, REPRESENTATIVE)['results']]
    again = [r['point']['base'] for r in rows(engine, BG, REPRESENTATIVE)['results']]
    reversed_ = [r['point']['base'] for r in rows(engine, BG, REPRESENTATIVE[::-1])['results']][::-1]
    assert first == again == reversed_
    stats = engine.runtime_status()['feature_cache']
    assert stats['hits'] > 0 and stats['entries'] <= stats['capacity']


# ------------------------------------------------- four M10C.1 corrections
def test_e1a_clips_members_before_averaging_and_preserves_zero(engine, native):
    """C3: individually clipped members, then mean; zero predictions survive (C1)."""
    from bandgap_engine.formulas import validate_formula

    from bandgap_atlas.v2_runtime import featurise

    for formula in ['Cu', 'Al', 'Fe', 'TiN', 'MgO', 'GaAs']:
        meta = validate_formula(formula, BG)
        x = featurise(formula, meta['parts'], meta['canonical_id'], 'band_gap')[None, :]
        members = {name: m.predict(x)[0] for name, m in native.models['band_gap'].items()}
        raw = {name: m.raw(x)[0] for name, m in native.models['band_gap'].items()}
        point = rows(engine, BG, [formula])['results'][0]['point']['base']
        assert point == pytest.approx(np.mean([max(v, 0.) for v in raw.values()]), abs=0) and point >= 0
        assert point == float(np.mean(list(members.values())))


def test_preprocessing_is_the_exported_median_plus_indicator_state(native):
    """C2: frozen SimpleImputer(median, add_indicator, keep_empty_features) exported natively."""
    for prop in ['band_gap', 'tc']:
        for model in native.models[prop].values():
            spec = model.spec['imputer']
            assert spec['strategy'] == 'median' and spec['add_indicator'] and spec['keep_empty_features']
            x = np.full((1, max(model.columns) + 1), np.nan)
            filled = model.transform(x)
            assert np.array_equal(filled[0, :len(model.columns)], model.statistics)
            assert np.all(filled[0, len(model.columns):] == 1.0)


def test_u4_interval_uses_frozen_group_quantiles_around_the_e1a_point(engine):
    """C4: two Mondrian groups at a predicted 0.1 eV; lower bound clipped at 0."""
    spec = json.loads((BUNDLE / 'manifest.json').read_text())['properties']['band_gap']['interval']
    for level in [.8, .9, .95]:
        response = rows(engine, BG, ['Cu', 'Al', 'MgO', 'CdSe', 'GaAs'], interval_level=level)
        for row in response['results']:
            point, interval = row['point']['base'], row['uncertainty']['intervals'][0]
            group = 'predicted_zero' if point < spec['group_threshold'] else 'predicted_positive'
            q = spec['quantiles'][str(level)][group]
            assert interval['quantile'] == q and interval['level'] == level and interval['compatible_point'] == 'e1a'
            assert interval['lower'] == max(point - q, 0.) and interval['upper'] == point + q
            assert interval['group'] == ('predicted_below_threshold' if group == 'predicted_zero' else 'predicted_at_or_above_threshold')


# --------------------------------------------------- disabled capabilities
def test_removed_version1_outputs_are_refused_or_null(engine, schema):
    from bandgap_engine.schemas import RequestError

    for outputs in [['ensemble'], ['error_scale'], ['classifiers'], ['members'], ['adaptive_intervals']]:
        with pytest.raises(RequestError):
            rows(engine, BG, ['ZnO'], requested_outputs=outputs)
    response = rows(engine, BG, ['ZnO', 'GaP', 'CdSe'], requested_outputs=['base', 'intervals', 'support', 'analogue', 'projection', 'network'])
    valid(schema, response, 'PredictionResponse')
    for row in response['results']:
        assert row['classifiers'] is None and row['uncertainty']['ensemble_sd'] is None and row['uncertainty']['predicted_error_scale'] is None
        assert row['point']['analogue_corrected'] is None and row['point']['pure_strict'] is None
        if row['analogue']:
            assert row['analogue']['numerical_correction'] is False and row['analogue']['applied_point_change'] is None
    tc = rows(engine, TC, ['MgB2'], requested_outputs=['base', 'intervals', 'analogue'])['results'][0]
    assert tc['uncertainty']['intervals'] == [] and 'intervals' in tc['unavailable'] and tc['analogue'] is None


def test_screening_supports_point_and_random_only(engine, schema):
    from bandgap_engine.schemas import RequestError

    pool = [{'formula': f, 'user_id': str(i)} for i, f in enumerate(['CdTe', 'GaAs', 'InP', 'CuInSe2', 'CdSe', 'ZnTe', 'AlSb', 'GaSe'])]
    result = engine.compare(BG, pool, target_range=[1.1, 1.8], budget=3, strategies=['point', 'random'])
    valid(schema, result, 'ComparisonResponse')
    point = result['rankings'][0]
    distances = [r['score'] for r in point['rankings']]
    assert distances == sorted(distances) and point['scientific_status'].startswith('descriptive')
    assert all(r['score'] == abs(r['prediction'] - (1.1 + 1.8) / 2) for r in point['rankings'])
    for strategy in ['ensemble_penalty', 'classifier', 'strict_corrected', 'pure_strict']:
        with pytest.raises(RequestError):
            engine.rank(BG, pool, target_range=[0.8, 2.5], budget=3, strategy=strategy)
    with pytest.raises(RequestError, match='Tc discovery ranking is unavailable'):
        engine.rank(TC, pool, target_range=[10, 20], budget=3)


# ------------------------------------------------- identity and support
def test_identity_membership_training_calibration_and_equivalents(engine):
    reference = json.loads(REFERENCE.read_text())['properties']
    bg = rows(engine, BG, ['ZnO', 'Zn2O2', 'TiO2'])['results']
    assert bg[0]['canonical_id'] == bg[1]['canonical_id'] and bg[0]['point'] == bg[1]['point']
    tio2 = bg[2]
    assert tio2['identity_status']['previously_evaluated'] == (tio2['canonical_id'] in reference['band_gap']['calibration'])
    tc = rows(engine, TC, ['MgB2', 'YBa2Cu3O7'])['results']
    for row in tc:
        cohorts = row['identity_status']['cohorts']
        assert (row['canonical_id'] in reference['tc']['training']) == (cohorts == ['train'])
        assert (row['canonical_id'] in reference['tc']['calibration']) == (cohorts == ['calibration'])
    assert not set(reference['band_gap']['training']) & set(reference['band_gap']['calibration'])


@pytest.mark.parametrize('formula,expected', [('He', {'unseen_elements', 'heavily_imputed'}), ('Og', {'unseen_elements', 'heavily_imputed'}),
                                              ('Ne', {'unseen_elements', 'heavily_imputed'}), ('MgO', set()), ('ZnO', set())])
def test_heavily_imputed_and_unseen_inputs_always_carry_cautions(engine, formula, expected):
    for prop in [BG, TC]:
        row = rows(engine, prop, [formula])['results'][0]
        assert set(row['chemical_support']['cautions']) == expected
        codes = {w['code'] for w in row['warnings']}
        if expected:
            assert {'unseen_elements', 'missing_features_imputed'} <= codes
            assert row['chemical_support']['imputed_descriptor_count'] > 0
        else:
            assert row['chemical_support']['imputed_descriptor_count'] == 0


def test_invalid_and_unsupported_formulas_are_structured_without_losing_valid_rows(engine):
    response = rows(engine, BG, INVALID + ['ZnO', 'Li1.000000000001O'])
    assert response['summary']['valid_rows'] == 1
    assert all(r['error'] and r['error']['code'] for r in response['results'] if r['original_formula'] != 'ZnO')
    assert response['results'][-1]['error']['code'] == 'canonical_precision_limit'


# ---------------------------------------------------------------- transport
def test_http_numerical_parity_and_schema(engine, schema):
    from bandgap_engine.service import ScientificServiceV2
    from local_scientific_api.server import Application
    from test_local_http import call, running

    candidates = [{'formula': f, 'user_id': str(i)} for i, f in enumerate(REPRESENTATIVE + INVALID[:3])]
    with running(Application(ScientificServiceV2(engine))) as port:
        status, registry, _ = call(port, '/v1/properties')
        assert status == 200 and registry['schema_version'] == '2.0.0'
        for prop in [BG, TC]:
            status, body, _ = call(port, '/v1/predictions', {'property_id': prop, 'candidates': candidates})
            assert status == 200
            valid(schema, body, 'PredictionResponse')
            direct = engine.predict(prop, candidates)
            assert [r['point'] for r in body['results']] == [r['point'] for r in direct['results']]
            assert [r['uncertainty'] for r in body['results']] == [r['uncertainty'] for r in direct['results']]
            assert body['provenance']['serving_manifest_sha256'] == digests()[0]
        status, body, _ = call(port, '/v1/predictions', {'property_id': BG, 'candidates': candidates[:2], 'requested_outputs': ['ensemble']})
        assert status == 422
        status, body, _ = call(port, '/v1/comparisons', {'property_id': BG, 'candidates': candidates[:6], 'target_range': [1, 2], 'budget': 2, 'strategies': ['classifier']})
        assert status == 422
        status, text, _ = call(port, '/v1/exports/predictions', {'property_id': BG, 'candidates': candidates[:3]})
        table = list(csv.DictReader(io.StringIO(text)))
        assert table[0]['schema_version'] == '2.0.0' and table[0]['model_version'] == 'bandgap-m10c-e1a-v2'
        assert float(table[0]['prediction']) == engine.predict(BG, candidates[:1])['results'][0]['point']['base']
        assert 'not a probability' in table[0]['interval_note']


def test_eligibility_uses_version2_training_and_calibration_population(engine):
    from bandgap_engine.service import ScientificServiceV2
    from local_scientific_api.discovery_review import ReviewedApplication

    app = ReviewedApplication(ScientificServiceV2(engine))
    reference = json.loads(REFERENCE.read_text())['properties']['band_gap']
    pool = [{'formula': f, 'user_id': str(i)} for i, f in enumerate(['TiO2', 'CdTe', 'GaAs', 'Zn2O2', 'bad'])]
    report, _ = app.dispatch('POST', '/v1/discovery/eligibility', {'property_id': BG, 'candidates': pool})
    assert report['policy'] == 'exclude-all-reference-known-v2'
    for row in report['rows']:
        if row['canonical_id'] in reference['training']:
            assert row['category'] == 'fitting' and not row['eligible']
        elif row['canonical_id'] in reference['calibration']:
            assert row['category'] == 'evaluated' and not row['eligible']


# ----------------------------------------------------------------- projects
def project_state(response):
    from test_projects import state

    value = state()
    value['response'] = response
    value['formula'] = response['results'][0]['original_formula']
    value['property'] = response['property_id']
    return value


def test_mixed_version_project_roundtrip_keeps_version1_packets_unchanged(engine, tmp_path):
    from bandgap_engine import Engine
    from local_projects.store import Store, digest

    v1_digest = json.loads((ROOT / 'results/milestone7/bundle_receipt.json').read_text())['manifest_sha256']
    v1 = Engine(ROOT / 'artifacts/local/m7-reference-v1', expected_manifest_sha256=v1_digest)
    old = v1.predict(BG, [{'formula': 'GaAs', 'user_id': 'single'}])
    new = engine.predict(BG, [{'formula': 'GaAs', 'user_id': 'single'}])
    assert old['schema_version'] == '1.0.0' and new['schema_version'] == '2.0.0'
    store = Store(tmp_path / 'projects.sqlite')
    store.capture(old)
    store.capture(new)
    state = project_state(new)
    state['investigations'] = [{'id': 'a', 'name': 'GaAs (Version 1)', 'savedAt': '2026-12-01T00:00:00Z', 'response': {'$packet': 'p0'}, 'rowIndex': 0},
                               {'id': 'b', 'name': 'GaAs', 'savedAt': '2026-12-09T00:00:00Z', 'response': {'$packet': 'p1'}, 'rowIndex': 0}]
    state['response'] = {'$packet': 'p1'}
    document = {'state': state, 'packets': {'p0': old, 'p1': new}}
    created = store.dispatch('create', {'name': 'Mixed', 'document': document})
    reopened = store.get(created['id'])['document']
    assert digest(reopened['packets']['p0']) == digest(old) and reopened['packets']['p0'] == old
    package = store.dispatch('export', {'id': created['id']})
    imported = store.dispatch('import', {'package': package})
    assert imported['origin'] == 'imported_unverified' and imported['document']['packets']['p0'] == old
    table = store.dispatch('csv', {'document': document, 'kind': 'investigation', 'selection': 'a'})
    assert 'bandgap-m5-system-v1' in table and 'ensemble_sd' in table.split('\n')[0]
    table = store.dispatch('csv', {'document': document, 'kind': 'investigation', 'selection': 'b'})
    assert 'bandgap-m10c-e1a-v2' in table and 'interval_lower' in table.split('\n')[0]
    forged = copy.deepcopy(new)
    forged['results'][0]['point']['base'] = 9.99
    bad = copy.deepcopy(document)
    bad['packets']['p1'] = forged
    from bandgap_engine.schemas import RequestError
    with pytest.raises(RequestError, match='Unrecognised scientific snapshot'):
        store.dispatch('create', {'name': 'Forged', 'document': bad})
    smuggled = copy.deepcopy(document)
    smuggled['packets']['p1']['results'][0]['uncertainty']['ensemble_sd'] = 0.1
    with pytest.raises(RequestError):
        store.dispatch('create', {'name': 'Smuggled', 'document': smuggled})


def test_exploration_cache_refuses_mixed_version_pairs(engine, tmp_path):
    from bandgap_engine import Engine
    from bandgap_engine.schemas import RequestError
    from local_projects.store import unpack

    v1_digest = json.loads((ROOT / 'results/milestone7/bundle_receipt.json').read_text())['manifest_sha256']
    v1 = Engine(ROOT / 'artifacts/local/m7-reference-v1', expected_manifest_sha256=v1_digest)
    from bandgap_engine.visualisation import projection_data
    old_projection = projection_data(v1.predict(BG, [{'formula': 'GaAs'}], requested_outputs=['base', 'ensemble', 'projection']))
    new_periodic = engine.periodic_table(BG, engine.predict(BG, [{'formula': 'GaAs'}], requested_outputs=['base']))
    state = project_state(engine.predict(BG, [{'formula': 'GaAs'}]))
    state['response'] = None
    state['exploration']['cached'] = {'k': {'projection': old_projection, 'periodic': new_periodic}}
    with pytest.raises(RequestError):
        unpack({'state': state, 'packets': {}})


# ------------------------------------------------------------- preservation
def test_version1_contract_bundle_and_historical_results_are_unchanged():
    from bandgap_engine.artifacts import sha

    receipt = json.loads((ROOT / 'results/milestone7/bundle_receipt.json').read_text())
    assert sha(ROOT / 'artifacts/local/m7-reference-v1/manifest.json') == receipt['manifest_sha256']
    base = '572eaca0a0a06da9a0aab5624cc07063f0b1e367'
    changed = subprocess.run(['git', 'diff', '--name-only', base, '--', 'inference/schemas/v1.0.0.json', 'inference/schemas/v1.0.0.d.ts',
                              'inference/fixtures', 'results/milestone7', 'results/milestone5', 'results/milestone10b', 'results/milestone10c/receipt_build.json',
                              'results/milestone10c/receipt_check.json', 'src/bandgap_atlas/v2_runtime.py', 'src/bandgap_atlas/m10c_serving.py',
                              'inference/bandgap_engine/engine.py', 'inference/bandgap_engine/ranking.py'],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    assert changed == []


def test_structure_display_binding_holds_only_while_identity_code_is_unchanged():
    import hashlib

    app = ROOT / 'apps/anisometric/src/integration'
    association = json.loads((app / 'curatedStructures.json').read_text())
    binding = json.loads((app / 'curatedStructuresV2.json').read_text())
    assert binding['base_serving_manifest_sha256'] == association['serving_manifest_sha256']
    assert binding['serving_manifest_sha256'] == digests()[0]
    assert binding['canonicalisation_sources_sha256'] == association['canonicalisation_sources_sha256']
    for name, value in binding['canonicalisation_sources_sha256'].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == value
    from bandgap_engine.formulas import validate_formula
    for entry in association['associations']:
        formula = {'As:1/2|Ga:1/2': 'GaAs', 'B:2/3|Mg:1/3': 'MgB2', 'O:1/2|Zn:1/2': 'ZnO', 'O:2/3|Ti:1/3': 'TiO2'}[entry['canonical_id']]
        assert validate_formula(formula, entry['property_id'])['canonical_id'] == entry['canonical_id']
