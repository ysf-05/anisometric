"""Do calculated materials help predict measured ones? See research/atlas_protocol.md."""

from __future__ import annotations

import json
import pickle

import lightgbm as lgb
import numpy as np
import pandas as pd

from bandgap_atlas import v2_stage_a as sa
from bandgap_atlas import v2_stage_b as sb
from bandgap_atlas.v2_protocol import balanced_group_folds

from . import features
from .data import LOCAL, ROOT
from .evaluate import clip, conformal
from .folds import assign, out_of_fold
from .network import predict as network_predict

AUXILIARY = ("pbe_gap", "e_form", "log_bulk_modulus", "log_shear_modulus")


# ------------------------------------------------------------------ auxiliary
# Which family supplies each estimate to the measured-property models. See Amendment 1.
SERVED_FAMILY = {"pbe_gap": "net", "e_form": "net", "log_bulk_modulus": "lgbm", "log_shear_modulus": "lgbm"}


def member(name: str, fold: int, x: np.ndarray, family: str | None = None) -> np.ndarray:
    if (family or SERVED_FAMILY[name]) == "net":
        with np.load(LOCAL / f"net_{name}_{fold}.npz") as arrays:
            return network_predict({k: arrays[k] for k in arrays.files}, x)
    return lgb.Booster(model_file=str(LOCAL / f"lgbm_{name}_{fold}.txt")).predict(x, num_threads=2)


def auxiliary(rows: pd.DataFrame, x: np.ndarray) -> np.ndarray:
    """Calculated-property estimates, each from models that never saw the row's chemical system."""
    folds = assign(rows.chemical_system, json.loads((LOCAL / "folds.json").read_text()))
    out = [clip(name, out_of_fold(np.column_stack([member(name, k, x) for k in range(5)]), folds)) for name in AUXILIARY]
    return np.column_stack(out)


def database_values(plausible_only: bool = True) -> pd.DataFrame:
    """The four calculated properties by composition, in model units.

    With ``plausible_only``, a value outside the 99% range of its own out-of-fold estimate is dropped (Amendment 4).
    """
    mp = pd.read_pickle(LOCAL / "mp.pkl").set_index("canonical_id")
    values = pd.DataFrame({"pbe_gap": mp.pbe_gap, "e_form": mp.e_form, "log_bulk_modulus": np.log10(mp.bulk_modulus),
                           "log_shear_modulus": np.log10(mp.shear_modulus)})[list(AUXILIARY)]
    if plausible_only:
        for name in AUXILIARY:
            with np.load(LOCAL / f"oof_{name}.npz") as oof:
                score = np.abs(oof["point"] - values[name].to_numpy(float)) / oof["scale"]
            values[name] = values[name].mask(score > conformal(score[np.isfinite(score)], 0.99))
    return values


def substituted(rows: pd.DataFrame, estimates: np.ndarray, plausible_only: bool = True) -> np.ndarray:
    """The database value where a plausible one exists, otherwise the estimate. Absence is never visible."""
    known = database_values(plausible_only).reindex(rows.canonical_id).to_numpy(float)
    return np.where(np.isfinite(known), known, estimates)


def stored_energy(rows: pd.DataFrame) -> np.ndarray:
    return pd.read_pickle(LOCAL / "mp.pkl").set_index("canonical_id").e_form.reindex(rows.canonical_id).to_numpy(float)


# ----------------------------------------------------------------- statistics
def paired_bootstrap(loss: pd.DataFrame, a: str, b: str, draws: int = 2000, seed: int = 20261230) -> dict:
    """``loss`` has one row per composition (repeat-averaged), a chemical_system column and one column per arm."""
    systems = loss.chemical_system.unique()
    grouped = loss.groupby("chemical_system")
    totals = grouped[[a, b]].sum().loc[systems].to_numpy()
    counts = grouped.size().loc[systems].to_numpy()
    rng = np.random.default_rng(seed)
    deltas = np.empty(draws)
    for i in range(draws):
        w = np.bincount(rng.integers(len(systems), size=len(systems)), minlength=len(systems))
        deltas[i] = (w @ (totals[:, 0] - totals[:, 1])) / (w @ counts)
    return {"delta": float((loss[a] - loss[b]).mean()), "lower": float(np.quantile(deltas, 0.025)),
            "upper": float(np.quantile(deltas, 0.975))}


