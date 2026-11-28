"""Small CPU baselines, common lockbox, and development-only parameter selection."""

import json
import logging
import pickle
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupShuffleSplit
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .chemistry import composition_parts
from .data import audit_rows, environment, load_official, sha256, write_json
from .evaluation import aggregate_predictions, validate_predictions, verify_saved_metrics
from .features import load_features
from .splits import ROLES, make_splits, validate_splits


def active_roles(rows: pd.DataFrame, prospective: pd.DataFrame, config: dict) -> pd.DataFrame:
    """Common test/calibration from original system fold 0; resplit only unlocked pool."""
    ref = prospective[(prospective.regime == config["reference_outer_regime"]) &
                      (prospective.fold == config["reference_outer_fold"])].copy()
    ref["fold"] = 0
    random = ref.copy()
    pool = random[random.role.isin(["train", "development"])]
    splitter = GroupShuffleSplit(n_splits=1, test_size=config["random_development_fraction"],
                                random_state=config["seed"] + 200)
    train, dev = next(splitter.split(pool, groups=pool.canonical_id))
    random.loc[pool.index[train], "role"] = "train"
    random.loc[pool.index[dev], "role"] = "development"
    random["regime"] = "random_composition"
    manifest = pd.concat([ref, random], ignore_index=True)
    validate_splits(manifest, set(rows.sample_id), require_outer_partition=False)
    for role in ("calibration", "test"):
        blocks = [set(b.sample_id) for _, b in manifest[manifest.role == role].groupby("regime")]
        if blocks[0] != blocks[1]:
            raise ValueError("Cross-regime lockbox mismatch")
    return manifest


def chemical_metadata(part: pd.DataFrame, train: pd.DataFrame, pairs: pd.DataFrame) -> pd.DataFrame:
    part = part.copy()
    elements = {e for f in train.original_formula for e in composition_parts(f)}
    part["seen_system"] = part.chemical_system.isin(train.chemical_system)
    part["unseen_element"] = [bool(set(composition_parts(f)) - elements) for f in part.original_formula]
    anchors = set(train.canonical_id)
    eligible = set(pairs.loc[pairs.id_a.isin(anchors), "id_b"]) | set(pairs.loc[pairs.id_b.isin(anchors), "id_a"])
    part["strict_analogue"] = part.canonical_id.isin(eligible)
    return part


def partition_diagnostics(rows: pd.DataFrame, roles: pd.DataFrame, pairs: pd.DataFrame) -> pd.DataFrame:
    output = []
    for (regime, fold), assignment in roles.groupby(["regime", "fold"]):
        train = rows[rows.sample_id.isin(assignment.loc[assignment.role == "train", "sample_id"])]
        for role in ROLES:
            part = rows[rows.sample_id.isin(assignment.loc[assignment.role == role, "sample_id"])]
            part = chemical_metadata(part, train, pairs)
            unique = part.drop_duplicates("canonical_id")
            output.append({"regime": regime, "fold": int(fold), "role": role,
                           "records": len(part), "compositions": part.canonical_id.nunique(),
                           "systems": part.chemical_system.nunique(),
                           "seen_system_compositions": int(unique.seen_system.sum()),
                           "unseen_system_compositions": int((~unique.seen_system).sum()),
                           "unseen_element_compositions": int(unique.unseen_element.sum()),
                           "strict_analogue_compositions": int(unique.strict_analogue.sum()),
                           "analogue_coverage": float(unique.strict_analogue.mean()),
                           "target_mean_eV": part.gap_eV.mean(), "target_median_eV": part.gap_eV.median(),
                           "target_std_eV": part.gap_eV.std(), "target_min_eV": part.gap_eV.min(),
                           "target_max_eV": part.gap_eV.max(), "zero_records": int((part.gap_eV == 0).sum()),
                           "positive_records": int((part.gap_eV > 0).sum()),
                           "primary_window_records": int(part.gap_eV.between(0.8, 2.5).sum()),
                           "primary_window_prevalence": float(part.gap_eV.between(0.8, 2.5).mean())})
    return pd.DataFrame(output)


