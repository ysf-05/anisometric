"""Run browser regression against an isolated SYNTHETIC database, never the pilot."""

import argparse
import json
import os
import subprocess
import threading
from pathlib import Path

from research.curation.server import Server
from research.curation.store import LOCAL, Store
from research.curation.testing.fixtures import prepared


def run(output, node_modules):
    if output.exists() or not output.resolve().is_relative_to(LOCAL):
        raise ValueError("Use a new ignored local browser-test directory.")
    output.mkdir(parents=True, mode=0o700)
    path = output / "synthetic.sqlite"
    store = Store.initialize(path, prepared())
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
