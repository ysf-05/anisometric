"""Deterministic structural regressions; no provider network or scientific refits."""

import base64
import io
import json
import os
import sys
import threading
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError
from urllib.request import Request

import pytest

ROOT = Path(__file__).resolve().parents[1]
DEPS = ROOT / '.cache/structural-deps'
if DEPS.exists():
    sys.path.insert(0, str(DEPS))
pytest.importorskip('gemmi', reason='Install the optional pinned structural requirements into .cache/structural-deps for structure tests.')

from bandgap_engine.schemas import BANDGAP, TC  # noqa: E402
from local_crystallography.cache import Cache  # noqa: E402
from local_crystallography.contracts import MAX_CIF, StructureError, encoded, sha  # noqa: E402
from local_crystallography.identity import cod_formula, composition, hill_formula  # noqa: E402
from local_crystallography.provider import Provider, SafeRedirect  # noqa: E402
from local_crystallography.server import StructureServer  # noqa: E402
from local_crystallography.service import Structures, parse_cif  # noqa: E402
from local_crystallography.worker import convert  # noqa: E402

MINIMAL = b'''data_ordered
_cell_length_a 3
_cell_length_b 4
_cell_length_c 5
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
_space_group_name_H-M_alt 'P 1'
_chemical_formula_sum 'Zn O'
loop_
_atom_site_label
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
_atom_site_occupancy
Zn1 Zn 0 0 0 1
O1 O .5 .5 .5 1
'''


@pytest.fixture(autouse=True)
def parser_environment(monkeypatch):
    monkeypatch.setenv('PYTHONPATH', os.pathsep.join([str(DEPS), str(ROOT / 'src'), str(ROOT / 'secondary'), str(ROOT / 'inference')]))


class FakeProvider:
    name = 'granada'
    base = 'https://qiserver.ugr.es/cod'

    def __init__(self, records=None, raw=None):
        # Explicit metadata doubles; CIF bytes use the reviewed permitted sources.
        self.rows = records if records is not None else [{'file': '2300450', 'formula': '- O Zn -', 'mineral': 'Zincite', 'flags': 'has coordinates'}]
        self.raw = raw or (ROOT / 'apps/anisometric/public/structures/cod/2300450.cif').read_bytes()
        self.calls = []

    def search(self, formula):
        self.calls.append(('search', formula))
        return self.rows, encoded(self.rows)

    def cif(self, identifier):
        self.calls.append(('cif', identifier))
        return self.raw


@pytest.fixture
def app(tmp_path):
    return Structures(Cache(tmp_path / 'cache'), FakeProvider(), parser=convert)


def body(formula='ZnO', **extra):
    return {'formula': formula, 'property_id': BANDGAP, **extra}


@pytest.mark.parametrize('property_id', [BANDGAP, TC])
def test_equivalent_formula_matching_uses_frozen_policy(property_id):
    assert composition('O2Zn2', property_id)['canonical_id'] == composition('ZnO', property_id)['canonical_id']
    assert cod_formula('- O Zn -', property_id)['canonical_id'] == composition('ZnO', property_id)['canonical_id']
    assert hill_formula(composition('Zn2O2', property_id)) == 'O Zn'
    assert hill_formula(composition('C4H8O4', property_id)) == 'C H2 O'
    with pytest.raises(StructureError):
        composition('ZnO0', property_id)


@pytest.mark.parametrize(('record_id', 'formula', 'sites'), [('2300450', 'ZnO', 4), ('9008845', 'GaAs', 8), ('1526507', 'MgB2', 3), ('9009083', 'TiO2', 6), ('5000223', 'TiO2', 12)])
def test_all_reviewed_cifs_convert_with_actual_symmetry_and_composition(app, record_id, formula, sites):
    raw = (ROOT / 'apps/anisometric/public/structures/cod' / (record_id + '.cif')).read_bytes()
    record = app.convert_record(raw, body(formula), 'cod', record_id)
    assert len(record['display']['sites']) == sites
    assert record['cif_sha256'] == sha(raw)
    assert record['display']['displayOnly']
    assert record['canonical_by_property'][BANDGAP] == composition(formula, BANDGAP)['canonical_id']
    if record_id == '5000223':
        assert any(entry['value'] == '573.15' and entry['units'] == 'K' for entry in record['metadata']['conditions'])
        assert '300' in record['metadata']['reference']