# ------------------------------------------------------------------- band gap
def _fit_member(spec: dict, x: np.ndarray, y: np.ndarray, extra: np.ndarray | None, idx: np.ndarray, seed_offset: int = 0):
    params = {k: v for k, v in spec["params"].items() if k != "target"}
    base = x if spec.get("columns") is None else x[:, spec["columns"]]
    if extra is not None:
        base = np.column_stack([base, extra])
    learner = sa.make_learner("lgbm", params, threads=2, seed=sa.SEED + seed_offset)
    learner.fit(base[idx], y[idx])
    return learner, base


def band_gap(units: list[tuple[int, int]] | None = None) -> pd.DataFrame:
    """Per-record predictions of every arm on the 15 Version 2 test splits."""
    base = sb.load_full(ROOT)
    rows, y = base.rows, base.rows.gap_eV.to_numpy(float)
    d2 = pickle.loads((sb.LOCAL / "d2_full.pkl").read_bytes())["d2"]
    x = np.column_stack([base.X["D0"], d2])
    wide = np.column_stack([x, base.X["FR"]])
    aux = auxiliary(rows, wide)
    known = substituted(rows, aux, plausible_only=False)
    np.save(LOCAL / "band_gap_auxiliary.npy", aux)
    manifest = pd.read_csv(ROOT / "results/study/local/v2_partitions.csv")
    out = []
    for repeat, fold in units or [(r, f) for r in range(3) for f in range(5)]:
        stored = pickle.loads((sb.LOCAL / f"units/B_r{repeat}_f{fold}/e1a.pkl").read_bytes())["payload"]["E1a_mean"]
        roles = sb.unit_roles(manifest, rows, "B_evaluation", repeat, fold)
        test = stored["preds"]["outer_test"]["idx"]
        if not np.array_equal(test, roles["outer_test"]):
            raise ValueError("Stored predictions and regenerated split disagree")
        frame = rows.iloc[test][["canonical_id", "chemical_system"]].assign(repeat=repeat, fold=fold, y=y[test],
                                                                          version2=stored["preds"]["outer_test"]["point"])
        calibration = roles["calibration"]
        for arm, extra in (("refit", None), ("taught", aux), ("looked_up", known)):
            test_members, cal_members = [], []
            for spec in stored["spec"]["members"]:
                learner, matrix = _fit_member(spec, x, y, extra, roles["fit"])
                test_members.append(sa.clip(learner.predict(matrix[test])))
                cal_members.append(sa.clip(learner.predict(matrix[calibration])))
            frame[arm] = np.mean(test_members, axis=0)
            pc = np.mean(cal_members, axis=0)
            if arm != "refit":
                lo, hi, _ = sb.mondrian_interval(rows.canonical_id.to_numpy()[calibration], y[calibration], pc, frame[arm].to_numpy(), 0.9)
                frame[f"{arm}_lo"], frame[f"{arm}_hi"] = lo, hi
        lo, hi = (pickle.loads((sb.LOCAL / f"units/B_r{repeat}_f{fold}/e1a.pkl").read_bytes())["payload"]["intervals"]
                  [("E1a_mean", "U4_mondrian_zero", 0.9)][k] for k in ("lo", "hi"))
        frame["version2_lo"], frame["version2_hi"] = lo, hi
        out.append(frame)
        print(repeat, fold, {a: round(sa.cb_mae(frame.y, frame[a], frame.canonical_id), 4)
                             for a in ("version2", "refit", "taught", "looked_up")}, flush=True)
    return pd.concat(out, ignore_index=True)


