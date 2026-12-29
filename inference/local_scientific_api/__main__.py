"""Operator-only bundle configuration; startup never rebuilds or refits artifacts.

``--generation v2`` (default) serves the trusted Version 2 bundle (schema 2.0.0) and needs
its independently trusted manifest digest plus the identity-only application reference and its
digest. ``--generation v1`` serves the preserved Version 1 bundle unchanged (schema 1.0.0), for
historical regression only.
"""

import argparse
import json
import sys
from pathlib import Path

from bandgap_engine.schemas import RequestError
from local_projects.application import ProjectApplication

from .server import LocalServer


def main():
    parser = argparse.ArgumentParser(description='Loopback-only ScientificService transport')
    parser.add_argument('--generation', choices=['v2', 'v1'], default='v2', help='Scientific model generation; Version 2 is the current default')
    parser.add_argument('--bundle', required=True, help='Operator path to existing native serving bundle')
    parser.add_argument('--trusted-manifest-sha256', required=True, help='Independently trusted digest, never computed from untrusted bundle')
    parser.add_argument('--application-reference', help='Version 2 identity-only training/calibration reference (local, ignored)')
    parser.add_argument('--trusted-reference-sha256', help='Committed digest of the Version 2 application reference')
    parser.add_argument('--research-version1-bundle', help='Optional preserved Version 1 bundle for the labelled research comparison only')
    parser.add_argument('--research-version1-sha256', help='Committed Version 1 manifest digest (results/inference_v1/bundle_receipt.json)')
    parser.add_argument('--atlas-bundle', help='Optional multi-property atlas bundle (material profiles and the property map)')
    parser.add_argument('--atlas-sha256', help='Committed atlas manifest digest (results/atlas/receipt.json)')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--project-store', help='Private local SQLite project file, outside repository')
    args = parser.parse_args()
    atlas = None
    try:
        # Reject incomplete configurations before importing the scientific stack.
        if args.generation == 'v2' and (not args.application_reference or not args.trusted_reference_sha256):
            raise RequestError('artifact_missing', 'Version 2 needs the application reference and its trusted digest.')
        if not (Path(args.bundle) / 'manifest.json').is_file():
            raise FileNotFoundError('Bundle manifest unavailable')
        if args.generation == 'v2':
            from bandgap_engine.engine_v2 import EngineV2
            from bandgap_engine.service import ScientificServiceV2

            trusted = {'expected_manifest_sha256': args.trusted_manifest_sha256, 'application_reference': args.application_reference,
                       'expected_reference_sha256': args.trusted_reference_sha256}
            if args.atlas_bundle:
                try:
                    from atlas_engine import AssistedEngine, AtlasEngine

                    atlas = AtlasEngine(args.atlas_bundle, expected_manifest_sha256=args.atlas_sha256)
                    engine = AssistedEngine(args.bundle, atlas=atlas, **trusted)
                except Exception as exc:
                    # Without the atlas the app serves Version 2 and hides material profiles.
                    print(json.dumps({'atlas': 'unavailable', 'code': getattr(exc, 'code', type(exc).__name__)}), file=sys.stderr)
                    atlas, engine = None, EngineV2(args.bundle, **trusted)
            else:
                engine = EngineV2(args.bundle, **trusted)
            service = ScientificServiceV2(engine)
        else:
            from bandgap_engine import Engine
            from bandgap_engine.service import ScientificService

            service = ScientificService(Engine(args.bundle, expected_manifest_sha256=args.trusted_manifest_sha256))
    except Exception as exc:
        code = exc.code if isinstance(exc, RequestError) else 'artifact_or_runtime_unavailable'
        # No paths, record contents, automatic reconstruction or hash weakening.
        print(json.dumps({'startup': 'unavailable', 'generation': args.generation, 'code': code, 'exception_type': type(exc).__name__}), file=sys.stderr)
        service = None
    version1 = None
    if service is not None and args.generation == 'v2' and args.research_version1_bundle:
        try:
            from bandgap_engine import Engine
            from bandgap_engine.service import ScientificService

            version1 = ScientificService(Engine(args.research_version1_bundle, expected_manifest_sha256=args.research_version1_sha256))
        except Exception as exc:
            # The research comparison then reports Version 1 as unavailable; nothing else changes.
            print(json.dumps({'research_version1': 'unavailable', 'code': getattr(exc, 'code', type(exc).__name__)}), file=sys.stderr)
    try:
        application = ProjectApplication(service, args.project_store)
        application.version1 = version1
        application.atlas = atlas
        server = LocalServer(args.port, application)
    except (OSError, OverflowError) as exc:
        print(json.dumps({'startup': 'not_started', 'code': 'listen_unavailable', 'exception_type': type(exc).__name__}), file=sys.stderr)
        raise SystemExit(2) from None
    print(f'Local scientific transport ({args.generation}): http://127.0.0.1:{server.server_port}; {"ready" if service else "unavailable"}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