@pytest.mark.parametrize(('raw', 'code'), [
    (b'<html>unavailable</html>', 'invalid_cif'),
    (MINIMAL + b'\ndata_second\n_cell_length_a 3\n', 'unsupported_blocks'),
    (b'\x1f\x8bzip', 'cif_size_or_format'),
    (b'x' * (MAX_CIF + 1), 'cif_size_or_format'),
    (MINIMAL.replace(b'_cell_length_a 3', b'_cell_length_a ?'), 'invalid_cell'),
    (MINIMAL.replace(b'_cell_length_a 3\n', b''), 'invalid_cell'),
    (MINIMAL.replace(b'Zn1 Zn 0 0 0 1', b'Zn1 Zn ? 0 0 1'), 'invalid_coordinates'),
    (MINIMAL.replace(b'Zn1 Zn 0 0 0 1', b'Zn1 Zn 0 0 0 .5'), 'unsupported_occupancy'),
    (MINIMAL.replace(b'Zn1 Zn 0 0 0 1', b'Zn1 Zn 0 0 0 ?'), 'unsupported_occupancy'),
    (MINIMAL.replace(b"_space_group_name_H-M_alt 'P 1'\n", b''), 'unsupported_symmetry'),
    (MINIMAL.replace(b"_space_group_name_H-M_alt 'P 1'", b"_space_group_name_H-M_alt 'P 4'"), 'incompatible_cell_symmetry'),
    (MINIMAL.replace(b'O1 O .5 .5 .5 1', b'O1 O 0 0 0 1'), 'overlapping_sites'),
    (MINIMAL.replace(b'_atom_site_occupancy', b'_atom_site_disorder_group\n_atom_site_occupancy').replace(b'Zn1 Zn 0 0 0 1', b'Zn1 Zn 0 0 0 1 1').replace(b'O1 O .5 .5 .5 1', b'O1 O .5 .5 .5 . 1'), 'unsupported_disorder'),
])
def test_invalid_oversized_or_unsupported_cifs_are_not_idealised(raw, code):
    with pytest.raises(StructureError) as error:
        convert(raw)
    assert error.value.code == code


def test_structural_resource_limits_and_conflicting_symmetry():
    raw = MINIMAL.split(b'Zn1')[0] + b'\n'.join(f'Zn{i} Zn .1 .2 .3 1'.encode() for i in range(129)) + b'\n'
    with pytest.raises(StructureError) as error:
        convert(raw)
    assert error.value.code == 'invalid_coordinates'
    raw = MINIMAL + b"\nloop_\n_space_group_symop_operation_xyz\n'x,y,z'\n'-x,-y,-z'\n"
    with pytest.raises(StructureError) as error:
        convert(raw)
    assert error.value.code == 'inconsistent_symmetry'


def test_declared_and_actual_composition_mismatch_and_record_id_guard(app):
    with pytest.raises(StructureError, match='Expanded occupied'):
        app.convert_record(MINIMAL, body('GaAs'), 'user', sha(MINIMAL))
    with pytest.raises(StructureError, match='declared CIF formula'):
        app.convert_record(MINIMAL.replace(b"'Zn O'", b"'Zn O2'"), body(), 'user', 'test')
    with pytest.raises(StructureError, match='identifier differs'):
        app.convert_record(app.provider.raw, body(), 'cod', '9008845')


