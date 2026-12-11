"""Research snapshot integrity, conflict, import and export boundaries; no model fitting."""

import copy
import json
import sqlite3

import pytest
from bandgap_engine.schemas import RequestError
from local_projects.application import ProjectApplication
from local_projects.sources import Populations
from local_projects.store import CONTRACT, Store, digest, unpack
from test_local_http import call, running, service  # noqa: F401


def state():
    return {'version': 1, 'notes': '=private note', 'investigations': [], 'shortlist': {},
            'discoverySession': {'property': 'experimental_bandgap_eV', 'text': '', 'format': 'formulas', 'rankingMode': 'discovery', 'range': [.8, 2.5], 'budget': 3, 'strategy': 'point'}, 'structures': {}, 'formula': '', 'property': 'experimental_bandgap_eV',
            'analysisIndex': 0, 'response': None, 'recipe': {'source': 'manual', 'include': '', 'exclude': '', 'system': '', 'seed': '', 'replace': '', 'targets': '', 'minimum': 1, 'maximum': 6, 'limit': 128, 'offline': False}, 'exploration': {'tab': 'space', 'system': '', 'element': None, 'camera': {'x': 0, 'y': 0, 'zoom': 1}, 'colour': 'property'}, 'lists': {},
            'shortlistName': 'Main', 'comparisons': [], 'populations': [], 'exploreSource': 'investigate'}


def document():
    return {'state': state(), 'packets': {}}


def test_atomic_projects_restart_conflict_recoverable_delete(tmp_path):
    path = tmp_path/'projects.sqlite'
    store = Store(path)
    original = store.dispatch('create', {'name': 'Question', 'document': document()})
    other = Store(path).get(original['id'])
    changed = document()
    changed['state']['notes'] = 'Saved without prediction'
    saved = store.dispatch('save', {'id': original['id'], 'revision': 1, 'document': changed})
    assert saved['revision'] == 2
    with pytest.raises(RequestError, match='another tab'):
        store.dispatch('save', {'id': original['id'], 'revision': other['revision'], 'document': document()})
    assert Store(path).get(original['id'])['document'] == changed
    deleted = store.dispatch('archive', {'id': original['id'], 'revision': 2})
    assert deleted['archived'] == 1
    restored = store.dispatch('restore', {'id': original['id'], 'revision': 3})
    assert restored['archived'] == 0 and restored['document'] == changed
    assert path.stat().st_mode & 0o777 == 0o600


def test_backup_import_checksum_unknown_version_no_replacement(tmp_path):
    store = Store(tmp_path/'p.sqlite')
    p = store.dispatch('create', {'name': 'Original', 'document': document()})
    package = store.dispatch('export', {'id': p['id']})
    assert package['contract'] == CONTRACT
    restored = store.dispatch('import', {'package': package})
    assert restored['id'] != p['id'] and restored['origin'] == 'imported_unverified'
    assert restored['document'] == p['document']
    package['document']['state']['notes'] = 'tampered'
    with pytest.raises(RequestError):
        store.dispatch('import', {'package': package})
    assert store.get(p['id'])['document']['state']['notes'] == '=private note'
    bad = document()
    bad['state']['version'] = 2
    with pytest.raises(RequestError):
        store.dispatch('create', {'name': 'Bad', 'document': bad})


def test_tampered_store_unknown_refs_and_synthetic_cannot_enter(tmp_path):
    store = Store(tmp_path/'p.sqlite')
    p = store.dispatch('create', {'name': 'Safe', 'document': document()})
    with sqlite3.connect(store.path) as db:
        db.execute('UPDATE projects SET payload=? WHERE id=?', (json.dumps(document())+' ', p['id']))
    # Canonical JSON hashes allow whitespace, but changing actual content is detected.
    bad = document()
    bad['state']['notes'] = 'changed'
    with sqlite3.connect(store.path) as db:
        db.execute('UPDATE projects SET payload=? WHERE id=?', (json.dumps(bad), p['id']))
    with pytest.raises(RequestError, match='integrity'):
        store.get(p['id'])
    for bad in [{'state': {'$packet': 'missing'}, 'packets': {}}, {'state': state(), 'packets': {'p0': {'mode': 'synthetic'}}}]:
        with pytest.raises(RequestError):
            unpack(bad)


def test_source_populations_survive_ttl_restart_with_checksum(tmp_path):
    store = Populations(tmp_path/'p.sqlite')
    pool = {'population_id': 'population_'+'a'*64, 'candidates': [], 'context': {'retrieved_at': 'original'}}
    store.put(pool)
    assert Populations(store.path).get(pool['population_id']) == pool
    with sqlite3.connect(store.path) as db:
        db.execute('UPDATE source_populations SET payload=?', ('{}',))
    with pytest.raises(RequestError):
        store.get(pool['population_id'])


