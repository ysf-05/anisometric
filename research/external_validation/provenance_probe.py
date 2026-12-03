"""Explicit bounded public-metadata/OA-route probe of ten seeded pilot DOI sources."""

import argparse
import hashlib
import json
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from network import fetch  # noqa: E402
from pipeline import PLAN, normalize_doi, private_path, summary_path  # noqa: E402


def date_parts(message):
    dates = []
    for key in ["published-online", "published-print", "published", "issued"]:
        for parts in message.get(key, {}).get("date-parts", []):
            if parts and type(parts[0]) is int:
                dates.append(tuple(parts))
    return min(dates) if dates else None


def selected_sources(pilot):
    selected = []
    for row in pilot:
        doi = normalize_doi(row["source_record"].get("DOI"))
        if doi and doi not in selected:
            selected.append(doi)
        if len(selected) == 10:
            break
    return selected


def probe(pilot_path, output, summary_output):
    private_path(pilot_path)
    private_path(output)
    summary_path(summary_output)
    if output.exists():
        raise ValueError("Refusing to overwrite a retained provenance probe.")
    pilot = json.loads(pilot_path.read_text())
    if not 1 <= len(pilot) <= 100:
        raise ValueError("Expected the bounded seeded pilot.")
    output.mkdir(parents=True)
    selected, results, previous = selected_sources(pilot), [], 0.0

    def retrieve(url):
        nonlocal previous
        delay = max(0.0, 1.0 - (time.monotonic() - previous))
        if delay:
            time.sleep(delay)
        previous = time.monotonic()
        return fetch(url, limit=3_000_000, timeout=20, deadline=45)

    for order, doi in enumerate(selected):
        result = {
            "source_DOI": doi,
            "source_order": order,
            "crossref_metadata": False,
            "original_measurement_verified": False,
            "human_verification": False,
            "source_date": None,
            "source_article_post_2018": None,
            "open_fulltext_route": False,
            "licence_verified_fulltext": False,
            "primary_measurement_independence": "unknown",
        }
        try:
            raw = retrieve("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe=""))
            message = json.loads(raw)["message"]
            if normalize_doi(message.get("DOI")) != doi:
                raise ValueError("DOI metadata identity mismatch.")
            (output / f"{order:02d}-crossref.json").write_bytes(raw)
            result["crossref_metadata"] = True
            result["source_date"] = date_parts(message)
            result["source_article_post_2018"] = (
                result["source_date"][0] > 2018 if result["source_date"] else None
            )
            result["crossref_licence_metadata"] = message.get("license", [])
            result["source_references_metadata_available"] = bool(message.get("reference"))
        except Exception as exc:
            result["crossref_error_type"] = type(exc).__name__
        try:
            query = urllib.parse.urlencode(
                {"query": "DOI:" + doi, "format": "json", "resultType": "core", "pageSize": 1}
            )
            raw = retrieve("https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + query)
            (output / f"{order:02d}-epmc.json").write_bytes(raw)
            matches = json.loads(raw).get("resultList", {}).get("result", [])
            match = next((m for m in matches if normalize_doi(m.get("doi")) == doi), None)
            if match:
                result["epmc_indexed"] = True
                result["open_fulltext_route"] = match.get("isOpenAccess") == "Y" and bool(
                    match.get("pmcid")
                )
                if result["open_fulltext_route"]:
                    pmcid = match["pmcid"]
                    if not __import__("re").fullmatch(r"PMC\d+", pmcid):
                        raise ValueError("Invalid OA article identifier.")
                    raw = retrieve(
                        "https://www.ebi.ac.uk/europepmc/webservices/rest/" + pmcid + "/fullTextXML"
                    )
                    article = ET.fromstring(raw)
                    licences = [
                        " ".join("".join(node.itertext()).split())
                        for node in article.iter("license")
                    ]
                    result["licence_verified_fulltext"] = any(
                        "creativecommons.org/licenses/" in licence for licence in licences
                    )
                    # Retain only explicitly licensed OA full text; do not pursue closed publisher routes.
                    if result["licence_verified_fulltext"]:
                        (output / f"{order:02d}-oa.xml").write_bytes(raw)
                        result["oa_fulltext_sha256"] = hashlib.sha256(raw).hexdigest()
                        result["oa_licence_text"] = licences
                    else:
                        result["fulltext_retention_blocker"] = (
                            "No explicit reusable licence established; content not retained."
                        )
        except Exception as exc:
            result["epmc_error_type"] = type(exc).__name__
        results.append(result)
        print(
            f"Seeded source probe {order + 1}/{len(selected)}: metadata={result['crossref_metadata']}, retained licensed OA={result['licence_verified_fulltext']}; measurement verification still unknown.",
            flush=True,
        )
    (output / "source_access_review.json").write_text(
        json.dumps(results, indent=2, sort_keys=True) + "\n"
    )
    lookup = {row["source_DOI"]: row for row in results}
    for row in pilot:
        status = lookup.get(normalize_doi(row["source_record"].get("DOI")))
        if status:
            row["source_publication_date"] = status["source_date"]
            row["source_access_probe"] = status
        # No automated promotion to confirmed eligibility or measurement/temporal independence.
    (output / "pilot_with_source_metadata.json").write_text(
        json.dumps(pilot, indent=2, sort_keys=True) + "\n"
    )
    summary = {
        "passed": True,
        "kind": "bounded_seeded_source_access_feasibility_not_measurement_verification",
        "pilot_size": len(pilot),
        "seed": PLAN["seed"],
        "distinct_source_DOIs_probed": len(selected),
        "crossref_metadata_retrieved": sum(r["crossref_metadata"] for r in results),
        "source_article_dates_found": sum(r["source_date"] is not None for r in results),
        "source_articles_post_2018": sum(r["source_article_post_2018"] is True for r in results),
        "licensed_OA_fulltexts_retained": sum(r["licence_verified_fulltext"] for r in results),
        "independently_human_verified_measurements": 0,
        "confirmed_temporally_independent_measurements": 0,
        "status_counts_unchanged": dict(Counter(r["review_status"] for r in pilot)),
        "errors_by_type": dict(
            Counter(
                r.get(key)
                for r in results
                for key in ["crossref_error_type", "epmc_error_type"]
                if r.get(key)
            )
        ),
        "pilot_input_sha256": hashlib.sha256(pilot_path.read_bytes()).hexdigest(),
        "local_output_sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in output.iterdir()
        },
        "qualifications": "First ten distinct syntactically routable source DOIs in seeded draw order; failed metadata requests retained without replacement. Source DOI metadata/date or OA route is not original-measurement evidence. This ten-source access probe does not estimate eligibility/verification rates of all100 records or the database. No credentials, closed-paper access, human verification or predictive model used.",
    }
    summary_output.parent.mkdir(parents=True, exist_ok=True)
    summary_output.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", required=True)
    parser.add_argument("--pilot", type=Path, required=True)
    parser.add_argument("--local-output", type=Path, required=True)
    parser.add_argument("--summary-output", type=Path, required=True)
    args = parser.parse_args()
    probe(args.pilot, args.local_output, args.summary_output)
