"""Build the identity-only Version 2 application reference (training / calibration membership).

Reads the ignored M10C.1 role files, verifies them against the frozen role-manifest hashes
and against the trusted bundle's training identities, and writes:

* ``results/milestone10c/local/v2_application/application_reference.json`` (ignored; identities);
* ``results/milestone10c/application_reference_receipt.json`` (committed; counts and hashes only).

No label, model, quantile or bundle file is read for content beyond identity lists, and
nothing in the bundle is written. Re-running is deterministic.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / "results/milestone10c/local"
BUNDLE = LOCAL / "v2_bundle"
TRUSTED_BUNDLE_SHA256 = "38c760c30ec4b5453ad7608758abc9c232c475734ccdb5e404df6c8880513481"
OUTPUT = LOCAL / "v2_application/application_reference.json"
RECEIPT = ROOT / "results/milestone10c/application_reference_receipt.json"
CONTRACT = "anisometric-v2-application-reference-1"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the existing reference without writing")
    args = parser.parse_args()
    if sha(BUNDLE / "manifest.json") != TRUSTED_BUNDLE_SHA256:
        raise SystemExit("Bundle manifest differs from the trusted M10C.1 receipt")
    manifest = json.loads((BUNDLE / "manifest.json").read_text())
    frozen = json.loads((ROOT / "results/milestone10c/freeze_receipt.json").read_text())["roles"]
    reference = {"contract": CONTRACT, "bundle_manifest_sha256": TRUSTED_BUNDLE_SHA256,
                 "freeze_receipt_sha256": manifest["freeze_receipt_sha256"], "properties": {}}
    summary = {}
    for prop in ("band_gap", "tc"):
        roles = pd.read_csv(LOCAL / f"roles_{prop}.csv", keep_default_na=False, dtype=str)
        text = roles.drop_duplicates().sort_values(["canonical_id", "role"]).to_csv(index=False, lineterminator="\n")
        if hashlib.sha256(text.encode()).hexdigest() != frozen[prop]["role_manifest_sha256"]:
            raise SystemExit(f"{prop}: role file differs from the frozen role manifest")
        if roles.canonical_id.duplicated().any() or set(roles.role) != {"fit", "selection", "calibration"}:
            raise SystemExit(f"{prop}: each composition must have exactly one serving role")
        training = sorted(roles.canonical_id[roles.role.isin(["fit", "selection"])])
        calibration = sorted(roles.canonical_id[roles.role == "calibration"])
        spec = manifest["properties"][prop]
        bundled = json.loads((BUNDLE / spec["support"]["training"]).read_text())
        if sorted(row["canonical_id"] for row in bundled) != training:
            raise SystemExit(f"{prop}: bundle training identities differ from fit + selection")
        if set(training) & set(calibration):
            raise SystemExit(f"{prop}: calibration overlaps training")
        reference["properties"][prop] = {"model_version": spec["model_version"], "training": training, "calibration": calibration}
        summary[prop] = {"model_version": spec["model_version"], "training_compositions": len(training),
                         "calibration_compositions": len(calibration),
                         "role_manifest_sha256": frozen[prop]["role_manifest_sha256"],
                         "bundle_training_file_sha256": manifest["files_sha256"][spec["support"]["training"]]}
    raw = (json.dumps(reference, sort_keys=True, separators=(",", ":")) + "\n").encode()
    digest = hashlib.sha256(raw).hexdigest()
    if args.check:
        if not OUTPUT.is_file() or sha(OUTPUT) != digest:
            raise SystemExit("Application reference is missing or differs from the role files")
        if json.loads(RECEIPT.read_text())["application_reference_sha256"] != digest:
            raise SystemExit("Committed receipt differs from the application reference")
        print(json.dumps({"check": "pass", "application_reference_sha256": digest}))
        return
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(raw)
    receipt = {"contract": CONTRACT, "application_reference_sha256": digest, "bundle_manifest_sha256": TRUSTED_BUNDLE_SHA256,
               "freeze_receipt_sha256": manifest["freeze_receipt_sha256"], "properties": summary,
               "statement": ("Identity-only membership derived from the frozen M10C.1 serving roles: training = fit + selection, "
                             "calibration = the held-out U4 calibration cohort. No labels, predictions or bundle contents are changed. "
                             "The reference itself (record-level identities) stays local and ignored.")}
    RECEIPT.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"written": str(OUTPUT.relative_to(ROOT)), "application_reference_sha256": digest}))


if __name__ == "__main__":
    main()
