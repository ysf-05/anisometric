"""Official Matminer retrieval, integrity checks and immutable raw-to-row lineage."""

import hashlib
import json
import platform
import subprocess
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
from matminer.datasets import load_dataset
from matminer.datasets.dataset_retrieval import _load_dataset_dict

from .chemistry import canonicalise

DATASET = "matbench_expt_gap"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def environment() -> dict:
    revision = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
    dirty = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True)
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "code_revision": revision.stdout.strip() if revision.returncode == 0 else None,
        "working_tree_dirty": bool(dirty.stdout.strip()) if dirty.returncode == 0 else None,
        "packages": {
            p: version(p)
            for p in [
                "matminer",
                "pymatgen",
                "pymatgen-core",
                "numpy",
                "pandas",
                "scikit-learn",
                "scipy",
                "matplotlib",
                "pytest",
            ]
        },
    }


def load_official(root: Path, download: bool = False) -> tuple[pd.DataFrame, dict]:
    raw_dir = root / "data/raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    metadata = _load_dataset_dict()[DATASET]
    raw = raw_dir / f"{DATASET}.json.gz"
    # Reject corrupted existing bytes BEFORE invoking the upstream loader.
    if raw.exists() and sha256(raw) != metadata["hash"]:
        raise ValueError("Raw dataset checksum mismatch; investigate without overwriting raw bytes")
    df = load_dataset(DATASET, data_home=str(raw_dir), download_if_missing=download)
    digest = sha256(raw)
    if digest != metadata["hash"]:
        raise ValueError("Downloaded dataset does not match Matminer SHA-256")
    if list(df.columns) != ["composition", "gap expt"]:
        raise ValueError(f"Unexpected official schema: {list(df.columns)}")
    provenance_path = raw_dir / "provenance.json"
    if not provenance_path.exists():
        write_json(
            provenance_path,
            {
                "dataset": DATASET,
                "benchmark_version": "Matbench v0.1",
                "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                "matminer_version": version("matminer"),
                "metadata": metadata,
                "sha256": digest,
                "rows": len(df),
                "schema": {c: str(t) for c, t in df.dtypes.items()},
                "row_identity": "Original pandas index and zero-based source position; no measurement IDs provided",
                "license_status": "See data/README.md and research/provenance.md; software license is not a data license",
            },
        )
    provenance = json.loads(provenance_path.read_text())
    if provenance["sha256"] != digest:
        raise ValueError("Provenance and raw checksum disagree")
    return df, provenance


def audit_rows(raw: pd.DataFrame) -> pd.DataFrame:
    records = []
    for position, (index, row) in enumerate(raw.iterrows()):
        formula = row["composition"]
        value = pd.to_numeric(pd.Series([row["gap expt"]]), errors="coerce").iloc[0]
        target_valid = bool(np.isfinite(value) and value >= 0)
        record = {
            "sample_id": f"mbeg-{position:05d}",
            "source_position": position,
            "source_index": str(index),
            "original_formula": formula,
            "gap_eV": float(value),
            "target_valid": target_valid,
            "formula_valid": False,
            "formula_error": "",
        }
        try:
            record.update(canonicalise(formula))
            record["formula_valid"] = True
        except (ValueError, TypeError, KeyError) as error:
            record["formula_error"] = str(error)
        records.append(record)
    return pd.DataFrame(records)
