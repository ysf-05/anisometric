"""Operator-only bundle configuration; startup never rebuilds or refits artifacts."""

import argparse
import json
import sys

from bandgap_engine import Engine
from bandgap_engine.schemas import RequestError
from bandgap_engine.service import ScientificService
from local_projects.application import ProjectApplication

from .server import LocalServer


def main():
    parser = argparse.ArgumentParser(description='Loopback-only ScientificService transport')
    parser.add_argument('--bundle', required=True, help='Operator path to existing native serving bundle')
    parser.add_argument('--trusted-manifest-sha256', required=True, help='Independently trusted digest, never computed from untrusted bundle')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--project-store', help='Private local SQLite project file, outside repository')
    args = parser.parse_args()
    try:
        service = ScientificService(Engine(args.bundle, expected_manifest_sha256=args.trusted_manifest_sha256))
    except Exception as exc:
        code = exc.code if isinstance(exc, RequestError) else 'artifact_or_runtime_unavailable'
        # No paths, record contents, automatic reconstruction or hash weakening.
        print(json.dumps({'startup': 'unavailable', 'code': code, 'exception_type': type(exc).__name__}), file=sys.stderr)
        service = None
    try:
        server = LocalServer(args.port, ProjectApplication(service, args.project_store))
    except (OSError, OverflowError) as exc:
        print(json.dumps({'startup': 'not_started', 'code': 'listen_unavailable', 'exception_type': type(exc).__name__}), file=sys.stderr)
        raise SystemExit(2) from None
    print(f'Local scientific transport: http://127.0.0.1:{server.server_port}; {"ready" if service else "unavailable"}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
