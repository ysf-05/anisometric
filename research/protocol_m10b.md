# M10B.1 frozen evaluation protocol — predictive science improvement (band gap)

Version M10B.1-v1.1, 6 December 2026. **Frozen before any M10B comparative experiment, and submitted for researcher review.** v1.1 is a pre-experiment revision of the uncommitted v1.0 draft, made for the M10B.1 request: it adds Roost, pretrained element-embedding statistics, the cross-fitted stack, zero-inflated prediction sets, the Tc plan and the descriptive materiality thresholds. No outcome informed it. No model has been fitted under this protocol. If the researcher asks for changes before Stage A starts, they will be recorded as a dated pre-experiment revision and the partitions and hashes regenerated. Changes after Stage A starts are amendments under §4. Configuration: `configs/m10b_protocol.json`. Identity-only partitions and their hashes: `results/milestone10b/freeze_receipt.json`. The audit that motivates this design is [MILESTONE_10B1_SCIENTIFIC_AUDIT.md](MILESTONE_10B1_SCIENTIFIC_AUDIT.md), and the methods are reviewed in [M10B1_LITERATURE_REVIEW.md](M10B1_LITERATURE_REVIEW.md).

This is a separate model-development investigation. The original Anisometric investigation (M1–M9, “Version 1”) is preserved: its protocols, configurations, frozen models, quantiles, receipts, serving bundle and historical results are not modified, refitted or re-labelled. Nothing here changes the serving model, website or Research section.

Data and labels are unchanged from Version 1. M10B's partitions are new, but they are not external validation (§1.3).

## 1. Scope and information boundary

### 1.1 Question

Can a different learner, representation, zero/positive decomposition, ensemble, uncertainty procedure or analogue treatment improve on the original pipeline? The comparison is made on identical populations with matched training data. The targets are point accuracy (overall and on positive gaps), operational screening error, behaviour on unseen chemical systems, interval informativeness at comparable coverage, and retrospective prioritisation. A null or negative result is a valid outcome. Superconducting Tc follows separately (§10), only after the band-gap work has been reviewed.

### 1.2 Data

* **Source:** the `matbench_expt_gap` v0.1 data used in Version 1: all 4,604 records, raw SHA-256 `783e7d14…ca75b2`, source order and index preserved. That is 4,601 rational canonical compositions in 3,705 chemical systems.
* **Labels:** targets are reported experimental benchmark labels, not verified phase-specific ground truth. A zero is a reported label, not a confirmed metal.
* **Training records:** all records are retained, including zeros, values above 10 eV and conflicting duplicates. Training weights each record equally.
* **Metrics:** reported per record and composition-balanced.
* **Extra data:** no additional labels, external measurements, computed labels or structures enter M10B (§8).

### 1.3 Pools

The pools come from the original fold-0 chemical-system roles. They are system-disjoint, as verified in the audit.

| Pool | Original roles | Records | Compositions | Systems | Use in M10B |
| --- | --- | ---: | ---: | ---: | --- |
| Design (D) | train + development | 2,929 | 2,927 | 2,372 | All exploratory development (Stage A) |
| Evaluation (E) | calibration + test | 1,675 | 1,674 | 1,333 | Scored only in Stage B, once per frozen finalist |

**What the evaluation pool is not.** E is a re-partitioning of known benchmark data:

* the researcher previously inspected its labels descriptively (M1);
* its calibration labels set the original conformal quantile (M4);
* the original model's test outcomes were revealed in M5.

E is therefore protected only in the sense that M10B design decisions cannot use it. It is **not** independent or external validation.

**Forbidden inputs to Stage A, design and any pre-Stage-B analysis:**

* every E-pool label;
* every record-level Version 1 calibration or test prediction, residual, score or interval, including `results/milestone4/local/reserved_calibration_*.csv` and the M5 local outcome files.

M10B code receives only the identities and roles it is entitled to.

### 1.4 Nested responsibilities

Every outer training set is split by chemical system into three inner roles. Equivalent compositions and whole chemical systems stay together in every role. The split is about 65 / 15 / 20% of compositions:

* **fit:** model fitting, preprocessing, feature selection, analogue anchors and OOF residuals;
* **selection:** hyperparameters, thresholds, ensemble weights and correction strengths;
* **calibration:** conformal quantiles only.

Outer test labels are used only for scoring.

There is no refit on fit + selection after selection, matching the Version 1 responsibility separation. Inner seed: `repeat_seed + 1000 × (outer_fold + 1)`.

