"""Read-only frozen-byte/application and historical-artifact availability verification."""

import argparse
import hashlib
import json
import subprocess
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "a0b369ec5cb17c7b451c65d446cb0c42d67ede63"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def historical_private_inventory():
    inventory = {}

    def add(prefix, values):
        for name, digest in values.items():
            path = str(Path(prefix) / name)
            if path in inventory and inventory[path] != digest:
                raise ValueError("Historical checksum receipts disagree.")
            inventory[path] = digest

    def read(name):
        return json.loads((ROOT / name).read_text())

    add("results/milestone4/local", read("results/milestone4/manifest.json")["local_sha256"])
    add("results/features/cache", read("results/features/quality.json")["cache_sha256"])
    design = read("results/superconductivity/design_freeze.json")["specification"]
    add("results/superconductivity/local/features", design["cache_sha256"])
    for key, filename in [
        ("roles_sha256", "roles.csv"),
        ("identities_sha256", "identities.csv"),
        ("lineage_sha256", "measurement_lineage.csv"),
    ]:
        add("results/superconductivity/local", {filename: design[key]})
    for key in ["artifacts_sha256", "auxiliary_sha256"]:
        add("results/milestone5/local", read("results/milestone5/prediction_commitment.json")[key])
    add(
        "results/milestone4/local",
        read("results/milestone4/final_method_freeze.json")["specification"]["model_sha256"],
    )
    add(
        "",
        {
            item["path"]: item["sha256"]
            for item in read("results/milestone5/model_registry.json")["models"].values()
        },
    )
    add(
        "results/superconductivity/local",
        {
            item["filename"]: item["sha256"]
            for item in read("results/superconductivity/model_manifest.json")["models"].values()
        },
    )
    add(
        "results/superconductivity/local",
        read("results/superconductivity/method_freeze.json")["specification"]["local_sha256"],
    )
    add(
        "data/raw",
        {"matbench_expt_gap.json.gz": read("results/features/quality.json")["raw_sha256"]},
    )
    add(
        "",
        {
            "data/processed/audited_compositions.csv": read("results/manifests/audit.json")[
                "output_sha256"
            ]["data/processed/audited_compositions.csv"],
            "results/baselines/local/active_roles.csv": read("results/baselines/manifest.json")[
                "active_roles_sha256"
            ],
        },
    )
    return inventory


def verify(science_root, output):
    if output.exists() or not output.resolve().is_relative_to(ROOT / "results/milestone8e1a"):
        raise ValueError("Use a new feasibility-only aggregate receipt.")
    paths = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", BASE], cwd=ROOT, text=True
    ).splitlines()
    protected = [p for p in paths if p not in ["AGENTS.md", ".gitignore"]]
    for name in protected:
        original = subprocess.check_output(["git", "show", BASE + ":" + name], cwd=ROOT)
        if (ROOT / name).read_bytes() != original:
            raise ValueError("Frozen baseline/application/historical path changed: " + name)
    for name in ["AGENTS.md", ".gitignore"]:
        original = subprocess.check_output(["git", "show", BASE + ":" + name], cwd=ROOT)
        current = (ROOT / name).read_bytes()
        if name == ".gitignore":
            assert current == original + b"results/milestone8e1a/local/\n"
        else:
            start, end = b"## Scientific safeguards", b"## Implementation and operations"
            assert (
                original[original.index(start) : original.index(end)]
                == current[current.index(start) : current.index(end)]
            )
    receipt = json.loads((ROOT / "results/milestone7/bundle_receipt.json").read_text())
    directory = science_root / "artifacts/local/m7-reference-v1"
    for name, digest in receipt["files_sha256"].items():
        if sha(directory / name) != digest:
            raise ValueError("Frozen serving artifact changed.")
    private_inventory = historical_private_inventory()
    for name, expected in private_inventory.items():
        path = science_root / name
        if not path.is_file():
            raise ValueError("Frozen historical prerequisite unavailable: " + name)
        if sha(path) != expected:
            raise ValueError("Frozen historical artifact checksum changed: " + name)
    runtime = json.loads((ROOT / "results/milestone8d2-review1/integrity_parity.json").read_text())[
        "scientific_runtime"
    ]
    assert all(version(name) == expected for name, expected in runtime.items())
    baseline_models = json.loads((ROOT / "results/milestone5/model_registry.json").read_text())[
        "models"
    ]
    availability = {}
    for name in [
        "chemical_system__base_xgboost",
        "chemical_system__fractions_xgboost",
        "chemical_system__without_electronic",
        "chemical_system__without_periodic",
    ]:
        item = baseline_models.get(name)
        if not item:
            availability[name] = {"registry_entry": False, "available": False}
            continue
        path = science_root / item["path"]
        match = path.is_file() and sha(path) == item["sha256"]
        availability[name] = {
            "registry_entry": True,
            "available": match,
            "original_sha256": item["sha256"],
            "format": "trusted historical local pickle; not loaded or converted during feasibility",
        }
    result = {
        "passed": True,
        "baseline": BASE,
        "code_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "all_protected_baseline_paths_unchanged": len(protected),
        "application_and_historical_receipts_byte_exact": True,
        "serving_files_unchanged": len(receipt["files_sha256"]),
        "historical_private_files_unchanged_by_byte_hash_only": len(private_inventory),
        "historical_private_inventory_digest": hashlib.sha256(
            json.dumps(private_inventory, sort_keys=True).encode()
        ).hexdigest(),
        "trusted_manifest_sha256": receipt["manifest_sha256"],
        "scientific_safeguards_unchanged": True,
        "scientific_runtime_unchanged": runtime,
        "historical_representation_artifact_availability": availability,
        "no_model_loading_predictions_fits_calibration_or_experiment_execution": True,
        "source_sha256": {
            str(p.relative_to(ROOT)): sha(p)
            for p in sorted((ROOT / "research/external_validation").glob("*.py"))
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(
        f"Frozen integrity passed: {len(protected)} baseline paths,all{len(receipt['files_sha256'])} serving files; historical artifact availability checked by bytes only."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--science-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    verify(args.science_root, args.output)
