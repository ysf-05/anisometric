"""Run browser regression against an isolated SYNTHETIC database, never the pilot."""

import argparse
import hashlib
import json
import os
import subprocess
import threading
from pathlib import Path

from research.curation.evidence import POLICY, digest
from research.curation.server import Server
from research.curation.store import LOCAL, Store
from research.curation.testing.fixtures import prepared


def run(output, node_modules):
    if output.exists() or not output.resolve().is_relative_to(LOCAL):
        raise ValueError("Use a new ignored local browser-test directory.")
    output.mkdir(parents=True, mode=0o700)
    path = output / "synthetic.sqlite"
    store = Store.initialize(path, prepared())
    # Briefs are presentation-only and must not prefill/confirm human answers.
    brief_folder = path.parent / "assistance"
    brief_folder.mkdir()
    packet = {
        "contract": "anisometric-curation-assistance-v1",
        "pilot_sha256": POLICY["pilot_sha256"],
        "source_snapshot_digest": digest(store.source),
        "records": [
            {
                "record_id": rid,
                "pilot_order": i,
                "assessment": "SYNTHETIC provisional assessment <img src=x onerror=alert(1)>",
                "evidence_basis": "Synthetic assistance only",
                "reasoning": ["Synthetic source limitations"],
                "review_checks": ["The human must decide"],
                "details": [{"label": "Synthetic method", "text": "Unavailable"}],
                "passages": [
                    {
                        "location": "Synthetic section",
                        "basis": "Synthetic",
                        "text": "<img src=x onerror=alert(1)>",
                    }
                ],
                "sources": [
                    {
                        "label": "Synthetic unsafe URL",
                        "url": "javascript:alert(1)",
                        "summary": "Synthetic",
                        "access_status": "Unavailable",
                    }
                ],
            }
            for i, rid in enumerate(store.ids)
        ],
    }
    raw = json.dumps(packet).encode()
    (brief_folder / "packet.json").write_bytes(raw)
    (brief_folder / "receipt.json").write_text(
        json.dumps({"packet_sha256": hashlib.sha256(raw).hexdigest()})
    )
    server = Server(store, 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        subprocess.run(
            [
                "node",
                str(Path(__file__).with_name("browser.cjs")),
                server.origin + "/",
                str(output.resolve()),
            ],
            check=True,
            env=os.environ | {"CURATION_TEST_NODE_MODULES": str(node_modules.resolve())},
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
    resumed = Store(path).summary()
    if resumed["human_adjudicated"] != 3 or resumed["independently_human_confirmed_eligible"] != 1:
        raise ValueError("Synthetic post-browser persistence mismatch.")
    receipt = json.loads((output / "browser.json").read_text())
    receipt["synthetic_restart_persistence"] = True
    (output / "browser.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node-modules", type=Path, required=True)
    args = parser.parse_args()
    run(args.output, args.node_modules)
