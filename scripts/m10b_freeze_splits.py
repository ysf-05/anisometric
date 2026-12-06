"""Generate and freeze the M10B identity-only nested grouped partitions.

Reads identities only (no targets, no predictions). Record-level manifests stay in
ignored local storage; the aggregate summary and freeze receipt are shareable.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from bandgap_atlas.m10b_protocol import (
    historical_anchor,
    manifest_sha256,
    nested_manifest,
    pools,
    summarise,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "milestone10b"
LOCAL = OUT / "local"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    config_path = ROOT / "configs/m10b_protocol.json"
    config = json.loads(config_path.read_text())
    roles_path = ROOT / "results/baselines/local/active_roles.csv"
    audited_path = ROOT / "data/processed/audited_compositions.csv"
    roles = pd.read_csv(roles_path)
    identities = pd.read_csv(audited_path, usecols=["sample_id", "canonical_id", "chemical_system", "elements"])
    pool_frame = pools(roles)
    check = pool_frame.merge(identities, on="sample_id", suffixes=("", "_audit"), validate="one_to_one")
    if not (check.canonical_id == check.canonical_id_audit).all() or not (
        check.chemical_system == check.chemical_system_audit
    ).all():
        raise ValueError("Role identities disagree with the audited identity table")
    if len(pool_frame) != 4604:
        raise ValueError("Expected all 4,604 source records")

    nested = nested_manifest(pool_frame, config)
    anchor = historical_anchor(pool_frame)
    manifest = pd.concat([nested, anchor], ignore_index=True)
    LOCAL.mkdir(parents=True, exist_ok=True)
    manifest_path = LOCAL / "m10b_partitions.csv"
    manifest.sort_values(["stage", "repeat", "fold", "sample_id"]).to_csv(
        manifest_path, index=False, lineterminator="\n"
    )
    elements = identities.set_index("sample_id").elements.map(json.loads)
    summary = summarise(manifest, elements)
    summary_path = OUT / "partition_summary.csv"
    summary.to_csv(summary_path, index=False, lineterminator="\n")

    code = [
        "src/bandgap_atlas/m10b_protocol.py",
        "scripts/m10b_freeze_splits.py",
        "scripts/m10b_audit_diagnostics.py",
        "tests/test_m10b_protocol.py",
    ]
    receipt = {
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "statement": "identity-only partitions frozen before any M10B comparative experiment; no targets read, no models fitted",
        "code_revision_base": subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True
        ).stdout.strip(),
        "protocol_sha256": sha256(ROOT / config["protocol"]),
        "config_sha256": sha256(config_path),
        "code_sha256": {c: sha256(ROOT / c) for c in code},
        "document_sha256": {
            d: sha256(ROOT / d)
            for d in (
                "research/MILESTONE_10B1_SCIENTIFIC_AUDIT.md",
                "research/M10B1_LITERATURE_REVIEW.md",
            )
        },
        "input_sha256": {
            "raw": sha256(ROOT / "data/raw/matbench_expt_gap.json.gz"),
            "active_roles": sha256(roles_path),
            "audited_compositions": sha256(audited_path),
        },
        "partition_manifest_rows": len(manifest),
        "partition_manifest_canonical_sha256": manifest_sha256(manifest),
        "partition_manifest_file_sha256": sha256(manifest_path),
        "partition_summary_sha256": sha256(summary_path),
        "pools": pool_frame.groupby("pool").agg(
            records=("sample_id", "size"),
            compositions=("canonical_id", "nunique"),
            systems=("chemical_system", "nunique"),
        ).to_dict(orient="index"),
    }
    if receipt["input_sha256"]["raw"] != config["raw_sha256"]:
        raise ValueError("Raw checksum mismatch")
    (OUT / "freeze_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
