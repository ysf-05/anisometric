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
    codes = {f: {w["code"] for w in atlas.profile(f)["warnings"]} for f in ("CdSe", "CdTe", "ZnO")}
    assert "suspect_record" in codes["CdSe"] and "suspect_record" not in codes["CdTe"] | codes["ZnO"]
