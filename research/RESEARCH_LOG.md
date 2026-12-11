# Research log

## 8 December 2026 — M10B-Tc Stage B confirmation (confirmation pool)

* **Steps.** Verify gate passed (no Tc value read); protocol erratum E1 appended; Stage A dry run exact; execution freeze `7520885`. Ran 15 units (5 folds × 3 repeats; 1.73 h / 1.64 h per worker); sealed 135 checkpoints (`2adb875`); then ran the frozen scorer.
* **Point.** Composition-median MAE: O0-Tc 12.09 K; LightGBM-D3 10.76, E1-Tc 10.81, LightGBM-D2 10.85, XGBoost-D2 11.10 (FR-Tc 10.72, descriptive). Only LightGBM-D3 is promoted; the others fail Fe-based non-inferiority on power. All four are material.
* **Intervals.** E1-Tc-U2 and LightGBM-D2-U2 are accepted (coverage 0.917 / 0.910, minimum bin ≥ 0.878) but do not beat O0-Tc-U0 on width (−1.9 K, CI includes 0). The reference fails at Tc ≥ 100 K (0.689).
* **Recommendation.** LightGBM-D3 point model with no confirmed interval; interval options left to the researcher. Combined integration assessment: `research/M10B_VERSION2_INTEGRATION_FEASIBILITY.md`.
* **Documents.** `research/MILESTONE_10B_TC_STAGE_B_RESULTS.md` and `research/M10B_TC_STAGE_B_EXECUTION_SPEC.md`. Outputs in `results/milestone10b/tc/stage_b/`.

## 8 December 2026 — M10B-Tc Stage A (critical temperature, design pool only)

The Tc protocol amendment, configuration, identity-only partitions and the label-free D2 block were committed before any fit (`76d6ade`). A timing pilot fixed n = 40 configurations per search by the frozen rule. Stage A took about 1.8 h wall (budget 6 h) and 22 MB. No confirmation-pool (Version 1 Tc test) label was loaded.

* **Composition-median MAE** (K, 12,131 design compositions):
  * O0-Tc 9.06; FR-Tc 8.75; XGBoost-D0 8.78;
  * D1/D2/D3 tuned 8.06–8.14;
  * **E1-Tc 7.98** (−1.09 K [−1.28, −0.91], −12%).
  * Measurement-weighted MAE: 8.79 → 7.70.
* **Where the gain comes from** (post hoc):
  * tuning −0.29 K;
  * adding fractions −0.7 K;
  * band-gap Matminer block ≈ 0 (not demonstrated);
  * log1p target +0.19 K worse.
* **Subgroups and noise:**
  * Every Tc range, family and distance tertile improves.
  * High Tc is still underpredicted (bias −10 to −14 K at ≥ 77 / ≥ 100 K).
  * Repeated reports deviate 3.2 K from their median (5.6 K for Cu∧O).
* **Intervals (90%):**
  * Only U2 (learned scale) keeps every Tc range ≥ 0.80. U0 undercovers ≥ 100 K (0.78–0.80) and CQR fails there (0.55–0.58).
  * E1-Tc-U2: 0.909 coverage, 36.1 K mean width (−6.6 K vs O0-Tc-U0).
* **Gate:**
  * Point finalists: E1-Tc, LightGBM-D2, XGBoost-D2, LightGBM-D3.
  * Interval finalists: E1-Tc-U2, LightGBM-D2-U2.
  * The tie-rule implementation was corrected to the band-gap boundary-slot precedent before the freeze; this is disclosed.
* **Confirmation freeze prepared:** `research/M10B_TC_STAGE_B_FREEZE.md`.
* **Stopped** before any confirmation outcome. See `research/MILESTONE_10B_TC_STAGE_A_RESULTS.md`.

## 7 December 2026 — M10B Stage B confirmatory evaluation (evaluation pool)

Frozen 5-fold × 3-repeat chemical-system confirmation on E (1,674 compositions, 1,333 systems), with O0 refit on identical populations. The integrity gate and an exact Stage A reproduction dry run were recorded before execution (`31b09c9`). Budget: 6.58 h and 6.04 h per worker of the 10 h cap. All 180 checkpoints were sealed before scoring (`eaf92e1`).

* **Repeat-averaged composition-balanced MAE** (eV): O0 0.460; O0-S 0.445; F1-D3 0.370; F1-D2 0.371; E1a 0.368; A1-E1a 0.363; Z1 0.388; E1b 0.436.
* **Promoted** (Holm, non-inferiority and the minimum gain): A1-E1a, E1a, F1-D3, F1-D2 and E1b. **Not promoted:** Z1, which fails positive-gap non-inferiority. **Material:** the four D2-based pipelines (about −20% overall and in the fixed window).
* **Stability:** E1a improves all 15 units (−0.060 to −0.125 eV). No subgroup is worse than O0.
* **Weaknesses:**
  * Gaps above 3 eV are underpredicted (E1a bias −0.86 eV).
  * The gain on compositions with reported gaps in 0.8–2.5 eV is not demonstrated (−0.021 eV, CI includes 0).
  * No change is demonstrated for compositions without a common anion.
* **Intervals:** E1a-U4, U2 and U0 all pass and are material, 22–29% narrower than O0-U0. U4 holds positives at 0.912 and the fixed window at 0.893. Every procedure undercovers gaps above 3 eV.
* **Screening (descriptive):** E1a precision@50 is 0.767 against 0.680 for O0. No screening superiority is claimed.
* **Recommendation:** E1a with E1a-U4. A1-E1a is not recommended: its increment is −0.005 eV, below the 0.010 eV minimum, and it has no compatible interval. This is a recommendation only, and Version 1 remains in service.
* **Secondary (descriptive, sealed at `58797bb` before scoring):**
  * The refit O0 reproduces the historical anchor exactly (MAE 0.4757 eV).
  * On the anchor, E1a reaches 0.3875 eV (−18.5%).
  * E1a-U4 window coverage is 0.909, against 0.840 for O0-U0.
  * Element holdouts: gains with O, Se, Cu and Ga held out. With S held out, the D2 pipelines are worse than O0 (E1a +0.024 eV). Held-out O gives errors above 1.2 eV for all pipelines.
  * E1b is omitted from the holdouts with researcher approval.
  * See `research/MILESTONE_10B_STAGE_B_RESULTS.md` §9.

## 7 December 2026 — M10B Stage A comparative model development (design pool only)

