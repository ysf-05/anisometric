"""Prospective audit splits; no targets used, no predictors fitted."""

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, KFold

from .analogues import graph_summary, training_pairs

ROLES = ("train", "development", "calibration", "test")


def make_splits(rows: pd.DataFrame, config: dict) -> pd.DataFrame:
    manifests = []
    seed, folds = config["seed"], config["folds"]
    for regime in ("random_composition", "chemical_system"):
        key = "canonical_id" if regime == "random_composition" else "chemical_system"
        groups = rows[key].to_numpy()
        if regime == "random_composition":
            unique = np.array(sorted(set(groups)))
            outer = [
                (
                    np.flatnonzero(np.isin(groups, unique[a])),
                    np.flatnonzero(np.isin(groups, unique[b])),
                )
                for a, b in KFold(folds, shuffle=True, random_state=seed).split(unique)
            ]
        else:
            outer = list(GroupKFold(folds).split(rows, groups=groups))
        for fold, (pool, test) in enumerate(outer):
            splitter = GroupShuffleSplit(
                n_splits=1,
                test_size=config["calibration_fraction_of_outer_training_groups"],
                random_state=seed + fold,
            )
            fit_dev_idx, cal_idx = next(splitter.split(pool, groups=groups[pool]))
            fit_dev, calibration = pool[fit_dev_idx], pool[cal_idx]
            splitter = GroupShuffleSplit(
                n_splits=1,
                test_size=config["development_fraction_of_remaining_groups"],
                random_state=seed + 100 + fold,
            )
            fit_idx, dev_idx = next(splitter.split(fit_dev, groups=groups[fit_dev]))
            for role, positions in zip(
                ROLES, (fit_dev[fit_idx], fit_dev[dev_idx], calibration, test), strict=True
            ):
                part = rows.iloc[positions][["sample_id", "canonical_id", "chemical_system"]].copy()
                part["regime"], part["fold"], part["role"] = regime, fold, role
                manifests.append(part)
    manifest = pd.concat(manifests, ignore_index=True).sort_values(["regime", "fold", "sample_id"])
    validate_splits(manifest, set(rows.sample_id))
    return manifest.reset_index(drop=True)


def validate_splits(manifest: pd.DataFrame, expected_ids: set[str], *, require_outer_partition: bool = True) -> None:
    for (regime, fold), block in manifest.groupby(["regime", "fold"]):
        if block.sample_id.duplicated().any() or set(block.sample_id) != expected_ids:
            raise ValueError(f"Missing/duplicate sample assignment: {regime}/{fold}")
        if set(block.role) != set(ROLES):
            raise ValueError("All four distinct roles required")
        if block.groupby("canonical_id").role.nunique().max() > 1:
            raise ValueError("Equivalent-composition leakage")
        if (
            regime == "chemical_system"
            and block.groupby("chemical_system").role.nunique().max() > 1
        ):
            raise ValueError("Chemical-system leakage")
    if not require_outer_partition:
        return
    for regime, block in manifest[manifest.role == "test"].groupby("regime"):
        if block.sample_id.duplicated().any() or set(block.sample_id) != expected_ids:
            raise ValueError(f"Outer test folds are not a partition: {regime}")


def analogue_availability(manifest: pd.DataFrame, pairs: pd.DataFrame) -> pd.DataFrame:
    neighbours = {}
    for row in pairs.itertuples():
        neighbours.setdefault(row.id_a, set()).add(row.id_b)
        neighbours.setdefault(row.id_b, set()).add(row.id_a)
    results = []
    for (regime, fold), block in manifest.groupby(["regime", "fold"]):
        training = set(block.loc[block.role == "train", "canonical_id"])
        test = set(block.loc[block.role == "test", "canonical_id"])
        eligible = {i for i in test if neighbours.get(i, set()) & training}
        retained = training_pairs(pairs, training)
        topology = graph_summary(retained)
        results.append(
            {
                "regime": regime,
                "fold": int(fold),
                "training_materials": len(training),
                "test_materials": len(test),
                "eligible_test_materials": len(eligible),
                "coverage": len(eligible) / len(test),
                "training_pairs": len(retained),
                "training_pair_materials": topology["matched_materials"],
                "training_pair_systems": topology["chemical_systems"],
                "training_pair_components": topology["connected_components"],
            }
        )
    return pd.DataFrame(results)