def test_multiple_provisional_results_validate_labels_then_require_actual_cif(app):
    app.provider.rows = [{'file': '9009083', 'formula': '- O2 Ti -'}, {'file': '5000223', 'formula': '- Ti2 O4 -'}, {'file': '2300450', 'formula': '- O Zn -'}, {'file': '9008845', 'formula': 'bad'}, {'file': '9011111', 'formula': '- O2 Ti -', 'flags': 'theoretical'}]
    result = app.search(body('TiO2'))
    assert [row['cod_id'] for row in result['matches']] == ['5000223', '9009083']
    assert all(row['cif_verification'] == 'pending' for row in result['matches'])
    assert result['skipped_metadata_rows'] == 3
    assert app.search(body('O4Ti2'))['status'] == 'cached_metadata'
    assert len(app.provider.calls) == 1
    app.provider.raw = (ROOT / 'apps/anisometric/public/structures/cod/5000223.cif').read_bytes()
    verified = app.record(body('TiO2', cod_id='5000223'))
    assert verified['status'] == 'provider_verified' and len(verified['record']['display']['sites']) == 12


def test_import_retains_raw_bytes_and_unknown_rights_export_is_byte_exact(app):
    result = app.import_cif(body('Zn2O2', filename='local sample.cif', cif_base64=base64.b64encode(MINIMAL).decode()))
    assert result['record']['kind'] == 'user' and result['record']['source_url'] is None
    assert 'not been independently verified' in result['record']['metadata']['licence']
    assert app.provider.calls == []
    raw, name = app.export_cif(body('OZn', record_key=result['record_key']))
    assert raw == MINIMAL and name.startswith('user-') and name.endswith('.cif')
    with pytest.raises(StructureError, match='does not match'):
        app.export_cif(body('TiO2', record_key=result['record_key']))
    with pytest.raises(StructureError, match='without paths'):
        app.import_cif(body(filename='../secret.cif', cif_base64=base64.b64encode(MINIMAL).decode()))


def test_provider_cache_offline_reuse_and_missing_no_external_request(app):
    first = app.record(body(cod_id='2300450'))
    calls = list(app.provider.calls)
    assert app.record(body('Zn2O2', cod_id='2300450', offline=True))['record'] == first['record']
    assert app.search(body(offline=True))['cached_records'][0]['record_key'] == first['record_key']
    assert app.provider.calls == calls
    with pytest.raises(StructureError) as error:
        app.record(body(cod_id='9008845', offline=True))
    assert error.value.code == 'offline_missing' and app.provider.calls == calls
    restarted = Structures(Cache(app.cache.root), FakeProvider(), parser=convert)
    assert restarted.record(body(record_key=first['record_key'], offline=True))['status'] == 'verified_cache'
    assert restarted.provider.calls == []


def test_cache_hashes_path_guards_eviction_and_failures(app, tmp_path):
    result = app.import_cif(body(cif_base64=base64.b64encode(MINIMAL).decode()))
    raw_path = app.cache.root / (result['record_key'] + '.cif')
    raw_path.write_bytes(MINIMAL + b'changed')
    with pytest.raises(StructureError) as error:
        app.cache.get_record(result['record_key'])
    assert error.value.code == 'cache_corrupt'
    with pytest.raises(StructureError):
        app.cache.get_record('../../private')
    raw_path.unlink()
    raw_path.symlink_to(ROOT / 'LICENSE')
    with pytest.raises(StructureError) as error:
        app.cache.get_record(result['record_key'])
    assert error.value.code == 'cache_corrupt'
    bounded = Structures(Cache(tmp_path / 'bounded', max_records=1), FakeProvider(), parser=convert)
    a = bounded.import_cif(body(cif_base64=base64.b64encode(MINIMAL).decode()))
    b = bounded.import_cif(body(cif_base64=base64.b64encode(MINIMAL + b'\n# second source\n').decode()))
    with pytest.raises(StructureError) as error:
        bounded.cache.get_record(a['record_key'])
    assert error.value.code == 'cache_missing'
    assert bounded.cache.get_record(b['record_key'])[1].endswith(b'# second source\n')
    with patch.object(bounded.cache, '_write', side_effect=OSError('/private/path')):
        with pytest.raises(StructureError) as error:
            bounded.import_cif(body(cif_base64=base64.b64encode(MINIMAL + b'# failure\n').decode()))
        assert error.value.code == 'cache_unavailable' and '/private' not in error.value.message


