"""Operator-only structural service configuration. No model or reference artifacts."""

import argparse
import json
from pathlib import Path

from .cache import Cache
from .contracts import PROVIDERS, StructureError
from .provider import Provider
from .server import StructureServer
from .service import Structures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8770)
    parser.add_argument('--provider', choices=sorted(PROVIDERS), default='granada')
    parser.add_argument('--cache-dir', type=Path, default=Path.home() / '.cache/anisometric/structures-v1')
    parser.add_argument('--project-store', type=Path, help='Optional private durable source-population store outside repository')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    try:
        if args.cache_dir.resolve().is_relative_to(root):
            raise StructureError('cache_configuration', 'Production structural cache must be outside the repository/static workspace.', 503)
        import gemmi
        if gemmi.__version__ != '0.7.5':
            raise StructureError('parser_version', 'Gemmi 0.7.5 is required in the isolated structural dependency directory.', 503)
        application = Structures(Cache(args.cache_dir), Provider(args.provider))
        server = StructureServer(args.port, application)
        if args.project_store:
            if args.project_store.resolve().is_relative_to(root):
                raise StructureError('cache_configuration', 'Project source store must remain outside the repository.', 503)
            from local_projects.sources import Populations
            server.app.discovery.retained = Populations(args.project_store)
    except Exception as exc:
        print(json.dumps({'startup': 'unavailable', 'code': exc.code if isinstance(exc, StructureError) else 'structural_runtime_unavailable', 'exception_type': type(exc).__name__}), flush=True)
        return 2
    print(f'Local structural display: http://127.0.0.1:{server.server_port}; ready; provider={args.provider}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