### 1.5 Stages

**Stage A, design.** Five chemical-system outer folds over D only (seed 20261206). Each fold's training set is the other four D folds, split into inner roles. E is absent from every Stage A role, and this is enforced in code. Stage A results are exploratory and optimistic after selection.

**Stage B, confirmation.** Five chemical-system outer folds over E, repeated with seeds 20261211, 20261212 and 20261213.

* Each outer training set is D plus the other four E folds, split into inner roles.
* Every E composition is predicted three times, each time by a model that never saw its system.
* Training sizes match across all candidates within a fold.

Stage B runs once per frozen finalist. A run is repeated only after a documented technical failure, with the configuration unchanged.

**H, historical anchor (secondary).** Uses the original fold-0 roles (train → fit, development → selection, calibration → calibration, test → outer test):

* run once, after the Stage B freeze;
* run only for promoted candidates and the original pipeline O0;
* reported beside the historical values;
* never used for promotion, selection or tuning;
* labelled *consumed test, not independent*.

## 2. Original pipeline (O0) as reproducible baseline

O0 is the Version 1 method, refit unchanged inside every fold and stage:

* **Inputs:** Magpie-safe features (126; GSbandgap statistics excluded).
* **Preprocessing:** median imputation with missingness indicators, fit on inner fit only.
* **Model:** XGBoost, depth 6, 200 trees, learning rate 0.05, full sampling, squared error, hist, two threads. Predictions are clipped below at 0.
* **Analogue correction (O0-S):** strict same-group correction with α fixed at 0.5. Anchors and five-fold system-grouped OOF residuals come from inner fit.
* **Intervals:** constant-scale split conformal on inner calibration. Scores are the unique-composition maximum absolute error, with k = ⌈(n+1)(1−α)⌉, infinity if k > n, and lower bounds clipped at 0.
* **Ensemble SD:** 12 system-bootstrap members, for diagnostics only.

O0 has no hyperparameter reselection. O0's base prediction is the primary comparator and interval centre; O0-S is the secondary comparator (serving point).

The frozen Version 1 fitted model cannot be scored on M10B folds, because it was trained on part of every Stage B outer test. Comparison with it is possible only in H.

## 3. Populations and metrics

**Unit.** Metrics are computed per repeat and reported as the mean and range over repeats. Paired inference uses each composition's absolute error averaged over the three repeats. Record and composition-balanced metrics are both reported. The primary weighting is composition-balanced.

### 3.1 Point metrics

MAE (primary), RMSE, mean signed error (prediction − label), R² (null if undefined) and median AE are reported on these populations:

| Population | Definition | Fixed across candidates? |
| --- | --- | --- |
| All E | — | Yes |
| Reported zero | Label = 0 | Yes |
| Reported positive | Label > 0 | Yes |
| Reported primary window | Label in 0.8–2.5 eV, inclusive | Yes |
| **O0 predicted window** | O0 base prediction in 0.8–2.5 eV, per repeat and fold | Yes |
| Own predicted window | Each candidate's own prediction in window | No; descriptive, never paired-tested as identical |

Subgroups with n < 10 have their errors suppressed; counts are kept.

### 3.2 Chemistry-shift diagnostics

All E compositions are unseen systems by construction. Unseen elements are a different matter: the frozen Stage B partitions contain **zero** E compositions with an element absent from their inner fit set (`partition_summary.csv`). System-grouped folds therefore test new systems built from familiar elements, not element extrapolation. Element-level shift is examined only through the secondary element holdouts below.

Diagnostics are reported by:

* the presence of an element unseen in inner fit (counted, and empty in Stage B);
* tertiles of nearest-training fraction-L1 distance (label-free);
* strict-analogue availability;
* number of elements;
* overlapping chemistry tags (oxide, halide, chalcogenide, pnictide, no common anion, transition metal, f-block).

**Secondary element holdouts** (repeat 0 only, promoted candidates and O0 only): O, S, Se, Cu and Ga are removed from all inner roles, and scoring is on E compositions containing the element. These are descriptive.

### 3.3 Screening

Screening counts unique compositions.

* **Ranking:** per repeat, a pooled out-of-fold ranking of E by the absolute distance of the point prediction from the window midpoint, with a deterministic canonical-ID tie-break.
* **Budgets:** K = 20, 50 and 100. P@50 in the primary window is the principal screening endpoint.
* **Also reported:** hits, recall, enrichment over prevalence with the exact random expectation, and selected-system diversity.
* **Operational error:** MAE in O0's fixed predicted window and in each model's own predicted window, plus the false-window fraction (reported zeros among predicted-window compositions).
* **Other windows:** narrow (1–2 eV) and broad (0.5–3 eV) are secondary.

