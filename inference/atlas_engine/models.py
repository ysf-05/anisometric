"""Load and evaluate the bundle's models with NumPy and LightGBM only. Nothing here can fit."""

import numpy as np

from anisometric_atlas.network import predict as network_predict


class Network:
    def __init__(self, path):
        with np.load(path, allow_pickle=False) as arrays:
            self.state = {k: arrays[k].astype(np.float32) if arrays[k].dtype == np.float16 else arrays[k] for k in arrays.files}

    def __call__(self, x):
        return np.asarray(network_predict(self.state, x), float)


class Trees:
    def __init__(self, path):
        import lightgbm

        self.booster = lightgbm.Booster(model_str=path.read_text())

    def __call__(self, x):
        return np.asarray(self.booster.predict(x, num_threads=1), float)


LOADERS = {'network': Network, 'trees': Trees}


class FoldEnsemble:
    """Families of five models, each trained without one fold of chemical systems.

    A query from a known system uses only the models that never saw it. A query from a new
    system uses all five. Families are then averaged.
    """

    def __init__(self, directory, families):
        self.families = [[LOADERS[f['kind']](directory / name) for name in f['files']] for f in families]

    def __call__(self, x, folds):
        folds = np.asarray(folds, int)
        out = np.zeros(len(x))
        for models in self.families:
            for k in np.unique(folds):
                rows = folds == k
                use = models if k < 0 else [models[k]]
                out[rows] += np.mean([m(x[rows]) for m in use], axis=0)
        return out / len(self.families)
