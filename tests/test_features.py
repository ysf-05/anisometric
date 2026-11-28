import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from bandgap_atlas.features import featurize_formulas, load_features


def test_fixed_features_order_canonical_consistency_and_manifest():
    matrices, manifest = featurize_formulas(["GaAs", "AsGa", "Ga2As2", "He"])
    assert {k: v.shape[1] for k, v in matrices.items()} == {
        "fractions": 118, "magpie_full": 132, "magpie_safe": 126, "combined": 244}
    assert len(manifest) == len({e["name"] for e in manifest}) == 250
    for entry in manifest:
        assert all(k in entry for k in ["name", "representation", "definition", "source",
                                       "category", "units", "potential_redundancy", "limitations"])
        if entry["property"] == "GSbandgap":
            assert not entry["active_in"]
    for matrix in matrices.values():
        np.testing.assert_array_equal(matrix[0], matrix[1])
        np.testing.assert_array_equal(matrix[0], matrix[2])
    np.testing.assert_allclose(matrices["fractions"].sum(axis=1), 1)
    assert np.isnan(matrices["magpie_full"][-1]).any()
    for name in ("fractions", "magpie_safe"):
        other, _ = featurize_formulas(["He", "GaAs"])
        np.testing.assert_array_equal(matrices[name][0], other[name][1])
    np.testing.assert_array_equal(matrices["combined"], np.column_stack([
        matrices["fractions"], matrices["magpie_safe"]]))


def test_saved_cache_alignment_and_manifest_missingness():
    path = Path("results/features/quality.json")
    if not path.exists():
        pytest.skip("make features creates integration cache")
    rows = pd.read_csv("data/processed/audited_compositions.csv")
    matrices = load_features(Path.cwd(), rows)
    assert matrices["combined"].shape == (4604, 244)
    manifest = json.loads(Path("results/features/feature_manifest.json").read_text())
    assert all("missingness" in e for e in manifest["features"])
    with pytest.raises(ValueError, match="alignment"):
        load_features(Path.cwd(), rows.iloc[::-1])
