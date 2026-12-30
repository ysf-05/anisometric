"""Single-purpose adapter behind authenticated ingress. No file or project routes."""
import json
from pathlib import Path

from reviewer_gateway import GAP, TC, Gateway


def create_gateway(root, origin):
    """Version 2 always; Version 3 band gaps and material profiles when the volume holds the atlas."""
    from bandgap_engine.engine_v2 import CONFIG, EngineV2
    from bandgap_engine.service import ScientificServiceV2

    config = json.loads(CONFIG.read_text())
    trusted = {
        'expected_manifest_sha256': config['trusted_bundle_manifest_sha256'],
        'application_reference': Path(root) / 'v2_application/application_reference.json',
        'expected_reference_sha256': config['trusted_application_reference_sha256'],
    }
    receipt = Path(__file__).resolve().parents[1] / 'results/atlas/receipt.json'
    atlas = None
    if receipt.is_file() and (Path(root) / 'atlas_bundle/manifest.json').is_file():
        from atlas_engine import AssistedEngine, AtlasEngine

        atlas = AtlasEngine(Path(root) / 'atlas_bundle', expected_manifest_sha256=json.loads(receipt.read_text())['manifest_sha256'])
        engine = AssistedEngine(Path(root) / 'v2_bundle', atlas=atlas, **trusted)
    else:
        engine = EngineV2(Path(root) / 'v2_bundle', **trusted)
    gateway = Gateway(ScientificServiceV2(engine), origin, enabled=(GAP, TC))
    gateway.atlas = atlas
    return gateway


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
