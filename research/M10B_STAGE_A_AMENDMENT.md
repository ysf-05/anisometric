# M10B Stage A — dated pre-experiment protocol amendment

6 December 2026.

* Branch: `claude/m10b-predictive-science`.
* Approved base: M10B.1 commit `5531a09ccbf4e8ef46d3bcda38200cf587db66b7`.
* Amends [protocol_m10b.md](protocol_m10b.md) v1.1 and `configs/m10b_protocol.json`; machine-readable form: `configs/m10b_stage_a.json`.
* **Status:** recorded and committed before any Stage A model was fitted or any Stage A outcome was computed.

Nothing here changes the frozen partitions, the information boundary, the populations, metrics, promotion and materiality thresholds, or the Stage A → B gate.

## 1. Researcher scope decisions

1. **Approved:**
   * the grouped design / confirmation geometry;
   * the frozen promotion and materiality thresholds;
   * Stage A comparative experiments.
2. **Dependencies.** Project-local installation of LightGBM 4.7.0 and CatBoost 1.2.10 is authorised. They go into a **separate** environment, `.venv-m10b` (517 MB), created with uv from the unchanged `requirements.lock` plus these two packages and their dependencies (narwhals, graphviz, plotly). The existing `.venv` is shared with other worktrees and is not modified. Both libraries load the project-local libomp 23.1.6 used by XGBoost.
3. **Priorities:**
   * Tier 1 and feasible Tier 1b run.
   * Tier 2 neural environments (Roost, MODNet, CrabNet-type) are **deferred** pending Stage A results.
   * TabPFN and text-trained embeddings (matscholar200, mat2vec) are **deferred**.
   * Additional datasets, multi-fidelity, structure-aware models and Tc remain separate future decisions.
4. **Stop before Stage B.** Only the Stage B finalist freeze is prepared. No Stage B, historical-anchor or element-holdout run takes place.

## 2. Budgets, agreed before experiments

* **Timing pilot first.** On Stage A outer fold 0 only, one configuration per learner and descriptor set, timing only. Pilot predictions are not used for selection.
* **Tier 1:** at most 6 h wall, as frozen.
* **Tier 1b**, a separate bounded budget: at most **3 h wall** and at most **1 GiB** of new disk. It covers P1 embedding statistics and the E1(b) cross-fitted stack. If the pilot projects Tier 1b beyond 3 h, the stack's expert set is cut in this order — kernel ridge, MLP, then kNN — before any fit, and the cut is recorded.
* **Parallelism.** Learner search fits use 4 threads; O0 and O0-S keep the original 2-thread settings. Thread counts do not change the estimand.
* **Stopping.** The frozen §7.3 rules apply.

## 3. Fixed details not specified in v1.1

All of these are set before outcomes.

### 3.1 Labels and the information boundary

Labels are read for design-pool rows only. The loader drops evaluation-pool rows before any target column is returned and asserts the pool membership.

### 3.2 Search

* Seeded random sampling, seed 20261215 combined with the outer fold, from the frozen spaces in protocol §6.
* T4 enumerates its 12 grid points for ExtraTrees **and** 12 for RandomForest.
* Selection is by inner-selection composition-balanced MAE of clipped predictions. Ties go to the lower configuration index.

### 3.3 "Best Tier-1 learner"

This is the T1–T4 learner and descriptor set (D0 or D1) with the lowest Stage A pooled outer-test composition-balanced MAE. It is used for the hurdle Z1 base family, F1 (D2/D3), P1 and A1. **This is adaptive family selection using Stage A results and is labelled exploratory development.** Stage B remains the confirmation of any finalist.

### 3.4 Descriptor sets

* **D2:** D0 plus the following Matminer 0.9.3 composition featurisers, computed per canonical composition. None reads compound labels. BandCenter and `gap_AO` are elemental-data heuristics, labelled as such.

| Featuriser | Features added |
| --- | --- |
| Stoichiometry | 6 p-norms |
| ValenceOrbital | 8 |
| IonProperty (`fast=True`) | 3 |
| BandCenter | 1 |
| AtomicOrbitals | HOMO energy, LUMO energy, `gap_AO`, and one-hot s/p/d/f HOMO and LUMO character |
| TMetalFraction | 1 |

* **D3:** D2 after an inner-fit-only greedy correlation filter. Features are visited in column order, and any feature with \|Pearson r\| > 0.98 to an already-kept feature is dropped.

### 3.5 P1 embedding statistics

Composition-weighted mean and fraction-free min, max and range of the aviary `megnet16` and `cgcnn92` element vectors, appended to D1.

