"""Authenticated hosted workspaces. No project store or file-serving endpoints."""
import json
import re
import tempfile
from collections import OrderedDict, deque
from http import HTTPStatus
from threading import Lock
from time import monotonic

from bandgap_engine.schemas import RequestError
from local_crystallography.contracts import StructureError
from local_crystallography.server import DISCOVERY_ROUTES, ROUTES
from local_scientific_api.discovery_review import ReviewedApplication
from local_scientific_api.server import (
    ATLAS_ROUTES,
    MAX_BYTES,
    METHODS,
    RESEARCH_ROUTES,
    REVIEW_ROUTES,
    STATUS,
)
from reviewer_gateway import unique

SCIENCE = set(METHODS) | RESEARCH_ROUTES | ATLAS_ROUTES | REVIEW_ROUTES | {
    '/v1/candidates', '/v1/exports/predictions', '/v1/exports/rankings'}
STRUCTURES = set(ROUTES) | set(DISCOVERY_ROUTES)


class Workspaces:
    """Short-lived, browser-isolated caches on scratch disk. No volume or model access."""

    def __init__(self):
        from local_crystallography.provider import Provider
        self.provider = Provider()
        self.sessions = OrderedDict()

    def __call__(self, path, body, session):
        from local_crystallography.cache import Cache
        from local_crystallography.discovery import Discovery
        from local_crystallography.service import Structures
        if not re.fullmatch('[0-9a-f]{64}', session):
            raise RequestError('origin_rejected', 'Missing browser session.')
        now = monotonic()
        while self.sessions and next(iter(self.sessions.values()))[0] < now - 900:
            self.sessions.popitem(last=False)[1][0].cleanup()
        if session in self.sessions:
            _, state = self.sessions.pop(session)
        else:
            if len(self.sessions) >= 12:
                self.sessions.popitem(last=False)[1][0].cleanup()
            folder = tempfile.TemporaryDirectory()
            app = Structures(Cache(folder.name, max_records=16, max_bytes=8_000_000), self.provider)
            state = (folder, app, Discovery(app))
        self.sessions[session] = now, state
        _, app, discovery = state
        if path in DISCOVERY_ROUTES:
            value = getattr(discovery, DISCOVERY_ROUTES[path])(body)
        else:
            value = getattr(app, ROUTES[path])(body)
        if path == '/structures/v1/export':
            return value[0], 'chemical/x-cif'
        return value, 'application/json'


def scientific(service, atlas=None):
    api = ReviewedApplication(service)
    api.atlas = atlas

    def dispatch(path, body, _session):
        # Keep reference files and original record strings private. Graph labels
        # describe the same strict substitution using the submitted notation.
        value, media = api.dispatch('POST', path, body)
        if path in ('/v1/predictions', '/v1/analogue-networks'):
            for row in value['results']:
                graph = row.get('network')
                if graph:
                    nodes = {n['id']: n for n in graph['nodes']}
                    for edge in graph['edges']:
                        nodes[edge['target']]['formula'] = re.sub(
                            re.escape(edge['replacement_element']) + '(?![a-z])',
                            edge['replaced_element'], row['original_formula'])
        return value, media
    return dispatch


def failure(status, code, message):
    return status, {'error': {'code': code, 'message': message}}, 'application/json'


def reject(_):
    raise ValueError


def hosted(origin, routes, dispatch, legacy=None):
    lock, quota, recent = Lock(), Lock(), deque()

    def handle(env):
        path = env.get('PATH_INFO')
        peer = env.get('HTTP_X_VISITOR', '')
        if env.get('HTTP_ORIGIN') != origin or not peer or env.get('QUERY_STRING'):
            return failure(403, 'origin_rejected', 'Use the public website.')
        if env.get('REQUEST_METHOD') != 'POST' or path not in routes:
            return failure(404, 'not_found', 'Unknown workspace request.')
        if env.get('CONTENT_TYPE') != 'application/json':
            return failure(415, 'content_type', 'JSON required.')
        n = int(env.get('CONTENT_LENGTH') or 0)
        if not 0 < n <= MAX_BYTES:
            return failure(413, 'body_limit', 'Request exceeds the public size limit.')
        with quota:
            now = monotonic()
            while recent and recent[0][0] <= now - 60:
                recent.popleft()
            if len(recent) >= 120 or sum(k == peer for _, k in recent) >= 40:
                return failure(429, 'rate_limit', 'Request limit reached. Retry in a minute.')
            recent.append((now, peer))
        raw = env['wsgi.input'].read(n)
        try:
            body = json.loads(raw.decode(), object_pairs_hook=unique, parse_constant=reject)
            if not isinstance(body, dict) or len(raw) != n:
                raise ValueError
        except (ValueError, RecursionError):
            return failure(400, 'invalid_json', 'Expected one JSON object.')
        if not lock.acquire(timeout=8):
            return failure(429, 'busy', 'Service busy. Please retry.')
        try:
            result, media = dispatch(path, body, env.get('HTTP_X_SESSION', ''))
            return 200, result, media
        finally:
            lock.release()

    def serve(env, start_response):
        if legacy and env.get('PATH_INFO') == '/estimate':
            return legacy(env, start_response)
        try:
            try:
                status, result, media = handle(env)
            except RequestError as e:
                status, result, media = failure(STATUS.get(e.code, 422), e.code, str(e))
            except StructureError as e:
                status, result, media = failure(e.status, e.code, e.message)
            if media == 'application/json':
                raw = json.dumps(result, allow_nan=False, separators=(',', ':')).encode()
            else:
                raw = result if isinstance(result, bytes) else result.encode()
            if len(raw) > 6_000_000:
                raise ValueError
        except Exception:
            status, media = 503, 'application/json'
            raw = b'{"error":{"code":"service_failure","message":"Request unavailable. Retry with a smaller input."}}'
        start_response(f'{status} {HTTPStatus(status).phrase}', [
            ('Content-Type', media), ('Content-Length', str(len(raw))),
            ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff')])
        return [raw]
    return serve
