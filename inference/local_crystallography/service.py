"""Independent structure orchestration. No models, prediction values or URLs in bodies."""

import base64
import binascii
import json
import re
import subprocess
import sys
import threading
from datetime import datetime, timezone

from bandgap_engine.schemas import BANDGAP, TC

from .cache import Cache
from .contracts import (
    CONTRACT,
    CONVERSION,
    MAX_CIF,
    MAX_MATCHES,
    MAX_RECORD_JSON,
    StructureError,
    fields,
    now,
    sha,
)
from .identity import cod_formula, composition, hill_formula
from .provider import Provider


def parse_cif(raw):
    try:
        message = json.dumps({'cif_base64': base64.b64encode(raw).decode()}).encode()
        process = subprocess.run([sys.executable, '-m', 'local_crystallography.worker'], input=message, capture_output=True, timeout=12, check=False)
        if len(process.stdout) > MAX_RECORD_JSON + 1000:
            raise StructureError('parser_limit', 'CIF conversion exceeded the local output bound.')
        if process.returncode != 0:
            raise StructureError('parser_failure', 'The isolated CIF parser exited without a valid result; no replacement was generated.', 503)
        value = json.loads(process.stdout)
        if not value['ok']:
            raise StructureError(value['error']['code'], value['error']['message'])
        return value['value']
    except subprocess.TimeoutExpired:
        raise StructureError('parser_timeout', 'The isolated CIF parser exceeded its local time limit; no replacement was generated.', 503) from None
    except (ValueError, KeyError, OSError):
        raise StructureError('parser_failure', 'The pinned local CIF parser is unavailable or returned an invalid response.', 503) from None