Run under the dated pre-experiment amendment (`cacca83`), on the five Stage A outer folds of the design pool. No evaluation-pool labels were loaded. Budgets: Tier 1 ≈ 4.5 h of 6 h, including the ablation; Tier 1b 0.6 h of 3 h.

* **Pooled composition-balanced MAE** (eV):

  | Pipeline | MAE |
  |---|---:|
  | O0 | 0.527 |
  | Best tuned learner on the original descriptors (LightGBM D0) | 0.501 |
  | Z1 hurdle | 0.464 |
  | F1 LightGBM with matminer composition featurisers, D2 | 0.429 |
  | F1, D3 | 0.428 |
  | E1a = mean of F1-D3 and F1-D2 | 0.424 |
  | A1-E1a | 0.421 |
  | E1b stack | 0.496 |
  | P1 embeddings | 0.508 |

  The D2-based pipelines improve every fold, and reduce zero, positive, fixed-window, > 3 eV and farthest-tertile errors.
* **Main driver.** The largest single contributor is the charge-balance flag `compound possible`. Removing it costs +0.026 eV [0.011, 0.040], mostly on zeros. Removing the gap-like elemental heuristics costs +0.009 eV [−0.002, 0.021], which is not demonstrated. Most of the gain is spread across the added featurisers.
* **Hurdle.** It halves false-window zeros but worsens positives (+0.099 eV) and large gaps.
* **Intervals.** E1a conformal intervals are 15–20% narrower at matched 90% coverage. Undercoverage of positives (0.86–0.89) and > 3 eV gaps (0.59–0.81) persists.
* **Gate.** 13 of 18 gate-eligible pipelines pass the frozen gate. The six point and three interval finalists are frozen in `research/M10B_STAGE_B_FREEZE.md`; Stage B was not run.
* **Adaptive selection.** Family and best-pipeline selection used Stage A results and is labelled exploratory.

## 6 December 2026 — M10B.1 predictive science audit and frozen improvement protocol (no experiments)

The researcher authorised a new investigation to improve accuracy, chemical generalisation and uncertainty, preserving Version 1. Work is on `claude/m10b-predictive-science` from M10A `d5e9931`.

**Setup.** A new isolated worktree. Ignored local inputs were copied or linked read-only; the raw checksum matches.

**Diagnostics** (`scripts/m10b_audit_diagnostics.py`, aggregates only). They use only design-pool outcomes: M4 system-grouped training OOF (2,360) and M4 development predictions (569). Tc variability uses Version 1 train-role measurements only. No calibration or test record-level labels or predictions were read and nothing was fitted.

**Demonstrated findings:**
- Zeros cause 40% of OOF error; 41% of zeros are predicted above 0.1 eV.
- 20.5% of the predicted window is reported zeros, with MAE 1.36 eV, causing 38% of window error. Window MAE is 0.742 eV, close to the historical 0.7155 eV.
- The positive slope is 0.60, with a −1.36 eV bias above 3 eV. Halides and oxides are worst (MAE 1.21 / 0.93 eV).
- Magpie-safe is complete with no duplicate vectors; Np- and Nd-valence statistics carry 31% of gain.
- In-sample OOF bin-wise conformal quantiles restore window coverage (82.9% → 90.0%) but **widen** intervals (mean 1.91 → 1.97 eV; window 2.47 → 3.02 eV). Narrower intervals must come from lower point error and zero-aware sets.
- Frozen Stage B partitions contain no element unseen in inner fit.
- Tc training repeats deviate by 3.4 K on average from the composition median, against the historical 9.5 K MAE.

**Literature and documentation checks.**
- The official Matbench `expt_gap` leaderboard uses random folds. XStack, a cross-fitted, tuned, multi-family composition stack, scores 0.2773 eV against RF/Magpie 0.4461 and a hurdle CatBoost 0.4419 eV.
- Matbench removed compositions whose reports spanned more than 0.1 eV, so measurement variability is hidden.
- Roost (aviary) defaults to text-mined matscholar200 embeddings; CrabNet's publication repository includes mat2vec featurisation.
- 38 bibliography entries were added from Crossref, arXiv, NeurIPS or official records.

**Protocol and partitions.** Protocol v1.1 is a pre-experiment revision of the uncommitted v1.0 draft, frozen with identity-only partitions and hashes. Design pool = original train+development. Confirmation pool = calibration+test, 5 folds × 3 seeds, not independent. O0 is refit on identical folds; the historical anchor is secondary on the consumed test. The protocol fixes a staged Tier-1 / 1b / 2 matrix, stopping rules, promotion and materiality criteria, and a separate Tc plan.

**Resources.** M2 (4P + 4E cores, 8-core GPU), 8 GiB memory and only 11 GiB of free disk. LightGBM, CatBoost, torch, TensorFlow, MODNet, CrabNet and aviary are not installed.

**Not done.** No comparative training, fitting, tuning, calibration, dependency installation, serving, application, website or Research change, or historical-result change. Stopped for researcher review. See [MILESTONE_10B1_SCIENTIFIC_AUDIT.md](MILESTONE_10B1_SCIENTIFIC_AUDIT.md).

## 4 December 2026 — final Anisometric M8D.3–M8D.4 functional completion

The researcher authorised the combined final functional milestone, private isolated-branch delivery and a stop for functional review. Implemented on `codex/m8d4-functional-completion` from exact M8D.2 gate `a0b369e`, leaving the M8E branch, curation database, pilot/source archive and earlier audit documentation in place. Added local projects and saved investigations/runs, named shortlists/notes/source sightings, independent structural attachments, compatible comparison, reproducible snapshot/recovery exports, request/state continuity and the Replit design handoff. Frozen scientific engine/schemas/configuration/artifacts and historical research evidence remain unchanged.

Fresh final checks: 270 Python, 53 frontend and 97 Chrome browser tests passed, zero failures/skips; typecheck/build, Ruff/Prettier/whitespace passed. Numerical parity covered 3,195 values across legacy, eligibility, prepared-population and exploration routes with maximum difference zero and exact legacy CSVs. Integrity checked 701 baseline paths and all 33 serving files. An actual process restart preserved a project/source population without inference. Real CIF retrieval passed with exact offline/export/reconversion; the real candidate-source endpoint returned honest HTTP503 provider-unavailable failures in final checks. This availability limit remains disclosed; no source fallback or automatic switch was added. Existing renderer size/upstream warnings remain visible. Full failure history, private captures and query outputs stay local/excluded.

