"""Transactional local project persistence and safe exports, separate from frozen science."""

import copy
import hashlib
import json
import os
import sqlite3
import time
import uuid
from pathlib import Path

from bandgap_engine.io import export_csv, export_rankings_csv
from bandgap_engine.schemas import RequestError

CONTRACT = 'anisometric-project-v1'
MAX_BYTES = 16_000_000
LIMITATION = ('Saved composition-only model outputs, not experimentally validated discoveries. '
              'External predictive generalisation remains unverified. Intervals attach only to compatible conventional points; '
              'ensemble variability and classifier/ranking scores are not individual probabilities. '
              'Independent structures are display references, not model inputs or structure-specific property estimates. '
              'Hypothetical suggestions do not establish chemical validity, stability or synthesis feasibility. '
              'Local restricted derivatives; export does not grant redistribution rights. '
              'Each saved result keeps the model version, schema and serving-manifest hash that produced it; Version 1 and Version 2 values are not interchangeable.')


def encoded(value):
    try:
        raw = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    except (ValueError, TypeError, RecursionError):
        raise RequestError('project_schema', 'Project must be finite, bounded JSON.') from None
    if len(raw) > MAX_BYTES:
        raise RequestError('project_limit', 'Project exceeds the 16 MB local snapshot limit; use a separate project.')
    return raw


def digest(value):
    # JSON/JavaScript roundtrips represent integral floats as integers. Normalize
    # that representation for project receipts only, without altering any stored
    # scientific value, frozen artifact hash or scientific pool identity.
    def canonical(item):
        if isinstance(item, dict):
            return {k: canonical(v) for k, v in item.items()}
        if isinstance(item, list):
            return [canonical(v) for v in item]
        if isinstance(item, float) and item.is_integer():
            return int(item)
        return item
    return hashlib.sha256(encoded(canonical(value))).hexdigest()


def require(condition, message='Invalid project request.'):
    if not condition:
        raise RequestError('project_schema', message)


def name(value):
    require(isinstance(value, str) and 0 < len(value.strip()) <= 120, 'Use a project name from 1 to 120 characters.')
    return value.strip()


