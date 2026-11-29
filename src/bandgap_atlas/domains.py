"""Training-only, explicitly regularised distances and unique-composition rejection."""

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from scipy.stats import spearmanr
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.impute import SimpleImputer


class SupportScaler(TransformerMixin, BaseEstimator):
    """Retain constant columns; nonzero floors never clip novel query values."""

    def __init__(self, robust=False, floor_fraction=.01):
        self.robust = robust
        self.floor_fraction = floor_fraction

    def fit(self, x, y=None):
        x = np.asarray(x, dtype=float)
        if not np.isfinite(x).all() or not len(x) or self.floor_fraction <= 0:
            raise ValueError("Finite nonempty training data and positive floor required")
        self.center_ = np.median(x, axis=0) if self.robust else x.mean(axis=0)
        self.std_ = x.std(axis=0)
        self.floor_ = self.floor_fraction * np.maximum(1., np.abs(x).max(axis=0))
        self.iqr_ = np.quantile(x, .75, axis=0) - np.quantile(x, .25, axis=0)
        base = np.where(self.iqr_ > self.floor_, self.iqr_, self.std_) if self.robust else self.std_
        self.scale_ = np.maximum(base, self.floor_)
        self.floored_ = base <= self.floor_
        self.minimum_, self.maximum_ = x.min(axis=0), x.max(axis=0)
        self.n_features_in_ = x.shape[1]
        return self

    def transform(self, x):
        x = np.asarray(x, dtype=float)
        if x.ndim != 2 or x.shape[1] != self.n_features_in_ or not np.isfinite(x).all():
            raise ValueError("Invalid scaling feature alignment or nonfinite inputs")
        return (x - self.center_) / self.scale_


def distances(train_fraction, query_fraction, train_magpie, query_magpie, ks=(1, 5), floor=.01):
    """Inputs use unique train compositions, aligned to matching representation rows."""
    if max(ks) > len(train_fraction):
        raise ValueError("Insufficient unique training neighbours")
    result, diagnostics = {}, {}
    spaces = {"fraction_l1": cdist(query_fraction, train_fraction, metric="cityblock")}
    imputer = SimpleImputer(strategy="median", keep_empty_features=True, add_indicator=True)
    a, b = imputer.fit_transform(train_magpie), imputer.transform(query_magpie)
    for robust, name in ((False, "magpie_standard"), (True, "magpie_robust")):
        scaler = SupportScaler(robust=robust, floor_fraction=floor).fit(a)
        aa, bb = scaler.transform(a), scaler.transform(b)
        spaces[name] = cdist(bb, aa) / np.sqrt(a.shape[1])
        diagnostics[name] = {"centre": scaler.center_.tolist(), "scale": scaler.scale_.tolist(),
                             "floor": scaler.floor_.tolist(), "std": scaler.std_.tolist(),
                             "floored_features": np.flatnonzero(scaler.floored_).tolist(),
                             "constant_features": int((scaler.std_ == 0).sum()),
                             "queries_outside_training_support": int(((b < scaler.minimum_) | (b > scaler.maximum_)).any(axis=1).sum()),
                             "max_absolute_scaled_query": float(np.abs(bb).max()),
                             "imputer_training_rows": len(a)}
    for name, matrix in spaces.items():
        ordered = np.sort(matrix, axis=1)
        for k in ks:
            result[f"{name}_k{k}"] = ordered[:, :k].mean(axis=1)
    return result, diagnostics


def summarise_distances(frame: pd.DataFrame, quantiles=5):
    """One error per composition for ranks; retain record counts and conflicts."""
    output, groups = [], []
    for (experiment, measure), block in frame.groupby(["experiment", "measure"], sort=True):
        units = block.groupby("canonical_id", sort=True).agg(
            distance=("distance", "first"), error=("absolute_error_eV", "mean"),
            records=("sample_id", "size"), chemical_system=("chemical_system", "first"),
            strict_analogue=("strict_analogue", "first"), seen_system=("seen_system", "first"))
        strata = {"all": units, "strict_analogue": units[units.strict_analogue],
                  "no_strict_analogue": units[~units.strict_analogue],
                  "seen_system": units[units.seen_system], "unseen_system": units[~units.seen_system]}
        for name, sub in strata.items():
            rho = (float(spearmanr(sub.distance, sub.error).statistic)
                   if len(sub) >= 10 and sub.distance.nunique() > 1 and sub.error.nunique() > 1 else None)
            output.append({"experiment": experiment, "measure": measure, "subgroup": name,
                           "records": int(sub.records.sum()), "compositions": len(sub),
                           "systems": sub.chemical_system.nunique(), "spearman": rho,
                           "distance_mean": float(sub.distance.mean()) if len(sub) else None,
                           "distance_median": float(sub.distance.median()) if len(sub) else None})
        units["quantile"] = pd.qcut(units.distance, quantiles, duplicates="drop", labels=False)
        for q, sub in units.groupby("quantile", observed=True):
            groups.append({"experiment": experiment, "measure": measure, "quantile": int(q) + 1,
                           "records": int(sub.records.sum()), "compositions": len(sub),
                           "distance_min": sub.distance.min(), "distance_max": sub.distance.max(),
                           "mae_eV": sub.error.mean(), "median_ae_eV": sub.error.median(),
                           "p90_ae_eV": sub.error.quantile(.9), "p95_ae_eV": sub.error.quantile(.95),
                           "analogue_fraction": sub.strict_analogue.mean(), "seen_system_fraction": sub.seen_system.mean()})
    return pd.DataFrame(output), pd.DataFrame(groups)


def risk_coverage(frame, coverages, seed, random_replicates):
    """Complete distance ties retained; random bands are subset-sampling variation."""
    output = []
    for (experiment, measure), block in frame.groupby(["experiment", "measure"], sort=True):
        units = block.groupby("canonical_id", sort=True).agg(distance=("distance", "first"),
                   error=("absolute_error_eV", "mean"), records=("sample_id", "size"))
        units = units.sort_values("distance", kind="stable")
        for coverage in coverages:
            cutoff = units.distance.iloc[max(0, int(np.ceil(coverage * len(units))) - 1)]
            retained = units[units.distance <= cutoff]
            n = len(retained)
            rng = np.random.default_rng(seed)
            random = [units.error.to_numpy()[rng.choice(len(units), n, replace=False)].mean()
                      for _ in range(random_replicates)]
            output.append({"experiment": experiment, "measure": measure, "requested_coverage": coverage,
                           "coverage": n / len(units), "compositions": n, "records": int(retained.records.sum()),
                           "threshold": cutoff, "mae_eV": retained.error.mean(),
                           "record_mae_eV": np.average(retained.error, weights=retained.records),
                           "random_mean_eV": np.mean(random), "random_low_eV": np.quantile(random, .025),
                           "random_high_eV": np.quantile(random, .975), "random_replicates": random_replicates,
                           "random_seed": seed})
    return pd.DataFrame(output)
