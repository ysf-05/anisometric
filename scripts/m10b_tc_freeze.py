"""Freeze the M10B-Tc identity-only partitions and the label-free D2 block before any Tc fit.

Usage:
  python scripts/m10b_tc_freeze.py

Reads identities, roles and label-free descriptors only: no Tc value is read and no model is
fitted. Record-level manifests and the D2 matrix stay in ignored local storage; the aggregate
partition summary and the receipt are shareable.
"""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from bandgap_atlas import m10b_stage_a as sa
from bandgap_atlas import m10b_tc as tc

CODE = ["src/bandgap_atlas/m10b_tc.py", "src/bandgap_atlas/m10b_protocol.py", "src/bandgap_atlas/m10b_stage_a.py",
        "scripts/m10b_tc_freeze.py"]


def main() -> None:
    config = tc.load_config()
    units = tc.verified_identities()
    tc.LOCAL.mkdir(parents=True, exist_ok=True)
    tc.OUT.mkdir(parents=True, exist_ok=True)
    d2_path = tc.LOCAL / "d2_block.npy"
    if not d2_path.exists():
        block, names = sa.d2_block(units)
        np.save(d2_path, block, allow_pickle=False)
        (tc.LOCAL / "d2_block_names.json").write_text(json.dumps(names) + "\n")
    block = np.load(d2_path, allow_pickle=False)
    names = json.loads((tc.LOCAL / "d2_block_names.json").read_text())
    if block.shape != (len(units), 30) or len(names) != 30:
        raise ValueError("Unexpected D2 block shape")
    manifest = tc.partition_manifest(units, config)
    path = tc.LOCAL / "tc_partitions.csv"
    manifest.sort_values(["stage", "repeat", "fold", "canonical_id"]).to_csv(path, index=False, lineterminator="\n")
    family = units.set_index("canonical_id").family
    summary = (manifest.assign(family=manifest.canonical_id.map(family))
               .groupby(["stage", "repeat", "fold", "role"])
               .agg(compositions=("canonical_id", "size"), systems=("chemical_system", "nunique"),
                    Cu_and_O=("family", lambda s: int((s == "Cu_and_O").sum())),
                    Fe_based=("family", lambda s: int((s == "Fe_and_pnictogen_or_chalcogen").sum())))
               .reset_index())
    summary.to_csv(tc.OUT / "partition_summary.csv", index=False, lineterminator="\n")
    missing = pd.DataFrame(block, columns=names).isna().mean()
    receipt = {
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "statement": "identity-only Tc partitions and label-free D2 block frozen before any M10B-Tc fit; no Tc value read",
        "code_revision_base": subprocess.run(["git", "rev-parse", "HEAD"], cwd=tc.ROOT, capture_output=True, text=True).stdout.strip(),
        "protocol_sha256": tc.sha256(tc.ROOT / config["protocol"]),
        "config_sha256": tc.sha256(tc.CONFIG),
        "code_sha256": {c: tc.sha256(tc.ROOT / c) for c in CODE},
        "input_sha256": {"identities": tc.sha256(tc.SC / "local/identities.csv"), "roles": tc.sha256(tc.SC / "local/roles.csv"),
                         "lineage": tc.sha256(tc.SC / "local/measurement_lineage.csv"),
                         "fractions": tc.sha256(tc.SC / "local/features/fractions.npy"),
                         "magpie_safe": tc.sha256(tc.SC / "local/features/magpie_safe.npy"),
                         "raw_unique_m": tc.sha256(tc.RAW)},
        "d2_block_sha256": tc.sha256(d2_path), "d2_block_columns": names,
        "d2_block_missing_fraction": {k: float(v) for k, v in missing.items() if v > 0},
        "partition_manifest_rows": len(manifest),
        "partition_manifest_canonical_sha256": tc.manifest_sha256(manifest),
        "partition_manifest_file_sha256": tc.sha256(path),
        "partition_summary_sha256": tc.sha256(tc.OUT / "partition_summary.csv"),
        "pools": units.groupby("pool").agg(compositions=("canonical_id", "size"), systems=("chemical_system", "nunique"),
                                           measurements=("measurement_count", "sum")).astype(int).to_dict(orient="index"),
    }
    (tc.OUT / "freeze_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({k: v for k, v in receipt.items() if k not in ("d2_block_columns",)}, indent=2))


if __name__ == "__main__":
    main()
