"""Deterministic application discovery; no external requests, targets or refits."""

import base64
import json
from copy import deepcopy
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import pytest
from bandgap_engine.schemas import BANDGAP, TC
from local_crystallography.discovery import (
    CodCompositions,
    Discovery,
    DiscoveryError,
    constraints,
    identity,
)
from test_crystallography import (
    MINIMAL,
    Cache,
    FakeProvider,
    Structures,
    body,
    call,
    convert,
    running,
)


@pytest.fixture
def app(tmp_path):
    return Structures(Cache(tmp_path / "cache"), FakeProvider(), parser=convert)


class Source:
    def __init__(self, rows=None, count=None):
        self.rows = rows if rows is not None else [
            {'file': '2300450', 'formula': '- O Zn -', 'authors': 'Reviewed source', 'title': 'Public retained structure'},
            {'file': '9004181', 'formula': '- O2 Zn2 -'},
            {'file': '9008845', 'formula': '- As Ga -'},
            {'file': '1000001', 'formula': 'ZnO0'},
            {'file': '1000002', 'formula': 'ZnO', 'flags': 'theoretical'},
            {'file': '1000003', 'formula': 'ZnO', 'duplicateof': '2300450'}]
        self.count = len(self.rows) if count is None else count
        self.calls = []

    def fetch(self, query):
        self.calls.append(deepcopy(query))
        return self.rows, self.count, 'a'*64


@pytest.fixture
def discovery(app):
    return Discovery(app, Source())


def request(**extra):
    return {'property_id': BANDGAP, **extra}


def generated(**extra):
    return request(seed='GaAs', replace_element='Ga', replacements=['In', 'Al'], **extra)


def test_deterministic_generation_uses_frozen_policy_and_never_claims_analogy(discovery):
    a, b = discovery.generate(generated()), discovery.generate(generated())
    assert a == b
    assert [row['formula'] for row in a['candidates']] == ['AlAs', 'AsIn']
    assert all(identity(row['formula'])['canonical_id'] == row['canonical_id'] for row in a['candidates'])
    assert all(row['sources'][0]['kind'] == 'hypothetical_suggestion' for row in a['candidates'])
    assert 'no charge balance' in a['qualification']
    assert discovery.source.calls == []


@pytest.mark.parametrize('update', [
    {'replacements': ['Zn']}, {'replace_element': 'Zn'}, {'replacements': ['Ga']}, {'replacements': ['As']},
    {'replacements': []}, {'replacements': ['Al']*9}, {'seed': 'GaAs0'}, {'seed': 'Ga'},
    {'seed': 'ZnO', 'replace_element': 'Zn', 'replacements': ['Cd']},
    {'seed': 'LaO', 'replace_element': 'La', 'replacements': ['Ac']},
    {'seed': 'XeO', 'replace_element': 'Xe', 'replacements': ['Kr']},
    {'seed': 'GaAs', 'replacements': ['In', 'In']}, {'property_id': TC}, {'seed': '/private/model'}])
def test_unsupported_generation_is_explicit(discovery, update):
    with pytest.raises(DiscoveryError):
        discovery.generate({**generated(), **update})


@pytest.mark.parametrize('query', [
    {'include': ['Bad']}, {'exclude': ['O']*5}, {'include': ['O'], 'exclude': ['O']},
    {'min_elements': 0}, {'max_elements': 7}, {'min_elements': True}, {'min_elements': 3, 'max_elements': 2},
    {'exact_system': ['Ga', 'As'], 'include': ['O']}, {'exact_system': ['O', 'Zn'], 'exclude': ['Zn']},
    {'include': ['Zn', 'O'], 'max_elements': 1}, {'url': 'http://private'}])
def test_constraint_errors(query):
    with pytest.raises(DiscoveryError):
        constraints({'constraints': query})


def test_generation_element_filters_and_explicit_truncation(discovery):
    pool = discovery.generate(generated(constraints={'include': ['As'], 'exclude': ['Al'], 'exact_system': ['In', 'As']}))
    assert len(pool['candidates']) == 1 and pool['candidates'][0]['formula'] == 'AsIn'
    assert pool['summary']['filtered_records'] == 1
    small = discovery.generate(generated(limit=1))
    assert small['summary']['population_size'] == 1 and small['summary']['truncated_compositions'] == 1
    assert small['population_id'] != pool['population_id']
    for limit in [0, 129, True, '2']:
        with pytest.raises(DiscoveryError):
            discovery.generate(generated(limit=limit))