def make_model(name: str, params: dict, config: dict) -> Pipeline:
    parameters = {**config.get("fixed_parameters", {}).get(name, {}), **params}
    if name == "dummy":
        estimator = DummyRegressor(strategy="median")
    elif name == "ridge":
        estimator = Ridge(**parameters)
    elif name == "random_forest":
        estimator = RandomForestRegressor(**parameters, random_state=config["seed"])
    elif name == "knn":
        estimator = KNeighborsRegressor(**parameters)
    elif name == "xgboost":
        from xgboost import XGBRegressor

        estimator = XGBRegressor(**parameters, random_state=config["seed"])
    else:
        raise ValueError(f"Unknown model {name}")
    steps = [("imputer", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True))]
    if name in ("ridge", "knn"):
        steps.append(("scaler", StandardScaler()))
    return Pipeline([*steps, ("model", estimator)])


def nonnegative(values) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("Nonfinite model predictions")
    return np.maximum(values, 0)


def select_model(name: str, x_train, y_train, x_dev, y_dev, config: dict):
    """No test/calibration arguments or access; deterministic grid-order tie break."""
    best = None
    trials = []
    for index, params in enumerate(config["models"][name]):
        model = make_model(name, params, config)
        started = time.perf_counter()
        model.fit(x_train, y_train)
        fit_seconds = time.perf_counter() - started
        raw = model.predict(x_dev)
        score = float(np.mean(np.abs(nonnegative(raw) - np.asarray(y_dev))))
        trial = {"candidate": index, "parameters": params, "development_mae_eV": score,
                 "fit_seconds": fit_seconds}
        trials.append(trial)
        if best is None or score < best[0]:
            best = (score, model, raw, params, fit_seconds)
    return best, trials


def training_development(rows: pd.DataFrame, assignment: pd.DataFrame):
    """Extract permitted labels before the modelling runner receives any data."""
    return tuple(rows[rows.sample_id.isin(assignment.loc[assignment.role == role, "sample_id"])].copy()
                 for role in ("train", "development"))


