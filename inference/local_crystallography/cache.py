"""Bounded, private, integrity-checked local structural cache. Never static content."""

import json
import os
import re
import stat
import tempfile
from pathlib import Path

from .contracts import CONVERSION, MAX_CIF, MAX_RECORD_JSON, StructureError, encoded, sha

KEY = re.compile(r'structure_[0-9a-f]{64}')


class Cache:
    def __init__(self, root, max_records=64, max_bytes=64 * 1024 * 1024):
        self.root = Path(root)
        self.max_records, self.max_bytes = max_records, max_bytes
        try:
            if self.root.is_symlink():
                raise OSError('Symlink cache root')
            self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
            marker = self.root / '.anisometric-structures-v1'
            if not marker.exists() and any(self.root.iterdir()):
                raise OSError('Unmanaged cache directory')
            if not marker.exists():
                self._write(marker, b'Local crystallographic display cache v1\n')
            os.chmod(self.root, 0o700)
        except OSError:
            raise StructureError('cache_unavailable', 'The operator structural cache is unavailable or is not a dedicated application directory.', 503) from None

    @staticmethod
    def record_key(record):
        return 'structure_' + sha(encoded([record['kind'], record['provider_id'], record['cif_sha256'], record['conversion_version']]))

    def _write(self, path, value):
        temporary = None
        try:
            if path.is_symlink():
                raise OSError('Symlink entry')
            descriptor, temporary = tempfile.mkstemp(prefix='.pending-', dir=self.root)
            with os.fdopen(descriptor, 'wb') as stream:
                stream.write(value)
                stream.flush()
            os.replace(temporary, path)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)

    def _read(self, path, maximum):
        descriptor = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
        with os.fdopen(descriptor, 'rb') as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise OSError('Non-file cache entry')
            value = stream.read(maximum + 1)
            if len(value) > maximum:
                raise ValueError('Oversized cache entry')
            return value

    def put_record(self, record, raw):
        key = self.record_key(record)
        assert sha(raw) == record['cif_sha256'] and record['conversion_version'] == CONVERSION
        payload = encoded({'record': record, 'metadata_sha256': sha(encoded(record))})
        if len(payload) > MAX_RECORD_JSON or len(raw) > MAX_CIF:
            raise StructureError('structure_limit', 'Verified structural cache entry exceeds its local byte bound.')
        existed = (self.root / (key + '.cif')).exists()
        try:
            self._write(self.root / (key + '.cif'), raw)
            self._write(self.root / (key + '.json'), payload)
            self._prune()
        except OSError:
            if not existed:
                try:
                    (self.root / (key + '.cif')).unlink(missing_ok=True)
                except OSError:
                    pass
            raise StructureError('cache_unavailable', 'Verified structure could not be retained safely in the operator cache; no record was substituted.', 503) from None
        return key

    def get_record(self, key):
        if not isinstance(key, str) or not KEY.fullmatch(key):
            raise StructureError('invalid_record_key', 'Select a verified structural record from this local application.')
        try:
            wrapper = json.loads(self._read(self.root / (key + '.json'), MAX_RECORD_JSON))
            record = wrapper['record']
            raw = self._read(self.root / (key + '.cif'), MAX_CIF)
            if sha(encoded(record)) != wrapper['metadata_sha256'] or sha(raw) != record['cif_sha256'] or record['conversion_version'] != CONVERSION or self.record_key(record) != key:
                raise ValueError('Integrity mismatch')
        except FileNotFoundError:
            raise StructureError('cache_missing', 'This verified structure is no longer in the bounded local cache; retrieve or import it again.', 404) from None
        except (OSError, ValueError, KeyError, TypeError):
            raise StructureError('cache_corrupt', 'Cached structural bytes/metadata failed integrity checks; no replacement was generated.', 503) from None
        return record, raw

    def list_records(self, property_id, canonical_id, limit=24):
        records = []
        for path in sorted(self.root.glob('structure_*.json')):
            if not KEY.fullmatch(path.stem):
                continue
            record, _ = self.get_record(path.stem)
            if record['canonical_by_property'].get(property_id) == canonical_id:
                records.append({'record_key': path.stem, 'kind': record['kind'], 'provider_id': record['provider_id'], 'name': record['metadata']['name'], 'cif_sha256': record['cif_sha256'], 'retrieved_at': record['retrieved_at'], 'source_url': record['source_url']})
        records.sort(key=lambda record: record['retrieved_at'], reverse=True)
        return records[:limit]

    def query_path(self, provider, property_id, canonical_id):
        return self.root / ('query_' + sha(encoded([provider, property_id, canonical_id])) + '.json')

    def put_query(self, provider, property_id, canonical_id, value):
        payload = encoded({'value': value, 'sha256': sha(encoded(value))})
        if len(payload) > 128_000:
            raise StructureError('provider_limit', 'Bounded COD search metadata is too large.', 503)
        try:
            self._write(self.query_path(provider, property_id, canonical_id), payload)
            queries = sorted(self.root.glob('query_*.json'), key=lambda path: path.stat().st_mtime)
            for path in queries[:-64]:
                if re.fullmatch(r'query_[0-9a-f]{64}\.json', path.name):
                    path.unlink()
            self._prune()
        except OSError:
            raise StructureError('cache_unavailable', 'COD metadata could not be cached safely.', 503) from None

    def get_query(self, provider, property_id, canonical_id):
        try:
            wrapper = json.loads(self._read(self.query_path(provider, property_id, canonical_id), 128_000))
            if sha(encoded(wrapper['value'])) != wrapper['sha256']:
                raise ValueError('Integrity mismatch')
            return wrapper['value']
        except FileNotFoundError:
            return None
        except (OSError, ValueError, TypeError, KeyError):
            raise StructureError('cache_corrupt', 'Cached COD search metadata failed integrity checks.', 503) from None

    def _prune(self):
        records = sorted((path for path in self.root.glob('structure_*.json') if KEY.fullmatch(path.stem)), key=lambda path: path.stat().st_mtime)
        def size():
            return sum(path.lstat().st_size for path in self.root.iterdir() if re.fullmatch(r'(structure|query)_[0-9a-f]{64}\.(json|cif)', path.name))
        while records and (len(records) > self.max_records or size() > self.max_bytes):
            path = records.pop(0)
            path.unlink()
            path.with_suffix('.cif').unlink(missing_ok=True)
