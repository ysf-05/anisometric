"""M10B scientific audit diagnostics (no fitting, no protected outcomes).

Information boundary
--------------------
* Label-free population and descriptor checks use identities/features for all rows.
* Outcome-based diagnostics use ONLY the fold-0 chemical-system design pool
  (original `train` + `development` roles): the M4 system-grouped training OOF
  predictions and the M4 development base predictions. Calibration and test
  record-level labels/predictions are never read here.
* Nothing is fitted. The frozen M4 base model is only loaded to read its
  feature-importance (gain) values.

Outputs are aggregate CSV/JSON in results/milestone10b/audit/. Errors for groups
with fewer than 10 compositions are suppressed (counts retained).
"""

from __future__ import annotations

import hashlib
import json
import pickle
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "milestone10b" / "audit"
MIN_N = 10
DESIGN_ROLES = {"train", "development"}
EVAL_ROLES = {"calibration", "test"}
HALOGENS = {"F", "Cl", "Br", "I"}
CHALCOGENS = {"S", "Se", "Te"}
PNICTOGENS = {"N", "P", "As", "Sb"}
NONMETAL_ANIONS = HALOGENS | CHALCOGENS | PNICTOGENS | {"O", "H", "C", "B", "Si"}
F_BLOCK = set("La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Ac Th Pa U Np Pu".split())
TRANSITION = set(
    "Sc Ti V Cr Mn Fe Co Ni Cu Zn Y Zr Nb Mo Tc Ru Rh Pd Ag Cd Hf Ta W Re Os Ir Pt Au Hg".split()
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def metrics(y: np.ndarray, p: np.ndarray) -> dict:
    n = int(len(y))
    if n < MIN_N:
        return {"n": n, "suppressed": True}
    err = p - y
    ss = float(((y - y.mean()) ** 2).sum())
    return {
        "n": n,
        "suppressed": False,
        "mae_eV": float(np.abs(err).mean()),
        "rmse_eV": float(np.sqrt((err**2).mean())),
        "mean_signed_eV": float(err.mean()),
        "median_ae_eV": float(np.median(np.abs(err))),
        "r2": None if ss == 0 else float(1 - (err**2).sum() / ss),
    }


def tags(elements: list[str]) -> dict[str, bool]:
    s = set(elements)
    return {
        "oxide": "O" in s,
        "halide": bool(s & HALOGENS),
        "chalcogenide_S_Se_Te": bool(s & CHALCOGENS),
        "pnictide_N_P_As_Sb": bool(s & PNICTOGENS),
        "no_common_anion": not bool(s & NONMETAL_ANIONS),
        "transition_metal": bool(s & TRANSITION),
        "f_block": bool(s & F_BLOCK),
    }


def subgroup_table(frame: pd.DataFrame, pred: str, source: str) -> list[dict]:
    y, p = frame.gap_eV.to_numpy(), frame[pred].to_numpy()
    rows = []

    def add(group: str, level: str, mask: np.ndarray) -> None:
        rows.append({"source": source, "group": group, "level": level, **metrics(y[mask], p[mask])})

    add("all", "all", np.ones(len(y), bool))
    add("label", "reported_zero", y == 0)
    add("label", "reported_positive", y > 0)
    add("label", "reported_window_0.8_2.5", (y >= 0.8) & (y <= 2.5))
    add("prediction", "predicted_window_0.8_2.5", (p >= 0.8) & (p <= 2.5))
    add("prediction", "predicted_positive_gt_0", p > 0)
    for lo, hi in [(0, 1), (1, 2), (2, 3), (3, 5), (5, 100)]:
        add("positive_label_bin", f"({lo},{hi}]", (y > lo) & (y <= hi))
    for k in (1, 2, 3, 4):
        mask = frame.n_elements.to_numpy() == k if k < 4 else frame.n_elements.to_numpy() >= 4
        add("n_elements", str(k) if k < 4 else ">=4", mask)
    tag_frame = pd.DataFrame([tags(json.loads(e)) for e in frame.elements])
    for col in tag_frame:
        add("chemistry_tag_overlapping", col, tag_frame[col].to_numpy())
    return rows


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    audited = pd.read_csv(ROOT / "data/processed/audited_compositions.csv")
    roles = pd.read_csv(ROOT / "results/baselines/local/active_roles.csv")
    roles = roles[(roles.regime == "chemical_system") & (roles.fold == 0)]
    frame = audited.merge(roles[["sample_id", "role"]], on="sample_id", validate="one_to_one")
    frame["pool"] = np.where(frame.role.isin(DESIGN_ROLES), "design", "evaluation")
    receipt: dict = {
        "information_boundary": "design-pool outcomes only; calibration/test labels and predictions not read",
        "code_revision": subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True
        ).stdout.strip(),
        "inputs": {},
    }
    for rel in [
        "data/raw/matbench_expt_gap.json.gz",
        "data/processed/audited_compositions.csv",
        "results/baselines/local/active_roles.csv",
        "results/milestone4/local/oof_predictions.csv",
        "results/milestone4/local/uncertainty_features.csv",
        "results/milestone4/local/chemical_system__primary__base.pkl",
        "results/features/cache/magpie_safe.npy",
        "results/features/cache/row_index.csv",
    ]:
        receipt["inputs"][rel] = sha256(ROOT / rel)

    # 1. Label-free population structure -------------------------------------------
    pop = []
    for pool, part in [("all", frame), *frame.groupby("pool"), *frame.groupby("role")]:
        pop.append(
            {
                "population": pool,
                "records": len(part),
                "compositions": part.canonical_id.nunique(),
                "systems": part.chemical_system.nunique(),
                **{
                    f"n_elements_{k}": int((part.drop_duplicates("canonical_id").n_elements == k).sum())
                    for k in (1, 2, 3, 4, 5)
                },
                "n_elements_ge6": int((part.drop_duplicates("canonical_id").n_elements >= 6).sum()),
            }
        )
    pd.DataFrame(pop).to_csv(OUT / "population.csv", index=False)
    design_elements = set().union(*[json.loads(e) for e in frame[frame.pool == "design"].elements])
    eval_part = frame[frame.pool == "evaluation"].drop_duplicates("canonical_id")
    unseen = eval_part.elements.map(lambda e: bool(set(json.loads(e)) - design_elements))
    system_sizes = frame.drop_duplicates("canonical_id").groupby("chemical_system").size()
    receipt["population"] = {
        "evaluation_compositions_with_element_absent_from_design_pool": int(unseen.sum()),
        "elements_in_design_pool": len(design_elements),
        "systems_by_composition_count": {
            "1": int((system_sizes == 1).sum()),
            "2-5": int(((system_sizes >= 2) & (system_sizes <= 5)).sum()),
            "6-20": int(((system_sizes >= 6) & (system_sizes <= 20)).sum()),
            ">20": int((system_sizes > 20).sum()),
        },
        "largest_system_compositions": int(system_sizes.max()),
        "role_composition_overlap": int(frame.groupby("canonical_id").role.nunique().gt(1).sum()),
        "role_system_overlap": int(frame.groupby("chemical_system").role.nunique().gt(1).sum()),
    }

    # 2. Design-pool label profile (already development-exposed) -------------------
    design = frame[frame.pool == "design"]
    y = design.gap_eV
    receipt["design_label_profile"] = {
        "records": len(design),
        "reported_zero": int((y == 0).sum()),
        "reported_positive": int((y > 0).sum()),
        "reported_window_0.8_2.5": int(((y >= 0.8) & (y <= 2.5)).sum()),
        "positive_quantiles_eV": {
            str(q): float(y[y > 0].quantile(q)) for q in (0.1, 0.25, 0.5, 0.75, 0.9, 0.99)
        },
        "gt_10_eV": int((y > 10).sum()),
        "compositions_with_multiple_records": int(design.groupby("canonical_id").size().gt(1).sum()),
    }

    # 3. Residual structure: training OOF + development base predictions -----------
    oof = pd.read_csv(ROOT / "results/milestone4/local/oof_predictions.csv")
    oof = oof[(oof.regime == "chemical_system") & (oof.sensitivity == "primary")]
    oof = oof.merge(frame[["sample_id", "n_elements", "elements", "role"]], on="sample_id")
    assert set(oof.role) == {"train"}, "OOF must come from fold-0 training only"
    unc = pd.read_csv(ROOT / "results/milestone4/local/uncertainty_features.csv")
    dev = unc[(unc.regime == "chemical_system") & (unc.sensitivity == "primary")]
    dev = dev[(dev.partition == "development") & (dev.method == "base_xgboost")]
    assert set(dev.sample_id) <= set(frame[frame.role == "development"].sample_id)
    rows = subgroup_table(oof, "oof_prediction_eV", "train_OOF_system_grouped")
    rows += subgroup_table(dev, "predicted_gap_eV", "development_base_xgboost")
    pd.DataFrame(rows).to_csv(OUT / "residual_structure.csv", index=False)

    # 4. Zero/positive structure ----------------------------------------------------
    zp = {}
    for name, part, col in [
        ("train_OOF", oof, "oof_prediction_eV"),
        ("development", dev, "predicted_gap_eV"),
    ]:
        yy, pp = part.gap_eV.to_numpy(), part[col].to_numpy()
        zero, pos = yy == 0, yy > 0
        abs_err = np.abs(pp - yy)
        slope, intercept = np.polyfit(yy[pos], pp[pos], 1)
        zp[name] = {
            "n": int(len(yy)),
            "auc_prediction_scores_positive_vs_zero": float(roc_auc_score(pos, pp)),
            "zero_labels_predicted_gt_0.1": float((pp[zero] > 0.1).mean()),
            "zero_labels_predicted_gt_0.5": float((pp[zero] > 0.5).mean()),
            "zero_labels_predicted_gt_1.0": float((pp[zero] > 1.0).mean()),
            "zero_labels_predicted_exactly_0_after_clip": float((pp[zero] == 0).mean()),
            "positive_labels_predicted_lt_0.1": float((pp[pos] < 0.1).mean()),
            "share_of_total_absolute_error_from_zero_labels": float(abs_err[zero].sum() / abs_err.sum()),
            "positive_prediction_on_label_slope": float(slope),
            "positive_prediction_on_label_intercept_eV": float(intercept),
            "positive_mean_signed_error_eV": float((pp[pos] - yy[pos]).mean()),
            "positive_label_gt3_mean_signed_error_eV": float((pp[yy > 3] - yy[yy > 3]).mean()),
        }
        win = (pp >= 0.8) & (pp <= 2.5)
        zp[name]["predicted_window"] = {
            "n": int(win.sum()),
            "reported_zero_fraction": float(zero[win].mean()),
            "reported_in_window_fraction": float(((yy >= 0.8) & (yy <= 2.5))[win].mean()),
            "reported_above_2.5_fraction": float((yy > 2.5)[win].mean()),
            "share_of_window_absolute_error_from_reported_zero": float(
                abs_err[win & zero].sum() / abs_err[win].sum()
            ),
            "mae_reported_zero_in_window_eV": float(abs_err[win & zero].mean()),
            "mae_reported_positive_in_window_eV": float(abs_err[win & pos].mean()),
        }
    receipt["zero_positive_structure"] = zp

    # 5. Heteroscedasticity by predicted gap (OOF) ----------------------------------
    het = []
    bins = [(-0.01, 0.1), (0.1, 0.8), (0.8, 2.5), (2.5, 4.0), (4.0, 100.0)]
    for name, part, col in [
        ("train_OOF", oof, "oof_prediction_eV"),
        ("development", dev, "predicted_gap_eV"),
    ]:
        pp = part[col].to_numpy()
        ae = np.abs(pp - part.gap_eV.to_numpy())
        global_q90 = float(np.quantile(ae, 0.9))
        for lo, hi in bins:
            m = (pp > lo) & (pp <= hi)
            row = {"source": name, "predicted_bin_eV": f"({max(lo, 0)},{hi}]", "n": int(m.sum())}
            if m.sum() >= MIN_N:
                row.update(
                    {
                        f"abs_error_q{int(q * 100)}_eV": float(np.quantile(ae[m], q))
                        for q in (0.5, 0.8, 0.9, 0.95)
                    }
                )
                row["coverage_of_global_q90_radius"] = float((ae[m] <= global_q90).mean())
                row["global_q90_radius_eV"] = global_q90
            het.append(row)
        if name == "development":
            sd = part.ensemble_sd.to_numpy()
            receipt.setdefault("development_error_scale_spearman", {})["ensemble_sd"] = float(
                spearmanr(sd, ae).statistic
            )
            receipt["development_error_scale_spearman"]["predicted_gap"] = float(
                spearmanr(pp, ae).statistic
            )
            pos = part.gap_eV.to_numpy() > 0
            receipt["development_error_scale_spearman"]["ensemble_sd_positive_only"] = float(
                spearmanr(sd[pos], ae[pos]).statistic
            )
    pd.DataFrame(het).to_csv(OUT / "heteroscedasticity.csv", index=False)

    # 5b. Interval-width decomposition on train OOF (IN-SAMPLE quantiles: optimistic bound)
    pp = oof.oof_prediction_eV.to_numpy()
    yy = oof.gap_eV.to_numpy()
    ae = np.abs(pp - yy)

    def clipped_width(radius: np.ndarray) -> np.ndarray:
        return (pp + radius) - np.maximum(pp - radius, 0.0)

    global_r = np.full_like(pp, np.quantile(ae, 0.9))
    binned_r = np.empty_like(pp)
    for lo, hi in bins:
        m = (pp > lo) & (pp <= hi)
        binned_r[m] = np.quantile(ae[m], 0.9)
    window = (pp >= 0.8) & (pp <= 2.5)
    widths = {}
    for name, r in (("global_q90", global_r), ("predicted_bin_q90", binned_r)):
        w = clipped_width(r)
        cover = ae <= r
        widths[name] = {
            "mean_clipped_width_eV": float(w.mean()),
            "coverage": float(cover.mean()),
            "predicted_window_mean_width_eV": float(w[window].mean()),
            "predicted_window_coverage": float(cover[window].mean()),
        }
    receipt["interval_width_decomposition_train_OOF_in_sample"] = widths

    # 6. Descriptor audit (label-free) ----------------------------------------------
    manifest = json.loads((ROOT / "results/features/feature_manifest.json").read_text())
    names = [f["name"] for f in manifest["features"] if "magpie_safe" in f["active_in"]]
    X = np.load(ROOT / "results/features/cache/magpie_safe.npy")
    index = pd.read_csv(ROOT / "results/features/cache/row_index.csv")
    assert (index.sample_id.to_numpy() == audited.sample_id.to_numpy()).all()
    first = ~audited.canonical_id.duplicated().to_numpy()
    Xu = X[first]
    unique_counts = np.array([len(np.unique(Xu[:, j])) for j in range(Xu.shape[1])])
    corr = np.corrcoef(Xu, rowvar=False)
    iu = np.triu_indices_from(corr, 1)
    with np.errstate(invalid="ignore"):
        high = np.abs(corr[iu]) > 0.98
    vec = pd.Series([hashlib.sha1(r.tobytes()).hexdigest() for r in Xu])
    pool_by_comp = frame.drop_duplicates("canonical_id").set_index("canonical_id").pool
    comp_ids = audited.canonical_id[first].to_numpy()
    dup_groups = pd.DataFrame({"vec": vec, "pool": pool_by_comp.loc[comp_ids].to_numpy()})
    multi = dup_groups.groupby("vec").filter(lambda g: len(g) > 1)
    receipt["descriptor_audit"] = {
        "representation": "magpie_safe",
        "features": len(names),
        "unique_compositions": int(Xu.shape[0]),
        "missing_values": int(np.isnan(Xu).sum()),
        "constant_features": [names[j] for j in np.flatnonzero(unique_counts == 1)],
        "features_with_le_5_distinct_values": int((unique_counts <= 5).sum()),
        "feature_pairs_abs_pearson_gt_0.98": int(high.sum()),
        "distinct_compositions_sharing_identical_magpie_vector": int(len(multi)),
        "identical_vector_groups_spanning_design_and_evaluation_pools": int(
            multi.groupby("vec").pool.nunique().gt(1).sum()
        ),
    }
    model = pickle.load(open(ROOT / "results/milestone4/local/chemical_system__primary__base.pkl", "rb"))
    booster = model.steps[-1][1].get_booster()
    gain = booster.get_score(importance_type="total_gain")
    n_in = model.steps[-1][1].n_features_in_
    # The imputer appends missingness indicators only for training columns with missing values.
    labels = names + [f"missing_indicator_{i}" for i in range(n_in - len(names))]
    imp = pd.DataFrame(
        [{"feature": labels[int(k[1:])], "total_gain": v} for k, v in gain.items()]
    ).sort_values("total_gain", ascending=False)
    imp["share"] = imp.total_gain / imp.total_gain.sum()
    imp["property"] = imp.feature.str.replace(r"^MagpieData (minimum|maximum|range|mean|avg_dev|mode) ", "", regex=True)
    imp.head(25).to_csv(OUT / "base_feature_importance_top25.csv", index=False)
    imp.groupby("property").share.sum().sort_values(ascending=False).rename("total_gain_share").to_csv(
        OUT / "base_feature_importance_by_property.csv"
    )
    receipt["descriptor_audit"]["model_features_in"] = int(n_in)
    receipt["descriptor_audit"]["features_used_in_any_split"] = int(len(gain))

    # 7. Tc measurement variability (Version 1 TRAIN role only; no development/test labels)
    tc_raw_path = ROOT / "data/raw/superconductivity/unique_m.csv"
    tc_lineage_path = ROOT / "results/superconductivity/local/measurement_lineage.csv"
    if tc_raw_path.exists() and tc_lineage_path.exists():
        receipt["inputs"]["data/raw/superconductivity/unique_m.csv"] = sha256(tc_raw_path)
        receipt["inputs"]["results/superconductivity/local/measurement_lineage.csv"] = sha256(tc_lineage_path)
        tc = pd.read_csv(tc_raw_path, usecols=["critical_temp"])
        lineage = pd.read_csv(tc_lineage_path)
        lineage = lineage[lineage.role == "train"]
        values = tc.critical_temp.to_numpy()[lineage.source_position.to_numpy()]
        part = lineage.assign(Tc_K=values)
        grouped = part.groupby("canonical_id").Tc_K
        multi = grouped.size() > 1
        med = grouped.transform("median")
        dev = (part.Tc_K - med).abs()[part.canonical_id.map(multi).to_numpy()]
        spread = grouped.agg(lambda s: s.max() - s.min())[multi]
        receipt["tc_training_measurement_variability"] = {
            "train_measurements": int(len(part)),
            "train_compositions": int(grouped.ngroups),
            "compositions_with_repeats": int(multi.sum()),
            "measurements_in_repeated_compositions": int(len(dev)),
            "mean_abs_deviation_from_composition_median_K": float(dev.mean()),
            "median_abs_deviation_from_composition_median_K": float(dev.median()),
            "within_composition_range_K_quantiles": {
                str(q): float(spread.quantile(q)) for q in (0.5, 0.75, 0.9, 0.99)
            },
            "fraction_repeated_compositions_range_gt_10K": float((spread > 10).mean()),
            "boundary": "Version 1 train role only; development/test Tc labels not read",
        }

    receipt["outputs"] = {p.name: sha256(p) for p in sorted(OUT.glob("*.csv"))}
    receipt["python"] = sys.version.split()[0]
    (OUT / "audit_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({k: v for k, v in receipt.items() if k not in {"inputs", "outputs"}}, indent=2))


if __name__ == "__main__":
    main()