def run_permitted(rows: pd.DataFrame, features: dict, roles: pd.DataFrame,
                  pairs: pd.DataFrame, conflicts: set[str], config: dict, local: Path) -> dict:
    """Input rows must contain only train/development labels; forbidden IDs rejected."""
    forbidden = set(roles.loc[roles.role.isin(["test", "calibration"]), "sample_id"])
    if set(rows.sample_id) & forbidden:
        raise ValueError("Held-out labels passed to model selection")
    predictions, trials, fitted = [], [], []
    positions = {s: i for i, s in enumerate(rows.sample_id)}
    for (regime, fold), assignment in roles.groupby(["regime", "fold"]):
        train, dev = training_development(rows, assignment)
        for representation in config["representations"]:
            x = features[representation]
            a, b = [positions[s] for s in train.sample_id], [positions[s] for s in dev.sample_id]
            for name in config["models"]:
                logging.info("Development fit %s/%s/%s", regime, representation, name)
                best, search = select_model(name, x[a], train.gap_eV, x[b], dev.gap_eV, config)
                _, model, raw, params, seconds = best
                trials.extend({"regime": regime, "fold": int(fold), "representation": representation,
                               "model": name, **t} for t in search)
                for sensitivity in ("primary", "exclude_conflicts"):
                    fit_train, fit_dev = train, dev
                    fitted_model, predicted_raw = model, raw
                    sensitivity_seconds = 0.0
                    if sensitivity == "exclude_conflicts":
                        fit_train = train[~train.canonical_id.isin(conflicts)]
                        fit_dev = dev[~dev.canonical_id.isin(conflicts)]
                        fitted_model = make_model(name, params, config)
                        started = time.perf_counter()
                        fitted_model.fit(x[[positions[s] for s in fit_train.sample_id]], fit_train.gap_eV)
                        sensitivity_seconds = time.perf_counter() - started
                        predicted_raw = fitted_model.predict(x[[positions[s] for s in fit_dev.sample_id]])
                    predicted = nonnegative(predicted_raw)
                    block = chemical_metadata(fit_dev, fit_train, pairs)
                    block["model"], block["representation"], block["regime"] = name, representation, regime
                    block["fold"], block["partition"], block["sensitivity"] = int(fold), "development", sensitivity
                    block["predicted_gap_eV"], block["unclipped_gap_eV"] = predicted, predicted_raw
                    block["signed_error_eV"] = predicted - block.gap_eV
                    block["absolute_error_eV"] = block.signed_error_eV.abs()
                    predictions.append(block)
                    model_path = local / f"{regime}_{representation}_{name}_{sensitivity}.pkl"
                    model_path.write_bytes(pickle.dumps(fitted_model, protocol=5))
                    fitted.append({"regime": regime, "fold": int(fold), "representation": representation,
                                   "model": name, "sensitivity": sensitivity, "parameters": params,
                                   "fit_seconds": seconds if sensitivity == "primary" else sensitivity_seconds,
                                   "model_bytes": model_path.stat().st_size, "model_sha256": sha256(model_path),
                                   "train_records": len(fit_train), "development_records": len(fit_dev),
                                   "training_ids_sha256": __import__("hashlib").sha256("\n".join(fit_train.sample_id).encode()).hexdigest()})
    predictions = pd.concat(predictions, ignore_index=True)
    validate_predictions(predictions, roles)
    for (regime, _fold, _model, _representation, sensitivity), block in predictions.groupby(
        ["regime", "fold", "model", "representation", "sensitivity"]
    ):
        permitted_dev = set(roles.loc[(roles.regime == regime) & (roles.role == "development"), "sample_id"]) & set(rows.sample_id)
        if sensitivity == "exclude_conflicts":
            permitted_dev -= set(rows.loc[rows.canonical_id.isin(conflicts), "sample_id"])
        if set(block.sample_id) != permitted_dev:
            raise ValueError("Incomplete development predictions")
    predictions.to_csv(local / "development_predictions.csv", index=False)
    metrics = aggregate_predictions(pd.read_csv(local / "development_predictions.csv"))
    metrics.to_csv(local / "metrics_complete.csv", index=False)
    verify_saved_metrics(local / "development_predictions.csv", local / "metrics_complete.csv")
    return {"metrics": metrics, "trials": trials, "fitted": fitted}


