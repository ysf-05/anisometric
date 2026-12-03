"""Explicit opt-in acquisition of the licence-verified Dong/Cole v1 deposit only."""

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from network import fetch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "results/milestone8e1a/local"
ARTICLE = "https://api.figshare.com/v2/articles/14079863/versions/1"
PAGE = "https://figshare.com/articles/dataset/Auto-generated_Database_of_Semiconductor_Band_Gaps_Using_ChemDataExtractor/14079863"


def acquire(destination):
    if not destination.resolve().is_relative_to(LOCAL):
        raise ValueError("Acquired records must remain in the ignored feasibility local directory.")
    if destination.exists():
        raise ValueError(
            "Refusing to overwrite an existing acquisition; use the retained bytes for offline audit."
        )
    metadata_raw, page = fetch(ARTICLE), fetch(PAGE)
    metadata = json.loads(metadata_raw)
    assert metadata["id"] == 14079863 and metadata["version"] == 1
    assert metadata["doi"] == "10.6084/m9.figshare.14079863.v1"
    scripts = re.findall(
        rb'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S
    )
    datasets = [json.loads(value) for value in scripts]
    dataset = next(value for value in datasets if value.get("@type") == "Dataset")
    assert dataset["license"] == "https://opensource.org/licenses/MIT"
    assert dataset["identifier"].endswith("10.6084/m9.figshare.14079863.v1")
    item = next(row for row in metadata["files"] if row["id"] == 31781996)
    distributions = dataset["distribution"]
    if isinstance(distributions, dict):
        distributions = [distributions]
    assert any(
        row.get("license") == "https://opensource.org/licenses/MIT"
        and row.get("contentUrl", "").endswith("/files/31781996")
        for row in distributions
    )
    assert (
        item["name"] == "Bandpgap_database_v2.zip"
        and item["download_url"] == "https://ndownloader.figshare.com/files/31781996"
    )
    assert item["size"] == 23885635
    raw = fetch(item["download_url"], limit=25_000_000)
    assert (
        len(raw) == item["size"] and hashlib.md5(raw).hexdigest() == item["computed_md5"]
    )  # Source transfer checksum, not a scientific trust substitution.
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(raw)
    destination.with_suffix(".metadata.json").write_bytes(metadata_raw)
    destination.with_suffix(".landing.html").write_bytes(page)
    receipt = {
        "source_id": "dong_cole_2022_v1",
        "doi": metadata["doi"],
        "file_id": item["id"],
        "file_name": item["name"],
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "source_md5_verified": True,
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_licence": dataset["license"],
        "licence_evidence": "Dataset and file-specific distribution JSON-LD on DOI-bound landing page; article DOI cross-link independently checked.",
        "landing_sha256": hashlib.sha256(page).hexdigest(),
        "metadata_sha256": hashlib.sha256(metadata_raw).hexdigest(),
        "api_licence_field": metadata.get("license"),
        "qualification": "API licence field missing despite explicit dataset/file MIT landing metadata. Source sentences and underlying publications retain third-party rights. Local research audit only; no record redistribution or bulk article access.",
    }
    destination.with_suffix(".receipt.json").write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n"
    )
    print(
        f"Permitted local deposit acquired: {len(raw)} bytes; SHA256 {receipt['sha256']}. No records printed or redistributed."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--online",
        action="store_true",
        required=True,
        help="Explicitly authorise this documented public-source request",
    )
    parser.add_argument("--destination", type=Path, default=LOCAL / "dong_cole_v1.zip")
    acquire(parser.parse_args().destination)
