# Milestone 10B.1 — predictive science audit and model improvement protocol

6 December 2026.

* **Branch:** `claude/m10b-predictive-science`, from the M10A product baseline `d5e99310464a488d1097976181c6ba111534d389` in the private `ysf-05/anisometric` repository.
* **Worktree:** `Anisometric-m10b-predictive-science`.

**Companion documents:**

* [methodological literature review](M10B1_LITERATURE_REVIEW.md);
* [frozen evaluation protocol](protocol_m10b.md) with `configs/m10b_protocol.json`;
* frozen identity-only partitions in `results/milestone10b/freeze_receipt.json`;
* aggregate audit evidence in `results/milestone10b/audit/`.

**Status:**

* No comparative model training has been done.
* No model was fitted, tuned, recalibrated or scored.
* No evaluation-pool label or Version 1 record-level calibration or test output was read.
* The serving models, application, website, Research section and every Version 1 artifact and result are unchanged.
* This stops for researcher review before Stage A.

**Evidence labels.** **[D]** = demonstrated on this project's data (Version 1 records or this audit's aggregates). **[L]** = literature or official record. **[H]** = hypothesis to be tested.

## 1. Executive summary

**The route to materially better predictions is not mainly a more complex network.** Version 1's error has three demonstrated mechanisms. Each points to a specific, inexpensive remedy that the frozen protocol tests first.

1. **Reported zeros predicted as semiconductors [D].**
   * Zeros cause 40% of design-pool OOF absolute error.
   * 21% of the operational predicted window consists of reported zeros, with MAE 1.36 eV, and these cause 38% of window error.
   * This mechanism, not ordinary scatter, is why operational MAE (0.7155 eV historical; 0.742 eV design-pool OOF) far exceeds overall MAE (0.4757 eV).
   * *Remedy:* a hurdle (zero classifier + positive regressor) and absolute-loss boosting [H].
2. **Shrinkage of positive gaps [D].**
   * The prediction-on-label slope is 0.60.
   * Gaps above 3 eV are underpredicted by 1.36 eV on average.
   * Oxides and halides have MAE of 0.93–1.21 eV.
   * *Remedy:* positive-only regression, a broader audited descriptor set, tuned boosting and a multi-family stack [H].
3. **Intervals sized for a mixture, not for the material [D].**
   * One global radius (1.378 eV at 90%) gives the window a 2.65 eV average width, wider than the 1.7 eV window itself, yet only 83.96% coverage.
   * Prediction-bin-adaptive intervals would *restore* coverage but would not narrow intervals (in-sample OOF: 1.97 vs 1.91 eV mean; window 3.02 vs 2.47 eV).
   * *Remedy:* informative intervals need lower point error and zero-aware prediction sets ({0} ∪ [a, b]), compared at matched coverage [H].

**What the literature suggests is achievable.** The best composition-only random-fold result on this exact dataset is XStack, a cross-fitted stack of tuned GBMs, extra trees, kernel methods, kNN and an MLP over broad Matminer descriptors: 0.277 eV against 0.446 eV for RF/Magpie (−38%) [L]. That is the strongest evidence that model and descriptor changes can matter. It is **random-fold** evidence; the system-grouped gain is unknown [H].

**What looks less promising here [L/H]:**

* MODNet, CrabNet and Roost are competitive on random folds but not clearly better than tuned tree stacks, and need isolated environments.
* Structure-aware and multi-fidelity learning are not feasible without new data.
* LLM and text-trained models are excluded because of leakage.

**Expectation, set before any result [H].** Credible gains are plausible for operational-window error, zero-label error and conditional interval coverage, and modest for overall MAE. Element extrapolation (for example oxygen) is unlikely to be solved by any composition-only method. Re-partitioning the known dataset is **not independent external validation**.

## 2. How the Version 1 models were built [D]

