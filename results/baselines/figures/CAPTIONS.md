# Milestone 2 development figures

All results use primary retained-record fits, nonnegative predictions, custom fold-0 development roles and development-selected parameters. They are exploratory; no test/calibration predictions exist. Magpie-safe excludes six GSbandgap statistics from the 132-feature preset. All figures are available at 300 dpi PNG and vector PDF/SVG. No confidence intervals or significance claims are made.

A: Prediction parity for the fixed illustrative XGBoost/Magpie-safe baseline in both regimes. Identity line and whole-development metrics are shown. Hexagons with fewer than five records are omitted for redistribution safeguards; axes retain the complete dataset range. The visible bins are not the whole population.

B: All five baselines with the same Magpie-safe representation; record MAE and RMSE. Both panels share an axis linear through 1 eV and logarithmic above it, preserving the Ridge failure.

C: Fixed XGBoost/Magpie-safe residual diagnostics. Target bins are prespecified at 0, .001, .8, 1.5, 2.5, 4, 6, 12 eV; signed/absolute means and residual histograms show bins with >=5 rows. Sparse bins are omitted, not removed from metrics. Negative signed error denotes underprediction.

D: Zero, positive and primary-window MAE by model; primary-window records are a subset of positives. Counts are in the legends.

E: All three representations under the same models, partitions and candidate counts. Both panels share the same linear-through-1/log-above-1 eV axis. Each cell selects its own frozen-grid parameters. No model/representation is universally best on the basis of one development split.