def without_metals() -> pd.DataFrame:
    """Amendment 2: the same splits with every zero-gap record removed from training and testing.

    With no metals left, nothing about how the dataset was assembled can hint that a material is not one.
    """
    base = sb.load_full(ROOT)
    rows, y = base.rows, base.rows.gap_eV.to_numpy(float)
    d2 = pickle.loads((sb.LOCAL / "d2_full.pkl").read_bytes())["d2"]
    x = np.column_stack([base.X["D0"], d2])
    aux = auxiliary(rows, np.column_stack([x, base.X["FR"]]))
    arms = {"measurements": None, "taught": aux, "looked_up": substituted(rows, aux, plausible_only=False)}
    manifest = pd.read_csv(ROOT / "results/study/local/v2_partitions.csv")
    out = []
    for repeat, fold in [(r, f) for r in range(3) for f in range(5)]:
        spec = pickle.loads((sb.LOCAL / f"units/B_r{repeat}_f{fold}/e1a.pkl").read_bytes())["payload"]["E1a_mean"]["spec"]
        roles = sb.unit_roles(manifest, rows, "B_evaluation", repeat, fold)
        train, test = (roles[k][y[roles[k]] > 0] for k in ("fit", "outer_test"))
        frame = rows.iloc[test][["canonical_id", "chemical_system"]].assign(repeat=repeat, fold=fold, y=y[test])
        for arm, extra in arms.items():
            members = []
            for one in spec["members"]:
                learner, matrix = _fit_member(one, x, y, extra, train)
                members.append(sa.clip(learner.predict(matrix[test])))
            frame[arm] = np.mean(members, axis=0)
        out.append(frame)
        print("without metals", repeat, fold, {a: round(sa.cb_mae(frame.y, frame[a], frame.canonical_id), 4) for a in arms}, flush=True)
    return pd.concat(out, ignore_index=True)


def filtered_band_gap() -> pd.DataFrame:
    """Amendment 4: the looked-up arm again, without implausible database values."""
    base = sb.load_full(ROOT)
    rows, y = base.rows, base.rows.gap_eV.to_numpy(float)
    d2 = pickle.loads((sb.LOCAL / "d2_full.pkl").read_bytes())["d2"]
    x = np.column_stack([base.X["D0"], d2])
    extra = substituted(rows, auxiliary(rows, np.column_stack([x, base.X["FR"]])))
    manifest = pd.read_csv(ROOT / "results/study/local/v2_partitions.csv")
    out = []
    for repeat, fold in [(r, f) for r in range(3) for f in range(5)]:
        spec = pickle.loads((sb.LOCAL / f"units/B_r{repeat}_f{fold}/e1a.pkl").read_bytes())["payload"]["E1a_mean"]["spec"]
        roles = sb.unit_roles(manifest, rows, "B_evaluation", repeat, fold)
        test, calibration = roles["outer_test"], roles["calibration"]
        parts = [], []
        for one in spec["members"]:
            learner, matrix = _fit_member(one, x, y, extra, roles["fit"])
            for part, idx in zip(parts, (test, calibration), strict=True):
                part.append(sa.clip(learner.predict(matrix[idx])))
        point, pc = (np.mean(part, axis=0) for part in parts)
        lo, hi, _ = sb.mondrian_interval(rows.canonical_id.to_numpy()[calibration], y[calibration], pc, point, 0.9)
        out.append(rows.iloc[test][["canonical_id", "chemical_system"]].assign(repeat=repeat, fold=fold, y=y[test], filtered=point,
                                                                              filtered_lo=lo, filtered_hi=hi))
        print("filtered", repeat, fold, round(sa.cb_mae(y[test], point, rows.canonical_id.iloc[test]), 4), flush=True)
    return pd.concat(out, ignore_index=True)


