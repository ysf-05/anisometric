"""Durable server-issued source populations; client JSON cannot assert provenance."""

import json
import sqlite3
import time
from pathlib import Path

from .store import digest, encoded


class Populations:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with sqlite3.connect(self.path) as db:
            db.execute('CREATE TABLE IF NOT EXISTS source_populations (id TEXT PRIMARY KEY, payload TEXT NOT NULL, checksum TEXT NOT NULL, created REAL NOT NULL)')
        self.path.chmod(0o600)

    def put(self, value):
        with sqlite3.connect(self.path, timeout=5) as db:
            db.execute('INSERT OR REPLACE INTO source_populations VALUES (?,?,?,?)', (value['population_id'], encoded(value).decode(), digest(value), time.time()))
            db.execute('DELETE FROM source_populations WHERE id NOT IN (SELECT id FROM source_populations ORDER BY created DESC LIMIT 256)')

    def get(self, identifier):
        with sqlite3.connect(self.path, timeout=5) as db:
            row = db.execute('SELECT payload, checksum FROM source_populations WHERE id=?', (identifier,)).fetchone()
        if row is None:
            return None
        value = json.loads(row[0])
        if digest(value) != row[1]:
            from bandgap_engine.schemas import RequestError
            raise RequestError('project_storage', 'Retained source population failed its checksum.')
        return value