### 3.4 Uncertainty

At 80, 90 and 95% (90% primary), report:

* marginal coverage, mean and median width, and the Winkler interval score;
* coverage and width in O0's fixed predicted window, in the own predicted window, and for reported zeros, reported positives and the farthest distance tertile.

These subgroup coverages are descriptive. Marginal coverage assumes exchangeability; there is no conditional, subgroup or chemistry-shift guarantee. Intervals are never converted into individual window-membership probabilities. Widths are never post-hoc rescaled.

For zero-inflated prediction sets of the form {0} ∪ [a, b], report three things: the Lebesgue length of the set, the fraction of sets that include zero, and the length of the positive part. Comparisons with contiguous intervals report all three, never length alone.

### 3.5 Inference

**Paired effects** use a chemical-system block bootstrap: 2,000 replicates, seed 20261214, 95% intervals, applied to repeat-averaged per-composition quantities. These intervals are conditional on fitted models and folds; repeats are not independent, and retraining uncertainty is not included.

**Multiplicity:** Holm adjustment across point finalists on the primary endpoint. Everything else is descriptive or secondary.

## 4. Stage A → B progression (finalist freeze)

A point pipeline becomes a Stage B finalist only if, on Stage A (D, all five folds, versus O0 refit on identical folds):

1. its composition-balanced MAE improves by at least 0.010 eV; and
2. the 90% paired system-bootstrap upper bound is below zero.

**Caps:** at most 6 point finalists and at most 3 interval procedures. If more qualify, the largest Stage A improvements win, with simpler pipelines preferred on ties within 0.005 eV.

**The finalist freeze** is written as a dated amendment, `research/M10B_STAGE_B_FREEZE.md`, before any Stage B run. It must contain:

* exact pipelines, search spaces, seeds and code hashes;
* the Stage A evidence.

It may not change §§1–3 or §5.

## 5. Promotion criteria (Stage B, against O0 on identical populations)

**Point model.** A candidate is promoted only if all of the following hold:

* the repeat-averaged composition-balanced MAE on all of E, candidate minus O0, is ≤ −0.010 eV;
* its Holm-adjusted 95% paired upper bound is below zero;
* it is non-inferior, meaning the paired 95% upper bound is below +0.020 eV, on:
  * reported positives;
  * reported zeros;
  * O0's fixed predicted window;
  * the farthest tertile of nearest-inner-fit fraction-L1 distance (label-free; the most chemically shifted third of E).

Claims of improvement on positive-gap MAE, operational error, P@K or chemistry shift each need their own paired interval excluding zero. Otherwise they are reported as *not demonstrated*.

**Interval procedure.** At 90%, a procedure is promoted only if:

* repeat-averaged coverage is ≥ 89.0% and within 1.5 percentage points of O0's;
* mean width is lower than O0's, with the paired 95% interval below zero;
* fixed O0-window coverage is no more than 2 points below O0's.

Width gains at lower coverage are not improvements.

**Materiality (descriptive, not a promotion requirement).** Beyond the promotion thresholds, an improvement is called **material** only if:

* overall composition-balanced MAE falls by ≥ 5% relative to O0, and fixed O0-window MAE falls by ≥ 10% (point); or
* mean width at matched coverage falls by ≥ 10%, or fixed O0-window coverage rises by ≥ 5 points without wider window intervals (intervals).

Both require the paired interval to exclude zero.

**Outcome.** If nothing is promoted, O0 remains the reference and the negative result is reported. Promotion here is a scientific recommendation only. Replacing the serving model, website or Research section needs separate researcher authorisation.

## 6. Experiment matrix and fixed search spaces

All candidates use the nested responsibilities. Search is seeded random sampling (seed 20261215) of 40 configurations per learner per outer fold from the spaces below, selected on inner-selection composition-balanced MAE with deterministic ties. Point predictions are clipped at 0. A grid may be expanded only as a dated Stage A amendment.

