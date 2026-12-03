"""Read-only curation boundary verification. Hash bytes; never load predictive models."""

import argparse
import hashlib
import json
import subprocess
from importlib.metadata import version
from pathlib import Path

from research.curation.evidence import OLD, POLICY, ROOT, original_pilot
from research.external_validation.verify_integrity import historical_private_inventory

BASE = "277f5ccd743503920153545da2f5d63847386996"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(science_root, output):
    if output.exists() or not output.resolve().is_relative_to(ROOT / "results/milestone8e1b0"):
        raise ValueError("Use a new curation-only integrity receipt, never overwrite history.")
    tree = subprocess.check_output(["git", "ls-tree", "-r", BASE], cwd=ROOT, text=True).splitlines()
    protected = 0
    for entry in tree:
        meta, name = entry.split("\t", 1)
        if name in ["AGENTS.md", ".gitignore"]:
            continue
        raw = (ROOT / name).read_bytes()
        if (
            hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
            != meta.split()[2]
        ):
            raise ValueError("Baseline/application/historical source differs: " + name)
        protected += 1
    for name in ["AGENTS.md", ".gitignore"]:
        original = subprocess.check_output(["git", "show", BASE + ":" + name], cwd=ROOT)
        current = (ROOT / name).read_bytes()
        if name == ".gitignore":
            if current != original + b"results/milestone8e1b0/local/\n":
                raise ValueError("Ignore rules weakened or changed unexpectedly.")
        else:
            a, b = b"## Scientific safeguards", b"## Implementation and operations"
            if (
                original[original.index(a) : original.index(b)]
                != current[current.index(a) : current.index(b)]
            ):
                raise ValueError("Scientific safeguards changed.")
    bundle = json.loads((ROOT / "results/milestone7/bundle_receipt.json").read_text())
    for name, expected in bundle["files_sha256"].items():
        if sha(science_root / "artifacts/local/m7-reference-v1" / name) != expected:
            raise ValueError("Frozen serving bytes changed.")
    inventory = historical_private_inventory()
    for name, expected in inventory.items():
        if sha(science_root / name) != expected:
            raise ValueError("Frozen historical/private scientific bytes changed.")
    runtime = json.loads((ROOT / "results/milestone8d2-review1/integrity_parity.json").read_text())[
        "scientific_runtime"
    ]
    if any(version(name) != expected for name, expected in runtime.items()):
        raise ValueError("Scientific runtime changed.")
    previous = 0
    for receipt, directory, key in [
        ("identity_feasibility", "audit-committed", "private_output_hashes"),
        ("source_access_probe", "source-probe-first", "local_output_sha256"),
        ("licensed_source_followup", "licensed-source-final", "local_hashes"),
    ]:
        values = json.loads((ROOT / f"results/milestone8e1a/{receipt}.json").read_text())[key]
        for name, expected in values.items():
            if sha(OLD / directory / name) != expected:
                raise ValueError("Historical feasibility private evidence changed.")
            previous += 1
    acquisition = json.loads((ROOT / "results/milestone8e1a/acquisition_receipt.json").read_text())
    if sha(OLD / "dong_cole_v1.zip") != acquisition["sha256"]:
        raise ValueError("Original openly licensed source archive changed.")
    original_pilot()
    result = {
        "passed": True,
        "baseline": BASE,
        "code_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "protected_baseline_application_and_historical_files_byte_exact": protected,
        "serving_files_byte_exact": len(bundle["files_sha256"]),
        "trusted_manifest_sha256": bundle["manifest_sha256"],
        "historical_private_scientific_files_byte_exact": len(inventory),
        "historical_feasibility_private_files_byte_exact": previous,
        "original_source_archive_byte_exact": True,
        "original_seeded100_pilot_sha256": POLICY["pilot_sha256"],
        "scientific_runtime_unchanged": runtime,
        "no_model_loading_predictions_fits_recalibration_or_external_evaluation": True,
        "source_sha256": {
            str(p.relative_to(ROOT)): sha(p)
            for p in sorted((ROOT / "research/curation").rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print(
        f"Frozen integrity passed: {protected} baseline paths; {len(bundle['files_sha256'])} serving and {len(inventory)} historical scientific files; pilot/evidence preserved. No models loaded."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--science-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    verify(args.science_root, args.output)
