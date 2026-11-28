"""Descriptive audit outputs; every statistic is regenerated from official raw rows."""

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .analogues import duplicate_nodes, match_pairs, pair_summary
from .data import audit_rows, environment, load_official, sha256, write_json
from .splits import analogue_availability, make_splits


def distribution(values: pd.Series) -> dict:
    if not len(values):
        return {"count": 0}
    return {
        str(k): float(v)
        for k, v in values.describe(percentiles=[0.05, 0.25, 0.5, 0.75, 0.95]).items()
    }


def summarise(raw: pd.DataFrame, rows: pd.DataFrame, config: dict) -> dict:
    valid = rows[rows.formula_valid & rows.target_valid]
    grouped = valid.groupby("canonical_id").gap_eV.agg(["size", "min", "max"])
    repeated = grouped[grouped["size"] > 1]
    finite = rows.loc[np.isfinite(rows.gap_eV), "gap_eV"]
    return {
        "records": len(raw),
        "valid_records": len(valid),
        "missing_by_raw_column": {c: int(v) for c, v in raw.isna().sum().items()},
        "invalid_formulas": int((~rows.formula_valid).sum()),
        "nonfinite_or_nonnumeric_targets": int((~np.isfinite(rows.gap_eV)).sum()),
        "negative_targets": int((finite < 0).sum()),
        "exact_duplicate_excess_rows": int(raw.duplicated().sum()),
        "unique_canonical_compositions": int(valid.canonical_id.nunique()),
        "duplicate_composition_groups": len(repeated),
        "duplicate_composition_excess_rows": int((repeated["size"] - 1).sum()),
        "conflicting_composition_groups": int(((repeated["max"] - repeated["min"]) > 1e-12).sum()),
        "conflicts_over_0_1_eV": int(((repeated["max"] - repeated["min"]) > 0.1).sum()),
        "zero_gap_records": int((valid.gap_eV == 0).sum()),
        "zero_gap_fraction": float((valid.gap_eV == 0).mean()),
        "positive_gap_records": int((valid.gap_eV > 0).sum()),
        "all_gap_eV": distribution(valid.gap_eV),
        "positive_gap_eV": distribution(valid.loc[valid.gap_eV > 0, "gap_eV"]),
        "large_gap_review_threshold_eV": config["large_gap_review_threshold_eV"],
        "large_gap_review_records": int(
            (valid.gap_eV > config["large_gap_review_threshold_eV"]).sum()
        ),
        "windows": {
            name: {
                "lower_eV": lo,
                "upper_eV": hi,
                "records": int(valid.gap_eV.between(lo, hi, inclusive="both").sum()),
                "fraction_all_valid": float(valid.gap_eV.between(lo, hi).mean()),
                "fraction_positive": float(
                    valid.loc[valid.gap_eV > 0, "gap_eV"].between(lo, hi).mean()
                ),
            }
            for name, (lo, hi) in config["windows_eV"].items()
        },
        "unique_elements": len({e for x in valid.elements for e in json.loads(x)}),
        "chemical_systems": int(valid.chemical_system.nunique()),
        "arity_counts": {
            str(int(k)): int(v) for k, v in valid.n_elements.value_counts().sort_index().items()
        },
        "higher_order_records": int((valid.n_elements >= 4).sum()),
        "record_policy": "All raw records retained in audit; invalid rows flagged. No outlier exclusion or target transformation.",
    }


def coverage_tables(rows: pd.DataFrame, config: dict) -> dict[str, pd.DataFrame]:
    valid = rows[rows.formula_valid & rows.target_valid].copy()
    elements = valid.assign(element=valid.elements.map(json.loads)).explode("element")
    tables = {}
    for name, key, frame in [
        ("elements", "element", elements),
        ("chemical_systems", "chemical_system", valid),
        (
            "families",
            "family",
            valid.assign(family=valid.families.str.split(";")).explode("family"),
        ),
    ]:
        frame = frame[frame[key] != ""]
        counts = (
            frame.groupby(key)
            .agg(
                records=("sample_id", "size"),
                zero_gap_records=("gap_eV", lambda x: (x == 0).sum()),
                median_gap_eV=("gap_eV", "median"),
            )
            .reset_index()
        )
        counts["fraction_all_valid"] = counts.records / len(valid)
        for label, (lo, hi) in config["windows_eV"].items():
            hits = frame[frame.gap_eV.between(lo, hi)].groupby(key).size()
            counts[f"{label}_window_records"] = counts[key].map(hits).fillna(0).astype(int)
        tables[name] = counts.sort_values(["records", key], ascending=[False, True]).reset_index(
            drop=True
        )
    return tables


