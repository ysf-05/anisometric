"""Bounded local HTTP transport. No static files, fitting, uploads or record logs."""

import copy
import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from bandgap_engine.io import export_csv, export_rankings_csv, read_candidates_csv
from bandgap_engine.schemas import TC, RequestError
from jsonschema import Draft202012Validator

SCHEMA = json.loads((Path(__file__).resolve().parents[1] / 'schemas/v1.0.0.json').read_text())
SCHEMA_V2 = json.loads((Path(__file__).resolve().parents[1] / 'schemas/v2.0.0.json').read_text())
SCHEMAS = {'1.0.0': SCHEMA, '2.0.0': SCHEMA_V2}  # historical Version 1 packets keep their unchanged contract
ORIGINS = frozenset({'http://127.0.0.1:5173', 'http://127.0.0.1:4173'})
MAX_BYTES = 2_100_000
REVIEW_ROUTES = {'/v1/discovery/eligibility', '/v1/discovery/comparisons', '/v1/discovery/exports/rankings'}
RESEARCH_ROUTES = {'/v1/research/representation', '/v1/research/version-comparison'}
ATLAS_ROUTES = {'/v1/atlas/profile', '/v1/atlas/map', '/v1/atlas/registry'}
RESEARCH_COMPARISON_ROWS = 8
MAX_ROWS = 128  # One complete bounded pool; never chunk rankings/comparisons.
METHODS = {
    '/v1/predictions': ('predict', 'PredictionRequest', 'PredictionResponse'),
    '/v1/rankings': ('rank', 'RankingRequest', 'RankingResponse'),
    '/v1/comparisons': ('compare', 'ComparisonRequest', 'ComparisonResponse'),
    '/v1/projections': ('project', 'PredictionRequest', 'ProjectionResponse'),
    '/v1/analogue-networks': ('network', 'PredictionRequest', 'PredictionResponse'),
    '/v1/periodic-summary': ('periodic', 'PredictionRequest', 'PeriodicTableResponse'),
}


def validate(value, definition, contract=SCHEMA):
    schema = {'$defs': contract['$defs'], '$ref': '#/$defs/' + definition}
    if not Draft202012Validator(schema).is_valid(value):
        raise RequestError('request_schema', f"Request does not match the {contract['$id'].rsplit(':', 1)[-1]} contract.")


def contract_for(value):
    """Schema of a saved or returned scientific packet, by its own declared version."""
    return SCHEMAS.get(value.get('schema_version')) if isinstance(value, dict) else None