| Stage | What was done (source records) |
| --- | --- |
| Data | `matbench_expt_gap` v0.1, 4,604 records. Rational canonical identity gives 4,601 compositions in 3,705 systems. All records retained, including zeros, values above 10 eV and 3 conflict groups. Raw SHA-256 verified (M1) |
| Partitions | One system-grouped fold-0 lockbox: train 2,360 / development 569 / calibration 754 / test 921 records. Folds 1–4 descriptive only (M2) |
| Representation | Magpie ElementProperty with GSbandgap statistics excluded a priori, giving Magpie-safe with 126 features. Also fractions (118) and combined (244). Training-only median imputation with indicators (M2) |
| Selection | Two-point grids per learner chosen on development MAE, with no refit on train+development. XGBoost selected depth 6 (200 trees, learning rate 0.05, squared error); RF selected max_features 0.5 / leaf 2; kNN k = 5; Ridge α = 100 (M2). M3 fixed depth-6 XGBoost / Magpie-safe as the primary model |
| Analogue correction | Strict same-group single-substitution anchors from training only. Residuals from 5-fold system-grouped OOF. Strength chosen from {0, .25, .5, .75, 1} on development: 0.5 for the system workflow and 0.25 for the random workflow; generic neighbours selected 0 (M4) |
| Uncertainty | 12 system-bootstrap XGBoost members (SD for ranking). OOF error-scale bins. Constant-scale split conformal on 753 calibration compositions: radii 0.746 / 1.378 / 1.892 eV at 80 / 90 / 95%. Adaptive scaling was rejected on development (M4) and kept as a secondary diagnostic (M5) |
| Screening | Midpoint-distance ranking, six direct classifiers, and an ensemble-SD penalty with λ = 2 selected on development (M5) |
| Evaluation | One protected test reveal with 2,000-replicate system block bootstrap; endpoints frozen beforehand (M5). Test outcomes are **consumed** |
| Serving | 29 trusted models exported to native XGBoost UBJ with exact preprocessing state. Strict correction with α = 0.5 applied dynamically. Intervals bound to the base prediction. Tc has no intervals, classifier or correction (M7) |
| Independent review | Confirmed the operational-versus-overall accuracy gap (0.7155 vs 0.4757 eV, operational R² 0.19) and the coverage gap (83.96% vs 90.66%) as disclosure issues. These were presented in the application, not refitted (M8D.2 review) |

**Historical protected results** are references only and are not optimisation targets:

| Measure | Value |
| --- | --- |
| Base MAE | 0.4757 eV (zero 0.350 / positive 0.609 / reported window 0.443) |
| Combined features | 0.4600 eV |
| Fractions only | 0.6081 eV |
| Ensemble mean | 0.4897 eV |
| Strict correction (eligible / full pool) | 0.4876 → 0.4221 eV / 0.4613 eV |
| Operational window | 318 compositions, MAE 0.7155 eV |
| 90% coverage | 90.66% (width 2.078 eV); operational 83.96% (width 2.648 eV) |
| Primary-window P@20 | 18/20 |

## 3. Findings on the existing science

All new diagnostics use only the design pool (original train+development): M4 system-grouped training OOF predictions from the exact O0 architecture (2,360 records) and M4 development base predictions (569). They are produced by `scripts/m10b_audit_diagnostics.py`; aggregates are in `results/milestone10b/audit/`.

### 3.1 Major sources of prediction error [D]

| Population (train OOF) | n | MAE (eV) | Mean signed error (eV) |
| --- | ---: | ---: | ---: |
| All | 2,360 | 0.486 | +0.024 |
| Reported zero | 1,267 | 0.363 | +0.363 |
| Reported positive | 1,093 | 0.629 | −0.368 |
| Positive (0, 1] | 263 | 0.348 | +0.157 |
| Positive (1, 2] | 311 | 0.398 | −0.126 |
| Positive (2, 3] | 287 | 0.484 | −0.306 |
| Positive (3, 5] | 185 | 1.170 | −1.081 |
| Positive > 5 | 47 | 2.490 | −2.469 |

The small overall bias hides two opposing systematic errors: zeros are overpredicted and positives underpredicted. Zeros account for 40.0% of total OOF absolute error (43.4% on development). Wide-gap materials (above 3 eV, 10% of records) have the largest individual errors.

