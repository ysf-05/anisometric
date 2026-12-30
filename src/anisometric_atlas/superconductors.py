"""Amendment 3: do calculated estimates help predict critical temperature?

    python -m anisometric_atlas.superconductors <folder with identities.csv and measurement_lineage.csv>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from bandgap_atlas import v2_stage_a as sa
from bandgap_atlas.v2_protocol import balanced_group_folds

from . import features
from .data import LOCAL, ROOT
from .evaluate import OUT
from .transfer import auxiliary, paired_bootstrap


def load(folder: Path) -> tuple[pd.DataFrame, np.ndarray]:
    rows = pd.read_csv(folder / "identities.csv", keep_default_na=False).rename(columns={"reduced_formula": "formula"})
    lineage = pd.read_csv(folder / "measurement_lineage.csv")
    raw = pd.read_csv(ROOT / "data/raw/superconductivity/unique_m.csv", usecols=["critical_temp"]).critical_temp.to_numpy()
    medians = pd.Series(raw[lineage.source_position], index=lineage.canonical_id).groupby(level=0).median()
    return rows, rows.canonical_id.map(medians).to_numpy(float)


def run(folder: Path, repeats: int = 2) -> pd.DataFrame:
    rows, y = load(folder)
    x = features.cached(rows, "superconductors")
    aux = auxiliary(rows, x)
    params = json.loads((ROOT / "results/serving/receipt_build.json").read_text())["tc"]["selected_params"]
    arms = {"version2_recipe": x, "taught": np.column_stack([x, aux])}
    out = []
    for repeat in range(repeats):
        folds = rows.chemical_system.map(balanced_group_folds(rows.chemical_system, 5, 20270201 + repeat)).to_numpy()
        for fold in range(5):
            train, test = np.flatnonzero(folds != fold), np.flatnonzero(folds == fold)
            frame = rows.iloc[test][["canonical_id", "chemical_system", "family"]].assign(repeat=repeat, fold=fold, y=y[test])
            for arm, matrix in arms.items():
                learner = sa.make_learner("lgbm", {k: v for k, v in params.items() if k != "target"}, threads=2)
                learner.fit(matrix[train], y[train])
                frame[arm] = sa.clip(learner.predict(matrix[test]))
            out.append(frame)
            print(repeat, fold, {a: round(float((frame[a] - frame.y).abs().mean()), 3) for a in arms}, flush=True)
    return pd.concat(out, ignore_index=True)


def report(d: pd.DataFrame) -> dict:
    arms = ["version2_recipe", "taught"]
    points, paired = [], []
    for name, mask in (("all", d.y >= 0), ("below_77_K", d.y < 77), ("reported_77_K_or_above", d.y >= 77), ("copper_oxides", d.family == "Cu_and_O"),
                       ("not_copper_oxides", d.family != "Cu_and_O")):
        block = d[mask]
        loss = block[["canonical_id", "chemical_system"]].assign(**{a: (block[a] - block.y).abs() for a in arms})
        loss = loss.groupby(["canonical_id", "chemical_system"], as_index=False)[arms].mean()
        points += [{"population": name, "arm": a, "compositions": len(loss), "mae": loss[a].mean(), "bias": (block[a] - block.y).mean()} for a in arms]
        paired.append({"population": name, "arm": "taught", "against": "version2_recipe", "relative": loss.taught.mean() / loss.version2_recipe.mean() - 1,
                       **paired_bootstrap(loss, "taught", "version2_recipe")})
    pd.DataFrame(points).to_csv(OUT / "critical_temperature_points.csv", index=False, float_format="%.5g")
    pd.DataFrame(paired).to_csv(OUT / "critical_temperature_paired.csv", index=False, float_format="%.5g")
    p = {r["population"]: r for r in paired}
    rules = {"upper_bound_below_zero": bool(p["all"]["upper"] < 0), "at_least_3_percent": bool(p["all"]["relative"] <= -0.03),
             "high_temperatures_not_worse": bool(p["reported_77_K_or_above"]["delta"] <= 0)}
    decision = {"primary": p["all"], "rules": rules, "promoted": all(rules.values())}
    (OUT / "decision_critical_temperature.json").write_text(json.dumps(decision, indent=2) + "\n")
    return decision


if __name__ == "__main__":
    d = run(Path(sys.argv[1]))
    d.to_pickle(LOCAL / "transfer_critical_temperature.pkl")
    print(json.dumps(report(d), indent=2))
