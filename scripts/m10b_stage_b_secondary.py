"""Seal and score the M10B secondary evaluations (historical anchor, element holdouts).

Usage:
  python scripts/m10b_stage_b_secondary.py seal    # hash secondary prediction checkpoints before scoring
  python scripts/m10b_stage_b_secondary.py score   # verify the seal, then descriptive aggregates

Both analyses are secondary and descriptive. The historical test was consumed in M5, so the anchor
is not independent validation. Nothing here feeds promotion, selection or tuning.
"""

from __future__ import annotations

import json
import pickle
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from bandgap_atlas import m10b_stage_a as sa
from bandgap_atlas import m10b_stage_b as sb

ROOT = sa.ROOT
LOCAL = sb.LOCAL / "secondary"
OUT = ROOT / "results" / "milestone10b" / "stage_b"
CFG_P = json.loads((ROOT / "configs/m10b_protocol.json").read_text())
LO, HI = sa.WINDOW
MIN_N = 10


def seal() -> None:
    files = sorted(LOCAL.glob("*/*.pkl"))
    body = {"phase": "seal_secondary", "finished_utc": datetime.now(timezone.utc).isoformat(),
            "statement": "secondary prediction checkpoints hashed before scoring",
            "prediction_sha256": {str(p.relative_to(LOCAL)): sb.sha256_file(p) for p in files}}
    (OUT / "receipt_seal_secondary.json").write_text(json.dumps(body, indent=2) + "\n")
    print(len(files), "secondary files sealed")


def payload(unit: str, step: str):
    path = LOCAL / unit / f"{step}.pkl"
    return pickle.loads(path.read_bytes())["payload"] if path.exists() else None


def unit_frame(unit: str, y: np.ndarray) -> tuple[pd.DataFrame, dict]:
    geo, o0, e1a, z1 = (payload(unit, s) for s in ("geometry", "o0", "e1a", "z1"))
    idx = geo["outer_idx"]
    frame = pd.DataFrame({"row": idx, "y": y[idx], "O0": o0["O0"]["preds"]["outer_test"]["point"],
                          "O0S": o0["O0S"]["preds"]["outer_test"]["point"]})
    for step, name in (("f1_D3", "F1_lgbm_D3"), ("f1_D2", "F1_lgbm_D2")):
        p = payload(unit, step)
        if p is not None:
            frame[name] = p["preds"]["outer_test"]["point"]
    if e1a is not None:
        frame["E1a_mean"] = e1a["E1a_mean"]["preds"]["outer_test"]["point"]
        frame["A1_E1a_mean"] = e1a["A1_E1a_mean"]["preds"]["outer_test"]["point"]
    if z1 is not None:
        frame["Z1_lgbm_D0"] = z1["preds"]["outer_test"]["point"]
    p = payload(unit, "e1b_stack")
    if p is not None:
        frame["E1b_stack"] = p["preds"]["outer_test"]["point"]
    intervals = {**o0["intervals"], **(e1a["intervals"] if e1a is not None else {})}
    return frame, intervals


def score() -> None:
    sealed = json.loads((OUT / "receipt_seal_secondary.json").read_text())
    for rel, digest in sealed["prediction_sha256"].items():
        if sb.sha256_file(LOCAL / rel) != digest:
            raise ValueError(f"Sealed secondary file changed: {rel}")
    rows = pd.read_csv(ROOT / "data/processed/audited_compositions.csv")
    y = rows.gap_eV.to_numpy(float)
    canonical = rows.canonical_id.to_numpy()
    out = []
    if (LOCAL / "H_anchor").exists():
        frame, intervals = unit_frame("H_anchor", y)
        w = sa.comp_weights(canonical[frame.row])
        window = (frame.O0 >= LO) & (frame.O0 <= HI)
        hist = CFG_P["historical_anchor"]["reference_values"]
        for name in [c for c in frame.columns if c not in ("row", "y")]:
            e = np.abs(frame[name] - frame.y).to_numpy()
            out.append({"analysis": "historical_anchor", "candidate": name, "records": len(frame),
                        "record_mae": float(e.mean()), "cb_mae": float(np.sum(w * e) / w.sum()),
                        "O0_window_records": int(window.sum()), "O0_window_record_mae": float(e[window].mean()),
                        "historical_base_mae": hist["base_mae_eV"], "historical_window_mae": hist["operational_predicted_window_mae_eV"]})
        for key, iv in intervals.items():
            cover = (frame.y >= iv["lo"]) & (frame.y <= iv["hi"])
            width = iv["hi"] - iv["lo"]
            out.append({"analysis": "historical_anchor_interval", "candidate": f"{key[0]}|{key[1]}|{key[2]}",
                        "records": len(frame), "coverage_record": float(cover.mean()), "mean_width_record": float(np.mean(width)),
                        "window_coverage_record": float(cover[window].mean()), "window_mean_width_record": float(np.mean(width[window])),
                        "historical_coverage_overall": hist["nominal90_coverage_overall"] if key[2] == 0.9 else None,
                        "historical_coverage_operational": hist["nominal90_coverage_operational"] if key[2] == 0.9 else None,
                        "historical_width_overall": hist["mean_width_overall_eV"] if key[2] == 0.9 else None})
    for element in ("O", "S", "Se", "Cu", "Ga"):
        parts = [unit_frame(p.name, y)[0] for p in sorted(LOCAL.glob(f"EH_{element}_f*"))]
        if not parts:
            continue
        frame = pd.concat(parts, ignore_index=True)
        w = sa.comp_weights(canonical[frame.row])
        for name in [c for c in frame.columns if c not in ("row", "y")]:
            e = np.abs(frame[name] - frame.y).to_numpy()
            n = int(pd.Series(canonical[frame.row]).nunique())
            out.append({"analysis": f"element_holdout_{element}", "candidate": name, "records": len(frame), "compositions": n,
                        "cb_mae": float(np.sum(w * e) / w.sum()) if n >= MIN_N else None,
                        "cb_mae_minus_O0": float(np.sum(w * (e - np.abs(frame.O0 - frame.y).to_numpy())) / w.sum()) if n >= MIN_N else None})
    pd.DataFrame(out).to_csv(OUT / "secondary_results.csv", index=False)
    print(pd.DataFrame(out).to_string(index=False))


if __name__ == "__main__":
    {"seal": seal, "score": score}[sys.argv[1]]()
