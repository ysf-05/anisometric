"""study frozen evaluation geometry: identity-only nested grouped partitions.

No targets are read and nothing is fitted here. Partitions are derived from the
original fold-0 chemical-system roles:

* design pool      = original ``train`` + ``development`` roles. All exploratory
                     method development (Stage A) happens here only.
* evaluation pool  = original ``calibration`` + ``test`` roles. Never used for
                     design; scored once per frozen candidate in Stage B.

Stage B outer folds partition the evaluation pool by chemical system. Each outer
training set is the design pool plus the other evaluation folds; it is divided by
chemical system into inner ``fit`` / ``selection`` / ``calibration`` roles.
Stage A uses the same nested geometry with outer folds over the design pool only.
"""

from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

DESIGN_ROLES = ("train", "development")
EVALUATION_ROLES = ("calibration", "test")
INNER_ROLES = ("fit", "selection", "calibration")
IDENTITY_COLUMNS = ["sample_id", "canonical_id", "chemical_system"]


def pools(original_roles: pd.DataFrame) -> pd.DataFrame:
    """Label-free pool assignment from the original fold-0 chemical-system roles."""
    block = original_roles[(original_roles.regime == "chemical_system") & (original_roles.fold == 0)]
    if block.sample_id.duplicated().any():
        raise ValueError("Duplicate sample in original roles")
    if set(block.role) != set(DESIGN_ROLES + EVALUATION_ROLES):
        raise ValueError("Unexpected original roles")
    out = block[IDENTITY_COLUMNS + ["role"]].rename(columns={"role": "original_role"}).copy()
    out["pool"] = np.where(out.original_role.isin(DESIGN_ROLES), "design", "evaluation")
    if out.groupby("chemical_system").pool.nunique().max() > 1:
        raise ValueError("Chemical system spans design and evaluation pools")
    return out.reset_index(drop=True)


def balanced_group_folds(groups: pd.Series, n_folds: int, seed: int) -> dict[str, int]:
    """Deterministic group -> fold assignment balancing composition counts.

    Groups are shuffled with ``seed`` and then assigned, largest first, to the fold
    with the fewest compositions (ties to the lowest fold index).
    """
    sizes = groups.value_counts()
    names = np.array(sorted(sizes.index))
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(names))
    shuffled = names[order]
    # Stable sort by descending size keeps the random order within equal sizes.
    ranked = sorted(range(len(shuffled)), key=lambda i: -int(sizes[shuffled[i]]))
    load = np.zeros(n_folds, dtype=int)
    assignment: dict[str, int] = {}
    for i in ranked:
        fold = int(np.argmin(load))
        assignment[shuffled[i]] = fold
        load[fold] += int(sizes[shuffled[i]])
    return assignment


def inner_roles(training: pd.DataFrame, fractions: dict[str, float], seed: int) -> pd.Series:
    """Assign training rows to fit/selection/calibration by chemical system."""
    if abs(sum(fractions.values()) - 1) > 1e-9 or set(fractions) != set(INNER_ROLES):
        raise ValueError("Inner fractions must cover fit/selection/calibration and sum to one")
    comps = training.drop_duplicates("canonical_id")
    sizes = comps.groupby("chemical_system").size()
    names = np.array(sorted(sizes.index))
    shuffled = names[np.random.default_rng(seed).permutation(len(names))]
    total = int(sizes.sum())
    targets = {role: fractions[role] * total for role in INNER_ROLES}
    load = dict.fromkeys(INNER_ROLES, 0)
    assignment: dict[str, str] = {}
    for name in shuffled:
        # Assign to the role furthest below its target share.
        role = max(INNER_ROLES, key=lambda r: (targets[r] - load[r]) / targets[r])
        assignment[name] = role
        load[role] += int(sizes[name])
    return training.chemical_system.map(assignment)