The [final functional checkpoint](MILESTONE_8D4_FUNCTIONAL_COMPLETION.md) records audit dispositions, architecture, exact validation and limitations. The [Replit handoff](../apps/anisometric/REPLIT_FINAL_FUNCTIONAL_HANDOFF.md) inventories every functional workspace/state and supplies explicit synthetic previews that need no restricted artifacts. Private delivery identifiers are recorded in the final checkpoint and response. No main merge, PR closure, public deployment, new model/property, external evaluation or resumed curation. Stop after delivery for final functional review.


## 28 November 2026 — Milestone 1 foundation and audit

**Scope:** the working directory was empty. Implemented only the immediate Milestone 1 instructions. No models, hyperparameter searches, external candidate queries or application were developed. No public repository or remote was created.

**Environment:** detected Apple Silicon, default Python 3.15.2 and an existing Python 3.11.17 interpreter. Created `.venv` with 3.11.17; installed and pinned the Matminer/Pymatgen/scientific stack locally. The first restricted-network install failed to resolve PyPI; authorised network execution succeeded. The setup command initially rejected an existing `.venv`; corrected it to preserve the environment with `--allow-existing`, then tested the complete target successfully. No global packages were installed.

**Dataset:** retrieved official Matbench v0.1 data through Matminer and verified its published compressed-file SHA-256. Counted 4,604 rows, no missing fields/invalid formulas/nonfinite/negative targets, 2,450 zeros and 2,154 positives. Retained six >10 eV rows for review. Source positions/indexes and raw bytes are preserved.

**Unexpected integrity finding:** rational fractional identity reveals three conflicting equivalent-formula pairs despite upstream deduplication. Raw labels were retained. Proposed grouped retention/composition-balanced evaluation and a fixed exclusion sensitivity require researcher review. A cited AlAs spot check also found a scientifically questionable zero label; no correction was made. This dataset should be described as reported benchmark gaps rather than a phase-resolved semiconductor handbook.

**Coverage:** 81 elements, 3,705 systems, 1,041 binaries, 2,287 ternaries and 1,276 quaternaries. The primary 0.8–2.5 eV window contains 1,099 rows. Composition-defined III–V and II–VI binary subsets contain only 12 and three rows, respectively; proposed descriptive treatment replaces strong family-level inference. Oxygen+metal is a broad overlapping proxy, not a semiconducting oxide label.

**Analogy feasibility:** 1,289 strict same-group single-element pairs, 1,518 distinct nodes, 1,298 systems and 524 graph components. Pair labels were attached after target-independent matching. Three pairs touch ambiguous nodes; descriptive medians and label-derived delta bounds are saved. Under prospective four-role five-fold splits, eligible training analogues cover about 20–24% of test compositions. A simple baseline is supported; correction/delta learning remain conditional. No predictive benefit was measured.

**Literature:** verified 13 records through publisher/primary pages and Crossref, with access levels documented. The close Chen & Ye 2026 study overlaps the planned OOD/uncertainty workflow on this exact benchmark; Borg et al. also studies discovery performance with it. Revised the framing to replication/extension plus a possible analogue-focused empirical comparison. No methodological novelty is established.

**Software and validation:** implemented reusable retrieval, chemistry, auditing, strict matching, prospective role manifests, coverage diagnostics and plotting modules. All four roles prevent equivalent-composition leakage; system-regime roles additionally keep complete systems together. Tests establish label-independent matching/role assignment. Magpie compatibility preflight verifies 132 labels, deterministic formula handling and preserved elemental missingness; full-dataset featurisation is deferred.

Executed corrected setup, full reproduction, smoke mode, figure regeneration, static checks and the test suite. Latest suite: 22 passed, none failed/skipped. Repeated full audit produced byte-identical results for 21 derived outputs, including split tables and vector/raster figures (run timestamps/timings excluded). Visually inspected both scientific figures and added explicit captions. Saved exact code/configuration/output hashes and test evidence; local JUnit output is ignored because it includes machine metadata. No scientific result changed during formatting/setup fixes.

**Repository/rights:** local Git initialised on `main`, without a remote. Git author identity is absent; requested name/email asynchronously and left the milestone commit pending rather than inventing identity. Original software/documentation receive MIT licensing; upstream dataset redistribution terms remain unresolved and are not inferred from a software licence. Raw and record-level derivatives remain ignored/local.

**Review gate:** protocol v0.1, decisions, limitations, provenance and target review, literature/bibliography, learning notes and machine-backed checkpoint are ready. Stop for researcher review. Next: review duplicate policy, sparse-family scope, role allocation and contribution framing; freeze amendments/hashes, then begin Milestone 2 descriptors/baselines. Remaining limits include missing phase/measurement metadata, unverified source-level zero labels, incomplete full-text access and unresolved data redistribution rights.

## 28 November 2026 — Milestone 2 chemical representations and development baselines

The researcher approved M1 with explicit amendments and authorised a validated commit/push to the existing private `ysf-05/BandGapAtlas` repository. The working tree initially was clean on main; the configured Git identity was present. This supersedes historical M1 statements about an absent remote/identity. No remote recreation, public release or unrelated edits.

Before fitting, updated direction/protocol to chemical understanding, generalisation, analogy and uncertainty-aware discovery. Approved retained conflicts with composition-balanced evaluation and fixed exclusion refits; documented future anchor medians and ambiguous unique-composition screening membership. Selected O/S/Se/Cu/Ga holdouts by chemistry/support, without running them.

A pre-evaluation integrity amendment reserves common test/calibration IDs from original chemical-system fold 0. Both development workflows use only the remaining pool; original folds 1–4 remain descriptive. This avoids cross-fold/cross-regime predictive outcome exposure during development selection. The existing public-data descriptive exposure is explicitly disclosed. Protocol/configuration/roles/raw hashes were frozen before full predictive evaluation; the first freeze is preserved on repeated runs.

Implemented target-independent fraction features (118), full Magpie cache (132) and safe model inputs excluding six elemental GSbandgap statistics (126; combined 244). All 4,604 rows succeeded, with no missing/infinite values and identical features for canonical equivalents. Kept 37 absent-element constant fraction columns and audited redundancy without full-data statistical filtering. Feature manifest records every definition/source/category/unit/missingness/limitation; local cache is about 23 MB.

