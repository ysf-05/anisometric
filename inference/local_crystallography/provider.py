"""Documented COD requests to fixed HTTPS destinations; no arbitrary URLs."""

import json
import re
import socket
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from .contracts import MAX_CIF, MAX_PROVIDER_JSON, PROVIDERS, StructureError


class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, newurl):
        before, after = urlsplit(request.full_url), urlsplit(newurl)
        count = getattr(request, 'redirect_count', 0)
        if count >= 2 or after.scheme != 'https' or after.hostname != before.hostname or after.port not in {None, 443} or after.username or after.password or after.path != before.path or after.query != before.query:
            raise StructureError('provider_redirect', 'COD returned an unsupported redirect; no alternate destination was fetched.', 503)
        redirected = super().redirect_request(request, response, code, message, headers, newurl)
        redirected.redirect_count = count + 1
        return redirected


class Provider:
    def __init__(self, provider='granada', opener=None, clock=time.monotonic, sleep=time.sleep):
        if provider not in PROVIDERS:
            raise StructureError('provider_configuration', 'Choose an operator-supported COD destination only.', 503)
        self.name, self.base = provider, PROVIDERS[provider]
        self.opener = opener or build_opener(ProxyHandler({}), SafeRedirect())
        self.clock, self.sleep, self.next_request = clock, sleep, 0.

    def _get(self, suffix, maximum):
        remaining = max(0., self.next_request - self.clock())
        if remaining:
            self.sleep(min(remaining, 10.))
        self.next_request = self.clock() + 10.  # Conservative documented bulk-download spacing; no auto retry.
        request = Request(self.base + suffix, headers={'User-Agent': 'Anisometric-local-research/0.1 (bounded on-demand COD client; local cache)', 'Accept-Encoding': 'identity'})
        try:
            with self.opener.open(request, timeout=8) as response:
                if response.headers.get('Content-Encoding', 'identity').lower() not in {'identity', ''}:
                    raise StructureError('provider_encoding', 'Compressed provider responses are unsupported by this bounded client.', 503)
                length = response.headers.get('Content-Length')
                if length and (not length.isdigit() or int(length) > maximum):
                    raise StructureError('provider_limit', 'COD response exceeds the bounded local byte limit.', 503)
                data, deadline = bytearray(), self.clock() + 12
                while True:
                    if self.clock() > deadline:
                        raise StructureError('provider_timeout', 'COD response exceeded the local time limit; cached/offline records remain separate.', 503)
                    part = getattr(response, 'read1', response.read)(min(16_384, maximum + 1 - len(data)))
                    if not part:
                        break
                    data.extend(part)
                    if len(data) > maximum:
                        raise StructureError('provider_limit', 'COD response exceeds the bounded local byte limit.', 503)
                return bytes(data)
        except StructureError:
            raise
        except (TimeoutError, socket.timeout):
            raise StructureError('provider_timeout', 'COD did not respond within the bounded network timeout; no fallback record was invented.', 503) from None
        except HTTPError as exc:
            code = 'provider_rate_limit' if exc.code == 429 else 'provider_unavailable'
            raise StructureError(code, 'COD returned an HTTP failure. Use explicit offline access or retry later; no automatic provider retry occurred.', 503) from None
        except (URLError, OSError, ValueError):
            raise StructureError('provider_unavailable', 'The selected COD destination is unavailable; use explicit offline access or retry later.', 503) from None

    def search(self, formula):
        raw = self._get('/result?' + urlencode({'formula': formula, 'format': 'json'}), MAX_PROVIDER_JSON)
        try:
            value = json.loads(raw, parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
            if not isinstance(value, list) or len(value) > 512 or any(not isinstance(row, dict) for row in value):
                raise ValueError('Unexpected metadata')
        except (ValueError, UnicodeError, RecursionError):
            raise StructureError('provider_schema', 'COD returned non-JSON, malformed or excessively broad metadata; results were not fabricated.', 503) from None
        return value, raw

    def cif(self, cod_id):
        if not isinstance(cod_id, str) or not re.fullmatch(r'[1-9][0-9]{6}', cod_id):
            raise StructureError('invalid_cod_id', 'A seven-digit COD identifier is required.')
        return self._get('/' + cod_id + '.cif', MAX_CIF)