def nested_manifest(pool_frame: pd.DataFrame, config: dict) -> pd.DataFrame:
    """Build Stage A (design) and Stage B (evaluation) nested manifests."""
    parts = []
    for stage, cfg in (("A_design", config["stage_a"]), ("B_evaluation", config["stage_b"])):
        outer_pool = "design" if stage == "A_design" else "evaluation"
        candidates = pool_frame[pool_frame.pool == outer_pool]
        # Stage A never sees evaluation-pool rows in any role.
        universe = pool_frame if stage == "B_evaluation" else candidates
        for repeat, seed in enumerate(cfg["repeat_seeds"]):
            folds = balanced_group_folds(candidates.chemical_system, cfg["folds"], seed)
            outer_fold = candidates.chemical_system.map(folds)
            for fold in range(cfg["folds"]):
                held = set(candidates.sample_id[outer_fold == fold])
                frame = universe[IDENTITY_COLUMNS + ["pool"]].copy()
                is_held = frame.sample_id.isin(held)
                training = frame[~is_held]
                inner_seed = seed + 1000 * (fold + 1)
                frame.loc[~is_held, "role"] = inner_roles(
                    training, config["inner_fractions"], inner_seed
                ).to_numpy()
                frame.loc[is_held, "role"] = "outer_test"
                frame["stage"], frame["repeat"], frame["repeat_seed"] = stage, repeat, seed
                frame["fold"], frame["inner_seed"] = fold, inner_seed
                parts.append(frame)
    manifest = pd.concat(parts, ignore_index=True)
    validate_nested(manifest, pool_frame)
    return manifest


def historical_anchor(pool_frame: pd.DataFrame) -> pd.DataFrame:
    """Original fold-0 roles mapped to study responsibilities (secondary analysis only)."""
    mapping = {"train": "fit", "development": "selection", "calibration": "calibration", "test": "outer_test"}
    out = pool_frame[IDENTITY_COLUMNS + ["pool"]].copy()
    out["role"] = pool_frame.original_role.map(mapping)
    out["stage"], out["repeat"], out["repeat_seed"], out["fold"], out["inner_seed"] = (
        "H_historical_anchor", 0, -1, 0, -1,
    )
    return out


def validate_nested(manifest: pd.DataFrame, pool_frame: pd.DataFrame) -> None:
    for (stage, repeat, fold), block in manifest.groupby(["stage", "repeat", "fold"]):
        expected = pool_frame if stage == "B_evaluation" else pool_frame[pool_frame.pool == "design"]
        if block.sample_id.duplicated().any() or set(block.sample_id) != set(expected.sample_id):
            raise ValueError(f"Incomplete or duplicated assignment {stage}/{repeat}/{fold}")
        if set(block.role) != set(INNER_ROLES) | {"outer_test"}:
            raise ValueError(f"Missing role in {stage}/{repeat}/{fold}")
        for key in ("canonical_id", "chemical_system"):
            if block.groupby(key).role.nunique().max() > 1:
                raise ValueError(f"{key} leakage in {stage}/{repeat}/{fold}")
        if stage == "A_design" and (block.pool != "design").any():
            raise ValueError("Evaluation-pool row entered Stage A")
        if stage == "B_evaluation" and (block[block.role == "outer_test"].pool != "evaluation").any():
            raise ValueError("Design-pool row in a Stage B outer test fold")
    for (stage, repeat), block in manifest[manifest.role == "outer_test"].groupby(["stage", "repeat"]):
        pool = "design" if stage == "A_design" else "evaluation"
        expected = set(pool_frame.sample_id[pool_frame.pool == pool])
        if block.sample_id.duplicated().any() or set(block.sample_id) != expected:
            raise ValueError(f"Outer tests do not partition the {pool} pool: {stage}/{repeat}")


def manifest_sha256(manifest: pd.DataFrame) -> str:
    ordered = manifest.sort_values(["stage", "repeat", "fold", "sample_id"]).reset_index(drop=True)
    return hashlib.sha256(ordered.to_csv(index=False, lineterminator="\n").encode()).hexdigest()


def summarise(manifest: pd.DataFrame, elements: pd.Series) -> pd.DataFrame:
    """Label-free aggregate summary, including elements unseen by each inner fit set."""
    element_sets = elements.map(frozenset)
    rows = []
    for (stage, repeat, fold), block in manifest.groupby(["stage", "repeat", "fold"]):
        fit_ids = block.sample_id[block.role == "fit"]
        seen = frozenset().union(*element_sets.loc[fit_ids])
        for role, part in block.groupby("role"):
            sets = element_sets.loc[part.drop_duplicates("canonical_id").sample_id]
            rows.append(
                {
                    "stage": stage,
                    "repeat": repeat,
                    "fold": fold,
                    "role": role,
                    "records": len(part),
                    "compositions": part.canonical_id.nunique(),
                    "systems": part.chemical_system.nunique(),
                    "design_pool_records": int((part.pool == "design").sum()),
                    "compositions_with_element_unseen_in_inner_fit": (
                        int(sum(bool(s - seen) for s in sets)) if role == "outer_test" else None
                    ),
                }
            )
    return pd.DataFrame(rows)