Preserved Python 3.11.17/.venv and the scientific package stack. Added XGBoost 3.2.0. Its first import failed for missing OpenMP; fetched and checksum-verified a Homebrew LLVM OpenMP 23.1.6 bottle, extracted only into the project cache and exported the runtime path. Real CPU fit/predict passed; no global install or estimator substitution.

Implemented median/Ridge/forest/XGBoost/conventional neighbours across three representations and two workflows, training-only preprocessing and development-only small-grid selection. Saved 34,620 traceable development prediction rows locally, unclipped/clipped outputs and errors, complete metrics, model files and metadata. Primary fits preserve each source label; conflict sensitivity removes groups from fitting/evaluation using selected parameters. No test/calibration predictions or outcomes; all protected-ID and mutation checks passed.

Actual primary XGBoost/Magpie-safe development MAE: random 0.503069 eV (587 rows) and grouped 0.489816 eV (569 rows). Positive-gap error exceeds zero-gap error; mean positive errors show underprediction. Random development already has 413/586 unseen-system compositions. Different populations/training sizes/targets preclude causal shift attribution. Ridge's random combined MAE 9.577878 eV is retained: an almost constant training minimum-elemental-magnetic-moment statistic becomes unstable under standardisation/extrapolation. Added a post-development diagnostic; no retroactive feature filtering, upper clipping, retuning or replaced result.

Generated five actual-output figure families in 300 dpi PNG/PDF/SVG and visually inspected them. Shared parity/residual figures use >=5-record bins, comparisons preserve extreme Ridge errors on clearly labelled mixed linear/log axes, and subgroup counts are explicit. Record derivatives/models stay local; only aggregates/definitions/code/docs are shareable. Some direct publisher pages remain inaccessible; targeted literature alignment reports that limit and makes no novelty/official-score claim.

Validation: make reproduce completed the checksum/audit/features/smoke/baseline/figure/metric pipeline; latest test suite 37 passed, 0 failures/errors/skips, with one explicit upstream future-default warning. Lint and dependency compatibility checks passed. Original audit reproduction matched 21 outputs byte-for-byte. Repeat complete baseline fits preserved parameters and training IDs; 34,620 prediction rows agreed within 1e-12, maximum prediction difference1.7763568394002505e-15 eV. Each full baseline run took about 64 seconds on this warm machine. Final manifests preserve actual timings and hashes rather than treating them as performance evidence.

The checkpoint and learning notes were generated/reviewed from saved outputs. Git integrity and full staged-content checks precede the authorised private push; final commit/branch/push verification are reported in the delivery receipt. Raw-data rights, missing phase/measurement provenance and limited independent inference remain unresolved scientific limits. Stop at Milestone 2 for independent review; no M3 experiments were run.


## 29 November 2026 — Milestone 3 controlled chemical knowledge and extrapolation

The researcher reports independent approval of M2 and authorises this milestone plus validated private push. Initial worktree clean on main at 1c1d58e; origin verified private. Read existing instructions/protocol/checkpoints/decisions/log/limitations/modules/tests/manifests/results. Preserved original frozen inputs, feature cache, partitions, M2 outcomes/environment and raw checksum. Added a versioned M3 supplement/configuration, frozen before full predictive fits. No extra dataset or paid/global service.

Implemented complete category ablations with fixed depth-6 XGBoost and supplementary valence/magnetic decomposition, both workflows; controlled system removal and three label-independent size controls; O/S/Se/Cu/Ga element exclusion, two representations and identical control populations; six training-only applicability measures, tie-preserving composition risk/random controls; one support-floor Ridge sensitivity; paired 2,000-replicate system bootstrap. Original Ridge predictions retained. Experiment engine receives unlocked labels only; future protected manifests contain identities/roles only. Added actual-engine protected-label mutation tests, scale/constant-feature tests, paired population/control/bootstrap/metric integrity tests. No protected predictions/outcomes.

Full run measured 68.587 s, summed fitting 51.031 s, 127 new fits and 22,432 prediction rows including historical Ridge comparisons. Complete rerun 66.171 s reproduced all predictions exactly with identical parameters/features/IDs and numerical aggregate tables. Smoke first caught XGBoost's non-JSON NaN parameter sentinel; recorded explicitly. A bootstrap test needed floating-point tolerance. Direct repeat script initially lacked the local OpenMP environment; Make exports it and the repeat then passed. No fit/metric failures suppressed.

Electronic ablation adds 0.0315 eV grouped MAE; most individual-category intervals overlap zero and electronegativity/miscellaneous removal slightly improves point scores. Controlled unfamiliar-system MAE 0.5217 versus familiar 0.4247 eV; three controls 0.4254–0.4422 eV. Related support matters beyond these size controls, with remaining distribution limitations. Magpie lowers excluded-element MAE in nine of ten cells; random Cu is the exception and O remains difficult. Separate penalty contrasts avoid equating absolute accuracy with extrapolation penalty.

Unexpectedly all six overall distance–error correlations are negative in both workflows; closest-half rejection worsens all six risks. Post-result target-mixture probes find more positive gaps among nearby compositions; weak positive correlations within positive labels do not validate a general gate. Selected nearest fraction L1 for descriptive interpretation only; no accepted adaptive uncertainty scale or reversed ranking. Original combined Ridge MAE 9.5779/max error 5,201.85 eV is retained; support-floor sensitivity MAE 0.7164/max 5.374 eV. Explain post-discovery status and numerical denominator mechanism.

Prepared strict-anchor/training-edge/distance manifests and documented future matched analogue/generic-neighbour/OOF-residual/delta comparisons, fallbacks/conflicts/shared-component dependence. Strict coverage shrinks severely under element exclusion. Corrected future screening language in the supplementary protocol: candidate identities/ranking precede hidden outcomes, conflicting revealed memberships give bounds with no removal/replacement. No analogue correction/delta/conformal/screening/classifier or extra dataset implemented.

Generated F–K from persisted aggregates, 300-dpi PNG and PDF/SVG. Visually inspected layouts, moved H/J legends and expanded K axis to retain 214.7 eV RMSE. Final sharing audit extended n<10 suppression to record/random risk and thresholds; all model predictions and unsuppressed full-population metrics unchanged, before/after provenance retained locally. Full tests: 46 passed, zero failures/errors/skips, one visible upstream future-default warning. Lint/dependency check passed; Git fsck succeeded with pre-existing dangling objects, without destructive cleanup. A final runner-manifest check isolates fit outputs from later validation/reproduction evidence to keep reruns verifiable. Final validation verifies predictions/metrics/hashes, full-repeat aggregates, figures/supplementary sources, canonical/control/holdout populations, exclusions and historical preservation.

