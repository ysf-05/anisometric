"""Assemble the private serving bundle and its public receipt.

    python -m anisometric_atlas.bundle

The bundle holds model files and the calculated catalogue, so it stays under ``results/atlas/local``.
``results/atlas/receipt.json`` carries only counts and the manifest digest that serving must match.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from importlib.metadata import version

import lightgbm as lgb
import numpy as np
import pandas as pd

from . import features, measured
from .data import LOCAL, NOBLE, ROOT
from .evaluate import FLOOR, LEVELS, SCALE_PARAMS, SCALE_ROUNDS, conformal
from .folds import N_FOLDS, SEED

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
    "bulk": ("bulk_any", 10, "GPa", "estimate"),
    "shear": ("shear_any", 10, "GPa", "estimate"),
}


# A solid with a shear modulus above 1.5 times its bulk modulus would have a negative Poisson ratio.
# A few real framework solids do. In this snapshot such entries are mostly failed calculations (Co3BiO8:
# bulk 1, shear 66 GPa), and they would top any search for hard materials. They are treated as unknown.
MAX_SHEAR_TO_BULK = 1.5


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


def served_families(name: str) -> list[str]:
    """Networks where they are more accurate on their own, trees otherwise. Small enough for one CPU."""
    from .transfer import SERVED_FAMILY

    return [SERVED_FAMILY[name]]


def calculated_property(public: str, x: np.ndarray, folds: np.ndarray, mp: pd.DataFrame) -> dict:
    from .evaluate import clip, error_scale
    from .folds import out_of_fold
    from .train_calculated import target

    name, units, transform, minimum = CALCULATED[public]
    families, members = [], []
    for family in served_families(name):
        files = []
        for k in range(N_FOLDS):
            file = f"{name}_{family}_{k}" + (".npz" if family == "net" else ".txt")
            source = LOCAL / f"{family}_{name}_{k}{'.npz' if family == 'net' else '.txt'}"
            compact_network(source, TARGET / file) if family == "net" else shutil.copyfile(source, TARGET / file)
            files.append(file)
        families.append({"kind": "network" if family == "net" else "trees", "files": files})
        members.append(clip(name, out_of_fold(np.load(LOCAL / f"{family}_{name}_members.npy").astype(float), folds)))
    y = target(mp, name)
    residual = np.abs(np.mean(members, axis=0) - y)
    scale = error_scale(name, x, residual, folds)
    return {"families": families, "units": units, "transform": transform, "minimum": minimum, "basis": "estimate", "assisted": False,
            "public": True, "model_version": f"{VERSION}-{public}", "scale": scale_models(name, public, x, residual, scale, FLOOR[name])}


def measured_enthalpy(folds: dict[str, int], use_database: bool, use_filter: bool) -> tuple[dict, dict[str, int]]:
    """Five fold-held-out models of measured formation enthalpy, on the shared fold map."""
    from .evaluate import error_scale
    from .folds import assign
    from .transfer import ENTHALPY, auxiliary, substituted

    rows = pd.read_pickle(LOCAL / "enthalpy.pkl")
    x = features.cached(rows, "enthalpy")
    # Systems that exist only in the measured data join the shared map, so they too are never self-tested.
    extra = sorted(set(rows.chemical_system) - set(folds))
    folds = folds | {s: i % N_FOLDS for i, s in enumerate(extra)}
    aux = auxiliary(rows, x)
    inputs = np.column_stack([x, substituted(rows, aux, use_filter) if use_database else aux])
    fold, y = assign(rows.chemical_system, folds), rows.enthalpy.to_numpy(float)
    files, point = [], np.full(len(y), np.nan)
    for k in range(N_FOLDS):
        model = lgb.train(ENTHALPY, lgb.Dataset(inputs[fold != k], y[fold != k]), 700)
        files.append(f"formation_enthalpy_{k}.txt")
        model.save_model(TARGET / files[-1])
        point[fold == k] = model.predict(inputs[fold == k])
    residual = np.abs(point - y)
    FLOOR["enthalpy"] = 0.01
    scale = error_scale("enthalpy", x, residual, fold)
    print("enthalpy, shared folds: MAE", residual.mean())
    return {"families": [{"kind": "trees", "files": files}], "units": "eV/atom", "transform": "identity", "minimum": None, "basis": "measured_estimate",
            "assisted": True, "public": True, "model_version": f"{VERSION}-formation_enthalpy",
            "scale": scale_models("enthalpy", "formation_enthalpy", x, residual, scale, 0.01)}, folds


def serving_roles(rows: pd.DataFrame) -> pd.Series:
    """Original records keep their Version 2 role. New compositions follow their chemical system where it has one,
    and otherwise one system in five is kept back for calibration, as before."""
    from bandgap_atlas.v2_protocol import balanced_group_folds

    # Roles are per composition; three compositions have two records each.
    role = rows.canonical_id.map(pd.read_csv(LOCAL / "roles_band_gap.csv").set_index("canonical_id").role)
    if role[~rows.new].isna().any():
        raise ValueError("A measured composition has no serving role")
    role = role.where(role.isna() | (role == "calibration"), "train")
    system = role[~rows.new].groupby(rows.chemical_system[~rows.new]).first()
    unseen = rows.new & ~rows.chemical_system.isin(system.index)
    fold = balanced_group_folds(rows.chemical_system[unseen], 5, SEED)
    system = pd.concat([system, pd.Series({s: "calibration" if k == 0 else "train" for s, k in fold.items()})])
    return role.fillna(rows.chemical_system.map(system))


def band_gap(interval_choice: tuple[str, bool]) -> tuple[dict, dict]:
    """The Version 2 serving recipe with four more input columns and the measurements of Amendment 5."""
    from bandgap_atlas import v2_serving as sv
    from bandgap_atlas import v2_stage_a as sa
    from bandgap_atlas import v2_stage_b as sb

    from .measured import EDGES, dataset, margins

    data = dataset()
    rows, y = data["rows"], data["corrected"]
    role = serving_roles(rows)
    train, calibration = np.flatnonzero(role != "calibration"), np.flatnonzero(role == "calibration")
    x = np.column_stack([data["x"], data["ruled"]])
    receipt = json.loads((ROOT / "results/serving/receipt_build.json").read_text())["band_gap"]["members"]
    base = json.loads((ROOT / "results/serving/local/v2_bundle/manifest.json").read_text())["properties"]["band_gap"]["models"]
    models, points = {}, []
    for name, member in receipt.items():
        columns = np.r_[base[name]["columns"], np.arange(data["x"].shape[1], x.shape[1])]
        learner = sa.make_learner("lgbm", {k: v for k, v in member["selected_params"].items() if k != "target"}, threads=2)
        learner.fit(x[train][:, columns], y[train])
        models[name] = sv.export_pipeline(learner, columns, x.shape[1], "raw", TARGET, f"band_gap_{name}.txt")
        points.append(sa.clip(learner.predict(x[calibration][:, columns])))
    p = np.mean(points, axis=0)
    groups, signed = interval_choice
    ids, edges = rows.canonical_id.to_numpy()[calibration], EDGES[groups]
    reach = {str(level): margins(ids, y[calibration], p, edges, signed, level) for level in sb.LEVELS}
    if not np.isfinite(np.asarray(list(reach.values()))).all():
        raise ValueError("A calibration group is too small for its interval")
    check = sa.cb_mae(y[calibration], p, rows.canonical_id.to_numpy()[calibration])
    print("band gap, serving holdout: MAE", check)
    interval = {"group_threshold": edges[0], "edges": list(edges), "margins": reach, "calibration_unit": "composition maximum",
                "groups": np.bincount(np.digitize(p, edges), minlength=len(edges) + 1).tolist()}
    return {"model_version": "bandgap-atlas-e1a-v3.1", "models": models, "interval": interval,
            "added_compositions": {c: r for c, r in zip(rows.canonical_id[rows.new], role[rows.new], strict=True)}}, {"construction_holdout_mae_eV": check, "compositions": int(rows.canonical_id.iloc[calibration].nunique()),
                                                                       "training_compositions": int(rows.canonical_id.iloc[train].nunique()), "new_compositions": int(rows.new.sum()),
                                                                       "labels_replaced": int((~rows.new & (np.abs(data["corrected"] - data["y"]) > 1e-9)).sum())}


def main() -> None:
    from .report import OUT
    from .train_calculated import load
    from .transfer import database_values

    decision = json.loads((OUT / "decision.json").read_text())
    use_database = {k: bool(decision[k]["use_database_values"]) for k in ("band_gap", "formation_enthalpy")}
    if len(set(use_database.values())) != 1:
        raise ValueError("The bundle format uses one rule for both measured properties")
    use = use_database["band_gap"]
    use_filter = bool(decision["lookup_filter"]["use_filter"])
    if not use or not decision["measured"]["promoted"]:
        raise ValueError("This builder makes the model that passed Amendment 5")
    shutil.rmtree(TARGET, ignore_errors=True)
    TARGET.mkdir(parents=True)
    mp, x, mapping, folds = load()
    properties = {name: calculated_property(name, x, folds, mp) for name in CALCULATED}
    properties["formation_enthalpy"], mapping = measured_enthalpy(mapping, use, use_filter)
    gap, construction = band_gap((decision["measured"]["interval"]["groups"], decision["measured"]["interval"]["separate"]))
    raw = measured.structures()
    disputed = mp.canonical_id.isin(measured.ambiguous(raw)).to_numpy()
    (TARGET / "measured_gaps.json").write_text(json.dumps(measured.catalogue(), sort_keys=True))
    (TARGET / "folds.json").write_text(json.dumps(mapping))

    number = mp.mpid.str.extract(r"mp-(\d+)$")[0]
    (TARGET / "catalogue_text.json").write_text(json.dumps({k: mp[k].tolist() for k in ("canonical_id", "formula", "chemical_system")}))
    estimate = {name: np.load(LOCAL / f"oof_{name}.npz")["point"] for name in ("log_bulk_modulus", "log_shear_modulus")}
    failed = mp.shear_modulus > MAX_SHEAR_TO_BULK * mp.bulk_modulus
    mp = mp.assign(bulk_modulus=mp.bulk_modulus.mask(failed), shear_modulus=mp.shear_modulus.mask(failed))
    noble = mp.chemical_system.str.split("-").map(lambda s: bool(set(s) & NOBLE)).to_numpy()
    bulk, shear = (np.where(mp[c].notna(), mp[c], np.where(noble, np.nan, 10 ** estimate[f"log_{c}"])) for c in ("bulk_modulus", "shear_modulus"))
    # A calculated bulk modulus is only ever paired with its own shear modulus.
    bulk, shear = (np.where(shear > MAX_SHEAR_TO_BULK * bulk, np.nan, v) for v in (bulk, shear))
    np.savez_compressed(TARGET / "catalogue.npz", mpid=pd.to_numeric(number).fillna(-1).to_numpy(np.int64), structures=mp.structures.to_numpy(np.int32),
                        e_form=mp.e_form.to_numpy(np.float64), e_hull=mp.e_hull.to_numpy(np.float64), pbe_gap=mp.pbe_gap.to_numpy(np.float32),
                        magnetisation=mp.magnetisation.to_numpy(np.float32), bulk_modulus=mp.bulk_modulus.to_numpy(np.float32),
                        shear_modulus=mp.shear_modulus.to_numpy(np.float32), bulk_any=bulk.astype(np.float32), shear_any=shear.astype(np.float32),
                        gap_estimate=np.zeros(len(mp), np.float32), enthalpy_estimate=np.zeros(len(mp), np.float32))
    # What the measured-property models look up, in their own units and exactly as in training.
    lookup = database_values(use_filter).reindex(mp.canonical_id)
    with np.load(TARGET / "catalogue.npz") as arrays:
        columns = {k: arrays[k] for k in arrays.files}
    np.savez_compressed(TARGET / "catalogue.npz", **columns, **{f"lookup_{k}": lookup[k].to_numpy(np.float64) for k in lookup},
                        lookup_pbe_gap_agreed=lookup.pbe_gap.mask(disputed).to_numpy(np.float64),
                        # Only a value the model still leans on needs a caution.
                        suspect_gap=(~disputed & mp.pbe_gap.notna().to_numpy() & database_values(True).pbe_gap.reindex(mp.canonical_id).isna().to_numpy()))
    calibration = pd.read_csv(OUT / "stability_curve.csv")
    elements = mp[mp.n_elements == 1].chemical_system
    appearances = mp.chemical_system.str.split("-").explode().value_counts()
    manifest = {"contract": "anisometric-atlas-bundle-1", "version": VERSION, "snapshot": "mp_nostruct_20181018", "attribution": ATTRIBUTION, "seed": SEED,
                "feature_count": x.shape[1], "properties": properties, "band_gap": gap, "use_database_values": use,
                "lookup_filter": use_filter,
                "assistance": [{"estimate": public, "column": f"lookup_{name}"} for public, name in
                               (("pbe_gap", "pbe_gap"), ("formation_energy", "e_form"), ("bulk_modulus", "log_bulk_modulus"), ("shear_modulus", "log_shear_modulus"))],
                "band_gap_lookup": {"lookup_pbe_gap": "lookup_pbe_gap_agreed"},
                "stability_curve": {"relative_energy": calibration.predicted.tolist(), "share_within_50_meV": calibration.share_within_50_meV.tolist()},
                "map_columns": {k: {"column": c, "factor": f, "units": u, "basis": b} for k, (c, f, u, b) in MAP_COLUMNS.items()},
                "elements": sorted(elements), "max_shear_to_bulk": MAX_SHEAR_TO_BULK, "noble_gases": sorted(NOBLE), "rare_elements": sorted(e for e in elements if appearances.get(e, 0) < 100),
                "runtime_versions": {k: version(k) for k in ("lightgbm", "numpy", "scipy", "matminer", "pymatgen-core")}}

    def seal() -> str:
        manifest["files_sha256"] = {p.name: digest(p) for p in sorted(TARGET.iterdir()) if p.name != "manifest.json"}
        (TARGET / "manifest.json").write_text(json.dumps(manifest, sort_keys=True))
        return digest(TARGET / "manifest.json")

    fill_estimates(seal(), mp, x)
    final = seal()
    receipt = {"contract": "anisometric-atlas-receipt-1", "manifest_sha256": final, "version": VERSION, "band_gap_model_version": gap["model_version"],
               "compositions": len(mp), "chemical_systems": int(mp.chemical_system.nunique()), "bytes": sum(p.stat().st_size for p in TARGET.iterdir()),
               "band_gap_construction_check": construction, "use_database_values": use, "lookup_filter": use_filter, "elastic_entries_dropped": int(failed.sum()), "disputed_gap_entries": int(disputed.sum()), "measured_gaps": len(json.loads((TARGET / "measured_gaps.json").read_text())), "protocol": "research/atlas_protocol.md"}
    (OUT / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2))


def fill_estimates(manifest_sha256: str, mp: pd.DataFrame, x: np.ndarray) -> None:
    """Band gap and formation enthalpy for the whole catalogue, made by the same code that serves requests."""
    import sys

    sys.path.insert(0, str(ROOT / "inference"))
    sys.path.insert(0, str(ROOT / "secondary"))
    from atlas_engine import AssistedEngine, AtlasEngine
    from bandgap_engine.engine_v2 import CONFIG
    from bandgap_engine.schemas import BANDGAP

    trusted = json.loads(CONFIG.read_text())
    atlas = AtlasEngine(TARGET, expected_manifest_sha256=manifest_sha256)
    serving = ROOT / "results/serving/local"
    engine = AssistedEngine(serving / "v2_bundle", atlas=atlas, expected_manifest_sha256=trusted["trusted_bundle_manifest_sha256"],
                            application_reference=serving / "v2_application/application_reference.json",
                            expected_reference_sha256=trusted["trusted_application_reference_sha256"])
    gaps, enthalpies = [], []
    for start in range(0, len(mp), 4000):
        rows, block = mp.iloc[start:start + 4000], x[start:start + 4000]
        queries = [{"canonical_id": c, "chemical_system": s, "fractions": f} for c, s, f in zip(rows.canonical_id, rows.chemical_system, block[:, -118:], strict=True)]
        gaps.append(engine._native(engine.property(BANDGAP), queries, block[:, :-118])["point"])
        help_ = atlas.assistance(block, rows.canonical_id.tolist(), rows.chemical_system.tolist())
        enthalpies.append(atlas._raw("formation_enthalpy", np.column_stack([block, help_]), [atlas.folds.get(s, -1) for s in rows.chemical_system]))
    with np.load(TARGET / "catalogue.npz") as arrays:
        columns = {k: arrays[k] for k in arrays.files}
    enthalpy = np.concatenate(enthalpies)
    enthalpy[mp.n_elements.to_numpy() == 1] = 0.0  # zero by definition
    columns |= {"gap_estimate": np.concatenate(gaps).astype(np.float32), "enthalpy_estimate": enthalpy.astype(np.float32)}
    np.savez_compressed(TARGET / "catalogue.npz", **columns)


if __name__ == "__main__":
    main()
