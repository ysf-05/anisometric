"""Single-purpose adapter behind authenticated ingress. No file or project routes."""
import json
from pathlib import Path

from reviewer_gateway import GAP, TC, Gateway


def create_gateway(root, origin):
    from bandgap_engine.engine_v2 import CONFIG, EngineV2
    from bandgap_engine.service import ScientificServiceV2

    config = json.loads(CONFIG.read_text())
    engine = EngineV2(
        Path(root) / 'v2_bundle',
        expected_manifest_sha256=config['trusted_bundle_manifest_sha256'],
        application_reference=Path(root) / 'v2_application/application_reference.json',
        expected_reference_sha256=config['trusted_application_reference_sha256'],
    )
    return Gateway(ScientificServiceV2(engine), origin, enabled=(GAP, TC))


def authenticated_app(gateway):
    # Only mounted behind Modal proxy authentication. The edge replaces the client
    # address with a short-lived pseudonym. Never trust forwarded-for chains.
    def serve(env, start_response):
        return gateway({
            **env,
            'wsgi.url_scheme': 'https',
            'REMOTE_ADDR': env.get('HTTP_X_VISITOR', ''),
        }, start_response)
    return serve
