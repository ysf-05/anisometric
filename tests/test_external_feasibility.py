"""Synthetic identity/provenance fixtures only; no external evaluation or model call."""

import ast
import hashlib
import importlib.util
import io
import json
import sys
import zipfile
from pathlib import Path

import pytest

MODULES = Path(__file__).resolve().parents[1] / "research/external_validation"
sys.path.insert(0, str(MODULES))


def module(name):
    spec = importlib.util.spec_from_file_location("external_test_" + name, MODULES / (name + ".py"))
    value = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = value
    spec.loader.exec_module(value)
    return value


audit, network, acquire, provenance = (
    module(name) for name in ["pipeline", "network", "acquire", "provenance_probe"]
)


def identity(formula):
    return audit.source_identity({"Name": formula})


@pytest.fixture
def references():
    rows = [identity(value) for value in ["NaCl", "ZnO", "GaAs", "SiC"]]
    systems = {row["canonical_id"]: row["chemical_system"] for row in rows}
    roles = {
        role: {row["canonical_id"]}
        for role, row in zip(["train", "development", "calibration", "test"], rows, strict=True)
    }
    return audit.References(systems, roles, {"Cl-Na"}, {}, 4)


def test_seeded_pilot_uses_original_positions_without_values_or_replacement():
    assert audit.sample_positions(1000) == audit.sample_positions(1000)
    assert audit.sample_positions(1000, seed=8) != audit.sample_positions(1000, seed=9)
    assert len(set(audit.sample_positions(1000))) == 100
    assert sorted(audit.sample_positions(4)) == [0, 1, 2, 3]
    with pytest.raises(ValueError):
        audit.sample_positions(0)
    with pytest.raises(ValueError):
        audit.sample_positions(1000, pilot_size=101)


def test_source_formula_aliases_zero_variables_and_upstream_normalization():
    assert identity("NaCl")["canonical_id"] == identity("Na2Cl2")["canonical_id"]
    assert identity("Na0Cl")["canonical_id"] is None
    assert identity("Na1-xClx")["canonical_id"] is None
    row = audit.source_identity({"Name": "named oxide", "Composition": {"Fe": 2, "O": 3}})
    assert row["formula_origin"] == "source_normalized_counts" and not row["original_name_valid"]
    assert row["canonical_id"] == identity("Fe2O3")["canonical_id"]
    assert "provisional" in row["normalization_qualification"]


def test_conflicting_name_and_supplied_counts_are_not_silently_selected():
    row = audit.source_identity({"Name": "NaCl", "Composition": {"K": 1, "Cl": 1}})
    assert row["name_composition_conflict"] and row["canonical_id"] is None


def test_supplied_decimal_counts_preserve_digits_without_rounding_or_tiny_dopant_removal():
    row = audit.source_identity(
        {"Name": "not a formula", "Composition": {"Na": 0.0000001, "Cl": 1}}
    )
    assert row["identity_formula"] == "Cl1Na0.0000001"
    assert row["canonical_id"] == identity("Na0.0000001Cl")["canonical_id"]
    tiny = audit.source_identity({"Name": "not a formula", "Composition": {"Na": 1e-15, "Cl": 1}})
    assert tiny["canonical_id"] is None
    assert (
        audit.source_identity({"Name": "invalid", "Composition": {"Na": True, "Cl": 1}})[
            "canonical_id"
        ]
        is None
    )


@pytest.mark.parametrize("unit", ["eV", "ElectronVolt^(1.0)"])
def test_source_actual_ev_unit_is_supported_without_invented_range_midpoint(unit):
    assert audit.scalar_gap({"Value": [2.0], "Unit": unit}) == 2.0
    assert audit.scalar_gap({"Value": [1.0, 3.0], "Unit": unit}) is None
    assert audit.scalar_gap({"Value": [float("nan")], "Unit": unit}) is None
    assert audit.scalar_gap({"Value": [True], "Unit": unit}) is None
    assert audit.scalar_gap({"Value": ["2.0"], "Unit": unit}) is None
    assert audit.scalar_gap({"Value": [2.0], "Unit": "unknown"}) is None