### 3.2 Zero versus positive gaps [D]

* 41% of reported zeros are predicted above 0.1 eV, 23% above 0.5 eV, and 13% above 1.0 eV.
* Only 2.1% of positives are predicted below 0.1 eV (3.1% on development).
* Regression output ranks positives above zeros with AUC 0.90 (development 0.87).
* Among positives, the prediction-on-label slope is 0.60 and the intercept 0.49 eV (development 0.69 / 0.36).

The dominant failure is zero-labelled compositions predicted as semiconductors, together with regression towards the dataset mean.

### 3.3 Performance within screening ranges [D]

| Window population | n | MAE (eV) | Reported zeros | Reported in window | Reported above 2.5 eV |
| --- | ---: | ---: | ---: | ---: | ---: |
| Predicted 0.8–2.5 eV (train OOF) | 799 | 0.742 | 20.5% | 57.1% | 16.3% |
| Reported 0.8–2.5 eV (label-defined) | 551 | 0.404 | — | — | — |

* **Zeros dominate the window error.** Reported zeros in the predicted window have MAE 1.36 eV and cause 37.5% of window error; in-window positives have MAE 0.58 eV.
* **The design pool reproduces the historical number.** The protected test gave 0.7155 eV on 318 compositions and the design-pool OOF gives 0.742 eV, so the mechanism is not test-specific.
* **R² in the window is low:** 0.20 OOF, 0.19 on the historical test.
* **Screening implication:** a screening-oriented model must reduce false-window zeros. Overall-MAE optimisation alone does not target this.

### 3.4 Difficult chemical families [D]

These are overlapping composition tags on the training OOF set. They are descriptive and not causal.

| Tag | n | MAE (eV) |
| --- | ---: | ---: |
| Halide | 190 | 1.21 |
| Oxide | 588 | 0.93 |
| Pnictide | 498 | 0.53 |
| Chalcogenide | 812 | 0.46 |
| Transition metal | 1,542 | 0.39 |
| f-block | 714 | 0.37 |
| No common anion (intermetallic-like) | 535 | 0.05 |

* Quaternary compositions (0.59 eV) are harder than ternaries (0.43 eV).
* Historically, excluding oxygen from training raised oxide-containing test MAE from 0.85 to 1.77 eV.
* Wide-gap halides and oxides combine the shrinkage problem (§3.2) with sparse high-gap support.

### 3.5 Descriptor limitations [D]

* **Quality.** Magpie-safe is clean: no missing values, no constant features, and no identical vectors across distinct compositions (so none spanning pools). It has 11 pairs with |r| > 0.98 and 10 low-cardinality features.
* **Use.** O0 uses 98 of 126 features. Gain is concentrated in the Np- and Nd-valence statistics (31% combined), then atomic volume, melting temperature and electronegativity.
* **Coverage.** Magpie statistics are composition-weighted elemental summaries. They do not encode oxidation state, bonding, structure, polymorph or dimensionality. Two polymorphs of one composition receive identical inputs [D, by construction].
* **Untested additions.** Stoichiometric norms, valence-orbital fractions, ionic character and learned element embeddings have not been tested in this project. The XStack evidence suggests broader label-free sets help on random folds [L].

### 3.6 Label conflicts and measurement variability

* **[D] Three conflict groups.** Three equivalent-composition groups disagree: Cu1.8S / Cu9S5 (2.30 / 0.00 eV), In1.5Cu0.5Se2.5 / In3CuSe5 (1.24 / 0.60) and Te0.5Se0.5 / TeSe (1.00 / 1.58). All are retained. The schema has no phase, temperature, method or reference fields.
* **[L] Upstream pre-filtering.** The official Matbench description states that compositions with reports spanning more than 0.1 eV were removed, and the remaining ones take the report closest to the mean. The benchmark is therefore pre-filtered for *consistent* reports. True measurement variability (optical versus electrical gap, temperature, polymorph) is hidden and **cannot be estimated from this dataset**. The surviving conflicts are differently written formulas that escaped deduplication.
* **[H] Consequence.** Part of the residual error is plausibly irreducible label noise or phase ambiguity, but its size is unknown. Some errors above 1 eV on zero labels may reflect label definition rather than model failure; the M1 spot check flagged a questionable AlAs zero.
* **[D] Tc noise floor.** In the Version 1 train role only (12,773 measurements; 1,449 compositions with repeats), repeated measurements deviate from their composition median by 3.4 K on average (median 0.76 K). 23% of repeated compositions span more than 10 K. This is a material noise floor relative to the historical 9.5 K MAE.