class Structures:
    def __init__(self, cache, provider=None, parser=parse_cif):
        self.cache = cache if isinstance(cache, Cache) else Cache(cache)
        self.provider, self.parser = provider or Provider(), parser
        self.worker = threading.Lock()

    def status(self):
        return {'contract': CONTRACT, 'display_only': True, 'provider': self.provider.name, 'conversion_version': CONVERSION,
                'limits': {'cif_bytes': MAX_CIF, 'matches': MAX_MATCHES, 'expanded_sites': 512, 'provider_minimum_spacing_seconds': 10, 'parser_timeout_seconds': 12, 'cache_records': self.cache.max_records, 'cache_bytes': self.cache.max_bytes}}

    @staticmethod
    def context(body):
        metadata = composition(body['formula'], body['property_id'])
        return metadata, {'contract': CONTRACT, 'property_id': body['property_id'], 'canonical_id': metadata['canonical_id']}

    @staticmethod
    def boolean(body, key):
        value = body.get(key, False)
        if not isinstance(value, bool):
            raise StructureError('request_schema', f'{key} must be a boolean.')
        return value

    def search(self, body):
        fields(body, {'formula', 'property_id'}, {'offline', 'refresh', 'limit'})
        metadata, envelope = self.context(body)
        offline, refresh = self.boolean(body, 'offline'), self.boolean(body, 'refresh')
        limit = body.get('limit', 12)
        if type(limit) is not int or not 1 <= limit <= MAX_MATCHES:
            raise StructureError('request_schema', 'Structural search limit must be from 1 to 24.')
        saved = self.cache.get_query(self.provider.name, body['property_id'], metadata['canonical_id'])
        cached = self.cache.list_records(body['property_id'], metadata['canonical_id'])
        try:
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(saved['retrieved_at'])).total_seconds() if saved else None
            fresh = age is not None and 0 <= age < 86400
        except (ValueError, TypeError, KeyError):
            raise StructureError('cache_corrupt', 'Cached COD retrieval time is invalid.', 503) from None
        if offline or (fresh and not refresh):
            return {**envelope, 'matches': (saved['matches'] if saved else [])[:limit], 'cached_records': cached, 'status': 'offline' if offline else 'cached_metadata', 'retrieved_at': saved['retrieved_at'] if saved else None, 'total_matches': len(saved['matches']) if saved else 0, 'query_formula': hill_formula(metadata), 'provider': self.provider.name, 'qualification': 'Search labels are provisional until the actual CIF passes validation. Cached records retain their original retrieval time; this is not a claim of a fresh provider search.'}
        values, raw = self.provider.search(hill_formula(metadata))
        matches, skipped = {}, 0
        for item in values:
            identifier = item.get('file')
            if not isinstance(identifier, str) or not re.fullmatch(r'[1-9][0-9]{6}', identifier) or item.get('duplicateof') or 'theoretical' in str(item.get('flags', '')).lower():
                skipped += 1
                continue
            try:
                if cod_formula(item.get('formula'), body['property_id'])['canonical_id'] != metadata['canonical_id']:
                    skipped += 1
                    continue
            except StructureError:
                skipped += 1
                continue
            def bounded(key, item=item):
                value = item.get(key)
                return str(value)[:1000] if value is not None else None
            matches[identifier] = {'cod_id': identifier, 'name': bounded('mineral') or bounded('commonname') or bounded('chemname'), 'formula': bounded('formula'), 'space_group': bounded('sg'), 'reference': ' '.join(v for v in [bounded('authors'), bounded('year'), bounded('title'), bounded('journal')] if v), 'temperature_K': bounded('diffrtemp') or bounded('celltemp'), 'cif_verification': 'pending', 'source_url': self.provider.base + '/' + identifier + '.html'}
        saved = {'matches': [matches[key] for key in sorted(matches)], 'retrieved_at': now(), 'response_sha256': sha(raw), 'skipped_metadata_rows': skipped}
        self.cache.put_query(self.provider.name, body['property_id'], metadata['canonical_id'], saved)
        return {**envelope, 'matches': saved['matches'][:limit], 'cached_records': cached, 'status': 'provider_metadata', 'retrieved_at': saved['retrieved_at'], 'total_matches': len(matches), 'skipped_metadata_rows': skipped, 'query_formula': hill_formula(metadata), 'provider': self.provider.name, 'qualification': 'Bounded metadata matches in COD-ID order, not a scientific/stability ranking. Select a record to verify its actual CIF; search labels alone are not a structure assignment.'}

    def cache_list(self, body):
        fields(body, {'formula', 'property_id'})
        metadata, envelope = self.context(body)
        return {**envelope, 'records': self.cache.list_records(body['property_id'], metadata['canonical_id']), 'status': 'offline_cache'}

    def checked_cached(self, body, record_key):
        metadata, envelope = self.context(body)
        record, raw = self.cache.get_record(record_key)
        if record['canonical_by_property'].get(body['property_id']) != metadata['canonical_id']:
            raise StructureError('composition_mismatch', 'This verified cached structure does not match the investigated composition.')
        return envelope, record, raw

    def record(self, body):
        fields(body, {'formula', 'property_id'}, {'cod_id', 'record_key', 'offline', 'refresh'})
        if ('cod_id' in body) == ('record_key' in body):
            raise StructureError('request_schema', 'Select exactly one COD identifier or verified local record key.')
        metadata, envelope = self.context(body)
        offline, refresh = self.boolean(body, 'offline'), self.boolean(body, 'refresh')
        if 'record_key' in body:
            _, record, _ = self.checked_cached(body, body['record_key'])
            return {**envelope, 'record': record, 'record_key': body['record_key'], 'status': 'verified_cache', 'offline': offline}
        identifier = body['cod_id']
        if not isinstance(identifier, str) or not re.fullmatch(r'[1-9][0-9]{6}', identifier):
            raise StructureError('invalid_cod_id', 'A seven-digit COD identifier is required.')
        matches = [entry for entry in self.cache.list_records(body['property_id'], metadata['canonical_id'], limit=self.cache.max_records) if entry['kind'] == 'cod' and entry['provider_id'] == identifier]
        matches.sort(key=lambda item: item['retrieved_at'], reverse=True)
        if matches and (offline or not refresh):
            _, record, _ = self.checked_cached(body, matches[0]['record_key'])
            return {**envelope, 'record': record, 'record_key': matches[0]['record_key'], 'status': 'verified_cache', 'offline': offline}
        if offline:
            raise StructureError('offline_missing', 'This COD CIF has not been verified and cached locally. Offline mode makes no provider request.', 404)
        raw = self.provider.cif(identifier)
        record = self.convert_record(raw, body, kind='cod', provider_id=identifier)
        key = self.cache.put_record(record, raw)
        return {**envelope, 'record': record, 'record_key': key, 'status': 'provider_verified', 'offline': False}

    def convert_record(self, raw, body, kind, provider_id, filename=None):
        if not 0 < len(raw) <= MAX_CIF:
            raise StructureError('cif_size_or_format', 'The maximum local CIF size is 1,000,000 bytes.', 413)
        value = self.parser(raw)
        actual = {prop: composition(value['cell_formula'], prop)['canonical_id'] for prop in [BANDGAP, TC]}
        expected = composition(body['formula'], body['property_id'])['canonical_id']
        if actual[body['property_id']] != expected:
            raise StructureError('composition_mismatch', 'Expanded occupied CIF sites do not match the investigated composition; no structure was substituted.')
        if value['declared_formula'] is not None:
            for prop in [BANDGAP, TC]:
                if cod_formula(value['declared_formula'], prop)['canonical_id'] != actual[prop]:
                    raise StructureError('composition_mismatch', 'The declared CIF formula and expanded occupied sites disagree.')
        if kind == 'cod' and value['source_cod_id'] is not None and value['source_cod_id'] != provider_id:
            raise StructureError('record_id_mismatch', 'Downloaded CIF identifier differs from the selected COD record.')
        digest = sha(raw)
        source_url = self.provider.base + '/' + provider_id + '.html' if kind == 'cod' else None
        reference = value['metadata']['reference'] or 'Original publication metadata not supplied in this CIF.'
        licence = 'COD public-domain / CC0 dedication; acknowledge original structural authors. Original CIF notices retained.' if kind == 'cod' else 'User-supplied local display only. Source rights and publication permission have not been independently verified.'
        source = {'title': 'COD ' + provider_id if kind == 'cod' else 'User-supplied CIF', 'reference': source_url or 'local-user-import:' + digest[:12], 'attribution': reference, 'localUsePermission': licence}
        return {'kind': kind, 'provider_id': provider_id, 'provider_destination': self.provider.name if kind == 'cod' else None, 'source_url': source_url, 'retrieval_url': self.provider.base + '/' + provider_id + '.cif' if kind == 'cod' else None, 'retrieved_at': now(), 'cif_sha256': digest, 'conversion_version': CONVERSION, 'canonical_by_property': actual, 'filename': filename,
                'metadata': {**value['metadata'], 'reference': reference, 'licence': licence}, 'display': {'status': 'available', 'displayOnly': True, 'relationshipToPrediction': 'not_model_input_or_predicted_structure', 'source': source, 'formulaLabel': value['formula_label'], 'cellVectorsAngstrom': value['cell_vectors'], 'sites': value['sites']}}

    def import_cif(self, body):
        fields(body, {'formula', 'property_id', 'cif_base64'}, {'filename'})
        _, envelope = self.context(body)
        text = body['cif_base64']
        if not isinstance(text, str) or not 0 < len(text) <= 1_333_336:
            raise StructureError('cif_size_or_format', 'Supply a bounded base64-encoded local CIF (maximum 1,000,000 original bytes).', 413)
        try:
            raw = base64.b64decode(text, validate=True)
        except (ValueError, binascii.Error):
            raise StructureError('invalid_cif', 'The local file encoding is invalid.') from None
        filename = body.get('filename')
        if filename is not None and (not isinstance(filename, str) or len(filename) > 160 or any(c in filename for c in '/\\\x00\r\n')):
            raise StructureError('request_schema', 'A short display filename without paths is required.')
        record = self.convert_record(raw, body, 'user', sha(raw), filename)
        key = self.cache.put_record(record, raw)
        return {**envelope, 'record': record, 'record_key': key, 'status': 'user_local_verified', 'offline': True}

    def export_cif(self, body):
        fields(body, {'formula', 'property_id', 'record_key'})
        _, record, raw = self.checked_cached(body, body['record_key'])
        filename = ('cod-' + record['provider_id'] if record['kind'] == 'cod' else 'user-' + record['cif_sha256'][:12]) + '.cif'
        return raw, filename