def test_benchmark_and_fitting_system_independence_are_separate(references):
    rows = [identity(s) for s in ["NaCl", "Na2Cl2", "NaCl2", "ZnO2", "MgO"]]
    summary = audit.identity_summary(rows, references)
    assert summary["valid_identity_records"] == 5 and summary["unique_canonical_compositions"] == 4
    assert (
        summary["benchmark_overlapping_compositions"] == 1
        and summary["benchmark_unseen_compositions"] == 3
    )
    assert summary["duplicate_composition_rows_beyond_first"] == 1
    assert summary["B_unseen_compositions_familiar_fitting_systems"] == 1
    assert summary["C_unseen_compositions_unseen_fitting_systems"] == 2
    assert summary["unseen_compositions_in_familiar_benchmark_systems"] == 2
    assert audit.identity_group(rows[3], references).startswith("C_")


def test_near_duplicate_fraction_diagnostics_do_not_merge_or_change_eligibility(references):
    rows = [identity(s) for s in ["Na1.0001Cl", "Na1.01Cl", "Na1.1Cl", "Na3Cl", "MgO"]]
    before = [row.copy() for row in rows]
    bins, private = audit.nearest_diagnostics(
        {r["canonical_id"]: r["chemical_system"] for r in rows}, references
    )
    assert (
        sum(bins.values()) == 5 and bins["le_0.001"] == 1 and bins["no_same_benchmark_system"] == 1
    )
    assert len(private) == 4 and rows == before


def test_lexical_triage_is_not_experimental_or_human_verification():
    source = {
        "Name": "GaAs",
        "Value": [1.4],
        "Unit": "ElectronVolt^(1.0)",
        "DOI": "10.1234/example",
        "Text": "The absorption edge was measured in a bulk crystal.",
    }
    state, reason = audit.review_state(source, identity("GaAs"), audit.text_flags(source))
    assert state == "provisionally_eligible" and "require researcher verification" in reason
    for text in [
        "The calculated DFT gap was compared with measurement.",
        "The literature reported a gap in [2].",
        "The thin film was measured.",
    ]:
        row = source | {"Text": text}
        assert (
            audit.review_state(row, identity("GaAs"), audit.text_flags(row))[0]
            == "requires_human_verification"
        )
    assert (
        audit.review_state(
            source | {"BandgapDB": True}, identity("GaAs"), audit.text_flags(source)
        )[0]
        == "requires_human_verification"
    )
    assert (
        audit.review_state(
            source | {"DOI": "10.1021/acs.jpclett.8b00124"},
            identity("GaAs"),
            audit.text_flags(source),
        )[0]
        == "ineligible"
    )
    assert "confirmed_eligible" not in {
        audit.review_state(source, identity("GaAs"), audit.text_flags(source))[0]
    }


def test_local_output_boundary_and_historical_receipts_are_protected(tmp_path, monkeypatch):
    monkeypatch.setattr(audit, "ROOT", tmp_path)
    monkeypatch.setattr(audit, "LOCAL", tmp_path / "results/milestone8e1a/local")
    with pytest.raises(ValueError):
        audit.private_path(tmp_path / "research/private.csv")
    receipt = tmp_path / "results/milestone8e1a/new.json"
    receipt.parent.mkdir(parents=True)
    receipt.write_text("{}")
    with pytest.raises(ValueError):
        audit.summary_path(receipt)
    with pytest.raises(ValueError):
        audit.summary_path(tmp_path / "research/manuscript.json")
    assert audit.summary_path(receipt.with_name("another.json"))


def archive(tmp_path, names):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as z:
        for name in names:
            z.writestr(name, json.dumps([{"Name": "GaAs"}]))
    path = tmp_path / "synthetic.zip"
    path.write_bytes(stream.getvalue())
    return path, hashlib.sha256(path.read_bytes()).hexdigest()


def test_bounded_source_archive_keeps_order_and_rejects_hash_or_traversal(tmp_path):
    path, digest = archive(tmp_path, [audit.MEMBER])
    rows, _ = audit.read_records(path, expected_sha=digest)
    assert rows == [{"Name": "GaAs"}]
    with pytest.raises(ValueError):
        audit.read_records(path)
    path, digest = archive(tmp_path, [audit.MEMBER, "../bad.json"])
    with pytest.raises(ValueError):
        audit.read_records(path, expected_sha=digest)