class Application:
    def __init__(self, service=None, version1=None, atlas=None):
        self.service = service
        self.atlas = atlas  # optional multi-property engine; Version 2 works without it
        self.version1 = version1  # optional preserved Version 1 service, research demonstration only
        self.worker = threading.Lock()
        self.schema_version = getattr(service, 'schema_version', '1.0.0')
        self.schema = SCHEMAS[self.schema_version]

    def atlas_request(self, path, body):
        """Material profiles and the property map. Read-only; nothing is stored or logged."""
        if self.atlas is None:
            raise RequestError('atlas_unavailable', 'Material profiles are not installed on this prediction service.')
        if path == '/v1/atlas/profile':
            if not isinstance(body, dict) or not {'formula'} <= set(body) <= {'formula', 'interval_level'} or not isinstance(body['formula'], str):
                raise RequestError('request_schema', 'A profile needs one formula string and an optional interval_level.')
            level = body.get('interval_level', .9)
            if isinstance(level, bool) or not isinstance(level, (int, float)):
                raise RequestError('request_schema', 'interval_level must be a number.')
            return self.atlas.profile(body['formula'], level)
        if body != {}:
            raise RequestError('request_schema', 'This request takes an empty JSON object.')
        return self.atlas.map() if path == '/v1/atlas/map' else self.atlas.registry()

    def dispatch(self, method, path, body=None):
        if self.service is None:
            raise RequestError('service_unavailable', 'Verified scientific artifacts/runtime are unavailable; ask the local operator to inspect startup diagnostics.')
        if method == 'GET' and path == '/v1/properties':
            return self.service.registry(), 'application/json'
        if method != 'POST':
            raise RequestError('not_found', 'Unknown local API route.')
        if path in RESEARCH_ROUTES:
            return self.research(path, body), 'application/json'
        if path in ATLAS_ROUTES:
            return self.atlas_request(path, body), 'application/json'
        if path == '/v1/candidates':
            if not isinstance(body, dict) or set(body) != {'csv'}:
                raise RequestError('request_schema', 'CSV parsing requires exactly the csv text field.')
            candidates = read_candidates_csv(body['csv'])
            if len(candidates) > MAX_ROWS:
                raise RequestError('workload_limit', 'Local HTTP accepts at most 128 rows in a complete pool.')
            return {'schema_version': self.schema_version, 'candidates': candidates}, 'application/json'
        exporting = path.startswith('/v1/exports/')
        route = '/v1/' + path.rsplit('/', 1)[-1] if exporting else path
        if route not in METHODS or (exporting and route not in {'/v1/predictions', '/v1/rankings'}):
            raise RequestError('not_found', 'Unknown local API route.')
        operation, definition, response_definition = METHODS[route]
        # The v1 ranking schema is band-gap-only. Let the authoritative service
        # explain a well-formed Tc attempt as an unavailable capability, rather
        # than concealing that scientific boundary behind a generic enum error.
        if operation in {'rank', 'compare'} and isinstance(body, dict) and body.get('property_id') == TC:
            getattr(self.service, operation)(body)
        validate(body, definition, self.schema)
        if len(body['candidates']) > MAX_ROWS:
            raise RequestError('workload_limit', 'Local HTTP accepts at most 128 rows in a complete pool.')
        if operation in {'project', 'network', 'periodic'}:
            self.service._fields(body, {'property_id', 'candidates'}, {'model_version'})
        if operation == 'periodic':
            # ScientificService has no periodic wrapper. The existing documented
            # Engine.periodic_table consumes a service-validated compatible pool.
            validated = self.service.predict({**body, 'requested_outputs': ['base']})
            response = self.service.engine.periodic_table(body['property_id'], validated)
        else:
            response = getattr(self.service, operation)(body)
        if operation == 'network':
            # Retain the frozen DTO, relationships and correction; withhold the
            # measurement-derived pure-copy value from this exploration route.
            # Never mutate the authoritative service's object or frozen logic.
            response = copy.deepcopy(response)
            for row in response['results']:
                if row['point'] is not None:
                    row['point']['pure_strict'] = None
                if row['analogue'] is not None:
                    row['analogue']['experimental_anchor_values_exposed'] = False
                    row['analogue']['anchor_value_policy'] = 'Private measurement-derived pure-copy values withheld from exploration transport; composition relationships and applied correction only.'
        # Response drift/failure is a service failure, never data to fabricate.
        schema = {'$defs': self.schema['$defs'], '$ref': '#/$defs/' + response_definition}
        if not Draft202012Validator(schema).is_valid(response) or response['mode'] != 'live' or response['schema_version'] != self.schema_version:
            raise RequestError('service_failure', 'Scientific service returned an incompatible response.')
        if exporting:
            return export_csv(response) if operation == 'predict' else export_rankings_csv(response), 'text/csv'
        return response, 'application/json'


def _research(self, path, body):
    """Bounded research-page demonstrations; never a listing, catalogue or record route."""
    if self.schema_version != '2.0.0':
        raise RequestError('not_found', 'Research demonstrations require the Version 2 service.')
    if path == '/v1/research/representation':
        if not isinstance(body, dict) or set(body) != {'formula'} or not isinstance(body['formula'], str):
            raise RequestError('request_schema', 'Representation requires exactly one formula string.')
        from bandgap_engine.engine_v2 import representation
        return representation(self.service.engine, body['formula'])
    if not isinstance(body, dict) or not {'property_id', 'candidates'} <= set(body) or set(body) - {'property_id', 'candidates'}:
        raise RequestError('request_schema', 'Version comparison requires property_id and candidates only.')
    request = {'property_id': body['property_id'], 'candidates': body['candidates']}
    validate(request, 'PredictionRequest', self.schema)
    if not 1 <= len(request['candidates']) <= RESEARCH_COMPARISON_ROWS:
        raise RequestError('workload_limit', f'Compare at most {RESEARCH_COMPARISON_ROWS} formulas in the research demonstration.')
    current = self.service.predict({**request, 'requested_outputs': ['base', 'intervals', 'support']})
    validate(current, 'PredictionResponse', self.schema)
    historical, status = None, 'unavailable'
    if self.version1 is not None:
        outputs = ['base', 'intervals'] if request['property_id'] == 'experimental_bandgap_eV' else ['base']
        historical = self.version1.predict({**request, 'requested_outputs': outputs})
        validate(historical, 'PredictionResponse', SCHEMA)
        status = 'available'
    return {'contract': 'anisometric-research-version-comparison-1', 'schema_version': '2.0.0', 'mode': 'live', 'property_id': request['property_id'],
            'version2': current, 'version1': historical, 'version1_status': status,
            'qualification': ('Research demonstration only. Version 1 and Version 2 were trained on different populations with different '
                              'methods; differences for one formula are not evidence of accuracy. Application comparisons keep the two versions separate.')}


Application.research = _research


STATUS = {'not_found': 404, 'origin_rejected': 403, 'host_rejected': 403, 'request_schema': 422,
          'body_limit': 413, 'workload_limit': 413, 'service_unavailable': 503, 'atlas_unavailable': 404, 'service_failure': 503,
          'project_missing': 404, 'project_conflict': 409, 'project_storage': 503, 'project_limit': 413, 'busy': 429, 'content_type': 415, 'invalid_json': 400, 'request_timeout': 408}


class LocalServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 4
    allow_reuse_address = True  # Permit a local restart after closed TCP sessions.

    def __init__(self, port, app):
        self.app = app
        self.connections = threading.BoundedSemaphore(8)
        super().__init__(('127.0.0.1', port), Handler)

    def process_request(self, request, client_address):
        if not self.connections.acquire(blocking=False):
            request.close()
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self.connections.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.connections.release()

    def handle_error(self, request, client_address):
        # Do not log a traceback that could contain records/paths.
        pass


class Handler(BaseHTTPRequestHandler):
    server_version = 'LocalScientificHTTP/1.0'
    sys_version = ''

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def log_message(self, *args):
        pass  # No URLs, formulas, IDs, bodies or query outputs in logs.

    def send_error(self, code, message=None, explain=None):
        self.respond(code, RequestError('http_request', 'Unsupported HTTP request.').as_dict())

    def respond(self, status, value, media='application/json'):
        data = (json.dumps(value, allow_nan=False) if media == 'application/json' else value).encode()
        self.send_response(status)
        self.send_header('Content-Type', media + '; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Connection', 'close')
        self.send_header('Vary', 'Origin')
        if self.headers.get('Origin') in ORIGINS:
            self.send_header('Access-Control-Allow-Origin', self.headers['Origin'])
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        if media == 'text/csv':
            self.send_header('Content-Disposition', 'attachment; filename="anisometric_local_scientific.csv"')
        self.end_headers()
        self.close_connection = True
        self.wfile.write(data)

    def handle_request(self):
        acquired = False
        try:
            host = f'127.0.0.1:{self.server.server_port}'
            if self.headers.get_all('Host') != [host]:
                raise RequestError('host_rejected', 'Only the configured loopback host is accepted.')
            origin = self.headers.get('Origin')
            if self.headers.get_all('Origin') and (len(self.headers.get_all('Origin')) != 1 or origin not in ORIGINS):
                raise RequestError('origin_rejected', 'Browser origin is not permitted.')
            # Requests without Origin are CLI/operator calls. Reject browser
            # no-cors navigations and cross-site fetches even without Origin.
            if self.headers.get('Sec-Fetch-Site') in {'cross-site', 'none'}:
                raise RequestError('origin_rejected', 'Browser navigation is not a scientific API request.')
            if self.command == 'OPTIONS':
                self.respond(200, {'schema_version': '1.0.0'})
                return
            from local_projects.application import ROUTES as PROJECT_ROUTES
            project_request = self.path in PROJECT_ROUTES
            if self.path not in {*PROJECT_ROUTES, *METHODS, *REVIEW_ROUTES, *RESEARCH_ROUTES, *ATLAS_ROUTES, '/v1/properties', '/v1/candidates', '/v1/exports/predictions', '/v1/exports/rankings'}:
                raise RequestError('not_found', 'Unknown local API route.')
            body = None
            if self.command == 'POST':
                if self.headers.get('Content-Type', '').split(';')[0].strip() != 'application/json':
                    raise RequestError('content_type', 'Use application/json.')
                lengths = self.headers.get_all('Content-Length', [])
                if self.headers.get('Transfer-Encoding') or len(lengths) != 1 or not lengths[0].isdigit():
                    raise RequestError('invalid_json', 'A single bounded Content-Length is required.')
                size = int(lengths[0])
                if not 0 < size <= (16_000_000 if project_request else MAX_BYTES):
                    raise RequestError('body_limit', 'Request exceeds the local byte limit.')
                raw = self.rfile.read(size)
                if len(raw) != size:
                    raise RequestError('invalid_json', 'Incomplete request body.')
                try:
                    body = json.loads(raw, parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
                except (ValueError, UnicodeDecodeError, RecursionError) as exc:
                    raise RequestError('invalid_json', 'Malformed JSON; use finite values and bounded nesting.') from exc
            # Registry is an immutable metadata snapshot, with no model work.
            # It must remain readable during inference and React's mount probes.
            if self.command == 'POST' and not project_request:
                acquired = self.server.app.worker.acquire(blocking=False)
                if not acquired:
                    raise RequestError('busy', 'Scientific worker is busy. Retry after the current request completes.')
            value, media = self.server.app.dispatch(self.command, self.path, body)
            self.respond(200, value, media)
        except RequestError as exc:
            self.respond(STATUS.get(exc.code, 422), exc.as_dict())
        except (TimeoutError, socket.timeout):
            self.respond(408, RequestError('request_timeout', 'Local request timed out.').as_dict())
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            self.respond(503, RequestError('service_failure', 'Scientific service failed; inspect the local operator diagnostics.').as_dict())
        finally:
            if acquired:
                self.server.app.worker.release()

    do_GET = do_POST = do_OPTIONS = handle_request