def split_diagnostics(manifest: pd.DataFrame, rows: pd.DataFrame) -> pd.DataFrame:
    merged = manifest.merge(
        rows[["sample_id", "gap_eV", "elements"]], on="sample_id", validate="many_to_one"
    )
    records = []
    for (regime, fold, role), part in merged.groupby(["regime", "fold", "role"]):
        train = merged[(merged.regime == regime) & (merged.fold == fold) & (merged.role == "train")]
        training_elements = {e for x in train.elements for e in json.loads(x)}
        records.append(
            {
                "regime": regime,
                "fold": int(fold),
                "role": role,
                "records": len(part),
                "chemical_systems": part.chemical_system.nunique(),
                "median_gap_eV": part.gap_eV.median(),
                "mean_gap_eV": part.gap_eV.mean(),
                "zero_fraction": (part.gap_eV == 0).mean(),
                "unseen_system_records": int(
                    (~part.chemical_system.isin(train.chemical_system)).sum()
                ),
                "unseen_element_records": int(
                    part.elements.map(
                        lambda x, known=training_elements: bool(set(json.loads(x)) - known)
                    ).sum()
                ),
            }
        )
    return pd.DataFrame(records)


def run_audit(root: Path, smoke: bool = False) -> dict:
    started = time.perf_counter()
    config_path = root / "configs/audit.json"
    config = json.loads(config_path.read_text())
    raw, provenance = load_official(root)
    if smoke:
        raw = raw.iloc[:200].copy()
    out = root / "results/audits" / ("smoke" if smoke else "")
    out.mkdir(parents=True, exist_ok=True)
    rows = audit_rows(raw)
    rows.to_csv(out / "rows.csv", index=False)
    summary = summarise(raw, rows, config)
    write_json(out / "summary.json", summary)
    valid = rows[rows.formula_valid & rows.target_valid].copy()
    for name, frame in coverage_tables(rows, config).items():
        frame.to_csv(out / f"{name}.csv", index=False)
    duplicate = valid[valid.canonical_id.duplicated(keep=False)].sort_values("canonical_id")
    duplicate.to_csv(out / "duplicate_compositions.csv", index=False)
    flags = rows[
        (~rows.formula_valid)
        | (~rows.target_valid)
        | (rows.gap_eV > config["large_gap_review_threshold_eV"])
    ]
    flags.to_csv(out / "review_flags.csv", index=False)
    nodes = duplicate_nodes(valid)
    pairs = match_pairs(nodes.drop(columns=["gap_eV"]))
    # Measured changes are attached only AFTER structural eligibility is established.
    gaps = nodes.set_index("canonical_id").gap_eV
    ranges = valid.groupby("canonical_id").gap_eV.agg(["min", "max"])
    pairs["gap_a_eV"] = pairs.id_a.map(gaps)
    pairs["gap_b_eV"] = pairs.id_b.map(gaps)
    pairs["delta_b_minus_a_eV"] = pairs.gap_b_eV - pairs.gap_a_eV
    pairs["delta_lower_eV"] = pairs.id_b.map(ranges["min"]) - pairs.id_a.map(ranges["max"])
    pairs["delta_upper_eV"] = pairs.id_b.map(ranges["max"]) - pairs.id_a.map(ranges["min"])
    pairs.to_csv(out / "substitution_pairs.csv", index=False)
    pair_stats = pair_summary(pairs, nodes)
    write_json(out / "substitution_summary.json", pair_stats)
    manifest = make_splits(valid, config)
    split_dir = out if smoke else root / "results/splits"
    split_dir.mkdir(parents=True, exist_ok=True)
    manifest.to_csv(split_dir / "prospective_roles.csv", index=False)
    availability = analogue_availability(manifest, pairs)
    availability.to_csv(out / "analogue_availability.csv", index=False)
    split_diagnostics(manifest, rows).to_csv(out / "split_diagnostics.csv", index=False)
    elements = pd.read_csv(out / "elements.csv")
    elements["eligible_by_size"] = (elements.records >= config["element_holdout_min_records"]) & (
        len(valid) - elements.records >= config["element_holdout_min_remaining_records"]
    )
    elements.to_csv(out / "element_holdout_feasibility.csv", index=False)
    processed = out if smoke else root / "data/processed"
    processed.mkdir(parents=True, exist_ok=True)
    rows.to_csv(processed / "audited_compositions.csv", index=False)
    if not smoke:
        from .visualisation import make_figures

        make_figures(root)
    generated = (
        list(out.glob("*.csv"))
        + list(out.glob("*.json"))
        + [split_dir / "prospective_roles.csv", processed / "audited_compositions.csv"]
    )
    if not smoke:
        generated += list((root / "results/figures").glob("*"))
    write_json(
        root / "results/manifests" / ("smoke.json" if smoke else "audit.json"),
        {
            "kind": "descriptive_data_audit",
            "smoke": smoke,
            "run_at_utc": datetime.now(timezone.utc).isoformat(),
            "duration_seconds": time.perf_counter() - started,
            "raw_sha256": provenance["sha256"],
            "configuration": config,
            "config_sha256": sha256(config_path),
            "environment": environment(),
            "code_sha256": {
                str(p.relative_to(root)): sha256(p) for p in sorted((root / "src").rglob("*.py"))
            },
            "output_sha256": {str(p.relative_to(root)): sha256(p) for p in sorted(set(generated))},
            "not_a_model_evaluation": True,
        },
    )
    return {
        "audit": summary,
        "substitutions": pair_stats,
        "analogue_availability": availability.to_dict("records"),
    }