@pytest.mark.parametrize(
    "url",
    [
        "http://api.figshare.com/v2/articles/1",
        "https://127.0.0.1/a",
        "https://evil.example/a",
        "https://api.figshare.com:444/a",
        "https://user:secret@api.figshare.com/a",
        "https://44c1cec316ec56bca76dfd65d2882b20.r2.cloudflarestorage.com/another-file",
    ],
)
def test_fixed_public_network_destinations_reject_unsafe_routes(url):
    with pytest.raises(ValueError):
        network.checked_url(url, resolve=False)


def test_dns_and_request_bounds_fail_closed(monkeypatch):
    monkeypatch.setattr(
        network.socket,
        "getaddrinfo",
        lambda *a, **k: [(None, None, None, None, ("127.0.0.1", 443))],
    )
    with pytest.raises(ValueError):
        network.checked_url("https://api.figshare.com/v2/articles/1")
    with pytest.raises(ValueError):
        network.fetch("https://api.figshare.com/v2/articles/1", limit=100_000_000)


def test_dataset_licence_must_be_explicit_before_binary_acquisition(tmp_path, monkeypatch):
    monkeypatch.setattr(acquire, "LOCAL", tmp_path)
    metadata = {"id": 14079863, "version": 1, "doi": "10.6084/m9.figshare.14079863.v1"}
    landing = b'<script type="application/ld+json">{"@type":"Dataset","license":"unknown"}</script>'
    calls = []

    def get(url):
        calls.append(url)
        return json.dumps(metadata).encode() if len(calls) == 1 else landing

    monkeypatch.setattr(acquire, "fetch", get)
    with pytest.raises(AssertionError):
        acquire.acquire(tmp_path / "records.zip")
    assert len(calls) == 2 and not (tmp_path / "records.zip").exists()


def test_source_dates_ignore_deposit_creation_and_pilot_source_order_is_fixed():
    message = {
        "created": {"date-parts": [[2025, 1, 1]]},
        "published-online": {"date-parts": [[2017, 12, 31]]},
        "published-print": {"date-parts": [[2018, 1]]},
    }
    assert provenance.date_parts(message) == (2017, 12, 31)
    assert provenance.date_parts({"created": message["created"]}) is None
    assert audit.normalize_doi("https://doi.org/10.1234/ABC") == "10.1234/abc"
    assert audit.normalize_doi("not a DOI") is None
    rows = [{"source_record": {"DOI": f"10.1234/{i // 2}"}} for i in range(30)]
    assert provenance.selected_sources(rows) == [f"10.1234/{i}" for i in range(10)]


def test_feasibility_pipeline_contains_no_predictive_or_fit_invocation():
    for file in MODULES.glob("*.py"):
        tree = ast.parse(file.read_text())
        calls = {
            node.func.attr
            for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        }
        assert not calls & {
            "predict",
            "predict_proba",
            "fit",
            "fit_transform",
            "rank",
            "compare",
            "evaluate",
            "calibrate",
        }
        assert "ScientificService(" not in file.read_text() and "Engine(" not in file.read_text()


def test_original_name_schema_upper_bound_does_not_certify_measurement():
    record = {
        "Name": "GaAs",
        "Value": [1.4],
        "Unit": "ElectronVolt^(1.0)",
        "DOI": "10.1234/example",
        "Text": "DFT calculated value.",
    }
    assert audit.source_schema_candidate(record, identity("GaAs"))
    assert (
        audit.review_state(record, identity("GaAs"), audit.text_flags(record))[0]
        == "requires_human_verification"
    )
    supplied = {
        "Name": "named material",
        "Composition": {"Ga": 1, "As": 1},
        "Value": [1.4],
        "Unit": "eV",
        "DOI": "10.1234/example",
    }
    assert not audit.source_schema_candidate(supplied, audit.source_identity(supplied))
    assert not audit.source_schema_candidate(record | {"BandgapDB": True}, identity("GaAs"))