### 3.7 Generalisation failures [D]

* **Unseen systems.** All protected test systems were unseen. The random-composition development workflow gave 0.4773 eV on the same test, almost identical to the grouped workflow, so the lockbox itself enforces the shift. Matbench's random-fold numbers are therefore not comparable.
* **Element extrapolation.** Version 1 holdouts were severe for O (1.77 vs 0.85 eV) and S (0.79 vs 0.52 eV), and mild for Ga and Se. The frozen M10B Stage B partitions contain **zero** compositions with an element unseen in inner fit, so system-grouped CV tests new systems built from familiar elements, not element extrapolation.
* **Distance and error.** Overall nearest-training distance correlates *negatively* with error (−0.21 fraction-L1), because of zero/positive target mixture. Distance is not a valid reliability gate here.

### 3.8 Analogue correction: strengths and weaknesses [D]

* **Strength.** On 203 strict-eligible test compositions, MAE fell from 0.4876 to 0.4221 eV (−13.4%), with all block intervals below zero. 58% of queries improved.
* **Weaknesses.**
  * Only 22% availability, so the full-pool gain is just −3.0%.
  * 35% of eligible queries got worse.
  * Pure copying (0.5426) is worse than ML.
  * Generic neighbours selected α = 0.
  * Delta learning failed its support gate.
  * Substitution establishes composition relationships only, not shared structure or phase.
* **M10B role.** A bounded add-on (A1) to the best new base. It is not a route to the main error modes.

### 3.9 Sources of excessive interval width [D]

1. **One global radius.** The 90% radius is 1.378 eV, so unclipped width is 2.76 eV; clipping at 0 lowers the mean to 2.08 eV. Any window prediction gets an interval wider than the window: for example, 1.6 eV → [0.22, 2.98].
2. **The radius is set by the error mixture.** Its tail comes from zero-labelled compositions predicted as positive and from underpredicted wide gaps (§3.1–3.3), not from typical positive-gap scatter (median absolute error 0.38 eV for positives).
3. **Heteroscedasticity.** The OOF 90% absolute error is 0.06 eV for predictions ≤ 0.1 eV, 0.75 for 0.1–0.8, 1.61 for 0.8–2.5, 2.85 for 2.5–4 and 4.39 above 4 eV. A global radius over-covers low predictions (99%) and under-covers high ones (62–83%).
4. **Adaptivity alone does not narrow intervals.** In-sample on OOF, bin-wise 90% quantiles keep marginal coverage (89.96%) and raise window coverage from 82.9% to 90.0%. But mean width rises from 1.91 to 1.97 eV and window width from 2.47 to 3.02 eV. Width saved at low predictions is already lost to clipping.
5. **Shift between calibration and test** systems, and the composition-only representation, add unmodelled variance [H].

**Conclusion:** materially more informative intervals require (a) lower point error, especially false-window zeros, and (b) zero-aware sets that exclude the gap between 0 and the positive range [H]. These are tested by U3–U5 at matched coverage.

## 4. Dataset improvement opportunities

This section reuses the M8E.1A feasibility and source audit (`research/m8e1-external-validation` branch: `MILESTONE_8E1A_FEASIBILITY.md`, `EXTERNAL_DATASET_SOURCE_AUDIT.md`) without repeating it.

**Is the dataset a fundamental limitation?** Partly, yes:

