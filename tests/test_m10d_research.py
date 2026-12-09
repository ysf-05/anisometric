"""M10D research-page safeguards: bounded research routes, aggregate suppression and bound claims."""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / 'apps/anisometric/src/data/researchV2.json').read_text())
BUNDLE = ROOT / 'results/milestone10c/local/v2_bundle'
REFERENCE = ROOT / 'results/milestone10c/local/v2_application/application_reference.json'
LOCAL = pytest.mark.skipif(not (BUNDLE / 'manifest.json').is_file() or not REFERENCE.is_file(), reason='restricted local Version 2 bundle')


def test_published_aggregates_respect_minimum_cell_size():
    k = DATA['k_min']
    assert k >= 5
    for prop in ('band_gap', 'tc'):
        agg = DATA['aggregates'][prop]
        assert all(cell['n'] >= k for cell in agg['landscape']['cells'])
        assert all(e['n'] is None or e['n'] >= k for e in agg['elements'].values())
        assert all(e['median'] is None or (e['n'] or 0) >= k for e in agg['elements'].values())
        assert all(v is None or v >= k for v in agg['complexity'].values())
        for quantiles in agg.get('descriptors', {}).values():
            assert quantiles['n'] >= k
    for h in DATA['aggregates']['band_gap']['labels']['positive'] + DATA['aggregates']['tc']['labels']['histogram']:
        assert h['n'] is None or h['n'] >= k


def test_aggregates_contain_no_identities_or_formulas():
    import re

    text = json.dumps(DATA)
    assert not re.search(r'[A-Z][a-z]?:\d+/\d+', text)  # canonical identities look like "Ga:1/2|As:1/2"
    for token in ('canonical_id', 'original_formula', '"formula"', 'sample_id'):
        assert token not in text


def test_receipt_binds_aggregates_to_committed_sources():
    import hashlib

    receipt = json.loads((ROOT / 'results/milestone10d/research_aggregates_receipt.json').read_text())
    raw = (ROOT / 'apps/anisometric/src/data/researchV2.json').read_bytes()
    assert receipt['output_sha256'] == hashlib.sha256(raw).hexdigest()
    for path, digest in receipt['committed_sources_sha256'].items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest


def test_headline_claims_match_committed_tables():
    import sys

    sys.path.insert(0, str(ROOT / 'scripts'))
    import m10d_evidence as ev

    c = ev.claims()
    assert c['bg_all_o0']['text'] == '0.460' and c['bg_all_e1a']['text'] == '0.368'
    assert c['bg_window_o0']['text'] == '0.708' and c['bg_window_e1a']['text'] == '0.561'
    assert c['bg_oxide_o0']['text'] == '0.836' and c['bg_oxide_e1a']['text'] == '0.623'
    assert c['bg_halide_o0']['text'] == '0.942' and c['bg_halide_e1a']['text'] == '0.648'
    assert c['iv_v1_all_width']['text'] == '1.971' and c['iv_u4_all_width']['text'] == '1.512'
    assert c['iv_v1_all_cov']['text'] == '90.3%' and c['iv_u4_all_cov']['text'] == '90.7%'
    assert c['iv_v1_O0_predicted_window_fixed_cov']['text'] == '82.7%' and c['iv_u4_O0_predicted_window_fixed_cov']['text'] == '89.3%'
    assert c['tc_O0_Tc_mae']['text'] == '12.09' and c['tc_T_lgbm_D3_mae']['text'] == '10.76'
    assert c['tc_O0_Tc_wmae']['text'] == '11.51' and c['tc_T_lgbm_D3_wmae']['text'] == '10.28'
    assert c['bg_units']['value'] == (15, 15) and c['tc_units']['value'] == (14, 15)
    assert c['total_records']['value'] == 25867


@pytest.fixture(scope='module')
def app():
    from bandgap_engine.engine_v2 import EngineV2
    from bandgap_engine.service import ScientificServiceV2
    from local_projects.application import ProjectApplication

    build = json.loads((ROOT / 'results/milestone10c/receipt_build.json').read_text())
    reference = json.loads((ROOT / 'results/milestone10c/application_reference_receipt.json').read_text())
    engine = EngineV2(BUNDLE, expected_manifest_sha256=build['bundle_manifest_sha256'], application_reference=REFERENCE,
                      expected_reference_sha256=reference['application_reference_sha256'])
    return ProjectApplication(ScientificServiceV2(engine))