def test_original_reference_loader_uses_identity_columns_and_fails_on_split_hash(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(audit, "ROOT", tmp_path)
    (tmp_path / "results/manifests").mkdir(parents=True)
    (tmp_path / "results/baselines/local").mkdir(parents=True)
    (tmp_path / "data/processed").mkdir(parents=True)
    formulas = ["NaCl", "ZnO", "GaAs", "SiC"]
    meta = tmp_path / "data/processed/audited_compositions.csv"
    roles = tmp_path / "results/baselines/local/active_roles.csv"
    with meta.open("w") as h:
        h.write("sample_id,original_formula,canonical_id,chemical_system,gap_eV\n")
        for i, f in enumerate(formulas):
            row = identity(f)
            h.write(f"{i},{f},{row['canonical_id']},{row['chemical_system']},OUTCOME_NOT_LOADED\n")
    with roles.open("w") as h:
        h.write("sample_id,canonical_id,chemical_system,regime,role\n")
        for i, (f, role) in enumerate(
            zip(formulas, ["train", "development", "calibration", "test"], strict=True)
        ):
            row = identity(f)
            h.write(f"{i},{row['canonical_id']},{row['chemical_system']},chemical_system,{role}\n")
    (tmp_path / "results/manifests/audit.json").write_text(
        json.dumps({"output_sha256": {"data/processed/audited_compositions.csv": audit.sha(meta)}})
    )
    (tmp_path / "results/baselines/manifest.json").write_text(
        json.dumps({"active_roles_sha256": audit.sha(roles)})
    )
    value = audit.load_references(tmp_path)
    assert value.source_rows == len(value.benchmark) == 4 and value.fitting_systems == {"Cl-Na"}
    roles.write_text(roles.read_text() + "tampered")
    with pytest.raises(ValueError, match="checksum"):
        audit.load_references(tmp_path)


def test_http_byte_and_redirect_limits_are_enforced(monkeypatch):
    monkeypatch.setattr(network, "checked_url", lambda url, **kwargs: url)

    class Response:
        headers = {"Content-Length": "100"}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

    class Opener:
        def open(self, *args, **kwargs):
            return Response()

    monkeypatch.setattr(network.urllib.request, "build_opener", lambda *args: Opener())
    with pytest.raises(ValueError, match="byte bound"):
        network.fetch("https://api.figshare.com/v2/articles/1", limit=10)
    redirect = network.SafeRedirect()
    redirect.count = 3
    with pytest.raises(ValueError, match="Redirect bound"):
        redirect.redirect_request(None, None, 302, "", {}, "https://api.figshare.com/next")


def test_licensed_source_sentence_location_is_exact_and_not_human_verification():
    import xml.etree.ElementTree as ET

    inspect = module("inspect_licensed_source")
    article = ET.fromstring(
        '<article><sec><title>Parent</title><sec><title>Background</title><p>Known   optical gap.<xref ref-type="bibr">1</xref></p></sec></sec></article>'
    )
    locations = inspect.sentence_locations(article, "Known optical gap.")
    assert locations == [{"section_title": "Background", "in_text_reference_count": 1}]
    assert inspect.sentence_locations(article, "Approximately similar gap.") == []


def test_source_publication_counts_preserve_aliases_without_inventing_independence(references):
    records = [
        {"Name": f, "Value": [2.0], "Unit": "eV", "DOI": d}
        for f, d in [
            ("NaCl2", "10.1234/a"),
            ("Na2Cl4", "10.1234/a"),
            ("ZnO2", "10.1234/a"),
            ("MgO", "10.1234/b"),
        ]
    ]
    identities = [audit.source_identity(row) for row in records]
    value = audit.source_diversity(records, identities, references)
    assert value["all_syntax_valid_source_dois"] == 2
    assert value["original_name_schema_unseen_source_dois"] == 2
    assert value["largest_source_article_schema_unseen_compositions"] == 2
    assert value["largest_source_article_fraction_of_schema_unseen_compositions"] == pytest.approx(
        2 / 3
    )
    assert "not verified original measurement" in value["qualification"]