class Response(io.BytesIO):
    def __init__(self, value, **headers):
        super().__init__(value)
        self.headers = headers


class Opener:
    def __init__(self, values):
        self.values, self.calls = list(values), []

    def open(self, request, timeout):
        self.calls.append((request.full_url, timeout))
        result = self.values.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


def test_documented_provider_destinations_queries_bounded_responses_and_spacing():
    state = [100.]
    sleeps = []
    def pause(seconds):
        sleeps.append(seconds)
        state[0] += seconds
    opener = Opener([Response(b'[]'), Response(MINIMAL)])
    provider = Provider(opener=opener, clock=lambda: state[0], sleep=pause)
    assert provider.search('O Zn')[0] == []
    assert provider.cif('2300450') == MINIMAL
    assert opener.calls == [('https://qiserver.ugr.es/cod/result?formula=O+Zn&format=json', 8), ('https://qiserver.ugr.es/cod/2300450.cif', 8)]
    assert sleeps == [10.]
    for value in ['http://outside.example', 'file:///private/secret', '../2300450']:
        with pytest.raises(StructureError):
            provider.cif(value)
    with pytest.raises(StructureError):
        Provider('http://outside.example')


@pytest.mark.parametrize(('response', 'code'), [(TimeoutError(), 'provider_timeout'), (URLError('private diagnostic'), 'provider_unavailable'), (Response(b'<html>down</html>'), 'provider_schema'), (Response(b'[]', **{'Content-Length': '3000000'}), 'provider_limit'), (Response(b'[]', **{'Content-Encoding': 'gzip'}), 'provider_encoding')])
def test_provider_failure_timeout_format_and_size_are_honest(response, code):
    provider = Provider(opener=Opener([response]))
    with pytest.raises(StructureError) as error:
        provider.search('O Zn')
    assert error.value.code == code and 'private' not in error.value.message


def test_redirects_cannot_leave_controlled_https_destination_or_path():
    handler = SafeRedirect()
    request = Request('https://qiserver.ugr.es/cod/2300450.cif')
    for url in ['http://qiserver.ugr.es/cod/2300450.cif', 'https://outside.example/2300450.cif', 'https://qiserver.ugr.es/private', 'file:///etc/passwd', 'https://user:pass@qiserver.ugr.es/cod/2300450.cif']:
        with pytest.raises(StructureError) as error:
            handler.redirect_request(request, None, 302, '', {}, url)
        assert error.value.code == 'provider_redirect'
    redirected = handler.redirect_request(request, None, 302, '', {}, request.full_url)
    assert redirected.redirect_count == 1


def test_actual_isolated_worker_and_parser_timeout(app):
    assert parse_cif(MINIMAL)['cell_formula'] == 'O1Zn1'
    import subprocess
    with patch('local_crystallography.service.subprocess.run', side_effect=subprocess.TimeoutExpired('private', 12)):
        with pytest.raises(StructureError) as error:
            parse_cif(MINIMAL)
        assert error.value.code == 'parser_timeout' and 'private' not in error.value.message


