from fractions import Fraction

import numpy as np
import pandas as pd
import pytest

from bandgap_atlas.chemistry import canonicalise, composition_parts, family_tags
from bandgap_atlas.data import audit_rows


@pytest.mark.parametrize(
    "a,b",
    [
        ("ZnS", "S2Zn2"),
        ("MoS2", "S4Mo2"),
        ("Li0.5Fe0.5O", "LiFeO2"),
        ("GaAs", "AsGa"),
        ("Li3Fe2(PO4)3", "Li6Fe4P6O24"),
    ],
)
def test_formula_equivalence(a, b):
    assert canonicalise(a)["canonical_id"] == canonicalise(b)["canonical_id"]


def test_stoichiometries_are_distinct_but_systems_match():
    assert canonicalise("FeO")["canonical_id"] != canonicalise("Fe2O3")["canonical_id"]
    assert canonicalise("FeO")["chemical_system"] == "Fe-O"
    assert canonicalise("O3Fe2")["chemical_system"] == "Fe-O"
    assert (
        canonicalise("Li0.5001Fe0.4999O")["canonical_id"]
        != canonicalise("Li0.5Fe0.5O")["canonical_id"]
    )


@pytest.mark.parametrize("formula", ["", "garbage", "Xx2O", None, np.nan])
def test_invalid_formula_rejected(formula):
    with pytest.raises((ValueError, TypeError)):
        canonicalise(formula)


def test_fractions_and_families():
    parts = composition_parts("MoS2")
    assert parts == {"Mo": Fraction(1, 3), "S": Fraction(2, 3)}
    assert "MX2_transition_metal_chalcogenide" in family_tags(parts)
    assert "MX2_transition_metal_chalcogenide" not in family_tags(composition_parts("MoS3"))
    assert "II-VI_binary" in family_tags(composition_parts("ZnO"))
    assert "oxygen_and_metal" in family_tags(composition_parts("ZnO"))
    assert "III-V_binary" in family_tags(composition_parts("GaAs"))


def test_invalid_targets_and_lineage_retained():
    raw = pd.DataFrame(
        {
            "composition": ["ZnS", "bad", "GaAs", "Si", "Fe"],
            "gap expt": [0, 1, -1, np.inf, "missing"],
        },
        index=[10, 11, 12, 13, 14],
    )
    rows = audit_rows(raw)
    assert len(rows) == len(raw)
    assert rows.source_index.tolist() == ["10", "11", "12", "13", "14"]
    assert rows.source_position.tolist() == list(range(5))
    assert rows.target_valid.tolist() == [True, True, False, False, False]
    assert rows.formula_valid.tolist() == [True, False, True, True, True]
    assert rows.iloc[0].gap_eV == 0
