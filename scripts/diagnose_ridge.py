"""Descriptive post-development failure audit; no refitting or parameter changes."""

import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

from bandgap_atlas.data import sha256, write_json
from bandgap_atlas.features import load_features

root = Path(__file__).resolve().parents[1]
rows = pd.read_csv(root / "data/processed/audited_compositions.csv")
features = load_features(root, rows)
local = root / "results/baselines/local"
predictions = pd.read_csv(local / "development_predictions.csv")
definitions = json.loads((root / "results/features/feature_manifest.json").read_text())["features"]
results = []
for (regime, representation), block in predictions[(predictions.model == "ridge") &
                                                  (predictions.sensitivity == "primary")].groupby(["regime", "representation"]):
    # Models are trusted local artifacts from this project, never arbitrary downloaded pickles.
    model = pickle.loads((local / f"{regime}_{representation}_ridge_primary.pkl").read_bytes())
    scaler = model.named_steps["scaler"]
    names = [e["name"] for e in definitions if representation in e["active_in"]]
    worst = block.sort_values("absolute_error_eV").iloc[-1]
    position = rows.index[rows.sample_id == worst.sample_id][0]
    x = features[representation][position][None, :]
    contributions = scaler.transform(model.named_steps["imputer"].transform(x))[0] * model.named_steps["model"].coef_
    smallest = int(np.argmin(scaler.scale_))
    dominant = int(np.argmax(np.abs(contributions)))
    results.append({"regime": regime, "representation": representation,
                    "development_records": len(block),
                    "predictions_above_dataset_max_11_7_eV": int((block.predicted_gap_eV > 11.7).sum()),
                    "smallest_training_scale": float(scaler.scale_[smallest]),
                    "smallest_scale_feature": names[smallest],
                    "dominant_feature_in_worst_error": names[dominant],
                    "diagnostic": "dominant feature name only; individual contributions remain unshared"})
write_json(root / "results/baselines/ridge_stability.json", {
    "status": "post-development descriptive diagnosis; primary pipeline and grid unchanged",
    "interpretation": "Training-standardised minimum elemental magnetic moment has very small variance in random training; extrapolation produces extreme Ridge predictions. No post hoc clipping/filtering repair was substituted.",
    "results": results, "source_predictions_sha256": sha256(local / "development_predictions.csv"),
    "script_sha256": sha256(Path(__file__)),
})