* It is small (4.6k), composition-only and pre-filtered for consistent reports.
* Zeros are reported labels, not verified metals.
* It has no phase or condition metadata, so polymorph-dependent gaps are unresolvable from inputs [D/L].
* These limits cap the attainable accuracy of *any* composition model, but the cap is not known. Model improvements on matched populations should be established before investing in data [H].

| Source | Label type | M8E finding | Achievable without substantial manual curation? |
| --- | --- | --- | --- |
| Dong & Cole (2022) | Text-mined, unverified | 100,236 records; MIT-licensed data deposit. 2,145 compositions overlap the benchmark, including 443 protected test identities | **No as ground truth.** Usable only as a labelled weak or auxiliary arm with per-fold system exclusion; independent verification is manual. Researcher curation is paused |
| Yang et al. (2023) | LLM-filtered extractions of the same sentences | No released measurement-level data | No |
| HTEM (NREL) | Experimental thin-film | API route unavailable during M8E | No (access blocker; domain shift) |
| DS2 (Masood 2023) | Experimental | Data permissions unresolved | No |
| Perovskite Database (NOMAD) | Experimental device / thin-film / hybrid | Permitted, but different domain | Stress-test only |
| Borlido et al. (2019) | Experimental, curated reference chain with structures | 472 materials; old compilations; terms need resolution | Small; terms first |
| Computed gaps (DFT databases) | **Computed**, not experimental | Not acquired | Technically yes (programmatic), but needs terms review, a polymorph policy and a separately labelled multi-fidelity arm |
| COD structures | Structure only | No sample or phase linkage to measurements | **No** automatic attachment |

**Realistic assessment.** The only data improvement achievable without substantial manual curation is a **computed-gap multi-fidelity arm**. It is a distinct estimand, must never be presented as experimental, and needs its own amendment. External experimental growth needs measurement-level verification, meaning curation. **Recommendation:** complete M10B on the existing benchmark, then decide on a separate M10C data-extension milestone with the evidence in hand.

## 5. Methodological literature review (summary)

Details and sources are in [M10B1_LITERATURE_REVIEW.md](M10B1_LITERATURE_REVIEW.md). Each method is assessed for this dataset size and label distribution, CPU-only resources and the system-generalisation objective, not for random-split leaderboard rank.

| Method | Verdict |
| --- | --- |
| Tuned GBMs (XGBoost, LightGBM, CatBoost; MAE and Huber losses) and ExtraTrees | Tier 1 |
| Broad audited descriptors, inner-fit feature selection, MEGNet16 / CGCNN92 embedding statistics | Tier 1 / 1b |
| Hurdle | Tier 1, for operational and interval targets. A random-fold hurdle-CatBoost entry gave no overall gain [L] |
| Cross-fitted diverse-family stack | Tier 1b; strongest leaderboard evidence [L] |
| CQR, normalised, Mondrian and zero-inflated conformal sets | Tier 1, judged at matched coverage |
| Strict analogue correction on the new base | Bounded add-on |
| Roost (preferred), MODNet, CrabNet-type | Tier 2; isolated environments; text-mined embeddings only as sensitivity |
| TabPFN | Optional; terms unverified |
| Structure-aware, multi-fidelity, external data | Deferred (data) |
| LLM and text-trained predictors | Excluded (leakage, external services) |

## 6. Frozen evaluation protocol (summary)

The full rules are in [protocol_m10b.md](protocol_m10b.md) (v1.1); hashes are in `freeze_receipt.json`.

* **Design pool D (development, Stage A).** Original train+development: 2,929 records / 2,927 compositions / 2,372 systems. Five chemical-system outer folds, each nested into inner **fit / selection / calibration** roles (~65/15/20%). The evaluation pool never appears in Stage A; this is enforced in code.
* **Confirmation pool E (Stage B).** Original calibration+test: 1,675 / 1,674 / 1,333. Five system folds × 3 seeds. Training is D plus the other E folds, with the same nested roles. Every E composition is predicted three times by models that never saw its system. Each frozen finalist runs once.
* **Original baseline O0.** Version 1 method refit unchanged on every identical fold: base XGBoost, strict correction O0-S, constant conformal and 12-member SD. Larger M10B training sets would otherwise confound method and data volume. The frozen fitted serving model appears only in the secondary **historical anchor**: original roles, consumed test, one run, never used for selection.
* **Populations.**
  * All E, reported zero, reported positive, reported window.
  * **O0's fixed predicted window** (an identical population for all candidates).
  * Each model's own predicted window, which is descriptive only and never paired-tested as identical.
  * Distance tertiles, chemistry tags, element count, analogue availability.
  * Secondary O/S/Se/Cu/Ga element holdouts.
