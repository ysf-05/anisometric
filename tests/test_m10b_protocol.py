"""Integrity tests for the M10B identity-only nested grouped partitions (synthetic data)."""

import numpy as np
import pandas as pd
import pytest

from bandgap_atlas.m10b_protocol import (
    balanced_group_folds,
    historical_anchor,
    inner_roles,
    manifest_sha256,
    nested_manifest,
    pools,
    validate_nested,
)

CONFIG = {
    "stage_a": {"folds": 3, "repeat_seeds": [11]},
    "stage_b": {"folds": 3, "repeat_seeds": [21, 22]},
    "inner_fractions": {"fit": 0.65, "selection": 0.15, "calibration": 0.20},
}


def synthetic_roles(n_systems: int = 120, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    role_cycle = ["train", "train", "development", "calibration", "test"]
    for s in range(n_systems):
        system = f"A{s}-B"
        role = role_cycle[s % len(role_cycle)]
        for c in range(int(rng.integers(1, 4))):
            canonical = f"A{s}:{c + 1}|B:1"
            # Equivalent-composition duplicate record for some compositions.
            for r in range(1 + int(c == 0 and s % 7 == 0)):
                rows.append(
                    {
                        "sample_id": f"s{s}-{c}-{r}",
                        "canonical_id": canonical,
                        "chemical_system": system,
                        "regime": "chemical_system",
                        "fold": 0,
                        "role": role,
                    }
                )
    return pd.DataFrame(rows)


@pytest.fixture()
def pool_frame():
    return pools(synthetic_roles())


def test_pools_follow_original_roles(pool_frame):
    design = pool_frame[pool_frame.pool == "design"].original_role
    assert set(design) == {"train", "development"}
    assert set(pool_frame[pool_frame.pool == "evaluation"].original_role) == {"calibration", "test"}


def test_nested_manifest_grouping_and_partition(pool_frame):
    manifest = nested_manifest(pool_frame, CONFIG)
    for _, block in manifest.groupby(["stage", "repeat", "fold"]):
        assert block.groupby("chemical_system").role.nunique().max() == 1
        assert block.groupby("canonical_id").role.nunique().max() == 1
    stage_a = manifest[manifest.stage == "A_design"]
    assert (stage_a.pool == "design").all()
    tests_b = manifest[(manifest.stage == "B_evaluation") & (manifest.role == "outer_test")]
    assert (tests_b.pool == "evaluation").all()
    for _, block in tests_b.groupby("repeat"):
        assert sorted(block.sample_id) == sorted(pool_frame.sample_id[pool_frame.pool == "evaluation"])


def test_nested_manifest_is_deterministic(pool_frame):
    assert manifest_sha256(nested_manifest(pool_frame, CONFIG)) == manifest_sha256(
        nested_manifest(pool_frame, CONFIG)
    )


def test_repeats_differ(pool_frame):
    manifest = nested_manifest(pool_frame, CONFIG)
    tests_b = manifest[(manifest.stage == "B_evaluation") & (manifest.role == "outer_test")]
    a = tests_b[tests_b.repeat == 0].set_index("sample_id").fold
    b = tests_b[tests_b.repeat == 1].set_index("sample_id").fold.loc[a.index]
    assert (a != b).any()


def test_validation_rejects_system_leakage(pool_frame):
    manifest = nested_manifest(pool_frame, CONFIG)
    block = manifest[(manifest.stage == "B_evaluation") & (manifest.repeat == 0) & (manifest.fold == 0)]
    held = block[block.role == "outer_test"]
    system = held.chemical_system.value_counts().index[0]
    victim = block.index[block.chemical_system == system]
    assert len(victim) >= 2
    broken = manifest.copy()
    broken.loc[victim[0], "role"] = "fit"
    with pytest.raises(ValueError):
        validate_nested(broken, pool_frame)


def test_validation_rejects_evaluation_rows_in_stage_a(pool_frame):
    manifest = nested_manifest(pool_frame, CONFIG)
    broken = manifest.copy()
    idx = broken.index[broken.stage == "A_design"][0]
    broken.loc[idx, "pool"] = "evaluation"
    with pytest.raises(ValueError):
        validate_nested(broken, pool_frame)


def test_inner_roles_fractions_and_grouping(pool_frame):
    roles = inner_roles(pool_frame, CONFIG["inner_fractions"], 5)
    frame = pool_frame.assign(role=roles.to_numpy())
    assert frame.groupby("chemical_system").role.nunique().max() == 1
    share = frame.drop_duplicates("canonical_id").role.value_counts(normalize=True)
    assert abs(share["fit"] - 0.65) < 0.08
    with pytest.raises(ValueError):
        inner_roles(pool_frame, {"fit": 0.5, "selection": 0.2, "calibration": 0.2}, 5)


def test_balanced_folds_cover_all_groups(pool_frame):
    folds = balanced_group_folds(pool_frame.chemical_system, 4, 3)
    assert set(folds) == set(pool_frame.chemical_system)
    assert set(folds.values()) == {0, 1, 2, 3}


def test_historical_anchor_maps_original_roles(pool_frame):
    anchor = historical_anchor(pool_frame)
    mapped = dict(zip(pool_frame.original_role, anchor.role, strict=True))
    assert mapped == {"train": "fit", "development": "selection", "calibration": "calibration", "test": "outer_test"}


def test_protocol_module_reads_no_targets():
    import inspect

    import bandgap_atlas.m10b_protocol as module

    source = inspect.getsource(module)
    assert "gap_eV" not in source and "gap expt" not in source
