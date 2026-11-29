# Milestone 3 development figures

Exploratory fixed-model comparisons on unlocked development populations; no protected predictive outcomes. PNG at 300 dpi plus vector PDF/SVG. All values come from saved aggregates, with source hashes in manifest.json. Intervals use 2,000 paired chemical-system bootstrap replicates, seed 20261203; they condition on fitted models and evaluated populations. They do not include training/selection uncertainty or correction for repeated comparisons. Figures use no record-level scatter.

F: Remove all six statistics of each category; positive change means worse MAE. Electronic decomposition is supplementary and overlaps the combined electronic removal. Feature dimensions appear in labels. Fractions/combined and all subgroup/relative effects appear in numerical tables.

G: Exactly the same seen-system random-development queries across all conditions. Collective removal of their systems is compared with three canonical-size-matched removals that preserve same-system support. Controls do not match all chemical or target covariates. Left: full MAE; right: paired change from familiar.

H: Identical held-element queries across inclusive/excluded fits. Positive penalty means worse MAE after removal. Parameters were previously selected with element-inclusive development information. Counts label records; size controls and full metrics are in tables.

I: All six candidate measures, composition-balanced errors by tie-preserving distance quintile. ρ is composition-level Spearman correlation with absolute error; no p-values. Green spans are error distributions (median to 90th percentile), not confidence intervals. Counts refer to robust mean-5 quintiles and can differ for other measures; all per-measure counts and 95th percentiles are saved. SD and robust scalings use the explicit training-only floor.

J: Distance-selected risk against actual retained composition coverage, preserving complete ties and all conflicting measurements. Gray bands describe 200 random unique-composition subsets for robust mean-5 retained counts; they are random-rejection variation, not confidence intervals. Indicators do not represent calibrated probabilities or intervals.

K: Original combined Ridge, post-discovery support-floor combined Ridge, and the principal XGBoost/Magpie-safe reference. Original failure is preserved. Upper panels show MAE/RMSE on labelled mixed scales; lower panels show aggregate tail errors on log scales. The fixed training-only scale floor prevents extremely small denominators without feature deletion or upper prediction clipping.