@LOCAL
def test_representation_route_returns_the_model_input_row(app):
    import numpy as np
    from bandgap_engine.formulas import validate_formula

    from bandgap_atlas.v2_runtime import featurise

    value, media = app.dispatch('POST', '/v1/research/representation', {'formula': 'GaAs'})
    assert media == 'application/json' and value['schema_version'] == '2.0.0' and value['mode'] == 'live'
    meta = validate_formula('GaAs', 'experimental_bandgap_eV')
    expected = featurise('GaAs', meta['parts'], meta['canonical_id'], 'band_gap')
    got = np.array([np.nan if f['value'] is None else f['value'] for f in value['features']])
    assert np.array_equal(np.isnan(got), np.isnan(expected)) and np.allclose(np.nan_to_num(got), np.nan_to_num(expected), atol=0)
    assert 'not causal' in value['qualification']


@LOCAL
@pytest.mark.parametrize('body', [{}, {'formula': ['GaAs']}, {'formula': 'GaAs', 'extra': 1}, {'formulas': 'GaAs'}])
def test_representation_route_is_bounded(app, body):
    from bandgap_engine.schemas import RequestError

    with pytest.raises(RequestError):
        app.dispatch('POST', '/v1/research/representation', body)


@LOCAL
def test_version_comparison_is_labelled_bounded_and_optional(app):
    from bandgap_engine.schemas import RequestError

    app.version1 = None
    value, _ = app.dispatch('POST', '/v1/research/version-comparison', {'property_id': 'experimental_bandgap_eV', 'candidates': [{'formula': 'GaAs'}]})
    assert value['version1_status'] == 'unavailable' and value['version1'] is None and value['version2']['schema_version'] == '2.0.0'
    assert 'different populations' in value['qualification']
    with pytest.raises(RequestError):
        app.dispatch('POST', '/v1/research/version-comparison', {'property_id': 'experimental_bandgap_eV', 'candidates': [{'formula': 'Si'}] * 9})
    v1 = ROOT / 'artifacts/local/m7-reference-v1'
    if (v1 / 'manifest.json').is_file():
        from bandgap_engine import Engine
        from bandgap_engine.service import ScientificService

        digest = json.loads((ROOT / 'results/milestone7/bundle_receipt.json').read_text())['manifest_sha256']
        app.version1 = ScientificService(Engine(v1, expected_manifest_sha256=digest))
        value, _ = app.dispatch('POST', '/v1/research/version-comparison', {'property_id': 'experimental_bandgap_eV', 'candidates': [{'formula': 'GaAs'}]})
        assert value['version1_status'] == 'available' and value['version1']['schema_version'] == '1.0.0'
        assert value['version1']['model_version'] != value['version2']['model_version']
        app.version1 = None


@LOCAL
def test_ordinary_application_comparison_safeguards_are_unchanged(app):
    """The research route does not make the Version 1 model available to ordinary prediction routes."""
    from bandgap_engine.schemas import RequestError

    with pytest.raises(RequestError):
        app.dispatch('POST', '/v1/predictions', {'property_id': 'experimental_bandgap_eV', 'model_version': 'bandgap-m5-system-v1', 'candidates': [{'formula': 'GaAs'}]})


def test_documents_meet_page_and_reference_requirements():
    receipt_path = ROOT / 'results/milestone10d/documents_receipt.json'
    if not receipt_path.is_file():
        pytest.skip('documents not built')
    receipt = json.loads(receipt_path.read_text())
    docs = receipt['documents']
    assert docs['Anisometric_Research_Brief.pdf']['pages'] == 2
    assert 10 <= docs['Anisometric_V2_Research_Paper.pdf']['pages'] <= 15
    import hashlib

    for name, info in docs.items():
        assert hashlib.sha256((ROOT / 'output/pdf' / name).read_bytes()).hexdigest() == info['sha256']
    bib = (ROOT / 'research/manuscript/references.bib').read_text()
    assert all('{' + key + ',' in bib for key in receipt['references'] if key not in ('ke2017', 'chen2016'))