| ID | Family | Specification |
| --- | --- | --- |
| R0 | References | Dummy median; O0; O0-S |
| T1 | Optimised XGBoost | depth {3,4,6,8,10}; learning rate log-U[0.01,0.2]; trees {200,400,800,1600}; subsample U[0.6,1]; colsample U[0.4,1]; min_child_weight {1,2,5,10}; λ log-U[0.1,10]; α {0,0.01,0.1,1}; objective {squared, absolute, pseudo-Huber} |
| T2 | LightGBM | leaves {15,31,63,127}; learning rate log-U[0.01,0.2]; trees {200,400,800,1600}; min_child_samples {5,10,20,40}; feature_fraction U[0.4,1]; bagging_fraction U[0.6,1] with bagging_freq 1; λ₂ log-U[0.1,10]; objective {l2, l1, huber} |
| T3 | CatBoost | depth {4,6,8,10}; learning rate log-U[0.02,0.2]; iterations {500,1000,2000}; l2_leaf_reg log-U[1,10]; random_strength U[0,2]; loss {RMSE, MAE} |
| T4 | ExtraTrees / RF | 600 trees; max_features {sqrt, 0.33, 0.5, 1.0}; min_samples_leaf {1,2,4}; squared error; 12 configurations |
| F1 | Descriptors | D0 Magpie-safe (126); D1 fractions + Magpie-safe (244); D2 = D0 + Matminer Stoichiometry p-norms + ValenceOrbital + IonProperty + BandCenter + AtomicOrbitals + TMetalFraction (composition-only, label-free; heuristic gap-like quantities such as BandCenter and `gap_AO` are labelled and ablated); D3 = D2 with an inner-fit-only correlation filter (\|r\| > 0.98) or MODNet-style relevance–redundancy selection. T1–T3 on D0 and D1; D2/D3 only with the best Tier-1 learner |
| P1 | Pretrained element embeddings | Composition-weighted mean, min, max and range of MEGNet16 (learned from computed formation energies) and CGCNN92 element embeddings, as files distributed with aviary (MIT; hashes recorded), appended to D1, with the best Tier-1 learner. Text-mined embeddings (matscholar200, mat2vec) only as a labelled sensitivity |
| Z1 | Two-stage hurdle | Classifier P(label > 0) with the same learner family (logistic objective) plus a positive-only regressor (target raw or log1p). Combination: hard threshold τ ∈ {0.30, 0.35, …, 0.70} chosen on selection; and expectation p·μ. Classifier AUC/Brier reported in Stage A only |
| N1 | MODNet | Isolated environment (§7); D2-equivalent features with target-adjacent statistics removed; package feature selection inside inner fit; at most 4 fixed architecture presets; 3 seeds |
| N3 | Roost (aviary) | Isolated local environment, Python 3.11 with torch ≥ 2.3. Primary embedding `onehot112`; secondary `megnet16`; `matscholar200` only as a labelled sensitivity. At most 2 fixed configurations; 3 seeds. Preferred over N2 when the Tier-2 budget only covers one network |
| N2 | Composition attention network (CrabNet-type) | Isolated environment, or a project-native PyTorch implementation cited as CrabNet-inspired, not a reproduction. Primary elemental embedding: Magpie elemental properties or one-hot. Text-mined embeddings (e.g. mat2vec) only as a labelled sensitivity. At most 2 fixed configurations; 3 seeds |
| E1 | Ensembles | (a) Equal-weight mean of 2–3 Stage A finalists. (b) A cross-fitted, simplex-weighted stack of diverse families: tuned GBMs, ExtraTrees, kNN, kernel ridge and a scikit-learn MLP, plus Tier-2 members if they qualify. Weights are fitted on inner-fit five-fold system-grouped OOF predictions, never on selection or outer tests. Bootstrap replicates of one learner do not count as diversity |
| U0–U4 | Uncertainty, on the best point model and on O0 | U0 constant split conformal; U1 normalised by floored ensemble SD (0.05 eV); U2 normalised by a learned \|residual\| scale (LightGBM on inner-fit OOF residuals, floor 0.05 eV); U3 conformalised quantile regression (LightGBM quantile models, conformal correction on calibration); U4 Mondrian split conformal by predicted zero (< 0.1 eV) versus positive. U5 zero-inflated prediction set: include 0 if the hurdle's conformal zero-membership score passes its calibration quantile at level α₀, plus a CQR interval on positives at level α₊, with α₀ + α₊ = α (fixed split α₀ = α₊ = α/2). All calibrated on inner calibration only |
| T5 | TabPFN (optional) | Only after researcher approval of weights and licence terms and a local CPU feasibility check. Otherwise *not evaluated* |
| A1 | Analogue correction | O0's strict residual correction on top of the best new base, with α re-selected on inner selection from {0, 0.25, 0.5, 0.75, 1}. Retained only if the Stage A strict-eligible effect passes §4 without full-pool harm |