def test_genuine_snapshot_receipt_safe_csv_no_inference_and_large_shortlist(tmp_path, service):  # noqa: F811
    app = ProjectApplication(service, tmp_path/'p.sqlite')
    response, _ = app.dispatch('POST', '/v1/predictions', {'property_id': 'experimental_bandgap_eV', 'candidates': [{'formula': 'ZnO', 'user_id': '=unsafe'}]})
    doc = document()
    doc['packets']['p0'] = response
    doc['state']['response'] = {'$packet': 'p0'}
    doc['state']['investigations'] = [{'id': 'inv', 'name': 'ZnO', 'savedAt': '2026-12-04', 'rowIndex': 0, 'response': {'$packet': 'p0'}}]
    p, _ = app.dispatch('POST', '/projects/v1/create', {'name': 'Actual', 'document': doc})
    assert p['origin'] == 'local_saved'
    clone = copy.deepcopy(doc)
    clone['packets']['p0']['results'][0]['point']['base'] += 1
    with pytest.raises(RequestError, match='retained local service'):
        app.dispatch('POST', '/projects/v1/save', {'id': p['id'], 'revision': 1, 'document': clone})
    app.service = None
    csv, media = app.dispatch('POST', '/projects/v1/csv', {'document': doc, 'kind': 'investigation', 'selection': 'inv'})
    assert media == 'text/csv' and "'=unsafe" in csv and response['model_version'] in csv
    item = {'row': response['results'][0], 'response': {'$packet': 'p0'}}
    doc['state']['shortlist'] = {str(i): item for i in range(129)}
    csv, _ = app.dispatch('POST', '/projects/v1/csv', {'document': doc, 'kind': 'shortlist', 'selection': response['property_id']})
    assert len(csv.splitlines()) == 130  # not 129 independently ranked batches
    assert app.service is None


def test_projects_http_host_origin_body_routes_and_conflict(tmp_path):
    app = ProjectApplication(None, tmp_path/'p.sqlite')
    with running(app) as port:
        assert call(port, '/projects/v1/list', {})[0] == 200
        code, p, _ = call(port, '/projects/v1/create', {'name': 'Offline', 'document': document()})
        assert code == 200
        assert call(port, '/projects/v1/save', {'id': p['id'], 'revision': 0, 'document': document()})[0] == 409
        assert call(port, '/projects/v1/list', {}, {'Origin': 'https://example.com'})[0] == 403
        assert call(port, '/projects/v1/list', {}, {'Host': 'example.com'})[0] == 403
        assert call(port, '/projects/v1/not-a-route', {})[0] == 404
        assert call(port, '/v1/predictions', {})[0] == 503


def test_imported_structure_attachment_checksum_not_provider_verification(tmp_path):
    store = Store(tmp_path/'p.sqlite')
    bad = document()
    bad['state']['structures'] = {'x': {'packet': {'record': {'cif_sha256': 'a'*64}}, 'cifBase64': 'eA=='}}
    with pytest.raises(RequestError, match='checksum'):
        store.dispatch('recovery', {'name': 'Unverified', 'document': bad})
    good = document()
    p = store.dispatch('recovery', {'name': 'Recovery', 'document': good})
    assert p['origin'] == 'imported_unverified'
    assert digest(p['document']) == digest(good)


def test_receipts_preserve_numeric_identity_across_browser_json_roundtrip():
    assert digest({'v': 1.0, 'zero': -0.0, 'x': 1e-7}) == digest({'v': 1, 'zero': 0, 'x': 0.0000001})
    assert digest({'v': 1.001}) != digest({'v': 1.002})


def test_failed_write_rolls_back_and_preserves_the_committed_project(tmp_path):
    app = ProjectApplication(None, tmp_path/'p.sqlite')
    p, _ = app.dispatch('POST', '/projects/v1/create', {'name': 'Committed', 'document': document()})
    with sqlite3.connect(app.projects.path) as db:
        db.execute("CREATE TRIGGER fail_write BEFORE UPDATE ON projects BEGIN SELECT RAISE(ABORT, 'simulated disk write failure'); END")
    changed = document()
    changed['state']['notes'] = 'Must not replace committed notes'
    with pytest.raises(RequestError, match='last committed project'):
        app.dispatch('POST', '/projects/v1/save', {'id': p['id'], 'revision': 1, 'document': changed})
    assert app.projects.get(p['id'])['document'] == p['document']
    assert app.projects.get(p['id'])['revision'] == 1


def test_imported_project_copy_cannot_be_promoted_and_malformed_state_rejected(tmp_path):
    store = Store(tmp_path/'p.sqlite')
    p = store.dispatch('recovery', {'name': 'Imported', 'document': document()})
    copied = store.dispatch('create', {'name': 'Copy', 'source_project_id': p['id'], 'document': p['document']})
    assert copied['origin'] == 'imported_unverified'
    for field in ['discoverySession', 'recipe', 'exploration']:
        invalid = document()
        invalid['state'][field] = {}
        with pytest.raises(RequestError):
            store.dispatch('recovery', {'name': 'Bad', 'document': invalid})
