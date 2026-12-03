"""Local-only pilot preparation and opt-in, bounded public-DOI evidence assistance."""

import argparse
import hashlib
import json
import os
import time
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

from research.external_validation.inspect_licensed_source import sentence_locations
from research.external_validation.network import fetch
from research.external_validation.pipeline import load_references, normalize_doi
from research.external_validation.provenance_probe import date_parts

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "results/milestone8e1b0/local"
OLD = ROOT / "results/milestone8e1a/local"
POLICY = json.loads((Path(__file__).parent / "policy.json").read_text())


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def private_directory(path):
    if not path.resolve().is_relative_to(LOCAL) or path.exists():
        raise ValueError(
            "Choose a new directory within ignored curation local/. Existing evidence is never overwritten."
        )
    path.mkdir(parents=True, mode=0o700)
    path.chmod(0o700)


def write(path, raw):
    path.write_bytes(raw)
    path.chmod(0o600)


def original_pilot():
    path = OLD / "audit-committed/pilot_researcher_review.json"
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != POLICY["pilot_sha256"]:
        raise ValueError("Original seeded pilot differs from the completed feasibility receipt.")
    rows = json.loads(raw)
    if (
        len(rows) != 100
        or [r["pilot_order"] for r in rows] != list(range(100))
        or len({r["source_row_index"] for r in rows}) != 100
    ):
        raise ValueError("Pilot order/identity integrity failed.")
    return rows


def source_key(doi):
    return hashlib.sha256(doi.encode()).hexdigest()


def cached_sources():
    result = {}
    folder = OLD / "source-probe-first"
    for path in sorted(folder.glob("*-crossref.json")):
        message = json.loads(path.read_text()).get("message", {})
        doi = normalize_doi(message.get("DOI"))
        if doi:
            result.setdefault(doi, {})["crossref"] = message
    for path in sorted(folder.glob("*-epmc.json")):
        for match in json.loads(path.read_text()).get("resultList", {}).get("result", []):
            doi = normalize_doi(match.get("doi"))
            if doi:
                result.setdefault(doi, {})["epmc"] = match
    extra = OLD / "licensed-source-followup-metadata.json"
    if extra.exists():
        for match in json.loads(extra.read_text()).get("resultList", {}).get("result", []):
            doi = normalize_doi(match.get("doi"))
            if doi:
                result.setdefault(doi, {})["epmc"] = match
    receipt = json.loads((ROOT / "results/milestone8e1a/licensed_source_followup.json").read_text())
    xml = OLD / "licensed-source-final/licensed_original.xml"
    if (
        xml.exists()
        and hashlib.sha256(xml.read_bytes()).hexdigest()
        == receipt["local_hashes"]["licensed_original.xml"]
    ):
        attach_xml(result, xml.read_bytes())
    return result


def attach_xml(result, raw, expected_doi=None):
    article = ET.fromstring(raw)
    dois = [
        normalize_doi(n.text)
        for n in article.findall('./front/article-meta/article-id[@pub-id-type="doi"]')
    ]
    doi = next((d for d in dois if d), None)
    licences = [" ".join("".join(n.itertext()).split()) for n in article.iter("license")]
    if (
        not doi
        or (expected_doi and doi != expected_doi)
        or not any("creativecommons.org/licenses/" in x for x in licences)
    ):
        raise ValueError("Original article DOI/licence not established; no full text retained.")
    result.setdefault(doi, {})["xml"] = raw.decode()
    result[doi]["xml_sha256"] = hashlib.sha256(raw).hexdigest()
    result[doi]["licences"] = licences


