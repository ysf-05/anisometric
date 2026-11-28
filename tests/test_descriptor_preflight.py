"""Only package compatibility and explicit missingness policy; no full featurisation."""

import numpy as np
import pytest
from matminer.featurizers.composition import ElementProperty
from pymatgen.core import Composition


def test_magpie_deterministic_and_missing_values_preserved():
    with pytest.warns(UserWarning, match="MagpieData"):
        featurizer = ElementProperty.from_preset("magpie", impute_nan=False)
    labels = featurizer.feature_labels()
    assert len(labels) == 132
    assert len(set(labels)) == 132
    gaas = np.asarray(featurizer.featurize(Composition("GaAs")))
    np.testing.assert_array_equal(gaas, featurizer.featurize(Composition("AsGa")))
    assert np.isfinite(gaas).all()
    helium = np.asarray(featurizer.featurize(Composition("He")))
    assert np.isnan(helium).any()  # do not silently replace missing elemental attributes
