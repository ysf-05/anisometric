"""Assemble the private serving bundle and its public receipt.

    python -m anisometric_atlas.bundle

The bundle holds model files and the calculated catalogue, so it stays under ``results/atlas/local``.
``results/atlas/receipt.json`` carries only counts and the manifest digest that serving must match.
"""

from __future__ import annotations

import hashlib
import re

import lightgbm as lgb
import numpy as np

from .data import LOCAL
from .evaluate import LEVELS, SCALE_PARAMS, SCALE_ROUNDS, conformal

TARGET = LOCAL / "atlas_bundle"
VERSION = "atlas-1"
ATTRIBUTION = "Materials Project (materialsproject.org), CC BY 4.0, snapshot of 18 October 2018"
CALCULATED = {
    "formation_energy": ("e_form", "eV/atom", "identity", None),
    "pbe_gap": ("pbe_gap", "eV", "identity", 0.0),
    "bulk_modulus": ("log_bulk_modulus", "GPa", "log10", None),
    "shear_modulus": ("log_shear_modulus", "GPa", "log10", None),
}
MAP_COLUMNS = {
    "gap": ("gap_estimate", 100, "eV", "measured_estimate"),
    "stability": ("e_hull", 1000, "eV/atom", "calculated"),
    "enthalpy": ("enthalpy_estimate", 100, "eV/atom", "measured_estimate"),
    "formation": ("e_form", 100, "eV/atom", "calculated"),
    "pbe_gap": ("pbe_gap", 100, "eV", "calculated"),
    "magnetisation": ("magnetisation", 10, "μB", "calculated"),
    "bulk": ("bulk_any", 1, "GPa", "estimate"),
    "shear": ("shear_any", 1, "GPa", "estimate"),
}


def digest(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compact_network(source, target) -> None:
    """Half-precision weights; the preprocessing statistics keep their precision."""
    with np.load(source) as arrays:
        out = {k: arrays[k] for k in arrays.files}
    np.savez_compressed(target, **{k: v.astype(np.float16) if re.search(r"_w$", k) else v for k, v in out.items()})


def scale_models(name: str, prefix: str, x: np.ndarray, residual: np.ndarray, scale: np.ndarray, floor: float) -> dict:
    """One served typical-error model, with interval widths set by the cross-fitted scores."""
    known = np.isfinite(residual)
    booster = lgb.train(SCALE_PARAMS, lgb.Dataset(x[known], residual[known]), SCALE_ROUNDS)
    file = f"{prefix}_scale.txt"
    booster.save_model(TARGET / file)
    scores = residual[known] / scale[known]
    return {"files": [file], "floor": floor, "quantiles": {str(level): conformal(scores, level) for level in LEVELS},
            "calibration_compositions": int(known.sum())}