Checkpoint, learning notes, supplementary analysis/analogy design, README/decisions/limitations updated. All record-level outputs/models/scales/roles/anchors stay ignored/local; permitted aggregates only prepared for the explicitly authorised private commit/push. Final commit/remote receipt is reported after delivery verification. Stop for independent scientific review before M4; novelty, analogue gain and calibrated reliability remain unproven.


## 29 November 2026 — Milestone 4 chemical analogy and predictive uncertainty

Researcher reports independent M3 approval and authorises M4 plus private delivery. Began on clean main at bdca837; existing origin verified private. Read instructions, historical checkpoints/protocols/logs/limitations, prepared analogue design, code/configurations/outputs. Preserved M1–M3 scientific evidence, raw checksum, active roles and pinned environment. M4 supplementary protocol/config frozen before full development fits. No extra dataset, paid/global installation, external screening or protected test evaluation.

Implemented strict measured-anchor and metric-matched generic one-neighbour baselines, historical KNN, five-strength strict/generic residual correction, fixed-strength conflict refits/common-eligible sensitivity. Every residual comes from five-fold chemical-system OOF fits, with full record/fold/fitting lineage and median conflicting-anchor aggregation. No fitted residuals or simulated training-query correction evaluation. Delta preflight finds 195/192 pairs in fixed fitting folds, below the 200 gate, so no delta learner. Added paired 2,000-replicate system, analogue/shared-anchor graph and combined-system blocks, conditional intervals and improvement/harm diagnostics.

Twelve system-bootstrap XGBoost members per workflow; ensemble mean and dispersion kept separate. One OOF-trained predicted-gap-bin error scale, with inference inputs restricted to predicted gap. All uncertainty rankings target the same single-model errors, with predicted-gap-alone/within-bin controls. Three development-system pseudo-calibration/evaluation splits compare constant/ensemble/bin-scaled intervals using unique-composition maximum source-error scores and finite-sample order statistics.

Actual full run: 96.292 s, 52 fits, 28,872 persisted prediction rows. Complete repeat: 106.231 s; all predictions exactly reproduced, plus OOF residuals, anchors, draws/scales, intervals, aggregates and selections. All 79 core local artifacts also match frozen bytes exactly. A fresh same-machine data destination rebuilt 71 ignored M2 inputs in 107.722 s without overwriting archived evidence; restore-M4 procedure verifies isolated fits/artifact hashes before copying only missing ignored files. Independent-machine behaviour remains unverified.

Selected strict correction lowers eligible composition-balanced MAE 0.4415→0.4099 eV random and 0.4281→0.3922 grouped; generic selects alpha zero. Full-pool gains only 1.35%/1.58%, all principal system/graph intervals include zero, and grouped correction harms more eligible queries than it improves. Pure strict analogues beat generic one-neighbour but not conventional ML. No independent-confirmation/novelty claim.

Ensemble dispersion correlates strongly with base absolute error (0.766/0.785) versus negative chemical-distance correlations; half-coverage risks 0.121/0.135 eV. Predicted gap alone is a strong control and ensemble shows additional positive within-bin associations. Ensemble mean point MAE worsens. Adaptive ensemble intervals are narrower but fail the fixed random-80%-coverage gate; bins also fail width/coverage criteria. Constant intervals also under-cover at that level. Retained standard constant-width conformal without relaxing criteria.

Final method/code/model/correction/ensemble/scale/calibration/screening-interface freeze: 2026-11-29T12:50:59.575102+00:00. Only after freeze, extracted reserved calibration targets, constructed constant base-model quantiles using 754 records/753 compositions/593 systems, and verified deterministic replay. No calibration self-coverage or selection, no final-test predictions/coverage/rankings/outcomes. Frozen quantiles do not automatically apply to corrected point methods. Future ranking interfaces are prediction-only, preserve windows/K and never remove/replace ambiguous revealed candidates; direct classifier is not trained here.

Validation: 59 tests passed, zero failures/errors/skips, one visible upstream warning. Tests include OOF held-fold label mutation, protected-label input invariance, fitted-residual rejection, alpha-zero/fallback, generic control/ties/conflicts, ensemble group integrity, uncertainty inputs, conformal units/quantiles/infinity/interval clipping, calibration-before-freeze rejection and frozen screening ambiguity. A graph test caught dropped point estimates under one-block dependence; fixed to retain effects and suppress intervals, then recomputed persisted aggregates before freeze. An initial Q figure-axis indexing error was corrected. Final repeat-use reconstruction found empty family tags parsed as NaN; fixed lossless parsing, verified no overwritten bytes, and added a passing roundtrip integrity test. No scientific failure suppressed.

L–Q generated from saved aggregates as 300-dpi PNG/PDF/SVG. Visual QA corrected title/legend overlap and correlation-axis clipping; no result changes. Checkpoint/learning notes, README, decisions/limitations/literature-access notes updated. Strategic recommendation: finish M5 first; any second dataset should test a precise question, with reliability/target-mixture replication currently better supported than transfer of an inconclusive analogue gain. No dataset acquired. Full validation/diff/credential/restricted-path audit precedes authorised private commit/push; final receipt reports actual commit/remote status. Stop for independent review before M5.

## 29 November 2026 — Milestone 5 protected predictive evaluation

Researcher reports independent M4 approval and explicitly authorises M5 plus validated delivery to the existing private origin. Started clean on main at 99d1901d7c40988265b3961c236a2f05156a0720. Read supplied M5 specification and existing protocols/checkpoints/configurations/code/freezes/calibration/results. Preserve original M1–M4 scientific hashes and frozen inference code; update current instructions for M5 and stop before M6.

Prepared a pretest protocol/JSON endpoint hierarchy, six compact direct classifiers, 84 historical regression/control refits with exact original train IDs and unlocked development prediction checks, fixed ranking/metric/ambiguity routines, and a separated fail-closed evaluator. Preparation took 51.866 s. Development grid selected lambda=2 for primary-window P20 in both workflows; no grid expansion or changes for secondary windows. All screening identities and complete orderings depend only on prediction-time quantities. No paid/global dependencies, extra data or external candidate discovery.

