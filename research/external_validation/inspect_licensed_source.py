"""Explicit follow-up of a permission-checked pilot OA source; no human confirmation."""

import argparse
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from network import fetch  # noqa: E402
from pipeline import normalize_doi, private_path, summary_path  # noqa: E402


def clean(text):
    return " ".join(text.split()).casefold()


def sentence_locations(article, text):
    target = clean(text or "")
    if not target:
        return []
    found = []
    for section in article.iter("sec"):
        # Direct paragraphs only, avoiding duplicate parent-section attribution.
        title = section.findtext("title") or "(untitled section)"
        for paragraph in section.findall("p"):
            content = clean("".join(paragraph.itertext()))
            if target in content:
                found.append(
                    {
                        "section_title": title,
                        "in_text_reference_count": len(
                            paragraph.findall('.//xref[@ref-type="bibr"]')
                        ),
                    }
                )
    return found


def inspect(metadata_path, pilot_path, source_probe, output, summary_output):
    for path in [metadata_path, pilot_path, source_probe, output]:
        private_path(path)
    summary_path(summary_output)
    if output.exists():
        raise ValueError("Use a new ignored source inspection directory.")
    matches = json.loads(metadata_path.read_text()).get("resultList", {}).get("result", [])
    if len(matches) != 1:
        raise ValueError("Inspect one explicitly selected OA source.")
    match = matches[0]
    doi = normalize_doi(match.get("doi"))
    pmcid = match.get("pmcid", "")
    pilot = json.loads(pilot_path.read_text())
    rows = [row for row in pilot if normalize_doi(row["source_record"].get("DOI")) == doi]
    if (
        not doi
        or not rows
        or match.get("isOpenAccess") != "Y"
        or not re.fullmatch(r"PMC\d+", pmcid)
    ):
        raise ValueError("OA metadata must match a source in the fixed pilot.")
    evidence = json.loads((source_probe / "source_access_review.json").read_text())
    rights = next(row for row in evidence if row["source_DOI"] == doi)
    if not any(
        "creativecommons.org/licenses/" in row.get("URL", "")
        for row in rights.get("crossref_licence_metadata", [])
    ):
        raise ValueError("Explicit pilot source licence evidence is required.")
    try:
        raw = fetch(
            "https://www.ebi.ac.uk/europepmc/webservices/rest/" + pmcid + "/fullTextXML",
            limit=3_000_000,
            timeout=30,
            deadline=90,
        )
    except (TimeoutError, OSError) as exc:
        result = {
            "passed": False,
            "kind": "explicit_licensed_pilot_source_followup",
            "retrieval_error_type": type(exc).__name__,
            "licensed_original_fulltexts_retained": 0,
            "independently_human_verified_measurements": 0,
            "confirmed_eligible_measurements": 0,
            "metadata_input_sha256": hashlib.sha256(metadata_path.read_bytes()).hexdigest(),
            "qualification": "Permitted OA route failed at retrieval; not evidence that the article is closed or that measurements are invalid. No substitute, source inference or human confirmation.",
        }
        summary_output.parent.mkdir(parents=True, exist_ok=True)
        summary_output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
        print(
            "Licensed source retrieval failed explicitly; no text retained or measurement verified."
        )
        return
    article = ET.fromstring(raw)
    licences = [" ".join("".join(node.itertext()).split()) for node in article.iter("license")]
    if not any("creativecommons.org/licenses/" in value for value in licences):
        raise ValueError(
            "Original full text has no established reusable licence; do not retain it."
        )
    actual = {
        normalize_doi(node.text)
        for node in article.findall('./front/article-meta/article-id[@pub-id-type="doi"]')
    }
    if doi not in actual:
        raise ValueError("Full-text DOI identity mismatch.")
    output.mkdir(parents=True)
    (output / "licensed_original.xml").write_bytes(raw)
    reviewed = []
    for row in rows:
        locations = sentence_locations(article, row["source_record"].get("Text"))
        reviewed.append(
            {
                "pilot_order": row["pilot_order"],
                "source_row_index": row["source_row_index"],
                "source_DOI": doi,
                "exact_whitespace_normalized_sentence_locations": locations,
                "source_article_date": rights.get("source_date"),
                "source_article_title": match.get("title"),
                "qualification": "Automated exact sentence location and bibliographic inspection only. Background/citation context can flag quotation risk; this is not independent human original-measurement verification.",
                "human_verified": False,
                "confirmed_eligible": False,
                "temporal_measurement_independence": "unknown",
            }
        )
    (output / "local_researcher_source_review.json").write_text(
        json.dumps(reviewed, indent=2, sort_keys=True) + "\n"
    )
    summary = {
        "passed": True,
        "kind": "explicit_licensed_pilot_source_followup_after_initial_route_timeout",
        "licensed_original_fulltexts_retained": 1,
        "pilot_records_linked": len(rows),
        "exact_sentence_locations_found": sum(
            bool(r["exact_whitespace_normalized_sentence_locations"]) for r in reviewed
        ),
        "matched_section_titles": sorted(
            {
                location["section_title"]
                for row in reviewed
                for location in row["exact_whitespace_normalized_sentence_locations"]
            }
        ),
        "independently_human_verified_measurements": 0,
        "confirmed_eligible_measurements": 0,
        "confirmed_temporal_independence": 0,
        "local_hashes": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in output.iterdir()
        },
        "qualification": "Separate explicit follow-up, not replacement of the first ten-source probe or an estimate of full-text access/measurement verification rates. No source sentence, formula, value or pilot DOI is redistributed in this aggregate.",
    }
    summary_output.parent.mkdir(parents=True, exist_ok=True)
    summary_output.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(
        "Licensed original-source follow-up retained locally; no independent human confirmation or model inference."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", required=True)
    parser.add_argument("--metadata", type=Path, required=True)
    parser.add_argument("--pilot", type=Path, required=True)
    parser.add_argument("--source-probe", type=Path, required=True)
    parser.add_argument("--local-output", type=Path, required=True)
    parser.add_argument("--summary-output", type=Path, required=True)
    args = parser.parse_args()
    inspect(args.metadata, args.pilot, args.source_probe, args.local_output, args.summary_output)
