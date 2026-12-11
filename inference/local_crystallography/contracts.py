"""Local structural contracts and bounds, separate from frozen scientific DTOs."""

import hashlib
import json
from datetime import datetime, timezone

CONTRACT = 'anisometric-structures-v1'
CONVERSION = 'gemmi-0.7.5-ordered-display-v1'
MAX_CIF = 1_000_000
MAX_JSON = 2_100_000
MAX_RECORD_JSON = 160_000
MAX_PROVIDER_JSON = 2_000_000
MAX_MATCHES = 24
ORIGINS = frozenset({'http://127.0.0.1:5173', 'http://127.0.0.1:4173'})
PROVIDERS = {'granada': 'https://qiserver.ugr.es/cod', 'cod': 'https://www.crystallography.net/cod'}


class StructureError(Exception):
    def __init__(self, code, message, status=422):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status

    def as_dict(self):
        return {'contract': CONTRACT, 'error': {'code': self.code, 'message': self.message}}


def fields(value, required, optional=()):
    if not isinstance(value, dict) or not set(required) <= set(value) or set(value) - set(required) - set(optional):
        raise StructureError('request_schema', 'Structural request fields do not match the local display contract.')


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(',', ':')).encode()


def sha(value):
    return hashlib.sha256(value).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()
