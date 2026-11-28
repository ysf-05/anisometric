import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from bandgap_atlas.analogues import duplicate_nodes, graph_summary, match_pairs, training_pairs
from bandgap_atlas.data import audit_rows
from bandgap_atlas.splits import analogue_availability, make_splits, validate_splits


def sample_rows():
    formulas = [
        "ZnS",
        "ZnSe",
        "ZnTe",
        "CdS",
        "CdSe",
        "GaP",
        "GaAs",
        "InAs",
        "MoS2",
        "MoSe2",
        "WS2",
        "WSe2",
        "FeO",
        "Fe2O3",
        "Zn2S2",
        "CuO",
        "AlN",
        "GaN",
        "CdTe",
        "HgTe",
        "NaCl",
        "KCl",
        "NaBr",
        "KBr",
        "LiF",
    ]
    return audit_rows(
        pd.DataFrame({"composition": formulas, "gap expt": np.arange(len(formulas)) / 10})
    )


def test_pair_rules_and_label_independence():
    nodes = duplicate_nodes(sample_rows())
    pairs = match_pairs(nodes.drop(columns="gap_eV"))
    by_formula = {frozenset((r.formula_a, r.formula_b)) for r in pairs.itertuples()}
    assert frozenset(("ZnS", "ZnSe")) in by_formula
    assert frozenset(("MoS2", "MoSe2")) in by_formula
    assert frozenset(("MoS2", "WS2")) in by_formula
    assert frozenset(("FeO", "Fe2O3")) not in by_formula
    assert frozenset(("GaAs", "ZnS")) not in by_formula
    assert not pairs.duplicated(["id_a", "id_b"]).any()
    nodes["gap_eV"] = -999
    assert_frame_equal(pairs, match_pairs(nodes))
    with pytest.raises(ValueError, match="unique"):
        match_pairs(sample_rows())


def test_no_trivial_elemental_or_fblock_substitutions():
    rows = audit_rows(
        pd.DataFrame({"composition": ["Na", "K", "CeO2", "PrO2"], "gap expt": [0] * 4})
    )
    assert match_pairs(rows).empty


def test_graph_support_does_not_count_pairs_as_independent_materials():
    rows = audit_rows(pd.DataFrame({"composition": ["ZnS", "ZnSe", "ZnTe"], "gap expt": [0, 1, 2]}))
    summary = graph_summary(match_pairs(rows))
    assert summary["pairs"] == 3
    assert summary["matched_materials"] == 3
    assert summary["connected_components"] == 1


def test_all_roles_disjoint_deterministic_and_target_independent():
    rows = sample_rows()
    config = json.loads(Path("configs/audit.json").read_text())
    first = make_splits(rows, config)
    assert_frame_equal(
        first,
        make_splits(rows.sample(frac=1, random_state=2).sort_values("source_position"), config),
    )
    rows["gap_eV"] = np.random.default_rng(15).random(len(rows))
    assert_frame_equal(first, make_splits(rows, config))
    validate_splits(first, set(rows.sample_id))
    pairs = match_pairs(duplicate_nodes(rows))
    for (_, _), block in first.groupby(["regime", "fold"]):
        training = set(block.loc[block.role == "train", "canonical_id"])
        retained = training_pairs(pairs, training)
        assert set(retained.id_a) | set(retained.id_b) <= training
    availability = analogue_availability(first, pairs)
    assert availability.coverage.between(0, 1).all()
    assert len(availability) == 10


def test_validator_catches_composition_leakage():
    config = json.loads(Path("configs/audit.json").read_text())
    manifest = make_splits(sample_rows(), config)
    block = manifest[(manifest.regime == "random_composition") & (manifest.fold == 0)]
    identity = block[block.canonical_id.duplicated(keep=False)].canonical_id.iloc[0]
    indices = block[block.canonical_id == identity].index
    current = manifest.loc[indices[0], "role"]
    manifest.loc[indices[0], "role"] = "test" if current != "test" else "train"
    with pytest.raises(ValueError):
        validate_splits(manifest, set(sample_rows().sample_id))