def collect(output):
    """No external formulas/values/benchmark flags transmitted; public source DOIs only."""
    private_directory(output)
    sources = cached_sources()
    rows = original_pilot()[: POLICY["review_limit"]]
    dois = list(dict.fromkeys(normalize_doi(r["source_record"].get("DOI")) for r in rows))
    dois = [d for d in dois if d]
    attempts = []
    previous = 0.0

    def get(url):
        nonlocal previous
        delay = max(0.0, 1.0 - (time.monotonic() - previous))
        if delay:
            time.sleep(delay)
        previous = time.monotonic()
        return fetch(url, limit=3_000_000, timeout=20, deadline=60)

    for doi in dois:
        entry = sources.setdefault(doi, {})
        key = source_key(doi)
        observation = {"source_key": key, "errors": []}
        if not entry.get("crossref"):
            try:
                raw = get("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe=""))
                message = json.loads(raw)["message"]
                if normalize_doi(message.get("DOI")) != doi:
                    raise ValueError("Metadata DOI mismatch.")
                entry["crossref"] = message
                write(output / (key + "-crossref.json"), raw)
            except Exception as exc:
                observation["errors"].append({"stage": "crossref", "type": type(exc).__name__})
        if not entry.get("epmc"):
            try:
                query = urllib.parse.urlencode(
                    {"query": "DOI:" + doi, "format": "json", "resultType": "core", "pageSize": 1}
                )
                raw = get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + query)
                write(output / (key + "-epmc.json"), raw)
                matches = json.loads(raw).get("resultList", {}).get("result", [])
                entry["epmc"] = next((m for m in matches if normalize_doi(m.get("doi")) == doi), {})
                entry["epmc_queried"] = True
            except Exception as exc:
                observation["errors"].append({"stage": "epmc", "type": type(exc).__name__})
        match = entry.get("epmc", {})
        pmcid = match.get("pmcid", "")
        licences = entry.get("crossref", {}).get("license", [])
        if (
            not entry.get("xml")
            and match.get("isOpenAccess") == "Y"
            and any(
                "creativecommons.org/licenses/" in licence.get("URL", "") for licence in licences
            )
        ):
            try:
                import re

                if not re.fullmatch(r"PMC\d+", pmcid):
                    raise ValueError("Invalid OA identifier.")
                raw = get(
                    "https://www.ebi.ac.uk/europepmc/webservices/rest/" + pmcid + "/fullTextXML"
                )
                attach_xml(sources, raw, doi)
                write(output / (key + "-licensed.xml"), raw)
            except Exception as exc:
                observation["errors"].append(
                    {"stage": "licensed_fulltext", "type": type(exc).__name__}
                )
        observation["bibliographic_metadata"] = bool(entry.get("crossref"))
        observation["licensed_fulltext"] = bool(entry.get("xml"))
        attempts.append(observation)
        print(
            f"First20 source assistance {len(attempts)}/{len(dois)}; metadata={observation['bibliographic_metadata']}, licensed text={observation['licensed_fulltext']}; no reviews.",
            flush=True,
        )
    write(output / "sources.json", json.dumps(sources, sort_keys=True, indent=2).encode())
    write(output / "attempts.json", json.dumps(attempts, sort_keys=True, indent=2).encode())
    print(
        "Evidence assistance complete; unknown/access failures remain unresolved, no decisions created."
    )


