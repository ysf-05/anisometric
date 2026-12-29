"""One chemical-system fold map shared by every atlas model.

A chemical system such as Ga-As goes to exactly one of five folds. The model that serves a
Ga-As query is the one that never saw any Ga-As compound, whether the data were calculated or
measured. Systems absent from the calculated data get the average of all five.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from bandgap_atlas.v2_protocol import balanced_group_folds

N_FOLDS = 5
SEED = 20261230


def fold_map(chemical_system: pd.Series) -> dict[str, int]:
    return balanced_group_folds(chemical_system, N_FOLDS, SEED)


def assign(chemical_system: pd.Series, mapping: dict[str, int]) -> np.ndarray:
    """Fold per row; -1 where the system does not occur in the calculated data."""
    return chemical_system.map(mapping).fillna(-1).astype(int).to_numpy()


def out_of_fold(member_predictions: np.ndarray, folds: np.ndarray) -> np.ndarray:
    """``member_predictions[:, k]`` comes from the model trained without fold ``k``."""
    rows = np.arange(len(folds))
    own = member_predictions[rows, np.maximum(folds, 0)]
    return np.where(folds >= 0, own, member_predictions.mean(axis=1))