Development-only end-to-end smoke, figure rehearsal, independent saved-statistic recomputation and 73 tests passed before protected generation (48.90 s; zero failures/errors/skips, one visible Matminer warning). An initial CI test had expected an interval below its small-group support rule; fixture corrected before freeze. Stale pretest specifications and member-array tampering fail closed. Existing M4 open predictions match, classifier fitting is unique/train-only, and hidden-label mutation cannot alter inference inputs/ranking.

Method freeze at 2026-11-29T14:49:38.800069+00:00, before additional reserved calibration for the explicitly secondary SD-floor diagnostic. M4 constant quantiles remain unchanged; adaptive rejection remains primary-history evidence. Protected predictions/rankings committed at 14:49:54.099279 UTC, ten CSVs plus four member/scaler files. Label-free verification confirms 921 compositions/740 systems, all eleven point methods and 42 complete ranking groups. Classifier CSV float32 round trips require appropriate score tolerance (max 2.98e-8); exact order/selections agree and no scientific code or committed predictions changed.

Separate protected outcome/statistics evaluation took 35.661 s; first receipt written 14:51:23.685744 UTC. Primary base MAE 0.4757 eV versus fractions 0.6081. Strict correction reduces eligible 0.4876→0.4221 eV (13.43%), all system/graph intervals below zero; coverage 203/921 limits full gain to 3.03%. Pure strict/ensemble-mean point methods worsen. Magpie beats fraction excluded-element MAE in eight of ten cells; oxygen failure is retained.

Full-pool primary half-retention ensemble risk 0.1929 versus predicted gap 0.1905 eV, paired interval spanning zero. Negative overall distance–error correlations persist. Operational predicted-window half-retention 0.4069 versus 0.7755 eV and bin-stratified risk controls support added ensemble information beyond target mixture; do not redefine the primary result. Standard 90% composition coverage 90.66%, mean width 2.0782 eV, operational-window coverage only 83.96%. Secondary adaptive 91.86%, 1.7968 eV average width but wider p90 and conditional undercoverage; original rejection unaltered.

Frozen primary screening: ensemble 18/20, midpoint 13/20, classifier 17/20, pure strict/strict corrected 14/20, seeded random 3/20 versus exact expectation 5.2334. Ensemble enrichment 3.4394, recall 7.47%; only one-hit advantage over classification and fewer systems (16 versus point 19/classifier 20). All windows/budgets, negative correction cases, diversity/target-mixture diagnostics and consistent ambiguity bounds saved. No test membership conflicts occur; no candidates removed/replaced after reveal.

Complete isolated fixed replay took 45.153 s and reproduced all fourteen prediction/member/scaler artifacts, outcomes and twelve aggregate tables byte-for-byte without replacing original evidence. Separate 90-fit reconstruction took 52.390 s, matching all model bytes/fitting IDs; a verifier initially compared summary row positions after sorted frozen JSON changed window iteration order. Sorting by workflow/window/threshold resolved that check without another refit or changed scientific result. All 118 registry entries/98 distinct registered models verified. Independent-platform and fully automatic complete fresh-clone reproduction remain unclaimed.

Generated aggregate R–X as 300-dpi PNG/PDF/SVG and visually inspected all seven layouts. Checkpoint has all 34 requested sections; learning notes, README, decisions and limitations distinguish protected endpoints, secondary diagnostics, researcher understanding and AI-assisted implementation. Recommend independent review of one future cross-property reliability/target-mixture question, not data expansion for size. No new sources were needed; verified bibliography and historical access limitations remain unchanged. Final saved-metric/freeze/hash/schema/dependency/lint/Git checks and private delivery verification follow; actual Git commit/remote receipt is reported in the delivery response. Stop after M5.

Final additional integrity verification: alternating all 921 protected target values to ±10^99 in memory left all fourteen prediction/member/scaler artifacts, complete ranking scores/order and selected identities byte-identical. Official raw bytes and original protected outcome evidence were unchanged; no outcomes were re-evaluated or methods selected. This full-engine check follows the original protected evaluation and supplements the pretest input/ranking invariance tests.

## 29 November 2026 — Milestone 6 cross-property replication and consolidation

Started clean on main at c07f402ac16724c93f7e429f9e3c32165a61a610. Read the M6 brief and current M1–M5 safeguards/evidence. Acquired only the official UCI464 archive; verified archive/CSV hashes, row alignment, amount/formula consistency and CC BY 4.0 source. Audit retains 21,263 records, 15,164 compositions, 3,365 systems, no invalid/nonpositive targets. Repeated temperatures remain lineage, not silently filtered. Fit composition medians; allocate systems once to 9,098/3,033/3,033 train/development/test compositions. Fixed fraction/descriptor XGBoost, dummy/KNN, five system-OOF fits and twelve bootstrap members use separate property-specific preprocessing.

All 93 scientific tests passed before final freeze (zero failures/errors/skips, two visible upstream warnings; 27.54 s). The pre-reveal default-CSV near-tie problem was corrected and disclosed before outcome extraction, preserving v1 evidence and unchanged model/prediction bytes. Optional correction was deferred by a fixed proxy-category gate; “other”, not Cu–O, exceeds 85% in one OOF fitting population. No Tc correction model, classifier, screening or conformal calibration was run.

Final method/prediction receipts precede outcome evaluation beginning 17:14:01.458876 UTC. Protected Magpie MAE 9.5315 K versus fractions 9.3173; global distance/error correlations −0.2458/−0.3758. Primary ensemble-SD exact-half risk 4.1735 K versus OOF error scale 4.0679; delta +0.1056 K, interval −0.2355 to +0.6407. Prespecified stratified delta −1.1274 K, interval −1.9420 to −0.3765; retain the primary null. Historical band-gap bytes remain intact.

Five prediction/member/ranking/anchor/block artifacts, outcomes and eight statistics tables replay byte-for-byte. Two training-only reconstructions preserve checked numerical states/native XGBoost buffers; some/all Python pickle bytes vary by route. An initial all-pickle assertion failed and was replaced by a read-only verifier that reports byte and numerical checks separately; original models/guards/results never changed. Across original, amended and two verification preparations, 84 full-population model fits were performed, plus small smoke/test fits. Final preparation wall time 22.89 s, maximum RSS 421,560,320 bytes; protected statistics 5.544 s. No API-latency or fresh-clone claim follows.