def prepare(output, science_root, evidence_directory=None):
    rows = original_pilot()
    sources = cached_sources()
    if evidence_directory:
        if not evidence_directory.resolve().is_relative_to(LOCAL):
            raise ValueError("Evidence must be in ignored local storage.")
        incoming = json.loads((evidence_directory / "sources.json").read_text())
        allowed = {normalize_doi(r["source_record"].get("DOI")) for r in rows[:20]}
        if (
            set(incoming) - allowed
        ):  # Cache may contain pre-existing first-ten sources, which are a subset of first20.
            raise ValueError("Evidence includes a source outside the first20.")
        sources.update(incoming)
    references = load_references(science_root)
    records = []
    articles = {}
    for row in rows:
        doi = normalize_doi(row["source_record"].get("DOI"))
        source = sources.get(doi, {})
        identity = row["identity"]
        canonical = identity.get("canonical_id")
        system = identity.get("chemical_system")
        member = {
            "in_benchmark": canonical in references.benchmark if canonical else None,
            "roles": [role for role, ids in references.roles.items() if canonical in ids]
            if canonical
            else [],
            "familiar_fitting_system": system in references.fitting_systems if system else None,
            "familiar_benchmark_system": system in set(references.systems.values())
            if system
            else None,
        }
        message = source.get("crossref", {})
        date = date_parts(message)
        public = {
            "doi": doi,
            "doi_url": "https://doi.org/" + urllib.parse.quote(doi, safe="/") if doi else None,
            "publication_date": list(date) if date else None,
            "publication_date_basis": "Source-article bibliographic date, not original measurement date."
            if date
            else "Unavailable",
            "title": (message.get("title") or [None])[0],
            "licence_metadata": [licence.get("URL") for licence in message.get("license", [])],
            "access_status": "licensed_cached"
            if source.get("xml")
            else "metadata_only_or_unresolved",
            "access_qualification": "No cached licensed text is not proof of a paywall or failed experiment. Human access adjudication remains pending.",
            "locations": [],
            "cited_measurement_leads": [],
        }
        if source.get("xml"):
            article = ET.fromstring(source["xml"])
            public["locations"] = sentence_locations(article, row["source_record"].get("Text"))
            for ref in article.findall(".//ref-list/ref"):
                cited = [
                    normalize_doi(n.text) for n in ref.findall('.//pub-id[@pub-id-type="doi"]')
                ]
                for cited_doi in cited:
                    if cited_doi:
                        public["cited_measurement_leads"].append(
                            {
                                "reference_id": ref.get("id"),
                                "doi": cited_doi,
                                "qualification": "Article reference lead only; not verified as the original measurement.",
                            }
                        )
            if row["pilot_order"] < 20:
                key = source_key(doi)
                plain = " ".join("".join(article.itertext()).split())
                articles[key] = {
                    "doi": doi,
                    "text": plain,
                    "xml_sha256": source["xml_sha256"],
                    "licence": source["licences"],
                    "text_sha256": hashlib.sha256(plain.encode()).hexdigest(),
                }
                public["cached_article_id"] = key
        record = {
            "record_id": digest(
                {
                    "pilot_sha256": POLICY["pilot_sha256"],
                    "order": row["pilot_order"],
                    "source_row_index": row["source_row_index"],
                }
            ),
            "pilot_order": row["pilot_order"],
            "source_row_index": row["source_row_index"],
            "pilot_row": row,
            "membership": member,
            "source": public,
            "duplicate_associations": [],
        }
        records.append(record)
    for record in records:
        row = record["pilot_row"]
        canonical = row["identity"].get("canonical_id")
        doi = record["source"]["doi"]
        value = row["source_record"].get("Value")
        for other in records:
            if other["record_id"] == record["record_id"]:
                continue
            same_formula = bool(
                canonical and canonical == other["pilot_row"]["identity"].get("canonical_id")
            )
            same_tuple = bool(
                same_formula
                and doi
                and doi == other["source"]["doi"]
                and value == other["pilot_row"]["source_record"].get("Value")
            )
            if same_formula:
                record["duplicate_associations"].append(
                    {
                        "record_id": other["record_id"],
                        "pilot_order": other["pilot_order"],
                        "same_canonical_composition": True,
                        "same_source_and_value": same_tuple,
                        "qualification": "Potential association, not proof of duplicate measurement; raw records remain separate.",
                    }
                )
    private_directory(output)
    payload = {
        "contract": "anisometric-curation-input-v1",
        "policy": POLICY,
        "pilot_sha256": POLICY["pilot_sha256"],
        "records": records,
        "articles": articles,
        "reference_identity_hashes": references.source_hashes,
        "reference_roles": {role: sorted(ids) for role, ids in references.roles.items()},
        "fitting_systems": sorted(references.fitting_systems),
        "benchmark_systems": sorted(set(references.systems.values())),
    }
    write(
        output / "prepared.json",
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False).encode(),
    )
    write(
        output / "preparation_receipt.json",
        json.dumps(
            {
                "prepared_sha256": hashlib.sha256(
                    (output / "prepared.json").read_bytes()
                ).hexdigest(),
                "original_pilot_sha256": POLICY["pilot_sha256"],
                "records": len(records),
                "reviewable_records": 20,
                "licensed_articles": len(articles),
                "human_reviews": 0,
                "independent_confirmations": 0,
                "policy_sha256": hashlib.sha256(
                    (Path(__file__).parent / "policy.json").read_bytes()
                ).hexdigest(),
            },
            indent=2,
        ).encode(),
    )
    print(
        f"Prepared original100 / first20 review queue; {len(articles)} licensed cached source articles; zero decisions or confirmations. Private output only."
    )


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    collect_parser = sub.add_parser("collect")
    collect_parser.add_argument("--online", action="store_true", required=True)
    collect_parser.add_argument("--output", type=Path, required=True)
    prep = sub.add_parser("prepare")
    prep.add_argument("--output", type=Path, required=True)
    prep.add_argument("--science-root", type=Path, required=True)
    prep.add_argument("--evidence", type=Path)
    args = parser.parse_args()
    if args.command == "collect":
        collect(args.output)
    else:
        prepare(args.output, args.science_root, args.evidence)
