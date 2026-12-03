"""Clearly synthetic curation inputs; never used as a fallback for real pilot data."""

from copy import deepcopy

from research.curation.store import POLICY, defaults, digest


def prepared():
    rows = []
    for order in range(100):
        rows.append(
            {
                "record_id": digest(
                    {
                        "pilot_sha256": POLICY["pilot_sha256"],
                        "order": order,
                        "source_row_index": order + 1000,
                    }
                ),
                "pilot_order": order,
                "source_row_index": order + 1000,
                "pilot_row": {
                    "source_record": {
                        "Name": "SYNTHETIC TEST ONLY",
                        "Composition": "NaCl",
                        "Value": [2.0],
                        "Unit": "eV",
                        "DOI": "10.1234/synthetic-test",
                        "Text": "<img src=x onerror=alert(1)> synthetic text only",
                        "Confidence": 0.5,
                        "Notes": "SYNTHETIC EXTRACTION NOTES",
                    },
                    "identity": {"identity_formula": "NaCl"},
                    "lexical_flags": ["SYNTHETIC"],
                    "triage_reason": "Unreviewed synthetic test fixture",
                },
                "membership": {
                    "in_benchmark": False,
                    "roles": [],
                    "familiar_fitting_system": False,
                },
                "source": {
                    "doi": "10.1234/synthetic-test",
                    "publication_date": [2020, 1, 1],
                    "publication_date_basis": "Synthetic article date, not measurement proof",
                    "title": "SYNTHETIC TEST ONLY",
                    "access_status": "metadata_only_or_unresolved",
                    "licence_metadata": [],
                    "locations": [],
                    "cited_measurement_leads": [],
                },
                "duplicate_associations": [],
            }
        )
    rows[0]["duplicate_associations"] = [
        {
            "record_id": rows[1]["record_id"],
            "pilot_order": 1,
            "same_canonical_composition": True,
            "same_source_and_value": False,
            "qualification": "Not proof of a duplicate",
        }
    ]
    return {
        "contract": "anisometric-curation-input-v1",
        "pilot_sha256": POLICY["pilot_sha256"],
        "policy": deepcopy(POLICY),
        "records": rows,
        "articles": {},
        "reference_roles": {},
        "fitting_systems": [],
        "benchmark_systems": [],
    }


def human_data(decision="uncertain"):
    return defaults() | {
        "reviewer": "SYNTHETIC TEST ROLE",
        "decision": decision,
        "reason": "Synthetic test reason",
        "source_locations": "Synthetic section only",
    }


def eligible_data():
    return human_data("eligible") | {
        "criteria": {key: "yes" for key in POLICY["criteria"]},
        "duplicate_status": "distinct",
        "verified_formula": "NaCl",
        "verified_value": "2",
        "verified_units": "eV",
        "original_measurement_doi": "10.1234/synthetic-test",
        "first_reported_date": "2020",
        "effort_complete": True,
    }
