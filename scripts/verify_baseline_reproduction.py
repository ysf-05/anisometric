"""Repeat the full development experiment; verify numerical predictions and selection."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from bandgap_atlas.baselines import run_baselines
from bandgap_atlas.data import write_json

root = Path(__file__).resolve().parents[1]
local = root / "results/baselines/local"
before = pd.read_csv(local / "development_predictions.csv")
selected_before = json.loads((root / "results/baselines/search_results.json").read_text())["selected_fits"]
first_manifest = json.loads((root / "results/baselines/manifest.json").read_text())
after_manifest = run_baselines(root)
after = pd.read_csv(local / "development_predictions.csv")
pd.testing.assert_frame_equal(before, after, check_exact=False, rtol=1e-12, atol=1e-12)
selected_after = json.loads((root / "results/baselines/search_results.json").read_text())["selected_fits"]
keys = ["regime", "fold", "representation", "model", "sensitivity", "parameters", "training_ids_sha256"]
assert [{k: x[k] for k in keys} for x in selected_before] == [{k: x[k] for k in keys} for x in selected_after]
write_json(root / "results/baselines/reproducibility.json", {
    "verified": True, "runs_compared": 2, "prediction_rows": len(after),
    "rtol": 1e-12, "atol": 1e-12,
    "maximum_prediction_absolute_difference_eV": float(np.max(np.abs(before.predicted_gap_eV - after.predicted_gap_eV))),
    "selected_parameters_identical": True, "training_ids_identical": True,
    "raw_sha256": after_manifest["raw_sha256"], "config_sha256": after_manifest["config_sha256"],
    "first_run_duration_seconds": first_manifest["duration_seconds"],
    "repeat_run_duration_seconds": after_manifest["duration_seconds"],
    "timings_model_pickle_bytes_and_run_metadata_not_required_identical": True,
    "code_sha256": after_manifest["code_sha256"],
})
print("Verified repeated development predictions and parameter choices")
