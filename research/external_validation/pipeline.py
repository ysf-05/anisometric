"""Offline identity/provenance feasibility only. Never load or invoke a predictive model."""

import argparse
import csv
import hashlib
import json
import math
import random
import re
import subprocess
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from pathlib import Path, PurePosixPath

import pandas as pd
from bandgap_engine.formulas import validate_formula
from bandgap_engine.schemas import BANDGAP, RequestError

from bandgap_atlas.chemistry import canonicalise

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "results/milestone8e1a/local"
PLAN = json.loads((Path(__file__).parent / "audit_plan.json").read_text())
MEMBER = "Bandpgap_database_v2/Bandgap.json"
SOURCE_SHA = "47c58e1e818b8935b40511672a7bb69af7c360452211ec657d86b97e7e94a639"
DOI = re.compile(r'10\.\d{4,9}/[^\s<>"\x00-\x1f]+', re.I)
COMPUTED = re.compile(
    r"\b(?:DFT|density.functional|first.principles|calculated|computed|computational|GGA|HSE|PBE|theoretical)\b",
    re.I,
)
QUOTED = re.compile(r"\b(?:reported|literature|previously|known|cited|reference)\b|\[\d+\]", re.I)
MEASUREMENT = re.compile(
    r"\b(?:measur\w*|absorption|reflectance|UV.vis|spectroscop\w*|photoluminescen\w*|Tauc)\b", re.I
)
FORMS = {
    "thin_film": r"\bthin[ -]?films?\b",
    "nanostructure": r"\b(?:nano\w*|quantum[ -]?dots?)\b",
    "powder": r"\bpowders?\b",
    "bulk": r"\bbulk\b",
    "single_crystal": r"\bsingle[ -]?crystal\w*\b",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def private_path(path):
    if not path.resolve().is_relative_to(LOCAL):
        raise ValueError("Record-level results must remain under ignored feasibility local/.")
    return path


def summary_path(path):
    if (
        not path.resolve().is_relative_to(ROOT / "results/milestone8e1a")
        or path.suffix != ".json"
        or path.exists()
    ):
        raise ValueError(
            "Use a new JSON receipt under feasibility results; never overwrite sources or historical evidence."
        )
    return path


def normalize_doi(value):
    if not isinstance(value, str):
        return None
    cleaned = re.sub(
        r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", value.strip(), flags=re.I
    ).lower()
    return cleaned if len(cleaned) <= 500 and DOI.fullmatch(cleaned) else None


def read_records(path, *, expected_sha=SOURCE_SHA):
    if sha(path) != expected_sha:
        raise ValueError("Source archive hash differs from the inspected, permitted version.")
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        if len(infos) > 20 or sum(i.file_size for i in infos) > 160_000_000:
            raise ValueError("Archive workload bound exceeded.")
        for item in infos:
            part = PurePosixPath(item.filename)
            if (
                part.is_absolute()
                or ".." in part.parts
                or (item.external_attr >> 16) & 0o170000 == 0o120000
            ):
                raise ValueError("Unsafe archive member.")
        candidates = [item for item in infos if item.filename == MEMBER]
        if len(candidates) != 1 or candidates[0].file_size > 70_000_000:
            raise ValueError("Expected one bounded original JSON member.")
        raw = archive.read(candidates[0])
    rows = json.loads(raw)
    if not isinstance(rows, list) or not 1 <= len(rows) <= 150_000:
        raise ValueError("Unexpected source record array.")
    return rows, hashlib.sha256(raw).hexdigest()


@dataclass
class References:
    systems: dict
    roles: dict
    fitting_systems: set
    source_hashes: dict
    source_rows: int

    @property
    def benchmark(self):
        return set(self.systems)


def load_references(science_root):
    metadata_path = science_root / "data/processed/audited_compositions.csv"
    roles_path = science_root / "results/baselines/local/active_roles.csv"
    audit = json.loads((ROOT / "results/manifests/audit.json").read_text())
    frozen = json.loads((ROOT / "results/baselines/manifest.json").read_text())
    if (
        sha(metadata_path) != audit["output_sha256"]["data/processed/audited_compositions.csv"]
        or sha(roles_path) != frozen["active_roles_sha256"]
    ):
        raise ValueError("Original identity/split checksum mismatch; no reconstruction is allowed.")
    # Select identity columns only. No targets, protected outcomes, features or model state.
    metadata = pd.read_csv(
        metadata_path,
        usecols=["sample_id", "original_formula", "canonical_id", "chemical_system"],
        keep_default_na=False,
    )
    roles = pd.read_csv(
        roles_path,
        usecols=["sample_id", "canonical_id", "chemical_system", "regime", "role"],
        keep_default_na=False,
    )
    primary = roles[roles.regime == "chemical_system"]
    if (
        len(primary) != len(metadata)
        or set(primary.sample_id) != set(metadata.sample_id)
        or primary.sample_id.duplicated().any()
    ):
        raise ValueError("Primary original role population is incomplete.")
    systems = {}
    for row in metadata.itertuples():
        identity = canonicalise(row.original_formula)
        if (
            identity["canonical_id"] != row.canonical_id
            or identity["chemical_system"] != row.chemical_system
        ):
            raise ValueError("Original identity differs from frozen Python policy.")
        systems[row.canonical_id] = row.chemical_system
    role_sets = {
        role: set(primary.loc[primary.role == role, "canonical_id"])
        for role in ["train", "development", "calibration", "test"]
    }
    if set.union(*role_sets.values()) != set(systems) or sum(map(len, role_sets.values())) != len(
        systems
    ):
        raise ValueError("Reference roles are incomplete or leak equivalent compositions.")
    fitting_systems = {systems[key] for key in role_sets["train"]}
    return References(
        systems,
        role_sets,
        fitting_systems,
        {"audited_identity_file": sha(metadata_path), "primary_roles_file": sha(roles_path)},
        len(metadata),
    )


def validated(value):
    try:
        return validate_formula(value, BANDGAP)
    except RequestError:
        return None


def source_identity(record):
    name = record.get("Name")
    original = validated(name)
    supplied, formula = record.get("Composition"), None
    normalized = None
    if isinstance(supplied, dict) and 1 <= len(supplied) <= 118:
        if all(
            isinstance(k, str) and type(v) in (int, float) and math.isfinite(v) and v > 0
            for k, v in supplied.items()
        ):
            # Serialize supplied elemental counts only; never infer counts from a name.
            def decimal(value):
                text = format(Decimal(str(value)), "f")
                return text

            formula = "".join(key + decimal(value) for key, value in sorted(supplied.items()))
            normalized = validated(formula)
    conflict = (
        original is not None
        and normalized is not None
        and original["canonical_id"] != normalized["canonical_id"]
    )
    selected = None if conflict else original or normalized
    return {
        "original_name_valid": original is not None,
        "supplied_composition_valid": normalized is not None,
        "name_composition_conflict": conflict,
        "formula_origin": "original_name"
        if selected is original and original
        else "source_normalized_counts"
        if selected
        else None,
        "identity_formula": name.strip()
        if selected is original and original
        else formula
        if selected
        else None,
        "canonical_id": selected["canonical_id"] if selected else None,
        "chemical_system": selected["chemical_system"] if selected else None,
        "normalization_qualification": "Source-supplied Composition is a provisional upstream interpretation, not independent confirmation of original text; conflicts are unresolved.",
    }


def scalar_gap(record):
    values = record.get("Value")
    if (
        not isinstance(values, list)
        or len(values) != 1
        or record.get("Unit") not in {"eV", "ElectronVolt^(1.0)"}
    ):
        return None
    value = values[0]
    return float(value) if type(value) in (int, float) and math.isfinite(value) else None


def source_schema_candidate(record, identity):
    """Conservative index upper bound only; no experimental/temporal certification."""
    value = scalar_gap(record)
    return bool(
        identity["canonical_id"]
        and identity["original_name_valid"]
        and value is not None
        and value > 0
        and normalize_doi(record.get("DOI"))
        and normalize_doi(record.get("DOI")) != "10.1021/acs.jpclett.8b00124"
        and record.get("BandgapDB") is not True
    )


def text_flags(record):
    text = record.get("Text") if isinstance(record.get("Text"), str) else ""
    return {
        "calculation_cue": bool(COMPUTED.search(text)),
        "quotation_cue": bool(QUOTED.search(text)),
        "measurement_cue": bool(MEASUREMENT.search(text)),
        "sample_form_cues": [
            name for name, pattern in FORMS.items() if re.search(pattern, text, re.I)
        ],
        "phase_cue": bool(
            re.search(
                r"\b(?:phase|polymorph|rutile|anatase|wurtzite|zincblende|cubic|tetragonal|orthorhombic|monoclinic)\b",
                text,
                re.I,
            )
        ),
        "qualification": "Lexical triage only; a cue is not proof of measured/calculated/quoted value, method, sample form or phase.",
    }


def identity_group(identity, references):
    canonical = identity["canonical_id"]
    if not canonical:
        return "unresolved"
    if canonical in references.benchmark:
        return "A_known_composition_measurement_independence_unverified"
    if identity["chemical_system"] in references.fitting_systems:
        return "B_unseen_composition_familiar_fitting_system"
    return "C_unseen_composition_unseen_fitting_system"


def review_state(record, identity, flags):
    value = scalar_gap(record)
    if identity["canonical_id"] is None or value is None or value <= 0:
        return (
            "ineligible",
            "Current draft strict primary schema/positive-scalar requirement unmet; retained source row, not a judgement of material existence.",
        )
    if normalize_doi(record.get("DOI")) == "10.1021/acs.jpclett.8b00124":
        return (
            "ineligible",
            "Direct Zhuo collection attribution cannot establish an independent new measurement.",
        )
    if (
        record.get("BandgapDB") is True
        or not normalize_doi(record.get("DOI"))
        or not record.get("Text")
    ):
        return (
            "requires_human_verification",
            "Primary measurement source/context must be recovered; legacy compilation is not itself new measurement evidence.",
        )
    if (
        flags["calculation_cue"]
        or flags["quotation_cue"]
        or any(
            name in flags["sample_form_cues"] for name in ["thin_film", "nanostructure", "powder"]
        )
    ):
        return (
            "requires_human_verification",
            "Ambiguous extraction/measurement/quotation/sample-form context; no automated definitive classification.",
        )
    return (
        "provisionally_eligible",
        "Index/schema candidate only; original experimental source, provenance/date, method, bulk/phase and independence require researcher verification.",
    )


def nearest_diagnostics(unique, references):
    by_system = defaultdict(list)
    for canonical, system in references.systems.items():
        by_system[system].append(
            {
                key: Fraction(value)
                for key, value in (piece.split(":") for piece in canonical.split("|"))
            }
        )
    bins, private = Counter(), {}
    for canonical, system in unique.items():
        if canonical in references.benchmark:
            continue
        parts = {
            key: Fraction(value)
            for key, value in (piece.split(":") for piece in canonical.split("|"))
        }
        distances = [
            sum(abs(parts[key] - reference[key]) for key in parts) / 2
            for reference in by_system.get(system, [])
        ]
        if not distances:
            bins["no_same_benchmark_system"] += 1
            continue
        distance = min(distances)
        label = (
            "le_0.001"
            if distance <= Fraction(1, 1000)
            else "0.001_to_0.01"
            if distance <= Fraction(1, 100)
            else "0.01_to_0.05"
            if distance <= Fraction(1, 20)
            else "gt_0.05"
        )
        bins[label] += 1
        private[canonical] = str(distance)
    return dict(bins), private


def identity_summary(identities, references):
    valid = [row for row in identities if row["canonical_id"]]
    unique = {row["canonical_id"]: row["chemical_system"] for row in valid}
    ids, systems = set(unique), set(unique.values())
    unseen = ids - references.benchmark
    return {
        "records": len(identities),
        "valid_identity_records": len(valid),
        "unique_canonical_compositions": len(ids),
        "unique_chemical_systems": len(systems),
        "duplicate_composition_rows_beyond_first": len(valid) - len(ids),
        "benchmark_overlapping_compositions": len(ids & references.benchmark),
        "benchmark_unseen_compositions": len(unseen),
        "benchmark_unseen_systems": len(systems - set(references.systems.values())),
        "overlap_by_original_primary_role": {
            role: len(ids & group) for role, group in references.roles.items()
        },
        "B_unseen_compositions_familiar_fitting_systems": sum(
            unique[key] in references.fitting_systems for key in unseen
        ),
        "C_unseen_compositions_unseen_fitting_systems": sum(
            unique[key] not in references.fitting_systems for key in unseen
        ),
        "unseen_composition_chemical_systems": len({unique[key] for key in unseen}),
        "unseen_compositions_in_familiar_benchmark_systems": sum(
            unique[key] in set(references.systems.values()) for key in unseen
        ),
        "unseen_compositions_in_unseen_benchmark_systems": sum(
            unique[key] not in set(references.systems.values()) for key in unseen
        ),
    }


def source_diversity(records, identities, references):
    all_dois, nonlegacy, candidate_sources = set(), set(), defaultdict(set)
    for record, identity in zip(records, identities, strict=True):
        if not isinstance(record, dict):
            continue
        doi = normalize_doi(record.get("DOI"))
        if not doi:
            continue
        all_dois.add(doi)
        if record.get("BandgapDB") is not True:
            nonlegacy.add(doi)
        if (
            source_schema_candidate(record, identity)
            and identity["canonical_id"] not in references.benchmark
        ):
            candidate_sources[doi].add(identity["canonical_id"])
    population = set().union(*candidate_sources.values()) if candidate_sources else set()
    largest = max(map(len, candidate_sources.values()), default=0)
    ch_free = {
        canonical
        for canonical in population
        if not {"C", "H"} & {piece.split(":")[0] for piece in canonical.split("|")}
    }
    ch_systems = {
        "-".join(piece.split(":")[0] for piece in canonical.split("|")) for canonical in ch_free
    }
    return {
        "all_syntax_valid_source_dois": len(all_dois),
        "nonlegacy_source_dois": len(nonlegacy),
        "original_name_schema_unseen_source_dois": len(candidate_sources),
        "largest_source_article_schema_unseen_compositions": largest,
        "schema_unseen_carbon_hydrogen_free_compositions": len(ch_free),
        "schema_unseen_carbon_hydrogen_free_systems": len(ch_systems),
        "schema_unseen_carbon_hydrogen_free_B": sum(
            "-".join(piece.split(":")[0] for piece in canonical.split("|"))
            in references.fitting_systems
            for canonical in ch_free
        ),
        "schema_unseen_carbon_hydrogen_free_C": sum(
            "-".join(piece.split(":")[0] for piece in canonical.split("|"))
            not in references.fitting_systems
            for canonical in ch_free
        ),
        "chemical_proxy_qualification": "C/H-free is only an elemental curation proxy, not verified inorganic/bulk/experimental status; it omits real inorganic carbides/hydrides/hydroxides and does not change identity eligibility.",
        "largest_source_article_fraction_of_schema_unseen_compositions": largest / len(population)
        if population
        else None,
        "qualification": "Source-article DOI associations only, not verified original measurement publications or independent experiments.",
    }


def sample_positions(size, pilot_size=None, seed=None):
    count = PLAN["pilot_size"] if pilot_size is None else pilot_size
    if type(size) is not int or size < 1 or type(count) is not int or not 1 <= count <= 100:
        raise ValueError("Pilot bounds require positive population and1–100 records.")
    return random.Random(PLAN["seed"] if seed is None else seed).sample(
        range(size), min(size, count)
    )


def safe_csv_cell(value):
    text = "" if value is None else str(value)
    return (
        "'" + text
        if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r", "\n"))
        else text
    )


def audit(archive, science_root, local_output, summary_output):
    private_path(local_output)
    summary_path(summary_output)
    private_path(archive)
    if local_output.exists():
        raise ValueError(
            "Refusing to overwrite an existing audit. Choose a new ignored local directory."
        )
    records, member_sha = read_records(archive)
    references = load_references(science_root)
    positions = sample_positions(len(records))
    identities, malformed, counts, fingerprint = [], 0, Counter(), Counter()
    for record in records:
        if not isinstance(record, dict):
            malformed += 1
            record = {}
        identity = source_identity(record)
        identities.append(identity)
        for key in [
            "original_name_valid",
            "supplied_composition_valid",
            "name_composition_conflict",
        ]:
            counts[key] += identity[key]
        counts["source_normalized_counts_used"] += (
            identity["formula_origin"] == "source_normalized_counts"
        )
        counts["source_DOI_syntax_valid"] += normalize_doi(record.get("DOI")) is not None
        counts["source_text_present"] += bool(record.get("Text"))
        counts["temperature_value_present"] += record.get("Temperature_value") is not None
        counts["scalar_eV_value_present"] += scalar_gap(record) is not None
        counts["positive_scalar_eV_value_present"] += (
            scalar_gap(record) is not None and scalar_gap(record) > 0
        )
        counts["legacy_BandgapDB_flag"] += record.get("BandgapDB") is True
        key = (
            normalize_doi(record.get("DOI")),
            identity["canonical_id"],
            json.dumps(record.get("Value"), sort_keys=True),
        )
        if key[0] and key[1]:
            fingerprint[key] += 1
    summary = identity_summary(identities, references)
    extracted = [
        identity
        for record, identity in zip(records, identities, strict=True)
        if isinstance(record, dict) and record.get("BandgapDB") is not True
    ]
    unique = {
        row["canonical_id"]: row["chemical_system"] for row in identities if row["canonical_id"]
    }
    original_name_candidates = [
        identity
        for record, identity in zip(records, identities, strict=True)
        if isinstance(record, dict) and source_schema_candidate(record, identity)
    ]
    near, near_private = nearest_diagnostics(unique, references)
    pilot = []
    for order, index in enumerate(positions):
        record = records[index] if isinstance(records[index], dict) else {}
        identity, flags = identities[index], text_flags(record)
        state, reason = review_state(record, identity, flags)
        pilot.append(
            {
                "pilot_order": order,
                "source_row_index": index,
                "source_id": "dong_cole_2022_v1",
                "source_record": record,
                "identity": identity,
                "lexical_flags": flags,
                "identity_cohort_only": identity_group(identity, references),
                "review_status": state,
                "triage_reason": reason,
                "measurement_verification": "not_human_verified",
                "source_publication_date": None,
                "original_measurement_date": None,
                "original_measurement_DOI": None,
                "independent_new_measurement": "unknown",
                "temporal_independence": "unknown",
                "measurement_method": None,
                "verified_phase": None,
                "verified_sample_form": None,
                "verified_pressure": None,
                "reviewer": None,
                "review_date": None,
                "source_locator": None,
                "rights_decision": None,
            }
        )
    local_output.mkdir(parents=True)
    with (local_output / "identity_index.jsonl").open("w") as handle:
        for index, identity in enumerate(identities):
            handle.write(json.dumps({"source_row_index": index, **identity}, sort_keys=True) + "\n")
    (local_output / "pilot_researcher_review.json").write_text(
        json.dumps(pilot, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )
    columns = [
        "pilot_order",
        "source_row_index",
        "original_name",
        "identity_formula",
        "formula_origin",
        "canonical_id",
        "chemical_system",
        "source_DOI",
        "source_text",
        "source_value",
        "unit",
        "identity_cohort_only",
        "review_status",
        "triage_reason",
        "calculation_cue",
        "quotation_cue",
        "measurement_cue",
        "sample_form_cues",
        "measurement_verification",
        "source_publication_date",
        "original_measurement_date",
        "original_measurement_DOI",
        "measurement_method",
        "verified_phase",
        "verified_sample_form",
        "verified_pressure",
        "reviewer",
        "review_date",
        "source_locator",
        "rights_decision",
    ]
    with (local_output / "pilot_researcher_review.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in pilot:
            source = row["source_record"]
            values = (
                {key: row.get(key) for key in columns}
                | row["lexical_flags"]
                | row["identity"]
                | {
                    "original_name": source.get("Name"),
                    "source_DOI": source.get("DOI"),
                    "source_text": source.get("Text"),
                    "source_value": json.dumps(source.get("Value")),
                    "unit": source.get("Unit"),
                }
            )
            writer.writerow({key: safe_csv_cell(values.get(key)) for key in columns})
    (local_output / "near_duplicate_distances.json").write_text(
        json.dumps(near_private, indent=2, sort_keys=True) + "\n"
    )
    pilot_ids = [row["identity"] for row in pilot]
    result = {
        "passed": True,
        "kind": "identity_and_provenance_feasibility_not_predictive_evaluation",
        "source_id": "dong_cole_2022_v1",
        "source_version_doi": "10.6084/m9.figshare.14079863.v1",
        "archive_sha256": sha(archive),
        "original_json_member_sha256": member_sha,
        "source_order_preserved": True,
        "malformed_records": malformed,
        "identity": summary,
        "non_legacy_extraction_subset_identity": identity_summary(extracted, references),
        "schema_presence_counts_not_verified_measurements": dict(counts),
        "source_article_diversity_not_measurement_independence": source_diversity(
            records, identities, references
        ),
        "original_name_positive_scalar_doi_nonlegacy_schema_upper_bound": identity_summary(
            original_name_candidates, references
        ),
        "potential_repeated_source_composition_value_rows": sum(
            max(0, n - 1) for n in fingerprint.values()
        ),
        "near_duplicate_diagnostics_unseen_compositions_only": near,
        "near_duplicate_policy": PLAN["near_duplicate"],
        "reference": {
            "source_rows": references.source_rows,
            "canonical_compositions": len(references.benchmark),
            "chemical_systems": len(set(references.systems.values())),
            "primary_role_compositions": {k: len(v) for k, v in references.roles.items()},
            "fitting_chemical_systems": len(references.fitting_systems),
            "identity_file_sha256": references.source_hashes,
        },
        "pilot": {
            "size": len(pilot),
            "seed": PLAN["seed"],
            "sampling": PLAN["pilot_sampling"],
            "position_sequence_sha256": hashlib.sha256(json.dumps(positions).encode()).hexdigest(),
            "identity": identity_summary(pilot_ids, references),
            "source_DOIs": len(
                {normalize_doi(r["source_record"].get("DOI")) for r in pilot} - {None}
            ),
            "status_counts": dict(Counter(row["review_status"] for row in pilot)),
            "human_confirmed_measurements": 0,
            "calculation_cue_records": sum(r["lexical_flags"]["calculation_cue"] for r in pilot),
            "quotation_cue_records": sum(r["lexical_flags"]["quotation_cue"] for r in pilot),
            "measurement_cue_records": sum(r["lexical_flags"]["measurement_cue"] for r in pilot),
            "sample_form_cue_records": sum(
                bool(r["lexical_flags"]["sample_form_cues"]) for r in pilot
            ),
            "phase_cue_records": sum(r["lexical_flags"]["phase_cue"] for r in pilot),
            "temperature_value_records": sum(
                r["source_record"].get("Temperature_value") is not None for r in pilot
            ),
            "qualifications": "Uniform source-record pilot, not a sample of unique unseen compositions; lexical indicators do not verify measurement type. No temporal or original-measurement verification rate is established without original sources and human review.",
        },
        "all_record_level_outputs_ignored": True,
        "private_output_hashes": {p.name: sha(p) for p in local_output.iterdir()},
        "audit_plan_sha256": sha(Path(__file__).parent / "audit_plan.json"),
        "code_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "no_predictions_models_labels_from_original_benchmark_or_outcome_metrics_loaded": True,
        "eligibility_qualification": "Counts are identity/schema candidates, not confirmed external measurements or eligible cohort estimates. Supplied-normalization-only rows remain provisional. New publication/DOI dates are not original measurement dates. A/B/C are identity strata, not independence certification.",
    }
    summary_output.parent.mkdir(parents=True, exist_ok=True)
    summary_output.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(
        f"Identity-only audit: {len(records)} source records; {summary['unique_canonical_compositions']} provisional canonical compositions; {summary['benchmark_unseen_compositions']} benchmark-unseen; {len(pilot)} seeded pilot records. No model invoked."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=LOCAL / "dong_cole_v1.zip")
    parser.add_argument("--science-root", type=Path, required=True)
    parser.add_argument("--local-output", type=Path, required=True)
    parser.add_argument("--summary-output", type=Path, required=True)
    args = parser.parse_args()
    audit(args.archive, args.science_root, args.local_output, args.summary_output)