# ---------------------------------------------------------- formation enthalpy
ENTHALPY = {"objective": "l1", "num_leaves": 15, "learning_rate": 0.03, "min_child_samples": 8, "feature_fraction": 0.3,
            "bagging_fraction": 0.8, "bagging_freq": 1, "lambda_l2": 1.0, "verbosity": -1, "num_threads": 2, "seed": 7}


def filtered_enthalpy(repeats: int = 3) -> pd.DataFrame:
    rows = pd.read_pickle(LOCAL / "enthalpy.pkl")
    x = features.cached(rows, "enthalpy")
    matrix, y = np.column_stack([x, substituted(rows, auxiliary(rows, x))]), rows.enthalpy.to_numpy(float)
    out = []
    for repeat in range(repeats):
        folds = rows.chemical_system.map(balanced_group_folds(rows.chemical_system, 5, 20270101 + repeat)).to_numpy()
        for fold in range(5):
            test = np.flatnonzero(folds == fold)
            idx = np.random.default_rng(100 * repeat + fold).permutation(np.flatnonzero(folds != fold))
            model = lgb.train(ENTHALPY, lgb.Dataset(matrix[idx], y[idx]), 700)
            out.append(rows.iloc[test][["canonical_id", "chemical_system"]].assign(repeat=repeat, fold=fold, y=y[test], filtered=model.predict(matrix[test])))
    return pd.concat(out, ignore_index=True)


def enthalpy(sizes: tuple[int, ...] = (), repeats: int = 3) -> pd.DataFrame:
    """Arms for measured formation enthalpy; ``sizes`` adds a learning curve over training-set size."""
    rows = pd.read_pickle(LOCAL / "enthalpy.pkl")
    x = features.cached(rows, "enthalpy")
    aux, y = auxiliary(rows, x), rows.enthalpy.to_numpy(float)
    known, database = substituted(rows, aux, plausible_only=False), stored_energy(rows)
    np.save(LOCAL / "enthalpy_auxiliary.npy", aux)
    calculated = aux[:, AUXILIARY.index("e_form")]
    arms = {"measurements": x, "taught": np.column_stack([x, aux]), "looked_up": np.column_stack([x, known])}
    out = []
    for repeat in range(repeats):
        mapping = balanced_group_folds(rows.chemical_system, 5, 20270101 + repeat)
        folds = rows.chemical_system.map(mapping).to_numpy()
        for fold in range(5):
            test, train = np.flatnonzero(folds == fold), np.flatnonzero(folds != fold)
            order = np.random.default_rng(100 * repeat + fold).permutation(train)
            for n in (*[s for s in sizes if s < len(train)], len(train)):
                idx = order[:n]
                frame = rows.iloc[test][["canonical_id", "chemical_system"]].assign(repeat=repeat, fold=fold, n=n if n < len(train) else -1,
                                                                                  y=y[test], median=np.median(y[idx]),
                                                                                  calculated=calculated[test], stored=database[test])
                for arm, matrix in arms.items():
                    model = lgb.train(ENTHALPY | {"min_child_samples": 8 if n > 400 else 4}, lgb.Dataset(matrix[idx], y[idx]), 700)
                    frame[arm] = model.predict(matrix[test])
                out.append(frame)
        print("repeat", repeat, flush=True)
    return pd.concat(out, ignore_index=True)


if __name__ == "__main__":
    import sys

    what = sys.argv[1]
    if what == "band_gap":
        band_gap().to_pickle(LOCAL / "transfer_band_gap.pkl")
    if what == "filtered":
        filtered_enthalpy().to_pickle(LOCAL / "transfer_filtered_enthalpy.pkl")
        filtered_band_gap().to_pickle(LOCAL / "transfer_filtered_band_gap.pkl")
    if what == "without_metals":
        without_metals().to_pickle(LOCAL / "transfer_without_metals.pkl")
    if what == "enthalpy":
        enthalpy((50, 100, 200, 400, 800)).to_pickle(LOCAL / "transfer_enthalpy.pkl")