def unpack(document):
    require(isinstance(document, dict) and set(document) == {'state', 'packets'}, 'Expected versioned state and packet table.')
    packets = document['packets']
    require(isinstance(packets, dict) and len(packets) <= 512)
    for key, value in packets.items():
        require(isinstance(key, str) and key.startswith('p') and isinstance(value, dict))
        if value.get('schema_version') in {'1.0.0', '2.0.0'} and value.get('mode') == 'live':
            # Each packet is checked against the unchanged contract of its own version:
            # Version 1 history stays Version 1; it is never migrated or recomputed.
            from jsonschema import Draft202012Validator
            from local_scientific_api.server import SCHEMAS
            kind = ('ComparisonResponse' if 'rankings' in value and 'comparison' in value else
                    'RankingResponse' if 'strategy' in value and 'rankings' in value else
                    'ProjectionResponse' if 'points' in value else
                    'PeriodicTableResponse' if 'elements' in value else 'PredictionResponse')
            contract = SCHEMAS[value['schema_version']]
            require(Draft202012Validator({'$defs': contract['$defs'], '$ref': '#/$defs/'+kind}).is_valid(value), 'Saved scientific packet does not match its unchanged schema.')
        else:
            require(value.get('contract') in {'anisometric-discovery-v1', 'anisometric-discovery-review-v1', 'anisometric-structures-v1'}, 'Unknown project packet contract.')
    def walk(value, depth=0):
        require(depth < 65, 'Project nesting exceeds its bound.')
        if isinstance(value, dict):
            if set(value) == {'$packet'}:
                require(value['$packet'] in packets, 'Missing saved packet.')
                return packets[value['$packet']]
            require(not {'__proto__', 'constructor', 'prototype'} & set(value), 'Unsupported project object key.')
            return {key: walk(item, depth+1) for key, item in value.items()}
        if isinstance(value, list):
            require(len(value) <= 4096)
            return [walk(item, depth+1) for item in value]
        require(value is None or isinstance(value, (str, int, float, bool)))
        return value
    state = walk(document['state'])
    require(isinstance(state, dict) and state.get('version') == 1, 'Unsupported research state version.')
    require(isinstance(state.get('investigations'), list) and len(state['investigations']) <= 256)
    require(isinstance(state.get('shortlist'), dict) and len(state['shortlist']) <= 1024)
    require(isinstance(state.get('notes'), str) and len(state['notes']) <= 100_000)
    require(isinstance(state.get('discoverySession'), dict))
    require(isinstance(state.get('formula'), str) and state.get('property') in {'experimental_bandgap_eV', 'critical_temperature_K'})
    require(type(state.get('analysisIndex')) is int and state.get('exploreSource') in {'investigate', 'discover'})
    require(isinstance(state.get('structures'), dict) and len(state['structures']) <= 256)
    require(isinstance(state.get('populations'), list) and len(state['populations']) <= 256)
    require(isinstance(state.get('comparisons'), list) and len(state['comparisons']) <= 4)
    require(isinstance(state.get('recipe'), dict) and isinstance(state.get('exploration'), dict))
    require(isinstance(state.get('lists'), dict) and len(state['lists']) <= 32 and isinstance(state.get('shortlistName'), str))
    for item in state['shortlist'].values():
        require(isinstance(item, dict) and isinstance(item.get('row'), dict) and isinstance(item.get('response'), dict))
        response, row = item['response'], item['row']
        require(response.get('mode') == 'live' and any(r == row for r in response.get('results', [])), 'Shortlist row must equal an original scientific result row.')

    for inv in state['investigations']:
        require(isinstance(inv, dict) and isinstance(inv.get('id'), str) and isinstance(inv.get('savedAt'), str))
        response = inv.get('response', {})
        require(response.get('mode') == 'live' and any(row['row_index'] == inv.get('rowIndex') for row in response.get('results', [])), 'Investigation selection must reference its original scientific row.')
    # Selected structure records cannot turn into scientific model inputs. Imported
    # snapshots remain explicitly unverified, regardless of supplied provenance.
    for selection in state.get('structures', {}).values():
        if selection.get('cifBase64'):
            import base64
            try:
                raw = base64.b64decode(selection['cifBase64'], validate=True)
            except (ValueError, TypeError):
                raise RequestError('project_schema', 'Malformed project CIF attachment.') from None
            record = selection.get('packet', {}).get('record', {})
            require(0 < len(raw) <= 1_000_000 and hashlib.sha256(raw).hexdigest() == record.get('cif_sha256'), 'Project CIF checksum differs from its selected record.')
    from .validation import validate_state
    validate_state(state)
    encoded(document)
    return state


