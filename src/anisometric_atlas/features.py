"""Composition descriptors for tens of thousands of formulas, computed once and cached.

Column order is the Version 2 band-gap order (126 Magpie statistics, then the D2 block) followed
by 118 atomic fractions, so one row serves every model on the site.
"""

from __future__ import annotations

import hashlib
import json
import re
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from .data import LOCAL


def _symbols(fractions: str) -> str:
    return "".join(f"{e}{v:.10g}" for e, v in json.loads(fractions).items())


def compute(rows: pd.DataFrame) -> np.ndarray:
    """``rows`` needs canonical_id, formula and atomic_fractions."""
    from bandgap_atlas.features import featurize_formulas
    from bandgap_atlas.v2_stage_a import d2_block

    warnings.filterwarnings("ignore")
    matrices, _ = featurize_formulas(rows.formula.tolist())
    extra, _ = d2_block(rows)
    return np.column_stack([matrices["magpie_safe"], extra, matrices["fractions"]])


def names() -> list[str]:
    from matminer.featurizers.composition import ElementProperty

    from bandgap_atlas.features import feature_definitions
    from bandgap_atlas.v2_stage_a import d2_block

    definitions = feature_definitions(ElementProperty.from_preset("magpie", impute_nan=False))
    probe = pd.DataFrame({"canonical_id": ["O:1/2|Zn:1/2"], "atomic_fractions": ['{"O": 0.5, "Zn": 0.5}']})
    return ([d["name"] for d in definitions if "magpie_safe" in d["active_in"]] + d2_block(probe)[1]
            + [d["name"] for d in definitions if d["representation"] == "fractions"])


def cached(rows: pd.DataFrame, label: str, workers: int = 2, folder: Path = LOCAL) -> np.ndarray:
    key = hashlib.sha256("\n".join(rows.canonical_id).encode()).hexdigest()[:16]
    path = folder / f"features_{re.sub('[^a-z0-9_]', '', label)}_{key}.npy"
    if path.exists():
        return np.load(path, allow_pickle=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    blocks = [rows.iloc[i:i + 1000] for i in range(0, len(rows), 1000)]
    with ProcessPoolExecutor(workers) as pool:
        out = np.vstack(list(pool.map(compute, blocks)))
    np.save(path, out, allow_pickle=False)
    return out