Generated and visually inspected four aggregate figure families Y/Z/AA/AB in PNG/PDF/SVG. Prepared the 37-section checkpoint, 20-section paper draft, learning notes, platform/inference/release specifications and roadmap. Verified primary literature metadata/access limits, source/dependency licence notices and actual model inventory; no public-release legal clearance is inferred. M7 paper/portable inference work and later platform/release remain proposed. Final validation and authorised private commit/push follow; final delivery reports the actual commit and remote result.

Final M6 delivery checks passed: the saved-evidence validator recomputed all metric estimands, correlations, exact risk counts and primary/stratified system intervals; verified all four figure families, preserved pre-reveal archives and unchanged frozen scientific code/models/protocols. All 212 history-hash entries equal their parent-commit bytes, and no other historical scientific path is modified. Current lint and dependency compatibility pass. Git fsck reports only dangling historical objects, no corruption. Staged-file audit covers 91 files (2,803,382 bytes before this note), excludes raw/record/model paths and finds no high-confidence credential patterns. Authenticated GitHub metadata verifies the existing origin remains private; remote main still equals the starting commit before delivery. Original pretest evidence remains 93 passes. Commit/push identity is the existing configured user identity.


## 29 November 2026 — Milestone 7 paper and local scientific inference

Progression was explicitly authorised after M6 scientific review. Began on main at 4864c052db897ba8e40fcbef760921b7c6b2951b. Read the completed scientific evidence and supplied full M7 requirements; preserve 302 historical scientific paths and all original local models, caches, commitments and outcomes. Five superseded planning/draft documents are archived byte-for-byte. No new predictive experiment, dataset, model retuning or outcome-based method selection was performed.

Critically revised the five-objective narrative into a 4,085-word editable manuscript with eight vector figure families and a 23-page supplement containing 19 table views (707 rows). The 13-page paper preserves primary nulls, adverse analogue cases, property-dependent descriptor performance and the rejected-primary status of adaptive intervals. All 36 compiled pages were visually inspected; automated geometry/source/reference checks pass and repeat PDFs are byte-identical. Important claims are source-bound; restricted publisher access and seven rate-limited metadata requests are disclosed rather than described as full-text review.

Built an isolated versioned inference package, typed service/CLI, 32-definition application schema, registry, genuine new-formula predictions, dynamic strict anchors, compatible uncertainty outputs, six band-gap ranking controls, safe CSV, display PCA, periodic/network DTOs, aggregate evidence and 19 explicitly synthetic interface fixtures. Native export of 29 existing models preserves imputation/order and is separate from original research artifacts. Bundles and genuine record-level examples remain ignored. Full 921-band-gap/3,033-Tc prediction-only parity passes; anchors and all complete rankings/top-K identities match exactly. Tiny classifier CSV differences are decimal float32 rendering; native classifier outputs match the original trusted pipeline exactly. No protected target loader, fitting or pickle operation is available in ordinary requests.

All 137 tests pass (93 historical plus 44 new parameterised cases), with zero failures/errors/skips and 18 visible upstream warnings. Benchmarked three cold processes and three warm repeats at 1/10/100/1,000 compositions, including parsing, features, base, ensemble, analogues, projection, ranking, export and peak process RSS. Actual 1,000-row warm medians are approximately 1.216 s band gap and 1.593 s Tc on this M2 environment; these are not API or concurrency guarantees. All acceptance details, limits and runtime/source hashes are in the checkpoint and receipts.

Prepared the design-neutral M8 handoff and researcher learning material. Authenticated GitHub metadata confirms the existing repository is private. Public rights, final author metadata and production web/security work remain unresolved; no external party was contacted. Final delivery validation, staged review, commit and remote verification are recorded separately. Stop for independent review before collaborative M8A design; no frontend or final visual identity is implemented.

Final M7 acceptance passed after exact original-inventory/model/cache/commitment/outcome checks, schema validation, genuine CLI demonstrations and all-page PDF review. Lint passes; installed predictive (52 packages) and isolated document (22 packages) dependency checks pass. Git fsck exits successfully with dangling historical objects only. The complete staged set contains code/documentation, permitted aggregates, synthetic fixtures and manuscript outputs; 14 explicitly updated historical documentation/build files and no frozen scientific path changes. High-confidence credential and restricted-path scans are clear. Matplotlib SVG trailing whitespace was normalised in the new generator; PDF/PNG figure bytes and compiled document bytes stayed identical. Private remote main still equals the starting revision before commit. Actual final commit/push status is reported in the delivery message; no public release or M8 work follows automatically.

## 30 November 2026 — Milestone 8A Anisometric local design prototype

The researcher approved M1–7 progression and explicitly selected one cohesive Anisometric prototype with formula-first search, an interactive abstract backdrop, light/dark comparison and reversible accent studies. Built `apps/anisometric` with local React/TypeScript/Vite, native SVG scientific interactions, transient candidate/shortlist state and separate fixture/evidence adapters. No live transport, model calculation, fitting, new dataset or API was introduced. Nineteen M8A synthetic DTOs validate against unchanged scientific schemas; twenty-four exact aggregate claims retain source provenance. Original M7 synthetic envelopes remain separate.

Actual final verification: 137 scientific tests pass (18 upstream warnings), 13 frontend tests pass, six isolated Chrome browser workflows pass, TypeScript/build/format/lint pass, thirty semantic text-token contrast pairs pass, npm audit reports zero vulnerabilities. The researcher explicitly authorised isolated Playwright after native browser conflicts. Twelve actual desktop/mobile screenshots were visually inspected. Label ambiguity, mobile overflow, SVG title/point interaction and Tc unsupported-capability wording were corrected. A clean npm reinstall required restarting the old Vite process before the final browser pass; failed/interrupted checks are disclosed in the checkpoint. Preserve 484 historical tracked paths byte-for-byte plus exact append-only ignore configuration; all 33 local serving-bundle file hashes remain unchanged. Prepare validated private delivery and stop for researcher review; no final appearance or M8B progression follows.

## 5 December 2026 — M9B final local integration

The researcher approved Replit's M9A visual direction and authorised one final local integration/verification delivery to the private `ysf-05/anisometric` repository. Created isolated `codex/m9b-final-integration` worktree from exact functional baseline f1d80b575df65e44dcfdb32f14b54967e72c749e, then fast-forwarded the approved visual commit 50323adb74d4b0b42904e9e905ffec8d359d3b27. The five approved production stylesheets remain exact. Genuine live review justified only comparison-number formatting, offline-source checkbox alignment and a local production-build launcher option to avoid development-HMR reconnects resetting unsaved state. No scientific DTO, model, calculation, calibration, generator rule, protected experiment or historical result changed.

