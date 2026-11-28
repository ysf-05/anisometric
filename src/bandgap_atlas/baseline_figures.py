"""Baseline figures from verified development outputs; shared plots aggregate records."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .data import sha256, write_json
from .evaluation import verify_saved_metrics

COLOURS = ["#0072B2", "#E69F00", "#009E73"]
MODELS = ["dummy", "ridge", "random_forest", "xgboost", "knn"]
LABELS = ["Median", "Ridge", "Random forest", "XGBoost", "Nearest neighbour"]
REGIMES = ["random_composition", "chemical_system"]
TITLES = ["Random-composition development", "System-grouped development"]


def baseline_figures(root: Path) -> None:
    out = root / "results/baselines/figures"
    out.mkdir(parents=True, exist_ok=True)
    local = root / "results/baselines/local"
    verify_saved_metrics(local / "development_predictions.csv", local / "metrics_complete.csv")
    predictions = pd.read_csv(local / "development_predictions.csv")
    predictions = predictions[predictions.sensitivity == "primary"]
    metrics = pd.read_csv(local / "metrics_complete.csv")
    metrics = metrics[(metrics.sensitivity == "primary") & (metrics.weighting == "record")]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "pdf.fonttype": 42, "svg.fonttype": "none", "svg.hashsalt": "bandgap-atlas-m2"})

    def save(fig, name):
        for ext in ("png", "pdf", "svg"):
            metadata = ({"CreationDate": None, "ModDate": None} if ext == "pdf"
                        else {"Date": None} if ext == "svg" else {})
            fig.savefig(out / f"{name}.{ext}", dpi=300, metadata=metadata)
        plt.close(fig)

    def selected(regime):
        return predictions[(predictions.regime == regime) & (predictions.model == "xgboost") &
                           (predictions.representation == "magpie_safe")]

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 4.7), layout="constrained")
    parity_tables = []
    for ax, regime, title in zip(axes, REGIMES, TITLES, strict=True):
        p = selected(regime)
        h = ax.hexbin(p.gap_eV, p.predicted_gap_eV, gridsize=24, extent=(0, 12, 0, 12),
                      mincnt=5, cmap="cividis", vmin=5, vmax=250)
        fig.colorbar(h, ax=ax, label="Records per occupied bin (n ≥ 5)", shrink=.8)
        ax.plot([0, 12], [0, 12], "--", color="#666666", lw=1)
        m = metrics[(metrics.regime == regime) & (metrics.model == "xgboost") &
                    (metrics.representation == "magpie_safe") & (metrics.subgroup == "all")].iloc[0]
        ax.text(.04, .96, f"n={len(p)}; MAE={m.mae_eV:.3f} eV\nRMSE={m.rmse_eV:.3f} eV; R²={m.r2:.3f}",
                transform=ax.transAxes, va="top", fontsize=9)
        ax.set(xlim=(0, 12), ylim=(0, 12), xlabel="Reported experimental band gap (eV)",
               ylabel="Predicted band gap (eV)", title=title)
        offsets, counts = h.get_offsets(), h.get_array()
        parity_tables.extend({"regime": regime, "reported_bin_center_eV": float(x),
                              "predicted_bin_center_eV": float(y), "records": int(count)}
                             for (x, y), count in zip(offsets, counts, strict=True))
    fig.suptitle("A  Development parity — XGBoost / Magpie-safe (126 features)", fontsize=13)
    save(fig, "A_prediction_parity")
    pd.DataFrame(parity_tables).to_csv(out / "parity_bins.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 4.7), layout="constrained")
    for ax, regime, title in zip(axes, REGIMES, TITLES, strict=True):
        m = metrics[(metrics.regime == regime) & (metrics.representation == "magpie_safe") &
                    (metrics.subgroup == "all")].set_index("model").loc[MODELS]
        y = np.arange(5)
        ax.barh(y - .18, m.mae_eV, height=.35, color=COLOURS[0], label="MAE")
        ax.barh(y + .18, m.rmse_eV, height=.35, color=COLOURS[1], label="RMSE")
        ax.set(yticks=y, yticklabels=LABELS, xlabel="Development error (eV)", title=title)
        ax.invert_yaxis()
        ax.set_xscale("symlog", linthresh=1)
        ax.set_xlim(0, 25)
        ax.set_xticks([0, .5, 1, 5, 25], ["0", "0.5", "1", "5", "25"])
        ax.set_xlabel("Development error (eV; linear ≤1, log >1)")
    fig.legend(*axes[-1].get_legend_handles_labels(), loc="outside lower center", ncols=2, frameon=False)
    fig.suptitle("B  Baseline comparison — Magpie-safe; development-selected parameters", fontsize=13)
    save(fig, "B_model_comparison")

    fig, axes = plt.subplots(2, 2, figsize=(10.6, 7.6), layout="constrained")
    residual_tables = []
    edges = [0, .001, .8, 1.5, 2.5, 4, 6, 12]
    for col, (regime, title) in enumerate(zip(REGIMES, TITLES, strict=True)):
        p = selected(regime).copy()
        p["target_bin"] = pd.cut(p.gap_eV, edges, include_lowest=True)
        grouped = p.groupby("target_bin", observed=True).agg(
            records=("sample_id", "size"), mean_target_eV=("gap_eV", "mean"),
            mean_signed_eV=("signed_error_eV", "mean"), mae_eV=("absolute_error_eV", "mean"))
        grouped = grouped[grouped.records >= 5]
        ax = axes[0, col]
        ax.plot(grouped.mean_target_eV, grouped.mean_signed_eV, "o-", color=COLOURS[0], label="Mean signed error")
        ax.plot(grouped.mean_target_eV, grouped.mae_eV, "s--", color=COLOURS[1], label="MAE")
        for row in grouped.itertuples():
            ax.annotate(f"n={row.records}", (row.mean_target_eV, row.mean_signed_eV),
                        xytext=(0, 7), textcoords="offset points", fontsize=7, ha="center")
        ax.axhline(0, color="#666666", lw=1)
        ax.set(xlabel="Mean reported band gap within bin (eV)", ylabel="Error (eV)", title=title,
               xlim=(-.2, 8.5), ylim=(-3.5, 4.2))
        ax.legend(frameon=False, fontsize=8)
        residual_tables.extend({"regime": regime, "target_bin": str(index), **row.to_dict()}
                               for index, row in grouped.iterrows())
        ax = axes[1, col]
        counts, bins = np.histogram(p.signed_error_eV, bins=np.linspace(-12, 12, 49))
        ax.bar((bins[:-1] + bins[1:]) / 2, np.where(counts >= 5, counts, 0), width=.45, color=COLOURS[2])
        ax.axvline(0, color="#666666", lw=1)
        ax.set(xlabel="Predicted − reported band gap (eV)", ylabel="Records (bins with n ≥ 5)")
    fig.suptitle("C  Development residuals — XGBoost / Magpie-safe", fontsize=13)
    save(fig, "C_residual_analysis")
    pd.DataFrame(residual_tables).to_csv(out / "residual_bins.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.7), layout="constrained")
    for ax, regime, title in zip(axes, REGIMES, TITLES, strict=True):
        for i, (subgroup, label) in enumerate(zip(["zero", "positive", "primary_window"],
                                                ["Reported zero", "Positive", "0.8–2.5 eV"], strict=True)):
            m = metrics[(metrics.regime == regime) & (metrics.representation == "magpie_safe") &
                        (metrics.subgroup == subgroup)].set_index("model").loc[MODELS]
            ax.barh(np.arange(5) + (i - 1) * .25, m.mae_eV, height=.23, color=COLOURS[i],
                    label=f"{label} (n={int(m.records.iloc[0])})")
        ax.set(yticks=np.arange(5), yticklabels=LABELS, xlabel="Development MAE (eV)", title=title)
        ax.set_xlim(0, 2.5)
        ax.invert_yaxis()
        ax.legend(frameon=False, fontsize=8, loc="lower right")
    fig.suptitle("D  Target subgroups — Magpie-safe; populations overlap", fontsize=13)
    save(fig, "D_subgroup_performance")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.7), layout="constrained")
    for ax, regime, title in zip(axes, REGIMES, TITLES, strict=True):
        for i, representation in enumerate(["fractions", "magpie_safe", "combined"]):
            m = metrics[(metrics.regime == regime) & (metrics.representation == representation) &
                        (metrics.subgroup == "all")].set_index("model").loc[MODELS]
            label = {"fractions": "Fractions (118)", "magpie_safe": "Magpie-safe (126)", "combined": "Combined (244)"}[representation]
            ax.barh(np.arange(5) + (i - 1) * .25, m.mae_eV, height=.23, color=COLOURS[i], label=label)
        ax.set(yticks=np.arange(5), yticklabels=LABELS, xlabel="Development MAE (eV)", title=title)
        ax.invert_yaxis()
        ax.set_xscale("symlog", linthresh=1)
        ax.set_xlim(0, 12)
        ax.set_xticks([0, .5, 1, 2, 5, 10], ["0", "0.5", "1", "2", "5", "10"])
        ax.set_xlabel("Development MAE (eV; linear ≤1, log >1)")
    fig.legend(*axes[-1].get_legend_handles_labels(), loc="outside lower center", ncols=3, frameon=False, fontsize=9)
    fig.suptitle("E  Chemical representations — identical roles and search budgets", fontsize=13)
    save(fig, "E_representation_comparison")
    (out / "CAPTIONS.md").write_text(
        "# Milestone 2 development figures\n\n"
        "All results use primary retained-record fits, nonnegative predictions, custom fold-0 development roles and development-selected parameters. "
        "They are exploratory; no test/calibration predictions exist. Magpie-safe excludes six GSbandgap statistics from the 132-feature preset. "
        "All figures are available at 300 dpi PNG and vector PDF/SVG. No confidence intervals or significance claims are made.\n\n"
        "A: Prediction parity for the fixed illustrative XGBoost/Magpie-safe baseline in both regimes. Identity line and whole-development metrics are shown. "
        "Hexagons with fewer than five records are omitted for redistribution safeguards; axes retain the complete dataset range. The visible bins are not the whole population.\n\n"
        "B: All five baselines with the same Magpie-safe representation; record MAE and RMSE. Both panels share an axis linear through 1 eV and logarithmic above it, preserving the Ridge failure.\n\n"
        "C: Fixed XGBoost/Magpie-safe residual diagnostics. Target bins are prespecified at 0, .001, .8, 1.5, 2.5, 4, 6, 12 eV; "
        "signed/absolute means and residual histograms show bins with >=5 rows. Sparse bins are omitted, not removed from metrics. "
        "Negative signed error denotes underprediction.\n\n"
        "D: Zero, positive and primary-window MAE by model; primary-window records are a subset of positives. Counts are in the legends.\n\n"
        "E: All three representations under the same models, partitions and candidate counts. Both panels share the same linear-through-1/log-above-1 eV axis. Each cell selects its own frozen-grid parameters. "
        "No model/representation is universally best on the basis of one development split.\n")
    write_json(out / "manifest.json", {"source_predictions_sha256": sha256(local / "development_predictions.csv"),
               "source_metrics_sha256": sha256(local / "metrics_complete.csv"),
               "code_sha256": sha256(Path(__file__)),
               "outputs": {p.name: sha256(p) for p in sorted(out.iterdir()) if p.name != "manifest.json"},
               "partition": "development", "record_level_points_shared": False})
