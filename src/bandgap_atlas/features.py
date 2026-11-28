"""Fixed, target-independent chemical representations and a regenerable local cache."""

import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from matminer.featurizers.composition import ElementProperty
from pymatgen.core import Composition, Element

from .chemistry import composition_parts
from .data import sha256, write_json

PROPERTIES = {
    "Number": ("periodic", "atomic number", "dimensionless"),
    "MendeleevNumber": ("periodic", "Magpie Mendeleev ordering index", "dimensionless"),
    "AtomicWeight": ("other", "standard elemental atomic weight", "u"),
    "MeltingT": ("other", "elemental melting temperature", "K"),
    "Column": ("periodic", "periodic table group", "dimensionless"),
    "Row": ("periodic", "periodic table period", "dimensionless"),
    "CovalentRadius": ("atomic_size", "elemental covalent radius", "pm"),
    "Electronegativity": ("electronegativity", "Pauling electronegativity", "dimensionless"),
    "GSvolume_pa": ("atomic_size", "elemental ground-state volume per atom", "angstrom^3/atom"),
    "GSbandgap": ("excluded_target_adjacent", "elemental ground-state band gap", "eV"),
    "GSmagmom": ("electronic", "elemental ground-state magnetic moment", "mu_B/atom"),
    "SpaceGroupNumber": ("other", "elemental ground-state space-group number", "dimensionless"),
}
for _prop in ("NsValence", "NpValence", "NdValence", "NfValence", "NValence",
              "NsUnfilled", "NpUnfilled", "NdUnfilled", "NfUnfilled", "NUnfilled"):
    PROPERTIES[_prop] = ("electronic", f"Magpie elemental {_prop} electron count", "electrons")

STATS = {
    "minimum": "minimum among constituent elements (unweighted)",
    "maximum": "maximum among constituent elements (unweighted)",
    "range": "maximum minus minimum",
    "mean": "atomic-fraction-weighted arithmetic mean",
    "avg_dev": "atomic-fraction-weighted absolute deviation from weighted mean",
    "mode": "property of most abundant element (np.isclose weight ties); smallest property value breaks ties",
}


def feature_definitions(featurizer: ElementProperty) -> list[dict]:
    entries = []
    for z in range(1, 119):
        symbol = Element.from_Z(z).symbol
        entries.append({
            "name": f"fraction_{symbol}", "representation": "fractions",
            "active_in": ["fractions", "combined"], "category": "stoichiometry_identity",
            "definition": f"Atomic fraction of {symbol} (Z={z}); fixed vocabulary Z=1..118",
            "source": "Pymatgen composition parsing; rational canonical atomic fractions",
            "units": "dimensionless", "property": symbol,
            "potential_redundancy": "fractions sum to one; correlated with elemental statistics",
            "limitations": "Identity only; unseen-element effects cannot be learned from absence",
        })
    for prop in featurizer.features:
        category, definition, unit = PROPERTIES[prop]
        table = Path(featurizer.data_source.data_dir) / f"{prop}.table"
        for stat in featurizer.stats:
            entries.append({
                "name": f"MagpieData {stat} {prop}", "representation": "magpie_full",
                "active_in": [] if prop == "GSbandgap" else ["magpie_safe", "combined"],
                "category": category, "definition": f"{definition}; {STATS[stat]}",
                "property": prop, "statistic": stat, "units": unit,
                "source": "Matminer 0.9.3 MagpieData packaged elemental table; Ward et al. 2016/2018",
                "source_table_sha256": sha256(table),
                "potential_redundancy": "range=max-min; correlated valence totals and extrema",
                "limitations": (
                    "Excluded before fitting: target-adjacent elemental gap; no claim it contains compound labels"
                    if prop == "GSbandgap" else
                    "Elemental property statistic; no compound phase/oxidation/structure information; table provenance not independently remeasured"
                ),
            })
    return entries


def featurize_formulas(formulas: list[str]) -> tuple[dict[str, np.ndarray], list[dict]]:
    f = ElementProperty.from_preset("magpie", impute_nan=False)
    definitions = feature_definitions(f)
    if len(f.feature_labels()) != 132 or len(set(f.feature_labels())) != 132:
        raise ValueError("Installed Magpie preset differs from frozen 132-feature definition")
    fractions, magpie = [], []
    by_identity = {}
    for formula in formulas:
        parts = composition_parts(formula)
        identity = tuple(parts.items())
        if identity not in by_identity:
            vector = np.zeros(118)
            for element, amount in parts.items():
                vector[Element(element).Z - 1] = float(amount)
            # Sorted, canonical elemental input also fixes mode ties and formula ordering.
            descriptor = f.featurize(Composition({e: float(v) for e, v in parts.items()}))
            by_identity[identity] = (vector, np.asarray(descriptor, dtype=float))
        a, b = by_identity[identity]
        fractions.append(a)
        magpie.append(b)
    a, full = np.asarray(fractions), np.asarray(magpie)
    safe_indices = [i for i, name in enumerate(f.feature_labels()) if not name.endswith(" GSbandgap")]
    b = full[:, safe_indices]
    return {"fractions": a, "magpie_full": full, "magpie_safe": b,
            "combined": np.column_stack([a, b])}, definitions