Verified actual researcher journeys, both appearances/accents, desktop/narrow layouts, keyboard/reduced motion, long identifiers, source distinctions, scientific-warning visibility, persistence/backup/import/conflict/recovery and manuscript access. New browser checks exercise genuine live workspaces and four-material comparisons. Verification-port/build-asset assumptions and an animation pause-task sampling race were corrected without weakening scientific or exact stillness assertions. Earlier failed/interrupted runs remain local and are disclosed in the checkpoint.

The previously observed COD source SSL failure was not reproduced: the fixed destination returned 21 metadata rows, deduplicated to three compositions. Separate real-provider structure verification returned 18 matches and one actual independently parsed CIF; original-byte export/offline/reconversion passed. An explicit intervening CIF acquisition correctly enriched a newly prepared offline population, without mutating the original source snapshot. Actual service shutdown showed explicit unavailability; actual launcher restart preserved the complete project and original source population without prediction/provider calls.

Final checks and exact source/output hashes are in `research/MILESTONE_9B_FINAL_INTEGRATION.md` and `results/milestone9b/`. Numerical parity covers 3,195 values with maximum absolute difference zero and exact scientific CSV. The integrity gate binds 737 protected functional-baseline paths, 33 serving files, 302 historical artifacts and unchanged scientific safeguards. Private inputs, genuine outputs, source acquisitions, projects, caches, captures/traces and raw logs remain excluded. M8E and previous worktrees/branches are preserved. No main merge, PR closure, deployment, fitting or independent external predictive evaluation. Stop after private branch delivery for final researcher approval.

## 5–6 December 2026 — M9C user experience and product refinement

The researcher approved the visual identity but asked for a simpler, guided, first-time-friendly experience. Work on `claude/m9c-user-experience` from M9B `9c430f690b17f24b84a777c9a5c7d2307368f512`, presentation only. A live walkthrough of the M9B build (captured before changes) showed the prediction below the fold behind historical tables, internal headings ("Conventional point · live local", "OOF predicted-error scale", "Prepare a considered population"), manual-only structure retrieval and an unguided Discover.

Implemented local formula autocomplete, a redesigned Investigate hierarchy with on-demand definitions and contextual limits, automatic deterministic structure selection over the unchanged structural API, a lightweight guided start, four-stage Discover, simplified Compare/Explore/Shortlist/Projects/Research copy and residual-branding fixes. Live review found and fixed duplicate automatic adoption, a busy-worker failure after rapid switching, a suggestion list covering results, broken table-cell layouts, a collapsing sources disclosure and 320 px overflow. A "keep results while typing" change was reverted to honour the existing stale-evidence safeguard.

Scientific parity is exact (3,195 values, maximum difference zero); Python 270 passed; the integrity gate confirms only presentation/test/documentation paths changed. Details, verification and limits: `research/MILESTONE_9C_USER_EXPERIENCE.md`. Stop for researcher approval; no deployment, main merge or PR closure.

## 6 December 2026 — M10A product corrections

The researcher reported missing element colours, a non-working comparison journey, frequently empty analogue sections and layout defects. All were reproduced on the live M9C build. Colours now cover 109 elements from the Jmol convention (pymatgen data, checksum recorded) with a deterministic distinctness guard; "Compare materials" opens a populated comparison with live add-a-material; analogue presentation separates strict analogues (all eligible anchors), system coverage and catalogue-only related compounds, and distinguishes genuine ineligibility from missing output. Rendered desktop/mobile review drove Discover, Explore, Investigation and Research formatting fixes. Parity exact (3,195 values); Python 270, frontend 59 and browser 111 passed. Details: `research/MILESTONE_10A_PRODUCT_CORRECTIONS.md`. Stop for researcher approval.

## 8 December 2026 — Version 2 serving-construction protocol (draft)
- At the researcher's request, drafted `research/M10B_VERSION2_SERVING_CONSTRUCTION_PROTOCOL.md`: refit rule for band-gap E1a-U4 and Tc LightGBM-D3 on all labelled data, held-out 20% calibration, frozen 40-configuration search, stop-only checks and freeze procedure. Four researcher decisions (R1–R4) are open. Document only: nothing fitted; serving models, engine and website unchanged.

## 9 December 2026 — M10C.1 Version 2 serving bundle
- Branch `claude/m10c-v2-integration` from `6c7eddc`. Corrected and froze the serving-construction protocol (`7583200`), committed the identity-only freeze (`e48e3ec`), built the bundle in 9.0 min and passed all 22 checks (integrity, byte-identical refit, plausibility against Stage B units, exact native parity, Version 1 and historical preservation). Report: `research/MILESTONE_10C1_SERVING_CONSTRUCTION.md`. The per-row parity table was moved to the ignored local directory after the check (genuine predictions stay local); `parity_summary.csv` is its aggregate. No application, website or Research-section change.

## 9 December 2026 — M10C.2 Version 2 application integration
- Integrated the trusted M10C.1 bundle into the local application (`a4a3a3c`): Version 2 engine and 2.0.0 contract, identity-only training/calibration reference, version-aware transport, eligibility, exports and projects, and a prediction-first Version 2 interface with proportionate cautions. Native = engine = HTTP parity exact (22/22 checks); Python 354 passed (2 need absent legacy prerequisites); frontend 59 and browser 111 passed against the running build. Single new prediction 0.12 s; 128-row pool 0.37 s. COD retrieval verified live after a period of provider latency beyond the frozen 8 s bound. Report: `research/MILESTONE_10C2_VERSION2_INTEGRATION.md`. Stop for researcher approval.

## 9 December 2026 — M10D research communication
- Built the interactive Research experience (landscape explorer, representation lab, Stage B/Tc explorers, uncertainty, screening and analogue labs, prediction laboratory), a 10-page Version 2 paper, a 9-page supplement and a two-page brief, with a claim-to-evidence inventory. Python 366 passed (2 legacy-prerequisite failures), M10D 12/12, frontend 59, browser 111. Report: `research/MILESTONE_10D_RESEARCH_COMMUNICATION.md`. Stop for researcher review.