@contextmanager
def running(app):
    server = StructureServer(0, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.server_port
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def call(port, path, data=None, headers=None):
    connection = HTTPConnection('127.0.0.1', port, timeout=15)
    body_bytes = encoded(data) if data is not None else None
    try:
        connection.request('POST' if data is not None else 'GET', path, body_bytes, {'Content-Type': 'application/json', **(headers or {})})
        response = connection.getresponse()
        raw = response.read()
        return response.status, raw if response.getheader('Content-Type') == 'chemical/x-cif' else json.loads(raw), response.getheaders()
    finally:
        connection.close()


def test_structural_http_roundtrip_errors_security_and_independent_worker(app):
    with running(app) as port:
        assert call(port, '/structures/v1/status')[0] == 200
        assert call(port, '/private/file')[0] == 404
        assert call(port, '/structures/v1/search', body(url='http://private'))[0] == 422
        assert app.provider.calls == []
        assert call(port, '/structures/v1/search', body(), {'Host': 'outside.example'})[0] == 403
        assert call(port, '/structures/v1/search', body(), {'Origin': 'https://outside.example'})[0] == 403
        assert call(port, '/structures/v1/status', headers={'Sec-Fetch-Site': 'none'})[0] == 403
        status, imported, _ = call(port, '/structures/v1/import', body(filename='local.cif', cif_base64=base64.b64encode(MINIMAL).decode()))
        assert status == 200
        status, raw, headers = call(port, '/structures/v1/export', body(record_key=imported['record_key']))
        assert status == 200 and raw == MINIMAL and any(name == 'Content-Disposition' and value.startswith('attachment; filename="user-') for name, value in headers)
        app.worker.acquire()
        try:
            assert call(port, '/structures/v1/search', body())[0] == 429
            assert call(port, '/structures/v1/status')[0] == 200
        finally:
            app.worker.release()
        with patch.object(app.provider, 'search', side_effect=StructureError('provider_timeout', 'Provider timeout.', 503)):
            status, error, _ = call(port, '/structures/v1/search', body(refresh=True))
            assert status == 503 and error['error']['code'] == 'provider_timeout'
        with patch.object(app, 'search', side_effect=RuntimeError('/private/records secret')):
            status, error, _ = call(port, '/structures/v1/search', body())
            assert status == 503 and 'secret' not in json.dumps(error) and '/private' not in json.dumps(error)


def test_malformed_http_and_workload_limits(app):
    with running(app) as port:
        for raw, expected in [(b'{', 400), (b'{"formula":NaN}', 400)]:
            conn = HTTPConnection('127.0.0.1', port, timeout=10)
            conn.request('POST', '/structures/v1/search', raw, {'Content-Type': 'application/json'})
            response = conn.getresponse()
            assert response.status == expected
            response.read()
            conn.close()
        conn = HTTPConnection('127.0.0.1', port, timeout=10)
        conn.putrequest('POST', '/structures/v1/search')
        conn.putheader('Content-Type', 'application/json')
        conn.putheader('Content-Length', '2100001')
        conn.endheaders()
        response = conn.getresponse()
        assert response.status == 413
        response.read()
        conn.close()
        assert call(port, '/structures/v1/search', body(), {'Content-Type': 'text/plain'})[0] == 415
        assert call(port, '/structures/v1/search', body(offline='yes'))[0] == 422
        assert call(port, '/structures/v1/search', body(limit=25))[0] == 422


def test_offline_identifier_lookup_covers_entire_bounded_cache_not_only_display_page(app):
    original = app.record(body(cod_id='2300450'))
    for index in range(25):
        raw = MINIMAL + f'\n# independent local import {index}\n'.encode()
        app.import_cif(body(cif_base64=base64.b64encode(raw).decode()))
    assert len(app.cache_list(body())['records']) == 24
    assert all(row['kind'] == 'user' for row in app.cache_list(body())['records'])
    calls = list(app.provider.calls)
    assert app.record(body(cod_id='2300450', offline=True))['record'] == original['record']
    assert app.provider.calls == calls


def test_extra_representation_and_context_bounds(app):
    with pytest.raises(StructureError, match='CIF 2.0'):
        convert(b'#\\#CIF_2.0\n' + MINIMAL)
    with pytest.raises(StructureError):
        app.search({'formula': 'ZnO', 'property_id': []})
    with pytest.raises(StructureError, match='Cell lengths'):
        convert(MINIMAL.replace(b'_cell_length_a 3', b'_cell_length_a 1001'))
    converted = convert(MINIMAL + b"\n_diffrn_ambient_temperature 'room temperature'\n")
    assert converted['metadata']['conditions'][0]['units'] == 'as reported (temperature text)'
