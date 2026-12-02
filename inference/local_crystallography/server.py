"""Independent bounded loopback HTTP boundary for structural display, never science."""

import json
import socket
import threading
from http.server import ThreadingHTTPServer

from local_scientific_api.server import Handler as ScientificHandler
from local_scientific_api.server import LocalServer

from .contracts import CONTRACT, MAX_JSON, ORIGINS, StructureError, encoded
from .discovery import CONTRACT as DISCOVERY_CONTRACT
from .discovery import Discovery, DiscoveryError

ROUTES = {'/structures/v1/search': 'search', '/structures/v1/records': 'record', '/structures/v1/import': 'import_cif', '/structures/v1/cache': 'cache_list', '/structures/v1/export': 'export_cif'}


DISCOVERY_ROUTES = {'/discovery/v1/'+name: name for name in ['manual', 'generate', 'documented', 'cached', 'review', 'export']}


class StructureServer(LocalServer):
    def __init__(self, port, app):
        self.app = app
        self.app.discovery = Discovery(app)
        self.connections = threading.BoundedSemaphore(8)
        ThreadingHTTPServer.__init__(self, ('127.0.0.1', port), StructureHandler)


class StructureHandler(ScientificHandler):
    server_version = 'LocalStructuralHTTP/1'

    def send_error(self, code, message=None, explain=None):
        self.respond(code, StructureError('http_request', 'Unsupported structural HTTP request.').as_dict())

    def respond(self, status, value, media='application/json', filename=None):
        if getattr(self, 'path', '').startswith('/discovery/') and isinstance(value, dict) and value.get('contract') == CONTRACT:
            value = {**value, 'contract': DISCOVERY_CONTRACT}
        data = encoded(value) if media == 'application/json' else value
        if len(data) > 4_000_000:
            data, status, media = encoded(StructureError('response_limit', 'Structural response exceeds its local bound.', 503).as_dict()), 503, 'application/json'
        self.send_response(status)
        self.send_header('Content-Type', media)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Connection', 'close')
        self.send_header('Vary', 'Origin')
        if self.headers.get('Origin') in ORIGINS:
            self.send_header('Access-Control-Allow-Origin', self.headers['Origin'])
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        if filename:
            self.send_header('Content-Disposition', f'attachment; filename="{filename}"')
        self.end_headers()
        self.close_connection = True
        self.wfile.write(data)

    def handle_request(self):
        acquired = False
        try:
            if self.headers.get_all('Host') != [f'127.0.0.1:{self.server.server_port}']:
                raise StructureError('host_rejected', 'Only the configured loopback host is permitted.', 403)
            origins = self.headers.get_all('Origin', [])
            if origins and (len(origins) != 1 or origins[0] not in ORIGINS):
                raise StructureError('origin_rejected', 'Browser origin is not permitted.', 403)
            if self.headers.get('Sec-Fetch-Site') in {'none', 'cross-site'}:
                raise StructureError('origin_rejected', 'Browser navigation is not a structural API call.', 403)
            if self.command == 'OPTIONS':
                self.respond(200, {'contract': CONTRACT})
                return
            if self.command == 'GET' and self.path == '/discovery/v1/status':
                self.respond(200, self.server.app.discovery.status())
                return
            if self.command == 'GET' and self.path == '/structures/v1/status':
                self.respond(200, self.server.app.status())
                return
            if self.command != 'POST' or self.path not in {*ROUTES, *DISCOVERY_ROUTES}:
                raise StructureError('not_found', 'Unknown local structural route.', 404)
            if self.headers.get('Content-Type', '').split(';')[0].strip() != 'application/json':
                raise StructureError('content_type', 'Use application/json.', 415)
            lengths = self.headers.get_all('Content-Length', [])
            if self.headers.get('Transfer-Encoding') or len(lengths) != 1 or not lengths[0].isdigit():
                raise StructureError('invalid_json', 'One bounded Content-Length is required.', 400)
            size = int(lengths[0])
            if not 0 < size <= MAX_JSON:
                raise StructureError('body_limit', 'Structural request exceeds its byte limit.', 413)
            raw = self.rfile.read(size)
            if len(raw) != size:
                raise StructureError('invalid_json', 'Incomplete structural request.', 400)
            try:
                body = json.loads(raw, parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
            except (ValueError, UnicodeError, RecursionError):
                raise StructureError('invalid_json', 'Malformed or non-finite structural JSON.', 400) from None
            acquired = self.server.app.worker.acquire(blocking=False)
            if not acquired:
                raise StructureError('busy', 'The independent structural worker is busy; scientific inference remains separate.', 429)
            value = getattr(self.server.app.discovery, DISCOVERY_ROUTES[self.path])(body) if self.path in DISCOVERY_ROUTES else getattr(self.server.app, ROUTES[self.path])(body)
            if self.path == '/structures/v1/export':
                self.respond(200, value[0], 'chemical/x-cif', value[1])
            else:
                self.respond(200, value)
        except StructureError as exc:
            if self.path.startswith('/discovery/') and not isinstance(exc, DiscoveryError):
                exc = DiscoveryError(exc.code, exc.message, exc.status)
            self.respond(exc.status, exc.as_dict())
        except (TimeoutError, socket.timeout):
            self.respond(408, StructureError('request_timeout', 'Local structural request timed out.', 408).as_dict())
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            self.respond(503, StructureError('structural_failure', 'The independent structural service failed; prediction values were not changed.', 503).as_dict())
        finally:
            if acquired:
                self.server.app.worker.release()

    do_GET = do_POST = do_OPTIONS = handle_request
