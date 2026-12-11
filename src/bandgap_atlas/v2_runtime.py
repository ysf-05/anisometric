"""Version 2 serving runtime: hash-bound native LightGBM models with exported preprocessing.

No pickle is read. A bundle is a directory with ``manifest.json`` (trusted by an
independently supplied SHA-256) and allowlisted ``.json``, ``.npz`` and ``.txt`` files.

Order of operations reproduces the evaluated research pipelines exactly:

* features: ``featurize_formulas`` (magpie_safe, fractions) and ``m10b_stage_a.d2_block``;
* preprocessing: median fill with frozen statistics, then missing indicators for the
  frozen indicator columns appended after the filled matrix (sklearn SimpleImputer with
  ``add_indicator=True, keep_empty_features=True``);
* model: native LightGBM booster; ``expm1`` when the target was ``log1p``; clip at 0;
* band gap E1a: members clipped individually, then averaged;
* band gap U4: Mondrian group chosen by the served point (< 0.1 eV), lower bound clipped at 0.
"""

from __future__ import annotations

import hashlib
import json
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

SCHEMA_VERSION = "2.0.0"
ALLOWED_SUFFIXES = {".json", ".npz", ".txt"}


class BundleError(ValueError):
    pass


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ------------------------------------------------------------------- features
def featurise(formula: str, atomic_fractions: dict[str, float], canonical_id: str, descriptor: str) -> np.ndarray:
    """One D2 row for a validated formula. ``descriptor`` is 'band_gap' or 'tc'.

    ``atomic_fractions`` are the property's own identity-policy fractions (the band-gap
    parser for band gap, exact parts for Tc), as used for the training D2 block.
    """
    from bandgap_atlas.features import featurize_formulas
    from bandgap_atlas.m10b_stage_a import d2_block

    matrices, _ = featurize_formulas([formula])
    rows = pd.DataFrame({"canonical_id": [canonical_id],
                         "atomic_fractions": [json.dumps({e: float(v) for e, v in atomic_fractions.items()})]})
    extra, _ = d2_block(rows)
    if descriptor == "band_gap":
        return np.column_stack([matrices["magpie_safe"], extra])[0]
    if descriptor == "tc":
        return np.column_stack([matrices["magpie_safe"], matrices["fractions"], extra])[0]
    raise BundleError(f"Unknown descriptor set {descriptor}")


# -------------------------------------------------------------------- models
class NativeLGBM:
    """Frozen median fill + missing indicators + native LightGBM text model."""

    def __init__(self, directory: Path, spec: dict):
        import lightgbm as lgb

        imp = spec["imputer"]
        if imp["strategy"] != "median" or not imp["keep_empty_features"] or not imp["add_indicator"]:
            raise BundleError("Unsupported preprocessing policy")
        self.spec = spec
        self.columns = np.asarray(spec["columns"], int)
        self.statistics = np.asarray(imp["statistics"], float)
        self.indicators = np.asarray(imp["indicator_features"], int)
        if len(self.statistics) != len(self.columns) or not np.isfinite(self.statistics).all():
            raise BundleError("Imputer state incompatible with the column selection")
        self.target = spec["target"]
        if self.target not in ("raw", "log1p"):
            raise BundleError("Unsupported target transform")
        self.booster = lgb.Booster(model_str=(directory / spec["file"]).read_text())
        expected = len(self.columns) + len(self.indicators)
        if self.booster.num_feature() != expected:
            raise BundleError("Booster feature count differs from the exported preprocessing")

    def transform(self, x: np.ndarray) -> np.ndarray:
        x = np.asarray(x, float)
        if x.ndim != 2 or np.isinf(x).any():
            raise BundleError("Invalid feature matrix")
        x = x[:, self.columns]
        missing = np.isnan(x)
        filled = np.where(missing, self.statistics, x)
        if len(self.indicators):
            filled = np.column_stack([filled, missing[:, self.indicators].astype(float)])
        return filled

    def raw(self, x: np.ndarray) -> np.ndarray:
        out = np.asarray(self.booster.predict(self.transform(x), num_threads=1), float)
        if self.target == "log1p":
            out = np.expm1(out)
        if not np.isfinite(out).all():
            raise BundleError("Nonfinite prediction")
        return out

    def predict(self, x: np.ndarray) -> np.ndarray:
        return np.maximum(self.raw(x), 0.0)


def mondrian_bounds(point: np.ndarray, quantiles: dict[str, float], threshold: float) -> tuple[np.ndarray, np.ndarray]:
    q = np.where(point < threshold, quantiles["predicted_zero"], quantiles["predicted_positive"])
    return np.maximum(point - q, 0.0), point + q


class BundleV2:
    def __init__(self, directory: Path, expected_manifest_sha256: str, check_versions: bool = True):
        self.directory = Path(directory).resolve()
        manifest_path = self.directory / "manifest.json"
        if not isinstance(expected_manifest_sha256, str) or sha256(manifest_path) != expected_manifest_sha256:
            raise BundleError("Bundle manifest does not match the trusted receipt")
        self.manifest = json.loads(manifest_path.read_text())
        if self.manifest["schema_version"] != SCHEMA_VERSION:
            raise BundleError("Unsupported bundle schema")
        if check_versions:
            for package, expected in self.manifest["runtime_versions"].items():
                if version(package) != expected:
                    raise BundleError(f"{package} differs from the verified runtime version")
        for name, digest in self.manifest["files_sha256"].items():
            path = self.directory / name
            if (Path(name).is_absolute() or ".." in Path(name).parts or path.is_symlink()
                    or not path.resolve().is_relative_to(self.directory)):
                raise BundleError("Unsafe artifact path")
            if path.suffix not in ALLOWED_SUFFIXES or not path.is_file() or sha256(path) != digest:
                raise BundleError(f"Artifact verification failed: {name}")
        self.models: dict[str, dict[str, NativeLGBM]] = {}
        self.support: dict[str, dict[str, np.ndarray]] = {}
        for prop, spec in self.manifest["properties"].items():
            listed = self.manifest["files_sha256"]
            for model in spec["models"].values():
                if model["file"] not in listed:
                    raise BundleError("Model outside the allowlist")
            self.models[prop] = {name: NativeLGBM(self.directory, m) for name, m in spec["models"].items()}
            if spec["support"]["arrays"] not in listed:
                raise BundleError("Support arrays outside the allowlist")
            with np.load(self.directory / spec["support"]["arrays"], allow_pickle=False) as arrays:
                self.support[prop] = {k: arrays[k] for k in arrays.files}

    def predict(self, prop: str, x: np.ndarray) -> dict:
        spec = self.manifest["properties"][prop]
        models = self.models[prop]
        members = {name: models[name].predict(x) for name in spec["point"]["members"]}
        point = np.mean(np.column_stack(list(members.values())), axis=1)  # members already clipped
        out = {"point": point, "members": members, "intervals": {}}
        interval = spec.get("interval")
        if interval:
            for level, qs in interval["quantiles"].items():
                out["intervals"][level] = mondrian_bounds(point, qs, interval["group_threshold"])
        return out