* **Source:** github.com/CompRhys/aviary at commit `3f4db21c2b807ebe993f02d8ba13aafbdd7e07a1`, MIT licence. Stored locally, not committed, under `data/external/aviary_embeddings/`.
* **SHA-256:** megnet16 `0600512a…bc234e8a6`; cgcnn92 `60facdae…77c446e0e`. Full hashes are in the config.
* **Coverage gaps:** an element missing from an embedding gets the training-free zero vector, with the missingness counted.

### 3.6 Z1 hurdle

* The classifier and the positive-only regressor each draw 40 configurations from the best family's space. The classifier uses a logistic or binary objective, with the regression-objective dimension removed. Classifier selection uses inner-selection log loss; regressor selection uses inner-selection MAE on positive rows. The regressor target (raw or log1p) is a sampled hyperparameter.
* **Combinations, both reported:**
  * hard threshold τ ∈ {0.30, 0.35, …, 0.70}, chosen on inner-selection composition-balanced MAE (ties to the τ closest to 0.5);
  * expectation p·μ.
* The better of the two on inner selection is Z1's point prediction. Both are reported.

### 3.7 E1 ensembles

* **E1(a):** equal-weight mean of the two best Stage A point pipelines.
* **E1(b) experts:** each tuned GBM (with its per-fold selected configuration), ExtraTrees and RandomForest (selected), plus:
  * kNN: k = 10, distance-weighted, standardised D0;
  * kernel ridge: RBF, α = 1.0, γ = 1/n_features, standardised D0;
  * MLP: scikit-learn, (256, 128), ReLU, Adam, early stopping, max_iter 500, seed 20261128, standardised D0.
* **E1(b) weights:** simplex weights minimising MAE on 5-fold system-grouped OOF predictions within inner fit (seed 20261205), optimised with SLSQP from equal weights. The experts are then refit on all of inner fit. Selection and outer-test rows never enter the weights.

### 3.8 Uncertainty: U0–U5 on O0 and on the best point pipeline

* **U0:** constant split conformal on inner calibration, using the unique-composition maximum absolute error and the frozen k rule.
* **U1:** scores |e| / max(SD, 0.05), with SD from 12 system-bootstrap refits of the pipeline on inner fit (seeds 20261210–21).
* **U2:** scores |e| / max(ŝ, 0.05), with ŝ from LightGBM (l2 objective on |OOF residual|; 31 leaves, learning rate 0.05, 400 trees, min_child_samples 20, seed 20261128) trained on inner-fit 5-fold system-grouped OOF residuals.
* **U3 (CQR):** LightGBM quantile models at α/2 and 1 − α/2 with the same fixed settings, trained on inner fit and conformalised on inner calibration with the max(lo − y, y − hi) score.
* **U4:** Mondrian constant quantiles for predicted < 0.1 eV versus ≥ 0.1 eV, from the point pipeline.
* **U5:** zero-inclusion uses the hurdle classifier probability p. Zero is included if p ≤ the conformal quantile of p among calibration reported-zero compositions, at level 1 − α/2. The positive part is CQR on positive-only rows (fit on positive inner fit, conformalised on positive inner calibration) at level 1 − α/2, as frozen.
  * The frozen α split is conservative for this label-conditional construction, so actual coverage may exceed nominal. This is reported, not changed.
  * Set length is the Lebesgue length; zero inclusion and positive-part length are reported separately.
* **Shared rules:** lower bounds are clipped at 0, there is no post-hoc rescaling, and widths are compared at matched coverage.

### 3.9 Analogue correction

* **O0-S:** frozen α = 0.5.
* **A1:** α from {0, .25, .5, .75, 1} on inner-selection strict-eligible composition-balanced MAE.
* **Shared rules:** anchors come from inner fit only (Version 1 `select_anchors`), with 5-fold system-grouped OOF residuals of the respective base within inner fit (seed 20261205).

### 3.10 Distance tertiles

Nearest inner-fit fraction-L1 distance per outer-test composition. Tertile edges are computed per outer fold from that fold's outer-test distances (label-free).

### 3.11 Statistics

Stage A gate: paired chemical-system block bootstrap over the pooled Stage A outer tests, where each design composition is scored once. 2,000 replicates, seed 20261214. 90% interval for the gate; 95% intervals reported.

## 4. Records

* All runs write ignored local predictions and models under `results/milestone10b/local/stage_a/`.
* Aggregate tables, figures and receipts go under `results/milestone10b/stage_a/`.
* Receipts hold code, configuration and input hashes, environment versions and per-fit timings.