class Store:
    def __init__(self, path):
        self.path = Path(path)
        if self.path.is_symlink() or self.path.parent.is_symlink():
            raise RequestError('project_storage', 'Project storage must use an ordinary private local directory.')
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS projects (id TEXT PRIMARY KEY, name TEXT NOT NULL, revision INTEGER NOT NULL, created REAL NOT NULL, updated REAL NOT NULL, archived INTEGER NOT NULL DEFAULT 0, origin TEXT NOT NULL, payload TEXT NOT NULL, checksum TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS captures (hash TEXT PRIMARY KEY, payload TEXT NOT NULL, captured REAL NOT NULL)')
        os.chmod(self.path, 0o600)

    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        return db

    def capture(self, value):
        """Capture actual service packets; project imports cannot populate this table."""
        if not isinstance(value, dict) or not (value.get('mode') == 'live' or value.get('contract') in {'anisometric-discovery-review-v1'}):
            return
        for item in value.values():
            if isinstance(item, dict):
                self.capture(item)
            elif isinstance(item, list):
                for entry in item:
                    self.capture(entry)
        raw = encoded(value).decode()
        with self.connect() as db:
            db.execute('INSERT OR IGNORE INTO captures VALUES (?,?,?)', (digest(value), raw, time.time()))
            # Saved projects retain their own packets; this is only an unsaved-session ledger.
            db.execute('DELETE FROM captures WHERE hash NOT IN (SELECT hash FROM captures ORDER BY captured DESC LIMIT 1024)')

    @staticmethod
    def metadata(row):
        return {key: row[key] for key in ['id', 'name', 'revision', 'created', 'updated', 'archived', 'origin']}

    def get(self, identifier):
        with self.connect() as db:
            row = db.execute('SELECT * FROM projects WHERE id=?', (identifier,)).fetchone()
        if row is None:
            raise RequestError('project_missing', 'Project is unavailable. Refresh the project list.')
        document = json.loads(row['payload'])
        require(digest(document) == row['checksum'], 'Saved project failed its integrity check; restore a known backup.')
        unpack(document)
        return {**self.metadata(row), 'document': document}

    def dispatch(self, route, body):
        require(isinstance(body, dict))
        allowed = {'list': set(), 'get': {'id'}, 'create': {'name', 'document'}, 'save': {'id', 'revision', 'document'},
                   'rename': {'id', 'revision', 'name'}, 'archive': {'id', 'revision'}, 'restore': {'id', 'revision'},
                   'export': {'id'}, 'import': {'package'}, 'recovery': {'document', 'name'}, 'csv': {'document', 'kind', 'selection'}, 'summary': {'id'}}
        require(route in allowed and (set(body) - ({'source_project_id'} if route == 'create' else set())) == allowed[route], 'Unknown project operation or fields.')
        if route == 'list':
            with self.connect() as db:
                return {'contract': CONTRACT, 'projects': [self.metadata(row) for row in db.execute('SELECT * FROM projects ORDER BY updated DESC')]}
        if route == 'csv':
            state = unpack(body['document'])
            selection = body['selection']
            require(isinstance(selection, str))
            if body['kind'] == 'batch':
                result = state['discoverySession'].get('response')
                require(result is not None)
                return export_csv(result)
            if body['kind'] == 'investigation':
                inv = next((v for v in state['investigations'] if v['id'] == selection), None)
                require(inv is not None)
                result = copy.deepcopy(inv['response'])
                result['results'] = [r for r in result['results'] if r['row_index'] == inv['rowIndex']]
                return export_csv(result)
            if body['kind'] == 'ranking':
                result = state['discoverySession'].get('comparison')
                require(result is not None)
                ranked = next((r for r in result['rankings'] if r['strategy'] == selection), None)
                require(ranked is not None)
                return export_rankings_csv(ranked)
            if body['kind'] == 'shortlist':
                items = [v for v in state['shortlist'].values() if v['response']['property_id'] == selection]
                require(bool(items), 'No selected property in this shortlist.')
                # Each row retains its own model/provenance. Header is emitted once.
                parts = []
                for item in items:
                    response = copy.deepcopy(item['response'])
                    response['results'] = [item['row']]
                    csv = export_csv(response)
                    parts.append(csv if not parts else csv.split('\n', 1)[1])
                return ''.join(parts)
            raise RequestError('project_schema', 'Unknown saved CSV kind.')
        if route == 'recovery':
            return self.create(name(body['name']), body['document'], 'imported_unverified')
        if route == 'import':
            package = body['package']
            require(isinstance(package, dict) and set(package) == {'contract', 'name', 'document', 'sha256', 'limitations'})
            require(package['contract'] == CONTRACT and digest(package['document']) == package['sha256'], 'Backup checksum/contract mismatch. No project was replaced.')
            return self.create(name(package['name'])+' (imported)', package['document'], 'imported_unverified')
        if route == 'create':
            origin = self.get(body['source_project_id'])['origin'] if body.get('source_project_id') else 'local_saved'
            return self.create(name(body['name']), body['document'], origin)
        record = self.get(body['id'])
        if route == 'get':
            return {'contract': CONTRACT, **record}
        if route == 'export':
            return {'contract': CONTRACT, 'name': record['name'], 'document': record['document'], 'sha256': digest(record['document']), 'limitations': LIMITATION}
        if route == 'summary':
            state = unpack(record['document'])
            lines = ['# Anisometric local research summary', '', record['name'], '', 'Saved notes:', state['notes'], '',
                     f"Investigations: {len(state['investigations'])}; current shortlist: {len(state['shortlist'])}.",
                     f"Snapshot origin: {record['origin']}. Numerical/source snapshots are historical, never automatically refreshed.", '', LIMITATION, '',
                     'Use the JSON backup for exact ordered inputs, screening settings, scientific packets, provenance and structural attachments.']
            run = state['discoverySession']
            lines.extend(['', '## Screening configuration', '',
                          f"Property: {run.get('property', 'unavailable')}; inclusive target range: {run.get('range')}; requested budget: {run.get('budget')}; strategy: {run.get('strategy')}; ranking mode: {run.get('rankingMode')}.",
                          'Refresh and rerun are explicit actions; this summary does not refresh or evaluate a population.', '', '## Current selected candidates', ''])
            for item in state['shortlist'].values():
                row, response = item['row'], item['response']
                lines.extend([f"- {row['original_formula']}: {row['point']['base']} {response['units']}; model {response['model_version']}; canonical {row['canonical_id']}.",
                              f"  Compatible uncertainty and warnings: {json.dumps(row.get('uncertainty'))}; {json.dumps(row.get('warnings'))}.",
                              f"  Note: {item.get('note', '')}; selection context: {json.dumps(item.get('selectionContext'))}.",
                              f"  Source: {json.dumps(item.get('origin'))}; artifact: {response['provenance']['serving_manifest_sha256']}."])
            lines.extend(['', '## Structural references', '', 'Conditions and phases apply only to independent display references, not composition predictions.'])
            for key, selection in state.get('structures', {}).items():
                record = selection.get('packet', {}).get('record')
                lines.append(f"- {key}: " + (f"{record['kind']}; {record['source_url']}; CIF SHA256 {record['cif_sha256']}; metadata {json.dumps(record['metadata'])}" if record else f"Bundled reference {selection.get('bundledId', 'default')}"))
            return '\n'.join(lines)+'\n'
        if route == 'save':
            unpack(body['document'])
            # Validate genuine scientific packets against actual current or previously
            # saved service captures. Imported projects remain imported/unverified.
            if record['origin'] == 'local_saved':
                with self.connect() as db:
                    prior = set(digest(v) for v in record['document']['packets'].values())
                    for packet in body['document']['packets'].values():
                        if packet.get('mode') == 'live':
                            h = digest(packet)
                            require(h in prior or db.execute('SELECT 1 FROM captures WHERE hash=?', (h,)).fetchone() is not None,
                                    'Scientific packet is not an actual retained local service response. Save imported material as an explicitly unverified imported project.')
            changes = {'payload': encoded(body['document']).decode(), 'checksum': digest(body['document'])}
        else:
            changes = {'name': name(body['name'])} if route == 'rename' else {'archived': int(route == 'archive')}
        require(type(body['revision']) is int)
        with self.connect() as db:
            count = db.execute('UPDATE projects SET '+','.join(key+'=?' for key in changes)+',revision=revision+1,updated=? WHERE id=? AND revision=?',
                               [*changes.values(), time.time(), body['id'], body['revision']]).rowcount
            if count != 1:
                raise RequestError('project_conflict', 'Project changed in another tab. Your draft is retained; reopen the latest project or save a separate copy.')
        return {'contract': CONTRACT, **self.get(body['id'])}

    def create(self, title, document, origin):
        unpack(document)
        # A client cannot make supplied predictions authoritative by creating a project.
        if origin == 'local_saved':
            with self.connect() as db:
                for packet in document['packets'].values():
                    if packet.get('mode') == 'live':
                        require(db.execute('SELECT 1 FROM captures WHERE hash=?', (digest(packet),)).fetchone() is not None, 'Unrecognised scientific snapshot; import it as an unverified historical project.')
        identifier, now = str(uuid.uuid4()), time.time()
        with self.connect() as db:
            require(db.execute('SELECT count(*) FROM projects').fetchone()[0] < 256, 'Local project limit reached. Export backups before creating more projects.')
            db.execute('INSERT INTO projects VALUES (?,?,?,?,?,0,?,?,?)', (identifier, title[:120], 1, now, now, origin, encoded(document).decode(), digest(document)))
        return {'contract': CONTRACT, **self.get(identifier)}
