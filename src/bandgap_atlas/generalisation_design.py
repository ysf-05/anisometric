"""Label-independent generalisation representations and controlled training populations."""

import hashlib

import numpy as np
import pandas as pd
from pymatgen.core import Element

CATEGORIES = ("electronic", "electronegativity", "atomic_size", "periodic", "other")


def ids_hash(ids) -> str:
    return hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()


def descriptor_variants(definitions: list[dict], supplementary: bool = True) -> dict:
    """Indices refer to existing ordered arrays; every property loses all six statistics."""
    safe = [e for e in definitions if "magpie_safe" in e["active_in"]]
    if len(safe) != 126 or any(e["property"] == "GSbandgap" for e in safe):
        raise ValueError("Magpie-safe identity changed")
    if set(e["category"] for e in safe) != set(CATEGORIES):
        raise ValueError("Unassigned or overlapping descriptor categories")
    variants = {}
    for rep in ("fractions", "magpie_safe", "combined"):
        names = [e["name"] for e in definitions if rep in e["active_in"]]
        variants[rep] = {"source": rep, "indices": list(range(len(names))),
                         "retained": names, "removed": []}
    groups = {f"without_{c}": {e["property"] for e in safe if e["category"] == c}
              for c in CATEGORIES}
    if supplementary:
        groups["without_magnetic_moment"] = {"GSmagmom"}
        groups["without_valence"] = {e["property"] for e in safe
                                      if e["category"] == "electronic" and e["property"] != "GSmagmom"}
    for name, properties in groups.items():
        keep = [i for i, e in enumerate(safe) if e["property"] not in properties]
        removed = [e["name"] for e in safe if e["property"] in properties]
        if len(removed) != 6 * len(properties):
            raise ValueError("Incomplete property-statistic ablation")
        variants[name] = {"source": "magpie_safe", "indices": keep,
                          "retained": [safe[i]["name"] for i in keep], "removed": removed,
                          "removed_properties": sorted(properties)}
    return variants


def element_mask(fractions: np.ndarray, element: str) -> np.ndarray:
    return fractions[:, Element(element).Z - 1] > 0


def matched_control(train: pd.DataFrame, excluded: pd.DataFrame, seed: int,
                    preserve_systems: set | None = None, held_ids: set | None = None) -> pd.DataFrame:
    """Sample canonical identities only; never consult target columns."""
    n_remove = train.canonical_id.nunique() - excluded.canonical_id.nunique()
    units = train.drop_duplicates("canonical_id").sort_values("canonical_id")
    candidates = units[~units.chemical_system.isin(preserve_systems or set())]
    if n_remove < 0 or n_remove >= len(units) or n_remove > len(candidates):
        raise ValueError("Infeasible size-matched control")
    rng = np.random.default_rng(seed)
    for _ in range(1000):
        remove = set(rng.choice(candidates.canonical_id.to_numpy(), n_remove, replace=False))
        retained = train[~train.canonical_id.isin(remove)].copy()
        if held_ids is None or set(retained.canonical_id) & held_ids:
            if retained.canonical_id.nunique() != excluded.canonical_id.nunique():
                raise ValueError("Control composition size mismatch")
            return retained
    raise ValueError("Cannot preserve held-element support")


def assert_pair_population(a: pd.DataFrame, b: pd.DataFrame) -> None:
    """Pair by source lineage, not array position or silently intersected populations."""
    if a.sample_id.duplicated().any() or b.sample_id.duplicated().any():
        raise ValueError("Duplicate paired source IDs")
    if set(a.sample_id) != set(b.sample_id):
        raise ValueError("Paired evaluation populations differ")
    columns = ["sample_id", "canonical_id", "chemical_system", "gap_eV"]
    pd.testing.assert_frame_equal(a[columns].sort_values("sample_id").reset_index(drop=True),
                                  b[columns].sort_values("sample_id").reset_index(drop=True))