def run_baselines(root: Path, smoke: bool = False) -> dict:
    started = time.perf_counter()
    config_path = root / "configs/baselines.json"
    config = json.loads(config_path.read_text())
    raw, provenance = load_official(root)
    rows = audit_rows(raw)
    audit_config = json.loads((root / "configs/audit.json").read_text())
    prospective = make_splits(rows, audit_config)
    saved = pd.read_csv(root / "results/splits/prospective_roles.csv")
    pd.testing.assert_frame_equal(prospective, saved)
    roles = active_roles(rows, prospective, config)
    pairs = pd.read_csv(root / "results/audits/substitution_pairs.csv", usecols=["id_a", "id_b"])
    out = root / "results/baselines" / ("smoke" if smoke else "")
    local = out / "local"
    local.mkdir(parents=True, exist_ok=True)
    roles.to_csv(local / "active_roles.csv", index=False)
    # Descriptive exposure, isolated from selection. No predictive held-out outcomes.
    partition_diagnostics(rows, prospective, pairs).to_csv(out / "prospective_diagnostics.csv", index=False)
    partition_diagnostics(rows, roles, pairs).to_csv(out / "active_diagnostics.csv", index=False)
    eligible = pd.read_csv(root / "results/audits/element_holdout_feasibility.csv")
    eligible["selected_for_future"] = eligible.element.isin(config["element_holdouts"])
    if not eligible.loc[eligible.selected_for_future, "eligible_by_size"].all():
        raise ValueError("Future holdout is not size-eligible")
    eligible.to_csv(out / "element_holdout_selection.csv", index=False)
    features = load_features(root, rows)
    conflicts = set(rows.groupby("canonical_id").gap_eV.agg(lambda x: x.max() - x.min()).loc[lambda x: x > 1e-12].index)
    # Freeze protocol, configuration and assignments before the first fit.
    frozen = {"protocol_sha256": sha256(root / "research/protocol.md"),
              "config_sha256": sha256(config_path), "configuration": config,
              "active_roles_sha256": sha256(local / "active_roles.csv"),
              "raw_sha256": provenance["sha256"], "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
              "selection_label_roles": ["train", "development"],
              "test_predictions_generated": False, "calibration_predictions_generated": False}
    freeze_path = out / "freeze.json"
    if freeze_path.exists():
        prior = json.loads(freeze_path.read_text())
        for key in ("protocol_sha256", "config_sha256", "active_roles_sha256", "raw_sha256"):
            if prior[key] != frozen[key]:
                raise ValueError(f"Frozen input changed: {key}; record a protocol amendment first")
        frozen = prior
    else:
        write_json(freeze_path, frozen)
    permitted = ~rows.sample_id.isin(roles.loc[roles.role.isin(["calibration", "test"]), "sample_id"])
    if smoke:
        allowed_ids = set()
        for _, assignment in roles.groupby("regime"):
            for role in ("train", "development"):
                allowed_ids.update(assignment.loc[assignment.role == role, "sample_id"].head(50))
        permitted &= rows.sample_id.isin(allowed_ids)
        config = json.loads(json.dumps(config))
        config["representations"] = ["magpie_safe"]
        config["models"] = {k: v[:1] for k, v in config["models"].items()}
        config["fixed_parameters"]["random_forest"]["n_estimators"] = 5
        config["fixed_parameters"]["xgboost"]["n_estimators"] = 5
    output = run_permitted(rows.loc[permitted].reset_index(drop=True),
                           {k: v[permitted.to_numpy()] for k, v in features.items()}, roles,
                           pairs, conflicts, config, local)
    # Suppress tiny subgroup errors in shared aggregate outputs; full local metrics retained.
    public = output["metrics"].copy()
    metric_columns = [c for c in public if c.endswith("eV") or c in ["r2", "overprediction_fraction", "underprediction_fraction"]]
    public.loc[public.records < 10, metric_columns] = np.nan
    public.to_csv(out / "metrics.csv", index=False)
    write_json(out / "search_results.json", {"trials": output["trials"], "selected_fits": output["fitted"]})
    env = environment()
    env["packages"]["xgboost"] = version("xgboost")
    files = [*out.glob("*.csv"), out / "freeze.json", out / "search_results.json",
             local / "development_predictions.csv", local / "metrics_complete.csv", local / "active_roles.csv"]
    manifest = {**frozen, "smoke": smoke, "executed_configuration": config,
                "environment": env, "duration_seconds": time.perf_counter() - started,
                "code_sha256": {str(p.relative_to(root)): sha256(p) for directory in ("src", "scripts")
                                for p in sorted((root / directory).rglob("*.py"))},
                "feature_manifest_sha256": sha256(root / "results/features/feature_manifest.json"),
                "feature_audit_sha256": sha256(root / "results/features/quality.json"),
                "openmp_manifest_sha256": sha256(root / "results/manifests/openmp.json") if (root / "results/manifests/openmp.json").exists() else None,
                "output_sha256": {str(p.relative_to(root)): sha256(p) for p in files},
                "prediction_metric_consistency": True, "model_selection_access": "train/development only",
                "overlapping_outer_folds_not_fitted": [1, 2, 3, 4]}
    write_json(out / "manifest.json", manifest)
    return manifest
