"""Compare the two selected models with their references using published tables."""

import argparse
import csv
import json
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


def json_record(task, units, values):
    count, reference, selected = values
    return {
        "task": task,
        "compositions": count,
        "units": units,
        "reference_mae": reference,
        "selected_mae": selected,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Print unrounded comparisons as JSON")
    args = parser.parse_args()

    gap = comparison(STUDY / "stage_b", "candidate", "O0", "E1a_mean", "mae_mean")
    tc = comparison(STUDY / "tc/stage_b", "pipeline", "O0_Tc", "T_lgbm_D3", "MAE_K")

    if args.json:
        records = [
            json_record("Band gap", "eV", gap),
            json_record("Critical temperature", "K", tc),
        ]
        print(json.dumps(records, indent=2, allow_nan=False))
    else:
        print("Mean absolute error on held-out chemical systems")
        print(f"Band gap ({gap[0]:,} compositions)  {gap[1]:.3f} → {gap[2]:.3f} eV")
        print(f"Critical temperature ({tc[0]:,} compositions)  {tc[1]:.2f} → {tc[2]:.2f} K")