def test_manual_dedup_retains_original_rows_user_ids_aliases_errors_and_all_provenance(discovery):
    pool = discovery.manual(request(candidates=[{'formula': 'ZnO', 'user_id': '=row'}, {'formula': 'Zn2O2', 'user_id': 'alias'}, {'formula': 'ZnO0', 'user_id': 'bad'}, {'formula': 'GaAs'}]))
    assert len(pool['candidates']) == 2 and pool['summary']['merged_equivalent_records'] == 1
    assert pool['summary']['invalid_records'] == 1
    assert pool['issues'][0]['source_index'] == 2
    assert [row['original_user_id'] for row in pool['candidates'][0]['sources']] == ['=row', 'alias']
    assert [row['original_formula'] for row in pool['candidates'][0]['sources']] == ['ZnO', 'Zn2O2']
    assert pool['candidates'][0]['user_id'] == 'candidate-0001'
    assert '=row' in json.dumps(discovery.export(request(population_id=pool['population_id'])))


def test_documented_sourcing_filters_invalid_records_preserves_dedup_provenance_and_no_targets(discovery):
    pool = discovery.documented(request(constraints={'include': ['Zn', 'O'], 'exact_system': ['Zn', 'O']}))
    assert len(pool['candidates']) == 1
    assert len(pool['candidates'][0]['sources']) == 2
    assert pool['context']['metadata_rows_received'] == 6 and len(pool['context']['rejected_metadata']) == 3
    assert pool['summary']['filtered_records'] == 1
    assert all(row['verification'] == 'provider_metadata_only' for row in pool['candidates'][0]['sources'])
    assert all(row['source_url'].startswith('https://qiserver.ugr.es/cod/') for row in pool['candidates'][0]['sources'])
    def keys(value):
        if isinstance(value, dict):
            return set(value) | {k for v in value.values() for k in keys(v)}
        if isinstance(value, list):
            return {k for v in value for k in keys(v)}
        return set()
    assert not {'band_gap', 'training_position', 'point', 'target', 'measured_bandgap'} & keys(pool)
    assert discovery.source.calls


def test_actual_cached_cif_validation_is_distinct_from_metadata_and_user_import(discovery, app):
    app.record(body(cod_id='2300450'))
    app.import_cif(body(cif_base64=base64.b64encode(MINIMAL).decode(), filename='private.cif'))
    pool = discovery.documented(request(constraints={'exact_system': ['O', 'Zn']}))
    sources = pool['candidates'][0]['sources']
    assert [row['verification'] for row in sources] == ['cif_composition_verified', 'provider_metadata_only']
    assert sources[0]['cif_sha256'] and sources[1]['cif_sha256'] is None
    cached = discovery.cached(request(constraints={'include': ['O']}))
    assert {source['kind'] for row in cached['candidates'] for source in row['sources']} == {'cod_cif', 'user_cif'}
    assert len(cached['candidates']) == 1
    assert discovery.cached(request(constraints={'exclude': ['Zn']}))['candidates'] == []


def test_provider_cache_reuse_offline_refresh_and_failure_no_substitute(discovery):
    query = request(constraints={'include': ['Zn', 'O']})
    first = discovery.documented(query)
    later = discovery.documented({**query, 'offline': True})
    assert len(discovery.source.calls) == 1
    assert later['candidates'] == first['candidates'] and later['context']['retrieved_at'] == first['context']['retrieved_at']
    with patch.object(discovery.source, 'fetch', side_effect=DiscoveryError('provider_timeout', 'Controlled timeout', 503)):
        with pytest.raises(DiscoveryError, match='Controlled timeout'):
            discovery.documented({**query, 'refresh': True})
        assert discovery.generate(generated())['candidates']
    with pytest.raises(DiscoveryError, match='No cached metadata'):
        discovery.documented(request(constraints={'exact_system': ['Ga', 'As']}, offline=True))


def test_population_identity_removal_original_ids_and_expiration(discovery):
    pool = discovery.generate(generated())
    last = pool['candidates'][-1]
    reviewed = discovery.review(request(population_id=pool['population_id'], keep_ids=[last['user_id']]))
    assert reviewed['candidates'] == [last]
    assert reviewed['population_id'] != pool['population_id']
    assert reviewed['context']['parent_population_id'] == pool['population_id']
    assert reviewed['summary']['reviewed_removals'] == 1
    assert len(discovery.get(pool['population_id'])['candidates']) == 2
    for ids in [['invented'], [last['user_id']]*2, 'all']:
        with pytest.raises(DiscoveryError):
            discovery.review(request(population_id=pool['population_id'], keep_ids=ids))
    assert discovery.review(request(population_id=pool['population_id'], keep_ids=[]))['candidates'] == []
    with pytest.raises(DiscoveryError):
        discovery.export(request(population_id=pool['population_id'], canonical_ids=['invented']))
    exported = discovery.export(request(population_id=pool['population_id'], canonical_ids=[last['canonical_id']]))
    assert exported['candidates'] == [last]
    discovery.clock = lambda: float('inf')
    with pytest.raises(DiscoveryError, match='expired'):
        discovery.get(pool['population_id'])