* **Metrics.**
  * Point: MAE (composition-balanced primary), RMSE, bias, R², median AE.
  * Intervals: coverage, width, Winkler interval score, conditional window coverage, and for zero-inflated sets the length, zero-inclusion rate and positive-part length.
  * Screening: P@K (K = 20/50/100, P@50 principal), recall, enrichment, system diversity and false-window fraction.
* **Statistics.** Paired chemical-system block bootstrap (2,000 replicates) on repeat-averaged per-composition quantities; Holm adjustment across point finalists.
* **Disclosure.** E is a **re-partitioning of known, previously examined data**: labels were inspected in M1, calibration was used in M4, and test outcomes were revealed in M5. It is not independent or external validation. Historical results are preserved unchanged.

## 7. Computational strategy

### 7.1 Local resources (inspected 6 December 2026) [D]

| Resource | Status |
| --- | --- |
| Hardware | Apple M2: 4 performance + 4 efficiency cores, 8-core GPU (Metal 4), **8 GiB** unified memory, macOS 26.5 |
| Disk | **11 GiB free** (94% used), a real constraint for TensorFlow and torch environments |
| Python 3.11 `.venv` | numpy 2.4.6, pandas 2.3.3, scikit-learn 1.9.1, scipy 1.17.1, Matminer 0.9.3, pymatgen, XGBoost 3.2.0 (with project-local libomp) |
| Not installed | LightGBM, CatBoost, torch, TensorFlow, MODNet, CrabNet, aviary, MAPIE, Optuna |
| Availability (PyPI / GitHub) | LightGBM 4.7.0 and CatBoost 1.2.10 have macOS arm64 wheels for Python 3.11. aviary needs Python ≥ 3.10 and torch ≥ 2.3. MODNet 0.4.5 needs TensorFlow ≤ 2.15, pandas ≤ 1.5 and scikit-learn ~1.3 (isolated environment). CrabNet 2.0.8 needs Python < 3.11 |
| Existing infrastructure to reuse | Feature cache, system-grouped splitting, strict analogue and OOF code, conformal and bootstrap statistics, the hash and receipt pattern, and the new `m10b_protocol` partitions |
| Measured timing | O0-type XGBoost fit plus prediction ≈ 0.9 s at 1.9–2.4k records with two threads (M4 `fits.json`). Nothing else timed |

No external service, paid API, cloud GPU or uncontrolled search is required. Searches are fixed at 40 seeded configurations per learner per fold.

### 7.2 Staged experiment matrix with relative requirements

Timings are estimates extrapolated from the one measured XGBoost timing. They will be replaced by a timing-only pilot before Stage A, using no evaluation outputs.

| Stage | Experiments | Estimated wall time | Peak memory | Implementation effort | Expected scientific value |
| --- | --- | --- | --- | --- | --- |
| 0. Pilot | Install LightGBM/CatBoost; time each learner on one design fold | < 0.5 h | < 1 GiB | Low | Calibrates the budget |
| Tier 1 | O0 refit; T1–T4 tuned trees on D0/D1; Z1 hurdle; F1 broad descriptors; U0–U5 conformal; A1 | 1.5–5 h (cap 6) | 1–2 GiB | Moderate (new runner, hurdle and conformal code, tests) | **High:** targets all three demonstrated error mechanisms |
| Tier 1b | P1 embedding statistics; E1 cross-fitted stack | 1–3 h | 1–2 GiB | Moderate | Moderate–high (leaderboard evidence) |
| Tier 2 | N3 Roost → N1 MODNet → N2 CrabNet-type, each with a 30-minute single-fold pilot gate | 5–15 h, capped at 12 | 2–5 GiB; environments 2–4 GB disk each | High (isolated environments, wrappers, seeds) | Low–moderate under system grouping |
| Stage B | ≤ 6 point + ≤ 3 interval finalists + O0, 5 × 3 folds | 2–10 h (cap 10) | ≤ 5 GiB | Low (reuse) | Confirmatory |
| H and element holdouts | Promoted candidates + O0 | < 1 h | < 1 GiB | Low | Context and extrapolation |

