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
from .folds import assign, out_of_fold

AUXILIARY = ("pbe_gap", "e_form", "log_bulk_modulus", "log_shear_modulus")
LOOKUP = ("pbe_gap", "e_form", "e_hull", "magnetisation", "bulk_modulus", "shear_modulus")


# ------------------------------------------------------------------ auxiliary
def auxiliary(rows: pd.DataFrame, x: np.ndarray) -> np.ndarray:
    """Calculated-property estimates, each from models that never saw the row's chemical system."""
    mapping = json.loads((LOCAL / "folds.json").read_text())
    folds = assign(rows.chemical_system, mapping)
    out = []
    for name in AUXILIARY:
        members = np.column_stack([lgb.Booster(model_file=str(LOCAL / f"lgbm_{name}_{k}.txt")).predict(x, num_threads=2)
                                   for k in range(5)])
        out.append(out_of_fold(members, folds))
    return np.column_stack(out)


def looked_up(rows: pd.DataFrame) -> np.ndarray:
    mp = pd.read_pickle(LOCAL / "mp.pkl").set_index("canonical_id")[list(LOOKUP)]
    return mp.reindex(rows.canonical_id).to_numpy(float)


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
    aux, known = auxiliary(rows, wide), looked_up(rows)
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
        for arm, extra in (("refit", None), ("taught", aux), ("looked_up", np.column_stack([aux, known]))):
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


# ---------------------------------------------------------- formation enthalpy
ENTHALPY = {"objective": "l1", "num_leaves": 15, "learning_rate": 0.03, "min_child_samples": 8, "feature_fraction": 0.3,
            "bagging_fraction": 0.8, "bagging_freq": 1, "lambda_l2": 1.0, "verbosity": -1, "num_threads": 2, "seed": 7}


def enthalpy(sizes: tuple[int, ...] = (), repeats: int = 3) -> pd.DataFrame:
    """Arms for measured formation enthalpy; ``sizes`` adds a learning curve over training-set size."""
    rows = pd.read_pickle(LOCAL / "enthalpy.pkl")
    x = features.cached(rows, "enthalpy")
    aux, known, y = auxiliary(rows, x), looked_up(rows), rows.enthalpy.to_numpy(float)
    np.save(LOCAL / "enthalpy_auxiliary.npy", aux)
    calculated = aux[:, AUXILIARY.index("e_form")]
    arms = {"measurements": x, "taught": np.column_stack([x, aux]), "looked_up": np.column_stack([x, aux, known])}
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
                                                                                  calculated=calculated[test], stored=known[test, 1])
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
    if what == "enthalpy":
        enthalpy((50, 100, 200, 400, 800)).to_pickle(LOCAL / "transfer_enthalpy.pkl")