def test_memory_bound_no_client_provenance_spoofing_and_unknown_fields(discovery):
    for n in range(20):
        discovery.manual(request(candidates=[{'formula': 'ZnO', 'user_id': str(n)}]))
    assert len(discovery.populations) == 16
    for method, payload in [('manual', request(candidates=[{'formula': 'ZnO', 'sources': [{'kind': 'cod_cif'}]}])),
                            ('review', request(population_id='population_'+'a'*64, keep_ids=[], sources=[])),
                            ('generate', {**generated(), 'model_path': '/private'})]:
        with pytest.raises(DiscoveryError):
            getattr(discovery, method)(payload)


def test_provider_count_preflight_uses_documented_constraints_and_discards_target_fields(app):
    calls = []
    def get(url, maximum):
        query = parse_qs(urlsplit(url).query)
        calls.append((query, maximum))
        return b'2\n' if query['format'] == ['count'] else json.dumps([{'file': '2300450', 'formula': '- O Zn -', 'band_gap': 99}, {'file': '9004181', 'formula': '- O Zn -'}]).encode()
    with patch.object(app.provider, '_get', side_effect=get, create=True):
        rows, count, _ = CodCompositions(app).fetch(constraints({'constraints': {'include': ['Zn', 'O'], 'exclude': ['C'], 'exact_system': ['Zn', 'O']}}))
    assert count == 2 and all('band_gap' not in row for row in rows)
    assert calls[0][0] == {'el1': ['O'], 'el2': ['Zn'], 'nel1': ['C'], 'strictmin': ['2'], 'strictmax': ['2'], 'format': ['count']}
    assert calls[1][0]['format'] == ['json']
    with patch.object(app.provider, '_get', return_value=b'513', create=True) as reader:
        with pytest.raises(DiscoveryError, match='above the 512'):
            CodCompositions(app).fetch(constraints({'constraints': {'include': ['O']}}))
        assert reader.call_count == 1
    with patch.object(app.provider, '_get', return_value=b'0', create=True) as reader:
        assert CodCompositions(app).fetch(constraints({'constraints': {'include': ['O']}}))[0] == []
        assert reader.call_count == 1


@pytest.mark.parametrize('raw', [b'<html>bad</html>', b'NaN', b'-1', b'99999999999999999'])
def test_provider_malformed_counts_rejected(app, raw):
    with patch.object(app.provider, '_get', return_value=raw, create=True), pytest.raises(DiscoveryError):
        CodCompositions(app).fetch(constraints({'constraints': {'include': ['O']}}))


def test_discovery_http_contract_boundaries_and_independent_scientific_population(app):
    with running(app) as port:
        status, value, _ = call(port, '/discovery/v1/generate', generated())
        assert status == 200 and value['contract'] == 'anisometric-discovery-v1'
        pool = value
        status, value, _ = call(port, '/discovery/v1/export', request(population_id=pool['population_id']))
        assert status == 200 and value == pool
        status, value, _ = call(port, '/discovery/v1/generate', {**generated(), 'property_id': TC})
        assert status == 422 and value['error']['code'] == 'unsupported_capability'
        assert value['contract'] == 'anisometric-discovery-v1'
        status, value, _ = call(port, '/discovery/v1/review', request(population_id=pool['population_id'], keep_ids=['invented']))
        assert status == 422
        assert call(port, '/discovery/v1/status')[0] == 200
        assert call(port, '/structures/v1/status')[0] == 200
        assert call(port, '/discovery/v1/generate', generated(), {'Origin': 'https://outside.invalid'})[0] == 403
        assert call(port, '/discovery/v1/generate', generated(), {'Host': 'outside.invalid'})[0] == 403
        app.worker.acquire()
        try:
            assert call(port, '/discovery/v1/generate', generated())[0] == 429
            assert call(port, '/discovery/v1/status')[0] == 200
        finally:
            app.worker.release()


def test_129_unique_source_compositions_are_explicitly_truncated_not_silently_batched(app):
    source = Source([{'file': str(1000000+i), 'formula': f'O{i} Zn'} for i in range(1, 130)])
    discovery = Discovery(app, source)
    pool = discovery.documented(request(constraints={'exact_system': ['Zn', 'O']}))
    assert len(pool['candidates']) == 128
    assert pool['summary']['unique_before_limit'] == 129
    assert pool['summary']['truncated_compositions'] == 1
    assert pool['summary']['input_records'] == 129
    assert len(source.calls) == 1
    assert len({row['canonical_id'] for row in pool['candidates']}) == 128


@pytest.mark.parametrize('raw', [b'<html/>', b'{}', b'[NaN]', json.dumps([{}]*513).encode()])
def test_documented_metadata_format_or_record_bound_failure(app, raw):
    with patch.object(app.provider, '_get', side_effect=[b'2', raw], create=True), pytest.raises(DiscoveryError):
        CodCompositions(app).fetch(constraints({'constraints': {'include': ['O']}}))