### 7.3 Stopping criteria

* **Fixed budgets.** No search grid is expanded after results, except by a dated Stage A amendment, and never in Stage B.
* **Dropping a method.** A Tier-1 family whose best configuration is not within 0.010 eV of O0 on Stage A composition-balanced MAE is dropped from point finalists. It can still appear in interval or screening analyses if it shows a specific benefit there.
* **Tier-2 entry.** Tier 2 starts only after Tier 1 is complete. A neural architecture is abandoned if its single-fold pilot exceeds 30 minutes or misses the best Tier-1 MAE by more than 0.02 eV. Tier 2 stops at its 12-hour cap.
* **Disk.** No environment is created if it would leave less than 4 GiB of free disk.
* **Stage A stops** when its families are complete or the budget is exhausted. Unfinished families are reported as *not evaluated*, never as negative results.
* **Stage B runs once.** Technical failures are re-run with the configuration unchanged.

## 8. Prioritised model-development strategy

1. **Re-establish O0** on the frozen Stage A folds; this checks the reproduction against the design-pool OOF behaviour.
2. **Error-mechanism remedies.** Run the Z1 hurdle (classifier + positive regressor, with a τ or expectation combination) and the T1–T3 boosting arms with MAE and Huber objectives. Judge them on overall, zero, positive and fixed O0-window MAE.
3. **Representation.** Test D1, D2/D3 broad audited descriptors and P1 embedding statistics with the best learner.
4. **Diversity.** Run the E1 cross-fitted stack over qualifying families.
5. **Uncertainty.** Run U0–U5 on the best point pipeline and on O0, comparing width only at matched coverage. Report zero-inflated sets with their three-part width.
6. **A1 correction** on the best base.
7. **Tier 2,** if justified.
8. **Freeze finalists** (`M10B_STAGE_B_FREEZE.md`) and **stop for review** before Stage B (the recommended default).
9. **Stage B, H and element holdouts;** a report including the negative results.
10. **Tc,** under a separate amendment (protocol §10).

## 9. Recommended quantitative acceptance criteria

These are frozen in protocol §5, and all comparisons are against O0 refit on identical Stage B populations.

**Point model promotion requires all of:**

* repeat-averaged composition-balanced MAE improvement of ≥ 0.010 eV on all of E;
* a Holm-adjusted 95% system-bootstrap upper bound below 0;
* non-inferiority (upper bound < +0.020 eV) on reported positives, reported zeros, O0's fixed predicted window and the farthest-distance tertile.

**Interval promotion requires:**

* 90% coverage ≥ 89.0% and within 1.5 points of O0;
* lower mean width with a paired interval below 0;
* fixed O0-window coverage no more than 2 points below O0.

**Materiality (descriptive).** An improvement is called *material* only if:

* overall MAE falls ≥ 5% **and** fixed O0-window MAE falls ≥ 10% (point); or
* width at matched coverage falls ≥ 10%, or O0-window coverage rises ≥ 5 points without wider window intervals (intervals).

**Separate claims.** Improvements in positive-gap MAE, P@K or chemistry-shift subgroups each need their own interval excluding zero; otherwise they are *not demonstrated*.

**Promotion is not deployment.** Replacing serving models, the application or the Research section needs separate authorisation.

## 10. Critical-temperature assessment (separate)

**Version 1 status [D]:**

