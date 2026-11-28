"""Figures from saved, audited records; no synthetic scientific results."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def make_figures(root: Path) -> None:
    out = root / "results/figures"
    out.mkdir(parents=True, exist_ok=True)
    audit = root / "results/audits"
    summary = json.loads((audit / "summary.json").read_text())
    rows = pd.read_csv(audit / "rows.csv")
    rows = rows[rows.formula_valid & rows.target_valid]
    elements = pd.read_csv(audit / "elements.csv").head(20).iloc[::-1]
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "pdf.fonttype": 42,
            "svg.fonttype": "none",
            "svg.hashsalt": "bandgap-atlas-milestone-1",
        }
    )
    fig, axes = plt.subplots(2, 2, figsize=(11, 8), layout="constrained")
    ax = axes[0, 0]
    ax.hist(rows.loc[rows.gap_eV > 0, "gap_eV"], bins=np.arange(0, 12.25, 0.25), color="#0072B2")
    ax.axvspan(0.8, 2.5, color="#E69F00", alpha=0.22, label="Primary window: 0.8–2.5 eV")
    ax.set(
        xlabel="Reported positive band gap (eV)",
        ylabel="Records",
        title="A  Positive-gap distribution",
    )
    ax.legend(frameon=False, fontsize=8)
    ax = axes[0, 1]
    counts = [summary["zero_gap_records"], summary["positive_gap_records"]]
    bars = ax.bar(["Reported zero", "Positive gap"], counts, color=["#666666", "#0072B2"])
    ax.bar_label(bars, labels=[f"{n:,} ({n / len(rows):.1%})" for n in counts], padding=4)
    ax.set(ylabel="Records", ylim=(0, max(counts) * 1.2), title="B  Target-label balance")
    ax = axes[1, 0]
    ax.barh(elements.element, elements.records, color="#0072B2")
    ax.set(
        xlabel="Records containing element (nonexclusive)",
        title="C  Twenty most represented elements",
    )
    ax.tick_params(axis="y", labelsize=8)
    ax = axes[1, 1]
    keys = ["narrow", "primary", "broad"]
    stats = [summary["windows"][k] for k in keys]
    bars = ax.bar(
        [f"{x['lower_eV']}–{x['upper_eV']}" for x in stats],
        [x["records"] for x in stats],
        color=["#56B4E9", "#E69F00", "#009E73"],
    )
    ax.bar_label(
        bars, labels=[f"{x['records']:,}\n{x['fraction_all_valid']:.1%}" for x in stats], padding=4
    )
    ax.set(
        xlabel="Inclusive screening window (eV)",
        ylabel="Records",
        ylim=(0, max(x["records"] for x in stats) * 1.25),
        title="D  Operational screening populations",
    )
    fig.suptitle(f"Matbench experimental band gaps: {len(rows):,} audited records", fontsize=14)
    for ext in ("png", "pdf", "svg"):
        metadata = (
            {"CreationDate": None, "ModDate": None}
            if ext == "pdf"
            else ({"Date": None} if ext == "svg" else {})
        )
        fig.savefig(out / f"01_dataset_coverage.{ext}", dpi=300, metadata=metadata)
    plt.close(fig)
    pairs = pd.read_csv(audit / "substitution_pairs.csv")
    availability = pd.read_csv(audit / "analogue_availability.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5), layout="constrained")
    axes[0].hist(pairs.delta_b_minus_a_eV.abs(), bins=np.arange(0, 12.5, 0.25), color="#009E73")
    axes[0].set(
        xlabel="Absolute reported gap difference (eV)",
        ylabel="Matched pairs",
        title=f"A  Strict same-group substitutions (n = {len(pairs):,})",
    )
    axes[1].boxplot(
        [
            availability.loc[availability.regime == r, "coverage"] * 100
            for r in ("random_composition", "chemical_system")
        ],
        tick_labels=["Random composition", "Chemical system"],
    )
    for i, regime in enumerate(("random_composition", "chemical_system"), start=1):
        axes[1].scatter(
            [i] * 5,
            availability.loc[availability.regime == regime, "coverage"] * 100,
            color="#0072B2",
            zorder=3,
        )
    axes[1].set(
        ylabel="Test materials with a training analogue (%)",
        ylim=(0, 100),
        title="B  Prospective availability across five folds",
    )
    fig.suptitle(
        "Substitution feasibility: shared endpoints are not independent samples", fontsize=12
    )
    for ext in ("png", "pdf", "svg"):
        metadata = (
            {"CreationDate": None, "ModDate": None}
            if ext == "pdf"
            else ({"Date": None} if ext == "svg" else {})
        )
        fig.savefig(out / f"02_substitution_feasibility.{ext}", dpi=300, metadata=metadata)
    plt.close(fig)
