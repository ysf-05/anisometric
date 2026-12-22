"""Compare the two selected models with their references using published tables."""

import csv
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1] / "results" / "study"


def comparison(folder, column, reference, selected, metric):
    with (folder / "point_metrics.csv").open(newline="", encoding="utf-8") as source:
        rows = [row for row in csv.DictReader(source) if row["population"] == "all"]
    baseline, = (row for row in rows if row[column] == reference)
    model, = (row for row in rows if row[column] == selected)
    count = int(float(model["compositions_per_repeat"]))
    if float(baseline["compositions_per_repeat"]) != count:
        raise ValueError("The two evaluation populations have different sizes")
    return count, float(baseline[metric]), float(model[metric])


if __name__ == "__main__":
    gap = comparison(STUDY / "stage_b", "candidate", "O0", "E1a_mean", "mae_mean")
    tc = comparison(STUDY / "tc/stage_b", "pipeline", "O0_Tc", "T_lgbm_D3", "MAE_K")
    print("Mean absolute error on held-out chemical systems")
    print(f"Band gap ({gap[0]:,} compositions)  {gap[1]:.3f} → {gap[2]:.3f} eV")
    print(f"Critical temperature ({tc[0]:,} compositions)  {tc[1]:.2f} → {tc[2]:.2f} K")