**Tiers.**

* **Tier 1:** R0, T1–T4, F1, Z1, E1 restricted to tree models, U0–U4 and A1.
* **Tier 1b:** P1 and E1(b), after the Tier-1 learners.
* **Tier 2:** N3, then N1, then N2. These start only after Tier 1 is complete and a single-fold pilot finishes within 30 minutes wall time, with MAE within 0.02 eV of the best Tier-1 pipeline.
* **Not run in M10B:** structure-aware and multi-fidelity models (no phase-linked structures or authorised computed-label corpus); LLM and text-trained predictors (§7).

A more complex model is never presumed superior.

## 7. Software, leakage and reproducibility controls

**Software and environments.**

* New dependencies are installed only into project-local environments, never globally, with versions pinned and recorded.
* LightGBM and CatBoost are installed into `.venv`, provided they resolve without upgrading the pinned scientific stack. Otherwise they go into a separate local environment.
* MODNet 0.4.5 pins pandas ≤ 1.5, TensorFlow 2.10–2.15 and scikit-learn ~1.3, so it needs a separate local environment.
* CrabNet 2.0.8 requires Python < 3.11.
* aviary (Roost) requires Python ≥ 3.10 and torch ≥ 2.3.
* About 11 GiB of disk is free; the TensorFlow and torch environments must fit within it, and are removed afterwards if the researcher wishes.

**Leakage controls.**

* Every new descriptor block passes a source audit before use. Statistics of elemental or compound computed gaps, Materials Project or other compound-level computed properties, and embeddings trained on text corpora are excluded from primary inputs.
* All preprocessing, scaling, feature selection, thresholds and weights are fitted on inner fit or selection only.
* Validation code asserts that design and evaluation pools are disjoint, that outer folds partition E, that systems and compositions stay grouped, and that no forbidden input is opened.

**Location and records.**

* Training is local only. No record-level data or labels go to external or cloud services.
* Every run records environment, configuration, code revision, input and output hashes, timings and seeds.
* Record-level predictions and models stay local and ignored. Aggregates are shared with the n < 10 suppression rule.

## 8. Data extensions (not part of the M10B comparison)

Any additional data source requires its own dated protocol amendment and researcher authorisation. Each one must:

* label its provenance as experimental, computed or surrogate;
* have its permitted use checked;
* exclude, per fold and by system, anything overlapping the outer test;
* be evaluated as a separate arm, never mixed silently into O0 comparisons.

Two specific restrictions apply:

* Dong–Cole extraction records are unverified text-mined values and are never used as experimental ground truth or evaluation labels.
* COD structures are never attached to historical measurements without evidence linking them to the sample or phase.

Structure-aware or multi-fidelity modelling is a separate extension.

LLM-based predictors and models trained on scientific text are excluded from all M10B arms. Their training corpora may contain the reported gaps of benchmark compounds, and they need external services.

## 9. Budget and stopping

| Stage | Wall-time cap |
| --- | --- |
| Tier 1 | ≤ 6 h |
| Tier 2 | ≤ 12 h |
| Stage B | ≤ 10 h |

All work runs on the local Apple M2 (8 cores, 8 GiB).

* **Stage A** stops when its families are complete or its budget is exhausted; a family that is unfinished at that point is reported as *not evaluated*.
* **Stage B** runs once. No family, search space or metric is added after Stage B begins.
* **Expected next stop:** after Stage A and the finalist freeze, for researcher review, before Stage B, unless the researcher authorises continuing directly.

## 10. Critical temperature (separate, later)

Tc work starts only after the band-gap Stage A/B review. When it does:

* **Same geometry.** The Version 1 Tc train+development roles become the design pool. The consumed Tc test becomes the confirmation pool, re-folded by chemical system (5 folds × 3 seeds), with O0-Tc (the fixed Version 1 Tc architecture) refit on identical folds.
* **Training targets.** Composition-median targets, as in Version 1.
* **Metrics.** Both measurement- and composition-weighted metrics. The noise floor is reported: on training repeats, the mean absolute deviation from the composition median is 3.4 K (audit §2.8).
* **Candidates.** Tuned GBMs with log1p and absolute-error objectives, broad descriptors and CQR intervals; Tc has no intervals in Version 1.
* **Not used.** Hurdle and window logic do not apply (positive-only sampling), and band-gap calibration, classifiers and analogue corrections are not transferred.
* **Approval.** A separate dated Tc amendment, frozen before Tc Stage A.

