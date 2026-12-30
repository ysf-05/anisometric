"""Load the two public source files and reduce them to one row per composition.

Sources (checksums are Matminer 0.9.3's own):

* ``mp_nostruct_20181018``: a Materials Project snapshot. Density-functional-theory values
  (PBE / PBE+U with MP corrections) for 83,989 structures, without the structures.
* ``expt_formation_enthalpy_kingsbury``: 2,135 measured standard formation enthalpies.

Composition is the only model input, so polymorphs collapse to the lowest-energy one. Its
label is therefore "the calculated value for the most stable structure on record".
"""

from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from bandgap_atlas.chemistry import composition_parts

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/atlas"
LOCAL = ROOT / "results/atlas/local"
SOURCES = {
    "mp_nostruct.json.gz": "48481abc390e0772defbbfa68d7db3b9bdef2519d407b82a581f2298f7df080f",
    "expt_formation_enthalpy_kingsbury.json.gz": "a2d2ced98d40349abd2041f169d9ed9c7f49453e86a77f82cab8c61c70dcb7ca",
}
NOBLE = {"He", "Ne", "Ar", "Kr", "Xe", "Rn"}
# A moduli row is used only where the calculation is physically sensible.
MODULUS_RANGE = (1.0, 600.0)
MODULUS_MAX_E_HULL = 0.15


def read_source(name: str, folder: Path = RAW) -> pd.DataFrame:
    path = folder / name
    blob = path.read_bytes()
    if hashlib.sha256(blob).hexdigest() != SOURCES[name]:
        raise ValueError(f"{name} does not match the published checksum")
    payload = json.loads(gzip.decompress(blob))
    return pd.DataFrame(payload["data"], columns=payload["columns"])


def identify(formulas: pd.Series) -> pd.DataFrame:
    """Canonical identity columns; rows that cannot be parsed get ``None``."""
    memo: dict[str, tuple] = {}
    out = []
    for formula in formulas:
        if formula not in memo:
            try:
                parts = composition_parts(formula)
                memo[formula] = ("|".join(f"{e}:{v}" for e, v in parts.items()), "-".join(parts), len(parts),
                                 json.dumps({e: float(v) for e, v in parts.items()}, sort_keys=True))
            except (ValueError, TypeError, KeyError):
                memo[formula] = (None, None, 0, None)
        out.append(memo[formula])
    return pd.DataFrame(out, columns=["canonical_id", "chemical_system", "n_elements", "atomic_fractions"], index=formulas.index)


def materials_project(folder: Path = RAW) -> tuple[pd.DataFrame, dict]:
    """One row per composition: ground-state energies plus the best available moduli."""
    raw = read_source("mp_nostruct.json.gz", folder)
    audit = {"structures": len(raw), "missing_formula": int(raw.formula.isna().sum())}
    raw = raw[raw.formula.notna()].reset_index(drop=True)
    raw = pd.concat([raw, identify(raw.formula)], axis=1)
    audit["unparsed_formula"] = int(raw.canonical_id.isna().sum())
    raw = raw[raw.canonical_id.notna()]
    raw = raw.sort_values(["canonical_id", "e_hull", "e_form", "mpid"], kind="stable").reset_index(drop=True)
    ground = raw.drop_duplicates("canonical_id").set_index("canonical_id")
    out = ground[["mpid", "formula", "chemical_system", "n_elements", "atomic_fractions", "e_hull", "e_form"]].copy()
    out["pbe_gap"] = ground["gap pbe"]
    out["magnetisation"] = ground["mu_b"].abs()
    out["structures"] = raw.canonical_id.value_counts()

    low, high = MODULUS_RANGE
    good = raw["bulk modulus"].between(low, high) & raw["shear modulus"].between(low, high) & (raw.e_hull <= MODULUS_MAX_E_HULL)
    good &= ~raw.chemical_system.str.split("-").map(lambda s: bool(set(s) & NOBLE))
    audit["structures_with_moduli"] = int(raw["bulk modulus"].notna().sum())
    audit["structures_with_accepted_moduli"] = int(good.sum())
    elastic = raw[good].drop_duplicates("canonical_id").set_index("canonical_id")
    out["bulk_modulus"] = elastic["bulk modulus"]
    out["shear_modulus"] = elastic["shear modulus"]
    out["elastic_mpid"] = elastic["mpid"]
    out = out.reset_index()
    audit |= {"compositions": len(out), "chemical_systems": int(out.chemical_system.nunique()),
              "elemental_compositions": int((out.n_elements == 1).sum()),
              "on_hull": int((out.e_hull <= 1e-8).sum()), "with_moduli": int(out.bulk_modulus.notna().sum())}
    return out, audit


def measured_enthalpy(folder: Path = RAW) -> tuple[pd.DataFrame, dict]:
    """Median measured formation enthalpy per composition, with the spread kept for the noise floor."""
    raw = read_source("expt_formation_enthalpy_kingsbury.json.gz", folder)
    raw = pd.concat([raw, identify(raw.formula)], axis=1)
    audit = {"records": len(raw), "unparsed_formula": int(raw.canonical_id.isna().sum())}
    raw = raw[raw.canonical_id.notna()]
    grouped = raw.groupby("canonical_id")
    out = grouped.agg(formula=("formula", "first"), chemical_system=("chemical_system", "first"),
                      n_elements=("n_elements", "first"), atomic_fractions=("atomic_fractions", "first"),
                      enthalpy=("expt_form_e", "median"), reported_uncertainty=("uncertainty", "median"),
                      records=("expt_form_e", "size"), spread=("expt_form_e", np.ptp)).reset_index()
    audit |= {"compositions": len(out), "chemical_systems": int(out.chemical_system.nunique()),
              "compositions_with_repeats": int((out.records > 1).sum())}
    return out, audit