def quality(matrix: np.ndarray, names: list[str]) -> dict:
    constants, near, duplicates = [], [], []
    for j, name in enumerate(names):
        values, counts = np.unique(matrix[np.isfinite(matrix[:, j]), j], return_counts=True)
        if len(values) <= 1:
            constants.append(name)
        elif counts.max() / len(matrix) >= 0.99:
            near.append(name)
        for k in range(j):
            if np.array_equal(matrix[:, j], matrix[:, k], equal_nan=True):
                duplicates.append([names[k], name])
    complete_variable = [j for j in range(len(names))
                         if np.isfinite(matrix[:, j]).all() and np.ptp(matrix[:, j]) > 0]
    redundant = []
    if len(complete_variable) > 1:
        correlation = np.corrcoef(matrix[:, complete_variable], rowvar=False)
        for i, j in zip(*np.where(np.triu(np.abs(correlation) >= 0.98, k=1)), strict=True):
            redundant.append({"a": names[complete_variable[i]], "b": names[complete_variable[j]],
                              "r": float(correlation[i, j])})
    return {"shape": list(matrix.shape), "missing_values": int(np.isnan(matrix).sum()),
            "infinite_values": int(np.isinf(matrix).sum()), "constant_columns": constants,
            "near_constant_columns": near, "duplicate_columns": duplicates,
            "high_correlation_complete_columns": redundant,
            "filtering": "Descriptive only; no columns removed based on this audit"}


def generate_features(root: Path, rows: pd.DataFrame) -> dict[str, np.ndarray]:
    started = time.perf_counter()
    out = root / "results/features"
    cache = out / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    matrices, manifest = featurize_formulas(rows.original_formula.tolist())
    if any(np.isinf(x).any() for x in matrices.values()):
        raise ValueError("Infinite feature values require investigation")
    for entry, column in zip(manifest, np.column_stack([matrices["fractions"], matrices["magpie_full"]]).T, strict=True):
        entry["missingness"] = {"count": int(np.isnan(column).sum()), "fraction": float(np.isnan(column).mean()),
                                "policy": "upstream impute_nan=False; train-only median with indicators"}
    write_json(out / "feature_manifest.json", {"features": manifest, "stoichiometric_preset":
               "Magpie ElementProperty includes no separate stoichiometric norms; fractions encode stoichiometry",
               "external_target_audit": "GSbandgap six statistics cached but excluded; remaining fixed tables do not access dataset compound labels"})
    audits = {}
    for representation, matrix in matrices.items():
        np.save(cache / f"{representation}.npy", matrix, allow_pickle=False)
        names = [e["name"] for e in manifest if representation in e["active_in"]]
        if representation == "magpie_full":
            names = [e["name"] for e in manifest if e["representation"] == "magpie_full"]
        audits[representation] = quality(matrix, names)
    rows[["sample_id", "canonical_id"]].to_csv(cache / "row_index.csv", index=False)
    write_json(out / "quality.json", {"representations": audits, "failures": [],
               "source_input_sha256": hashlib.sha256(rows[["sample_id", "canonical_id", "original_formula"]].to_csv(index=False).encode()).hexdigest(),
               "feature_code_sha256": sha256(Path(__file__)),
               "raw_sha256": sha256(root / "data/raw/matbench_expt_gap.json.gz"),
               "canonical_consistency": all(
                   all(np.array_equal(matrices[r][idx[0]], matrices[r][i], equal_nan=True)
                       for i in idx) for idx in rows.groupby("canonical_id").indices.values()
                   for r in matrices),
               "cache_bytes": sum(p.stat().st_size for p in cache.iterdir()),
               "duration_seconds": time.perf_counter() - started,
               "cache_sha256": {p.name: sha256(p) for p in sorted(cache.iterdir())}})
    return matrices


def load_features(root: Path, rows: pd.DataFrame) -> dict[str, np.ndarray]:
    cache = root / "results/features/cache"
    quality_path = root / "results/features/quality.json"
    audit = json.loads(quality_path.read_text())
    input_hash = hashlib.sha256(rows[["sample_id", "canonical_id", "original_formula"]].to_csv(index=False).encode()).hexdigest()
    if input_hash != audit["source_input_sha256"]:
        raise ValueError("Feature row alignment or formula provenance mismatch")
    if audit["feature_code_sha256"] != sha256(Path(__file__)):
        raise ValueError("Feature implementation changed; regenerate cache")
    for name, expected in audit["cache_sha256"].items():
        if sha256(cache / name) != expected:
            raise ValueError("Feature cache checksum mismatch")
    index = pd.read_csv(cache / "row_index.csv")
    if not index.equals(rows[["sample_id", "canonical_id"]].reset_index(drop=True)):
        raise ValueError("Feature row alignment mismatch")
    return {name: np.load(cache / f"{name}.npy", allow_pickle=False)
            for name in audit["representations"]}
