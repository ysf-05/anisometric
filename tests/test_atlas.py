"""The atlas: composition arithmetic, the energy hull, network serving and the public evidence files."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "inference"), str(ROOT / "secondary")]

from atlas_engine.mechanics import derived  # noqa: E402

from anisometric_atlas.folds import assign, out_of_fold  # noqa: E402
from anisometric_atlas.hull import Hull  # noqa: E402
from anisometric_atlas.transfer import paired_bootstrap  # noqa: E402

BUNDLE = ROOT / "results/atlas/local/atlas_bundle"
RECEIPT = ROOT / "results/atlas/receipt.json"
needs_bundle = pytest.mark.skipif(not (BUNDLE / "manifest.json").is_file() or not RECEIPT.is_file(), reason="private atlas bundle not present")


def table(entries):
    return pd.DataFrame([{"canonical_id": name, "formula": name, "atomic_fractions": json.dumps(parts), "e_form": energy, "e_hull": hull}
                         for name, parts, energy, hull in entries])


def test_hull_finds_the_cheapest_mixture():
    hull, stable = Hull.from_compositions(table([("A", {"Na": 1.0}, 0, 0), ("B", {"Cl": 1.0}, 0, 0), ("AB", {"Na": 0.5, "Cl": 0.5}, -2.0, 0)]))
    # A quarter Na, three quarters Cl: half the atoms as NaCl and half as chlorine.
    answer = hull.compete({"Na": 0.25, "Cl": 0.75})
    assert answer.energy == pytest.approx(-1.0)
    assert {stable.formula.iloc[i]: round(x, 6) for i, x in answer.phases} == {"AB": 0.5, "B": 0.5}


def test_a_compound_never_competes_with_itself():
    hull, stable = Hull.from_compositions(table([("A", {"Na": 1.0}, 0, 0), ("B", {"Cl": 1.0}, 0, 0), ("AB", {"Na": 0.5, "Cl": 0.5}, -2.0, 0)]))
    own = int(np.flatnonzero(stable.formula == "AB")[0])
    assert hull.compete({"Na": 0.5, "Cl": 0.5}, exclude=own).energy == pytest.approx(0.0)


def test_out_of_fold_uses_only_the_model_that_never_saw_the_row():
    members = np.arange(15, dtype=float).reshape(3, 5)
    assert out_of_fold(members, np.array([0, 4, 2])).tolist() == [0.0, 9.0, 12.0]
    # A system outside the map was seen by no model, so all five may vote.
    assert out_of_fold(members, np.array([-1, 0, 0]))[0] == pytest.approx(2.0)
    assert assign(pd.Series(["Na-Cl", "X"]), {"Na-Cl": 3}).tolist() == [3, -1]


def test_mechanics_match_diamond_by_hand():
    # Bulk 443 and shear 535 GPa: Young's 9BG/(3B+G), Poisson (3B-2G)/(2(3B+G)).
    d = derived(443, 535)
    assert d["youngs_modulus"] == pytest.approx(9 * 443 * 535 / (3 * 443 + 535))
    assert d["poisson_ratio"] == pytest.approx((3 * 443 - 2 * 535) / (2 * (3 * 443 + 535)))
    assert 85 < d["vickers_hardness"] < 105


def test_paired_bootstrap_recovers_a_constant_difference():
    loss = pd.DataFrame({"chemical_system": list("aabbcc"), "x": np.arange(6.0), "y": np.arange(6.0) + 0.5})
    out = paired_bootstrap(loss, "x", "y", draws=200)
    assert out["delta"] == out["lower"] == out["upper"] == pytest.approx(-0.5)


def test_public_evidence_is_current():
    subprocess.run([sys.executable, str(ROOT / "scripts/build_atlas_evidence.py"), "--check"], check=True)


def test_registered_result_is_what_the_decision_says():
    decision = json.loads((ROOT / "results/atlas/decision.json").read_text())["band_gap"]
    points = pd.read_csv(ROOT / "results/atlas/band_gap_points.csv").set_index(["population", "arm"]).mae
    assert decision["primary"]["taught_mae"] == pytest.approx(points["all", "taught"], abs=1e-4)
    assert decision["promoted"] == all(decision["rules"].values())
    assert not decision["use_database_values"] or (decision["lookup"]["no_leak"] and decision["without_metals"]["still_helps"])


@pytest.fixture(scope="module")
def atlas():
    from atlas_engine import AtlasEngine

    return AtlasEngine(BUNDLE, expected_manifest_sha256=json.loads(RECEIPT.read_text())["manifest_sha256"])


@needs_bundle
def test_profile_keeps_calculated_and_estimated_apart(atlas):
    known = atlas.profile("GaAs")
    assert known["familiarity"]["exact_composition"] and known["stability"]["basis"] == "calculated"
    invented = atlas.profile("Na7Ga3Te11")
    assert not invented["familiarity"]["exact_composition"] and invented["known"] is None
    assert invented["stability"]["basis"] == "estimate" and invented["mechanics"]["basis"] == "estimate"
    for name, e in invented["estimates"].items():
        assert e["lower"] <= e["value"] <= e["upper"], name


@needs_bundle
def test_equivalent_formulas_give_one_answer(atlas):
    a, b = atlas.profile("NaCl"), atlas.profile("Cl2Na2")
    assert a["canonical_id"] == b["canonical_id"]
    assert a["estimates"] == b["estimates"] and a["stability"] == b["stability"]


@needs_bundle
def test_competing_phases_balance_the_atoms(atlas):
    out = atlas.profile("BaTiO3")
    phases = {p["formula"]: p["atomic_share"] for p in out["stability"]["competing_phases"]}
    assert sum(phases.values()) == pytest.approx(1, abs=1e-3)


@needs_bundle
def test_tampered_bundle_is_refused(tmp_path):
    import shutil

    from atlas_engine import AtlasEngine
    from bandgap_engine.schemas import RequestError

    copy = tmp_path / "bundle"
    shutil.copytree(BUNDLE, copy)
    (copy / "folds.json").write_text("{}")
    with pytest.raises(RequestError):
        AtlasEngine(copy, expected_manifest_sha256=json.loads(RECEIPT.read_text())["manifest_sha256"])


def test_hosted_site_names_the_served_band_gap_model():
    receipt = json.loads(RECEIPT.read_text())
    hosted = json.loads((ROOT / "apps/anisometric/hosted/registry.json").read_text())["properties"][0]
    evidence = json.loads((ROOT / "configs/atlas.json").read_text())["band_gap"]["evidence"]
    assert (hosted["model_version"], hosted["serving_manifest_sha256"]) == (receipt["band_gap_model_version"], receipt["manifest_sha256"])
    assert hosted["evidence"] == evidence


@needs_bundle
def test_suspect_database_entries_are_flagged(atlas):
    codes = {f: {w["code"] for w in atlas.profile(f)["warnings"]} for f in ("NdO2", "CdSe", "CdTe", "ZnO")}
    # The wrong CdSe entry is no longer used, because its own near-equal forms contradict it.
    assert "suspect_record" in codes["NdO2"] and "suspect_record" not in codes["CdSe"] | codes["CdTe"] | codes["ZnO"]


def test_margins_can_reach_further_up_than_down():
    from anisometric_atlas.measured import bounds, margins

    # Predictions of 5 that are always 1 too low: nothing is needed below, and 1 above.
    point, truth = np.full(60, 5.0), np.full(60, 6.0)
    table = margins(np.arange(60), truth, point, (3.0,), True, 0.9)
    assert table[1] == (0.0, 1.0)
    low, high = bounds(np.array([5.0]), [(9.0, 9.0), table[1]], (3.0,))
    assert (low[0], high[0]) == (5.0, 6.0)


def test_disagreeing_forms_cannot_vouch_for_a_gap():
    from anisometric_atlas.measured import ambiguous

    raw = pd.DataFrame({"canonical_id": ["x", "x", "y", "y"], "above": [0, 0.001, 0, 0.2], "gap pbe": [3.6, 0.6, 3.6, 0.6]})
    # The two forms of x are almost equally stable. The second form of y is not a competitor.
    assert ambiguous(raw) == {"x"}


def test_the_served_model_passed_the_rule_written_down_first():
    d = json.loads((ROOT / "results/atlas/decision.json").read_text())["measured"]
    assert d["promoted"] == (d["change_on_original_splits"] <= d["allowed_increase"])
    assert d["familiar_after_mae"] < d["familiar_before_mae"]


@needs_bundle
@pytest.mark.parametrize("formula, low, high", [("ZnO", 3.2, 3.6), ("GaAs", 1.3, 1.6), ("GaN", 3.3, 3.6), ("Si", 1.0, 1.3), ("CdSe", 1.6, 2.0)])
def test_familiar_materials_have_their_measured_gap(atlas, formula, low, high):
    record = atlas.profile(formula)["measured_gap"]
    assert record["typical"] and low < record["value"] < high and record["doi"].startswith("10.")


@needs_bundle
def test_a_measurement_of_another_form_is_not_called_typical(atlas):
    diamond = atlas.profile("C")["measured_gap"]
    assert diamond["value"] > 5 and not diamond["typical"]
    assert atlas.profile("Na7Ga3Te11")["measured_gap"] is None


@needs_bundle
def test_the_map_uses_measurements_where_they_exist(atlas):
    columns = atlas.map()["columns"]
    zno = columns["formula"].index("ZnO")
    assert columns["known_gap"][zno] == 1 and 320 < columns["gap"][zno] < 360


@needs_bundle
def test_newly_measured_materials_are_reported_as_familiar():
    from atlas_engine import AssistedEngine, AtlasEngine
    from bandgap_engine.engine_v2 import CONFIG
    from bandgap_engine.schemas import BANDGAP

    trusted, serving = json.loads(CONFIG.read_text()), ROOT / "results/serving/local"
    if not (serving / "v2_bundle/manifest.json").is_file():
        pytest.skip("private band-gap bundle not present")
    atlas = AtlasEngine(BUNDLE, expected_manifest_sha256=json.loads(RECEIPT.read_text())["manifest_sha256"])
    engine = AssistedEngine(serving / "v2_bundle", atlas=atlas, expected_manifest_sha256=trusted["trusted_bundle_manifest_sha256"],
                            application_reference=serving / "v2_application/application_reference.json",
                            expected_reference_sha256=trusted["trusted_application_reference_sha256"])
    now, before = (engine.predict(BANDGAP, [{"formula": "ZnO"}, {"formula": "CdSe"}], model_version=v)["results"] for v in (None, "bandgap-m10c-e1a-v2"))
    assert now[0]["identity_status"]["known_training"] and now[0]["chemical_support"]["familiar_system"]
    assert not before[0]["identity_status"]["known_training"] and not before[0]["chemical_support"]["familiar_system"]
    # CdSe leaned on a wrong database entry and used to come out at 3.63 eV.
    assert 1.4 < now[1]["point"]["base"] < 2.1
