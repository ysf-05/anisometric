"""Five-fold, system-held-out LightGBM models of the calculated properties.

    python -m anisometric_atlas.train_calculated e_form pbe_gap ...

Writes, per target, the five boosters and the out-of-fold prediction for every composition.
"""

from __future__ import annotations

import json
import sys
import time

import lightgbm as lgb
import numpy as np
import pandas as pd

from . import features
from .data import LOCAL
from .folds import N_FOLDS, assign, fold_map

LARGE = {"objective": "l1", "num_leaves": 127, "learning_rate": 0.06, "min_child_samples": 15, "feature_fraction": 0.3,
         "bagging_fraction": 0.8, "bagging_freq": 1, "lambda_l2": 1.0, "max_bin": 127, "verbosity": -1, "num_threads": 2, "seed": 7}
SMALL = LARGE | {"num_leaves": 31, "learning_rate": 0.03, "min_child_samples": 8, "max_bin": 255}
TARGETS = {
    "e_form": {"column": "e_form", "params": LARGE, "rounds": 1600},
    "pbe_gap": {"column": "pbe_gap", "params": LARGE, "rounds": 1600},
    "log_bulk_modulus": {"column": "bulk_modulus", "transform": np.log10, "params": SMALL, "rounds": 1500},
    "log_shear_modulus": {"column": "shear_modulus", "transform": np.log10, "params": SMALL, "rounds": 1500},
}


def load():
    mp = pd.read_pickle(LOCAL / "mp.pkl")
    x = features.cached(mp, "mp")
    mapping = fold_map(mp.chemical_system)
    return mp, x, mapping, assign(mp.chemical_system, mapping)


def target(mp: pd.DataFrame, name: str) -> np.ndarray:
    spec = TARGETS[name]
    y = mp[spec["column"]].to_numpy(float)
    return spec["transform"](y) if "transform" in spec else y


def main(names: list[str]) -> None:
    mp, x, mapping, folds = load()
    (LOCAL / "folds.json").write_text(json.dumps(mapping))
    for name in names:
        y = target(mp, name)
        known = np.isfinite(y)
        members = np.full((len(y), N_FOLDS), np.nan)
        for k in range(N_FOLDS):
            start = time.time()
            fit = known & (folds != k)
            booster = lgb.train(TARGETS[name]["params"], lgb.Dataset(x[fit], y[fit]), TARGETS[name]["rounds"])
            booster.save_model(LOCAL / f"lgbm_{name}_{k}.txt")
            members[:, k] = booster.predict(x)
            test = known & (folds == k)
            print(name, "fold", k, "n", test.sum(), "MAE", round(np.abs(members[test, k] - y[test]).mean(), 4),
                  "mean-guess", round(np.abs(np.median(y[fit]) - y[test]).mean(), 4), round(time.time() - start), "s", flush=True)
        np.save(LOCAL / f"lgbm_{name}_members.npy", members.astype(np.float32))


if __name__ == "__main__":
    main(sys.argv[1:] or list(TARGETS))