* **Data:** UCI superconductivity (Hamidieh 2018): 21,263 measurements; train / development / test of 9,098 / 3,033 / 3,033 compositions, system-grouped.
* **Model:** the fixed band-gap architecture with no hyperparameter search.
* **Results:** consumed-test MAE 9.53 K (R² 0.82). Fractions-only gave 9.32 K, so the band-gap descriptor advantage did not reproduce. The ensemble-SD reliability endpoint was inconclusive. There are no intervals, classifier or analogue correction.

**Assessment.**

* **Noise floor:** repeated-measurement noise (mean 3.4 K deviation from the composition median; 23% of repeated compositions span > 10 K) [D].
* **Headroom:** there is plausible room from tuning and broader descriptors, because Version 1 did no Tc optimisation [H]. Family heterogeneity (cuprates and others) and positive-only sampling limit discovery claims [L: `stanev2018`, `meredig2018`].
* **Recommendation:** run the same protocol geometry after the band-gap review, with Tc-specific CQR intervals. Expected value is moderate.

## 11. Explicit scientific limitations

1. **Not independent validation.** Every M10B evaluation re-partitions a benchmark whose labels were inspected and whose test outcomes were consumed. Only new, independently measured data could provide external validation.
2. **Design-pool exposure.** The design pool was already used for Version 1 development. Stage A results are optimistic after selection, and only Stage B is confirmatory.
3. **Label quality.** Labels are reported values pre-filtered upstream for consistency, with no phase or condition metadata. Zeros are not confirmed metals. Irreducible noise is unknown.
4. **Composition only.** Polymorphs share inputs. Substitution and analogue relations do not imply shared structure.
5. **Limited shift testing.** System grouping does not test element extrapolation, which is assessed only by five secondary holdouts. Random-fold literature results do not transfer.
6. **Coverage is marginal only.** Conformal coverage is marginal under exchangeability. There are no conditional, subgroup or shifted-population guarantees, and no individual window-membership probabilities.
7. **Conditional inference.** Bootstrap intervals are conditional on fitted models and folds. Repeats are dependent, and retraining uncertainty is not captured.
8. **Unverified estimates.** Compute estimates beyond XGBoost are extrapolated. Literature claims stay at the metadata and abstract level, except for the directly inspected official records.
9. **Hypotheses only.** The interval-width and window analyses here use in-sample OOF quantiles on the design pool. They are descriptive and motivate hypotheses; they are not results.
10. **Rights.** Dataset redistribution rights are unresolved. Record-level data stay local and nothing is sent to external services.

## 12. Decisions requested from the researcher

1. Approve the design / confirmation geometry, or choose repeated nested CV over all data. That alternative has more data, but design and confirmation would overlap.
2. Approve the promotion thresholds and the materiality definitions.
3. Authorise local installation of LightGBM and CatBoost in `.venv`, and of the isolated Tier-2 environments (Roost first). Note the 11 GiB disk limit.
4. Decide on TabPFN (weights and licence review) and on text-mined embedding sensitivities.
5. Confirm the stop after Stage A and the finalist freeze for review (the recommended default).
6. Confirm that data extensions and Tc remain separate, later amendments.

## 13. Work done in M10B.1 and verification

**Added:**

* `scripts/m10b_audit_diagnostics.py`, with aggregate outputs and `audit_receipt.json` holding input and output hashes;
* `src/bandgap_atlas/m10b_protocol.py` and `scripts/m10b_freeze_splits.py`, the identity-only nested grouped partitions;
* `tests/test_m10b_protocol.py`, with 10 tests;
* the protocol and configuration, this audit, the literature review, 38 bibliography additions (Crossref, arXiv, NeurIPS or official-record verified), and the AGENTS, log and decision records.

**Integrity boundaries:**

* The record-level partition manifest and local inputs are ignored.
* The frozen Version 1 base model was loaded only to read gain importances.
* Tc labels were read only for Version 1 train-role measurements.

**Not done:**

* no comparative training, tuning, calibration, Stage A/B or historical-anchor runs;
* no dependency installation;
* no change to Version 1 artifacts, results, serving, application, website or Research section;
* no main merge, PR or deployment.
