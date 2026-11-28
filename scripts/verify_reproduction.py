"""Verify a repeat audit gives identical scientific output bytes (ignore run timing)."""

import json
from pathlib import Path

from bandgap_atlas.audit import run_audit
from bandgap_atlas.data import write_json

root = Path(__file__).resolve().parents[1]
path = root / "results/manifests/audit.json"
before = json.loads(path.read_text())
run_audit(root)
after = json.loads(path.read_text())
changed = [
    name
    for name in sorted(set(before["output_sha256"]) | set(after["output_sha256"]))
    if before["output_sha256"].get(name) != after["output_sha256"].get(name)
]
if changed:
    raise RuntimeError(f"Non-reproducible outputs: {changed}")
write_json(
    root / "results/manifests/reproducibility.json",
    {
        "verified": True,
        "comparison": "Two complete audit runs; exact derived CSV/JSON and figure bytes",
        "outputs_compared": len(after["output_sha256"]),
        "raw_sha256": after["raw_sha256"],
        "code_sha256": after["code_sha256"],
        "run_timestamp_and_duration_excluded": True,
        "changed_outputs": changed,
    },
)
print(f"Verified identical bytes for {len(after['output_sha256'])} audit outputs")
