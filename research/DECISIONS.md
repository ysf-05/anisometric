# Scientific and technical decisions

## 28 November 2026 — Milestone 1

1. **Scope:** complete only the foundation/audit milestone, then stop. No predictive fits, searches, external candidates or application. This follows the immediate execution instructions, despite the larger master specification.
2. **Environment:** use existing CPython 3.11.17 on Apple Silicon in `.venv`; default shell Python is 3.15.2. Matminer 0.9.3 resolves and imports with the pinned scientific stack. This avoids changing system Python. XGBoost is deferred; its execution compatibility has not been tested.
3. **Data retrieval:** official Matminer loader and packaged metadata checksum. Keep original compressed bytes, order, raw index and zero-based position. No recuration of the raw table.
4. **Identity:** rational atomic fractions rather than the display reduced formula alone. Fractional formula-unit multiples revealed three conflicting pairs; a string-only duplicate check would miss them.
5. **Conflict handling:** retain originals with grouped roles. Median gaps are used only for descriptive node-level gap-change summaries. Proposed later policy and exclusion sensitivity are in the protocol and require review before modelling. Phase/condition explanations cannot be established from this schema.
6. **Outliers:** retain all six gaps >10 eV. Formulas are wide-gap fluoride/oxide candidates; the review trigger is not evidence that a record is erroneous. No independent measurement verification was possible from per-row metadata.
7. **Family definitions:** use explicit, overlapping composition proxies. The III–V and II–VI subsets are too sparse for robust family-level claims. The oxygen-and-metal tag includes metallic/zero-labelled records and mixed-anion compositions; do not call all such records semiconducting oxides.
8. **Strict substitutions:** same-group, one-element replacement at equal atomic fraction, same shared-element fractions, non-f-block, at least binary. Keep this heuristic despite imperfect structural equivalence. Assess full graph, distinct endpoints/systems/components and training-only availability, not pair count alone.
9. **Prospective custom splits:** five outer folds with four disjoint roles, all composition-equivalent rows grouped; all chemical systems grouped in the system regime. Seed 20261128. Their current purpose is feasibility; researcher review precedes formal freezing and model evaluation.
10. **Prior art:** Chen & Ye (2026) substantially overlaps chemistry-shift controls and uncertainty experiments on the exact dataset. Borg et al. (2023) also studies discovery performance with it. Frame those parts as replication/extension. Initial search does not establish whether the precise analogue comparison is new.
11. **Missing features:** Matminer Magpie preflight explicitly disables upstream elemental-data imputation. Preserve missing values for training-only handling later. The package warns that its default may change; pin and set the argument explicitly.
12. **Distribution:** no dataset-specific redistribution grant was found in the inspected metadata. Matbench software licensing does not settle upstream data rights. Keep raw and record-level derivatives ignored by Git, provide loader/checksums and aggregated results. Resolve source conditions before public data release. This does not block local analysis.
13. **Minimal architecture:** create only implemented modules, tests, one audit configuration, generated results and research documents. Defer empty notebooks, model modules, final report and application scaffolding.
14. **Target plausibility:** a cited exploratory AlAs spot check flags a questionable zero label. Retain the downloaded value; any source-based correction would require a separately versioned re-curation, outside this milestone. Describe the target as reported benchmark gaps.

## Proposed amendments for researcher review

- Make family analysis descriptive for subsets below 30 test records; focus the main inference on the complete dataset and operational windows.
- Keep ambiguous duplicate labels rather than selecting a supposedly correct measurement; add composition-balanced metrics and a fixed exclusion sensitivity.
- Retain delta learning as conditional even though raw pair availability is encouraging; fold-level independence and positive-gap support must pass the documented gate.
- Describe the scientific contribution as a controlled empirical investigation. Do not claim the general OOD/uncertainty methodology is original.

## 28 November 2026 — approved Milestone 2 amendments (before predictive evaluation)

15. **Research direction:** adopt the chemistry-aware property-prediction/discovery title and four pillars; remove semiconductor-channel applications as a constraint. Windows remain operational and unchanged. The researcher explicitly approved M1 and authorised M2, including a validated commit/push to the existing private repository.
16. **Conflicts approved:** keep every reported measurement for primary fits; equal total weight per composition for balanced evaluation. Refit a fixed-parameter exclusion sensitivity. Future conflicting analogue anchors use training-only medians after label-independent selection; future screening treats membership disagreement as ambiguous and evaluates unique compositions.
17. **Common protected outcomes:** retain original chemical-system outer fold 0 calibration/test IDs for both workflows. Randomly resplit only its train+development pool by canonical composition; use original grouped development roles for the system workflow. Five overlapping development folds would expose future outer-test labels, so folds 1–4 remain descriptive only. This is a justified pre-evaluation amendment, not an official random outer-fold benchmark. Freeze protocol/configuration/roles/raw hashes before fitting; do not compute calibration/test predictions.
18. **Exposure boundary:** M1 already exposed full-data and held-out descriptive target statistics and label-based substitution differences. New descriptive role statistics are separated from modelling. Computationally protected predictive outcomes are not a claim of researcher blinding. Final model/screening decisions must be frozen before one subsequent test evaluation.
19. **Element holdouts selected before performance:** O, S, Se, Cu, Ga, from the 54 size-eligible elements, for oxygen/chalcogen contrast, a same-group pair and d-/p-block diversity with substantial representation. No element-holdout models in M2.
20. **Target-adjacent feature exclusion:** full installed Magpie has 132 features (22 properties ×6 statistics), including GSbandgap. Cache/document all, but conservatively exclude its six elemental gap statistics from modelling, yielding 126 and combined 244. This does not assert they contain experimental compound targets; it avoids target-adjacent external information and prevents an unjustified full-preset comparison. No additional descriptors or full-data statistical filtering.
21. **Preprocessing and grids frozen:** training-only median imputation with indicators/empty-column retention; training-only standardisation for Ridge/Euclidean neighbours; fixed small grids in JSON; selection by development record MAE; deterministic candidate-order ties; nonnegative clipping with unclipped local values. Primary training is record-weighted; balanced evaluation does not imply balanced training.
22. **Local runtime fix:** XGBoost 3.2.0 wheel initially failed because libomp was absent. Fetch/check/extract Homebrew LLVM OpenMP 23.1.6 into the project cache; export its path through Makefile. Verified actual CPU fit/predict. No global install, other scientific dependency upgrade or fallback estimator.
23. **Distribution:** keep feature matrices/row index, roles, predictions and pickled models local. Share code, definitions, aggregate metrics and binned figures; suppress n<10 subgroup errors, show counts, and require >=5 rows per displayed parity/residual bin. Upstream rights remain unresolved, not silently assumed granted by a private repository.

## Post-development observations and operational changes

24. **Ridge failure retained:** random-development Magpie/combined Ridge suffers extreme extrapolation associated with a training scale ~6.4e-6 for minimum elemental magnetic moment. No upper clipping, variance filtering or enlarged grid was retroactively introduced. `ridge_stability.json` is a post-development diagnostic, not a prespecified hypothesis. Recommend a training-only stability treatment as an explicit M3 amendment.
25. **Figure axis adjustment:** comparison plots use common axes linear through 1 eV and logarithmic above it so extreme Ridge errors remain visible while nonlinear-model comparisons remain readable. This changes presentation only. Binned figure privacy thresholds are disclosed and do not change metric populations.
26. **Integrity fixes:** the active single-lockbox allocation uses role validation without requiring five outer tests to cover all rows; complete original five-fold manifests still require that invariant. Smoke exposed the inappropriate outer-partition check and it was corrected before full fits. Cache checks, prediction completeness and preserved freeze timestamps were strengthened without changing splits, descriptors, model grids or selected predictions.


## 29 November 2026 — approved Milestone 3 and observed findings

27. **Scope supersession:** researcher reports independent M2 approval and authorises M3 plus validated private-origin push. Preserve historical protocol/configuration/results/freezes; supplementary protocol/config define M3. Stop before M4.
28. **Fixed design:** depth-6 XGBoost with unchanged M2 fixed settings; five disjoint complete descriptor groups and supplementary valence/magnetic decomposition. Both development workflows; no retuning. Canonical-count-matched controls use three predetermined seeds; all queries remain identical across paired conditions.
29. **Information boundary:** engine receives unlocked targets only and rejects protected IDs. Future protected element manifests contain identities/roles only. Original five outer folds remain descriptive; prior audit exposure prevents blinding claims.
30. **Controlled familiarity:** evaluate 173 seen-system random-development compositions; remove all their 136 systems together. Controls remove other canonical groups preserving familiar support. One record mismatch reflects preserved conflicting duplicates; chemical/target distributions are not completely matched.
31. **Element holdouts:** retain O/S/Se/Cu/Ga in both workflows with identical fraction/Magpie controls. Inherited element-inclusive parameter selection is disclosed. Magpie lowers excluded MAE in nine of ten cases, but does not uniformly reduce penalties; oxygen/copper exceptions are retained.
32. **Numerical policy fixed before new outcomes:** training-only support floor 0.01×max(1,max absolute training value), retain constant dimensions/novel values; robust IQR uses SD/floor fallback. One combined Ridge sensitivity, alpha 100, no upper clipping. Original Ridge failure preserved.
33. **Conditional inference:** 2,000 paired chemical-system block replicates, seed 20261203; record/composition-balanced effects, no retraining uncertainty, multiplicity correction or causal claims. Post-result representation penalty contrasts are identified as supplementary.
34. **Negative domain result:** all six overall correlations are negative; closest-half rejection harms risk in both workflows. Nearest-fraction L1 is the primary descriptive distance for interpretation, not an accepted reliability gate. Target-mixture probes were added after results and cannot define hidden-label eligibility. Do not reverse ranking or optimise a favourable cutoff. No automatic rationale for distance-adaptive calibration.
35. **Screening correction:** freeze candidate identities/ranking before revealed outcomes. Conflicting revealed labels never remove/replace selected candidates; use pessimistic/optimistic hit bounds. Keep windows/K and future direct classifier. M3 supplement supersedes v0.2 candidate exclusion by hidden membership.
36. **Analogue preparation only:** persist label-independent anchors/distances/training edges; document OOF/component dependence, matched queries and fallback comparisons. No analogue predictor/correction/delta/conformal/screening implementation in M3.
37. **Validation/sharing:** full fit rerun reproduces 22,432 rows exactly; historical hashes preserved. Smoke caught JSON NaN metadata; corrected before full run. Final sharing audit extended n<10 suppression to all risk/random fields and thresholds, with before/after manifests preserved locally; no model/metric changes. F–K layouts reviewed and corrected for visible axes/legend overlap. Independent review remains required.


## 29 November 2026 — approved Milestone 4

38. **Scope:** researcher reports independent M3 approval; M4 analogue/uncertainty experiments and private push authorised. Preserve historical evidence and final-test exclusion; stop before M5. Supplementary protocol/config frozen before formal fits.
39. **Matched chemical controls:** strict and generic one-neighbour predictions share robust metric/scaler, training labels, anchor count and ties. Only training anchors; conflicting anchors use training medians. KNN remains a separate secondary benchmark. Pure fallback=training median; hybrid fallback=base ML.
40. **OOF residuals:** five system-grouped shuffled folds, seed 20261205, training-only preprocessing, residual=true−OOF prediction. Median source residual per anchor with lineage. No fitted residuals or simulated-training-query correction assessment. Differing OOF fits/smaller populations and endpoint dependence disclosed.
41. **Fixed correction grid:** [0,.25,.5,.75,1] for strict/generic, eligible composition-balanced development selection. Strict selects .25 random/.5 grouped; generic selects zero. Fixed-strength conflict exclusion and common-eligible sensitivity; no search expansion. Gains remain selected and intervals include zero.
42. **Dependence:** 2,000 paired system replicates plus analogue/shared-anchor graph and combined-system blocks. Suppress unsupported graph intervals (<20 blocks or >25% largest block) while retaining observed effects. No pooled overlapping workflows or independent-edge claims.
43. **Delta deferred:** fixed OOF fitting subsets include 195/192 pairs below the 200-pair gate; full diversity/positive/mixed gates saved. Do not change seed/gates to force a learner.
44. **Uncertainty design:** 12 system-bootstrap XGBoost members; mean and sample SD separate. Error-scale bins train on unique-composition OOF predicted gaps/absolute errors, inference uses predicted gap only, .05 eV floor. No fitted/invalid OOF ensemble feature. All rankings target the same single-model errors.
45. **Observed uncertainty result:** dispersion strongly outperforms distance for error ranking; predicted-gap-alone and within-bin controls expose target-mixture effects. Ensemble mean MAE worsens. No automatic inference that ranking establishes calibrated coverage.
46. **Conformal selection:** three system-separated development pseudo-calibration simulations, unique-composition maximum source-error scores, exact order statistic/infinity/lower clipping. Neither adaptive candidate passes all fixed criteria, despite narrower ensemble intervals; retain constant-scale. Constant also under-covers at random 80%, so rejection is not proof of adaptive inferiority.
47. **Freeze/calibration:** final method/code/model/selection freeze precedes separate extraction of reserved calibration labels. Only base-model constant quantiles constructed from 754 records/753 compositions; no self-coverage, method selection, test prediction or screening. Selected hybrid point controls have no automatically transferable base intervals.
48. **Reconstruction:** scratch rebuilding preserves raw/feature/role hashes and archived numerical evidence; fresh data destination recovered 71 ignored inputs. M4 isolated repeat matches 79 local artifacts exactly; restore only missing files after frozen-byte checks, never overwrite archived manifests. Independent-platform behaviour unverified.
49. **Direction:** strongest evidence concerns distinction between chemical relevance and predictive reliability; modest strict-residual gains are inconclusive. Finish M5 before expanding data. A tightly scoped reliability replication currently has clearer justification than cross-property transfer of an unconfirmed analogue gain. No second dataset acquired.

## 29 November 2026 — Milestone 5 protected evaluation

1. **Authorisation and hierarchy:** researcher reports independent M4 approval and requests M5 only, including validated private commit/push. Chemical-system workflow is primary; the random-development fit is secondary on the same 921 compositions/740 unseen systems. Freeze five primary endpoints before reveal; no independent-replication or full random-versus-grouped outer-benchmark claim.
2. **Protected boundary:** preserve M1–M4 scientific artifacts and original inference source hashes. Separate preparation, method freeze, additional secondary calibration, label-free inference/ranking commitment and outcome evaluation. Commit ten core CSV and four member/scaler hashes before outcome extraction; reject changed models/code/configuration/history/quantiles/ranks. Never overwrite the original protected commitment or outcome receipt; reproduce in ignored isolated storage.
3. **Additional methods before reveal:** reconstruct 84 historical regression/element-control models and fit six fixed training-only unique-composition classifiers; verify original M3 populations and development predictions. Preserve strict alpha 0.5/0.25 and generic zero, twelve fixed bootstrap members and M4 error-bin scale. No protected-label fitting or refit on development/calibration outcomes.
4. **Screening design:** inclusive windows and K10/20/50 unchanged. Development primary-window pessimistic P20 selects lambda=2 from [0,.25,.5,1,2] in both workflows; transfer it unchanged to other windows. Keep the grid despite a boundary selection. Constant-radius addition cannot rank uncertainty; clipped-width geometry remains diagnostic only. Classification scores are not asserted calibrated probabilities.
5. **Secondary conformal amendment:** freeze ensemble SD floored 0.05 eV and the unchanged base point before using additional reserved calibration outcomes. Construct 753-composition quantiles only, without selection. Standard M4 quantiles remain primary and unchanged; original adaptive rejection is preserved regardless of subsequent secondary results.
6. **Statistical and mixture controls:** same-composition comparisons, 2,000 system blocks plus frozen graph sensitivities; tie-preserving risk primary and exact-count secondary; all predetermined retention levels/bins. Recompute retained selections inside system bootstrap. Operational predicted-window/positive and bin-stratified controls remain distinct from revealed-label diagnostic subsets. Shared ambiguous candidates cancel in paired hit bounds; joint recall/enrichment bounds and exact random expectations avoid inconsistent denominators.
7. **Protected findings and interpretation:** strict correction improves primary eligible MAE 0.4876→0.4221 eV, with all three block intervals below zero; sparse 22.04% availability limits full impact to 3.03%. Descriptor advantages survive but oxygen exclusion fails. Ensemble's primary full-pool half-retention risk does not beat predicted gap alone; operational/bin controls show added error information. Screening yields 18/20 versus point 13/20 and classifier 17/20, with lower selected-system diversity. Near-nominal standard marginal 90% coverage (90.66%) coexists with broad intervals and operational-window undercoverage. No universal or prospective discovery claim.
8. **Reproduction and reporting:** full fixed replay matches fourteen prediction/member/scaler artifacts and twelve aggregate tables byte-for-byte. Separate isolated refit matches all new model bytes/fitting IDs; same-environment only. Keep first evidence unchanged and disclose verification-fixture/float32-summary-order issues without relabelling them scientific corrections. Checkpoint has all 34 requested sections; learning notes distinguish understanding from AI-assisted execution. Test outcomes are consumed; stop for independent review before M6, dataset extension, external candidates or publication.

## 29 November 2026 — Milestone 6 decisions

The researcher reports independent approval of M5 and authorises only the focused second-property replication and scientific/application consolidation. Preserve all band-gap scientific bytes; put Tc-specific code in a separate namespace. Use UCI464, verified official archive SHA-256 and CC BY 4.0 attribution, with no other new dataset. Preserve every source measurement and exact decimal scale-invariant identity; fit one median per composition and distinguish the measurement estimand. One identity-only 60/20/20 chemical-system split and fixed architecture, five training OOF folds and twelve system-bootstrap members; no hyperparameter search or Tc conformal study.

Primary contrast is exact-half ensemble-SD minus training-OOF predicted-temperature-error-scale risk; raw predicted Tc and distances/random remain controls. Within-bin equal retention is prespecified secondary. Retain primary inconclusiveness (+0.1056 K, interval −0.2355 to +0.6407), the conditional benefit and the failed Magpie replication. Negative global distance/error ordering without zeros does not isolate a cause.

The optional analogy gate fails one OOF fitting population: 560/656 matched nodes in heterogeneous “other”, over 85%. The early Cu–O description was incorrect; saved identities establish the correct label. Do not loosen this weak proxy-category gate from test evidence; no Tc correction strengths, delta learner or correction results. Preserve the deferral and discuss the gate limitation.

Before any protected outcome extraction, verification found default CSV parsing merged near-equal L1 scores. Archive the first protocol/code/commitment, add round-trip loading and a near-tie test, rerun preparation/tests/freeze. All 22 original registered model/reference entries and five prediction artifacts remain byte-identical. No endpoint, score direction or selected-half set changed. After reveal, no scientific source or frozen protocol/configuration changed.

Frozen reference inference/outcomes/eight statistics tables replay exactly; Python serialisation varies on reconstruction despite matching checked numeric/native states. Preserve originals and report the distinction. Public data/model/service rights, complete fresh-clone reconstruction and independent-platform inference remain unresolved. Deliver private aggregates/code/report/specifications, then stop before M7. No application is implemented by these design documents.


## Milestone 7 decisions — 29 November 2026

1. Use the completed five-objective investigation as the paper narrative; retain primary inconclusive comparisons and all important negative controls. The paper is an empirical extension/replication, not a new learning algorithm or prospective discovery report.
2. Put inference in `inference/bandgap_engine`, preserving frozen source and scientific outputs. Export 29 trusted fitted models to native XGBoost UBJ with separate exact preprocessing/reference state; never fit for serving convenience. Hash-bound local bundles stay excluded.
3. Preserve each property's canonical identity policy. Reject new band-gap formulas whose tiny distinctions the legacy rational policy would silently merge; retain exact Tc identity. Numerical descriptor resolution is a separate diagnostic.
4. Implement arbitrary-query strict matching dynamically with frozen alpha=0.5 and training OOF residuals. Disable in-sample correction for known training identities; preserve no-anchor fallback and original pure-copy control semantics.
5. Keep intervals bound to conventional band-gap base predictions; adaptive intervals remain secondary. Tc receives no inherited band-gap calibration, classifier, analogue correction or discovery ranking.
6. Use explicit typed numerical DTOs, 32 JSON Schema definitions and TypeScript declarations. Separate 19 synthetic UI fixtures from genuine ignored model outputs, and never automatically fall back to fixtures. Display-only PCA is not a new reliability method.
7. Bound local batches at 1,000 using actual benchmarks. Candidate budgets count unique canonical compositions, maintain the same valid pool across strategies, and return errors/mappings rather than silently dropping valid difficult rows. CSV escapes active spreadsheet text.
8. Preserve exact M6 draft/planning snapshots before requested updates. Historical integrity is checked against the original fixed inventories; do not edit old verifiers to accommodate their forward-discovered checkpoint scope.
9. Use an isolated locked document toolchain with native-vector figures and STIX typography. Inspect every compiled page and bind numerical claims/figures/tables to saved sources; disclose AI assistance and neutral pending author metadata.
10. Stop after authorised private delivery. M8A requires collaborative creative direction and researcher approval before extensive frontend implementation; scientific calculations remain outside the frontend. Public source/model/service permissions are separate from the MIT code licence and are not asserted.

## 30 November 2026 — Milestone 8A design foundation

1. Use Anisometric only for the new local application. Preserve repository, Python/model identities, manuscript and frozen research bytes. The explicit M8A request supersedes older milestone stop instructions for this local prototype only.
2. Build one React/TypeScript/Vite workspace with central tokens and reusable SVG/components. Native primitives suffice for current preview scale; avoid extra chart/graph/motion infrastructure. Typography, asymmetric mark, four functional navigation groups plus shortlist, control geometry and first forest accent study are provisional implementation choices, documented for review.
3. Keep all per-material previews and ranking orders explicitly invented. Use unchanged M7 schemas; no frontend predictive methods, canonicaliser, score calculator or fixture fallback masquerading as live output. Unsupported input/pool/range must not receive a manufactured result. Research aggregates retain source hashes and primary/negative findings.
4. Share selected candidate, discovery scenario and transient shortlist between views; persist only appearance preferences. Simple formula CSV import deliberately discloses missing user-ID retention. Export identifies synthetic values and escapes spreadsheet-active text.
5. Use isolated non-persistent Playwright Chrome only after explicit researcher authorisation; avoid the user's active tabs/profile. Record actual screenshots, keyboard/responsive/reduced-motion tests and remaining review limits. Restart the local Vite process after dependency reinstall before final verification.
6. Private delivery only. Preserve 484 historical files and allow only exact ignore append beyond intentional project-status/log updates. Verify all 33 original serving-bundle file hashes. Stop for visual researcher review before any M8B integration, permanent default aesthetic, naming/public release or hosting.

## 5–6 December 2026 — M9C user experience

1. Prioritise user objectives in presentation, not by removing evidence: limits that affect decisions (composition-only basis, operational-regime accuracy/coverage, analogue disagreement, Tc conditionality, benchmark status) stay beside the result; full historical tables, identifiers and hashes move into disclosures and exports. Ensemble SD is "model spread", never confidence.
2. Autocomplete uses an independent hand-curated catalogue of familiar compounds with no benchmark labels or membership; ordering is textual plus a fixed familiarity tier and is never presented as likelihood. Matching is local only.
3. Automatic structure selection is frontend orchestration over the unchanged structural API with a deterministic, documented policy (`anisometric-structure-selection-v1`): bundled first, cache before provider, bounded search and verification, ambient/documented preference, identity match with the prediction, no substitution on failure, explicit offline option, exact reopening of saved selections. It expresses a documentation preference, not stability or measurement linkage.
4. The general browser suite runs with the offline-only preference so tests never contact the real COD; online lookup is tested only through the deterministic local fixture provider. Genuine provider checks are recorded separately as aggregate evidence.
5. Keep the approved five stylesheets byte-exact; add new styles in separate files with existing tokens. Keep existing control names where accurate; rename where the old label was internal language and update tests without weakening scientific assertions.
6. Editing the formula continues to clear the previous result and crystallography (existing safeguard), even though keeping it would be slightly more convenient.

## 6 December 2026 — M10A product corrections

1. Element colours follow the recognised Jmol convention, taken verbatim from installed MIT-licensed pymatgen data with its checksum recorded, softened for the approved style; the seven approved tones are retained. A deterministic per-structure guard (ΔE76 ≥ 28) takes precedence over convention when elements shown together would be hard to tell apart.
2. Related-material context uses only data already authorised for display: the service's strict anchors and aggregate system flag, plus the independent suggestion catalogue. Training identities beyond strict anchors are not exposed, and no broader similarity is used for correction.
3. Adding a material in Compare is a new live prediction using the selected materials' property and model; mixed models are refused and saved results are never recalculated.
4. Where a layout fix would harm legibility (shrinking the projection's axis labels on mobile), the original scrollable behaviour is kept.

## 6 December 2026 — M10B.1 audit and protocol freeze (before comparative experiments)

1. **Separate investigation.** M10B.1 is a new branch and worktree. Version 1 protocols, models, quantiles, receipts, serving bundle and results are preserved byte-for-byte and not refitted. Promotion is a scientific recommendation only; serving, application, website and Research changes need separate authorisation.
2. **Design and confirmation pools.** Use the original fold-0 train+development roles as the design pool and calibration+test as the confirmation pool. They are already system-disjoint, they separate design from confirmation outcomes computationally, and Stage B scores all 1,674 compositions three times. Repeated nested CV over all data was rejected because design and confirmation would overlap. Prior exposure (M1 labels, M4 calibration, M5 test) means this is not blind, independent or external validation.
3. **Matched original baseline.** O0 is the Version 1 method refit unchanged inside every fold, because the frozen fitted model was trained on part of every Stage B test fold and larger training sets would confound method gains with data volume. The frozen model appears only in the secondary historical anchor.
4. **Responsibilities.** Nested system-grouped inner fit / selection / calibration (≈65/15/20%), with no refit after selection.
5. **Criterion revised before experiments.** Stage B has no element unseen in inner fit, so unseen-element non-inferiority became the farthest nearest-distance tertile. Element extrapolation stays a secondary holdout diagnostic.
6. **Interval strategy follows the evidence.** In-sample OOF analysis shows that prediction-adaptive conformal redistributes width rather than narrowing it. Interval methods are therefore judged at matched coverage, with conditional window coverage reported. Zero-inflated {0} ∪ [a, b] sets are added (U5), with three-part width reporting so their length is not gamed.
7. **Staged budget.**
   - Tier 1: tuned GBMs with MAE/Huber losses, hurdle, broad audited descriptors, conformal variants, analogue add-on.
   - Tier 1b: MEGNet16 / CGCNN92 embedding statistics and a cross-fitted multi-family stack.
   - Tier 2: Roost first, then MODNet, then CrabNet-type, gated by a 30-minute pilot within 0.02 eV of Tier 1 and a 12-hour cap. No environment may leave less than 4 GiB of free disk.
   - Up to 6 point and 3 interval finalists, frozen before Stage B.
8. **Leakage and exclusions.** Text-mined element embeddings (matscholar200, mat2vec) are sensitivity-only. LLM and text-trained predictors are excluded. New descriptor blocks are audited; heuristic gap-like elemental quantities are labelled and ablated. Structure-aware and multi-fidelity arms are deferred, because there are no phase-linked structures or authorised computed-label corpus and computed gaps must not be conflated with experimental ones. TabPFN needs approval of its terms.
9. **Materiality.** Promotion thresholds (0.010 eV; non-inferiority 0.020 eV; interval rule) are complemented by descriptive materiality thresholds (≥ 5% overall and ≥ 10% window MAE; ≥ 10% width or +5 points window coverage) so that small but significant gains are not overstated.
10. **Tc.** Assessed separately. The noise floor (3.4 K mean deviation among training repeats) and the absence of any Version 1 Tc tuning or intervals are recorded. The same geometry applies under a later dated amendment.

## 7 December 2026 — M10B Stage A execution and finalist freeze

1. **Budgets and environment.**
   * Tier 1 and Tier 1b ran within their pre-agreed budgets in a separate `.venv-m10b`; the shared `.venv` was not modified.
   * The stack's expert set was not cut, because the pilot projected Tier 1b well under 3 h.
2. **Adaptive selections, recorded as exploratory.**
   * Best Tier 1 learner: LightGBM on D0. It sets the F1 learner and the Z1, P1 and A1 bases.
   * Best point pipeline: E1a. It sets the uncertainty base and A1.
   * Stage B is the only confirmation.
3. **Reporting additions, made after outcomes and labelled as such.** None changes a criterion.
   * The Z1 soft combination is reported but is gate-ineligible.
   * A Stage A preview of the §5 non-inferiority checks is reported.
   * Per-fold deltas are reported.
   * F1 descriptor ablations were added to honour decision 8 of the M10B.1 freeze ("heuristic gap-like elemental quantities are labelled and ablated"), plus a `compound possible` mechanism ablation. They are sensitivity analyses and gate-ineligible.
4. **Finalist cap applied literally.** Six point finalists are frozen by largest Stage A improvement, even though four are D2 near-duplicates and Z1 previews as non-inferiority-failing. Interval finalists are E1a-U4, U2 and U0. No threshold was weakened.
5. **Not evaluated.** Combining D2 with the hurdle or the stack is the most promising untested candidate. It needs a new dated Stage A amendment, so it is not added to Stage B.
6. **Neural experiments.** The recommendation is not to start Tier 2 now. The rationale is in the results document, §9.


## 8 December 2026 — M10B-Tc Stage B confirmation

1. **Protocol erratum E1 (before any Stage B fit).** The Tc protocol wrongly said Stage B trains within the confirmation pool "as in band-gap Stage B". Band-gap Stage B trained on design plus the other evaluation folds. The frozen Tc geometry (confirmation pool only, inner fit about 1,550) is kept. The erratum is appended to the protocol; the frozen prefix is byte-identical and hash-verified by the runner.
2. **Integrity.**
   * The verify gate passed without reading any Tc value.
   * The Stage A fold-0 dry run reproduced every prediction and interval bound exactly (0.0 K).
   * The execution freeze (`7520885`) was committed before any fit.
   * All 135 checkpoints were sealed and pushed (`2adb875`) before the scorer read outcomes.
   * Finalist membership and the Stage A tie-rule interpretation are unchanged.
3. **Budget.** The per-worker meter recorded 1.73 h and 1.64 h, within the 3 h cap. Wall clock was 3 h 08 min, on battery with Low Power Mode. The researcher authorised a documented technical overrun in case the cap was reached; it was not needed.
4. **Promotion (frozen rules).**
   * Only **LightGBM-D3** is promoted: −1.34 K [−1.82, −0.82], −11.1%, material.
   * E1-Tc, LightGBM-D2 and XGBoost-D2 pass Holm and are material. Each fails only the Fe∧(pnictogen|chalcogen) non-inferiority bound (upper bounds +0.64 / +0.70 / +1.01 K against the +0.45 K margin), with negative point estimates. The rule is applied unchanged.
5. **Intervals.** E1-Tc-U2 and LightGBM-D2-U2 pass acceptance but do not beat O0-Tc-U0 on width (CIs include zero), and are not material. O0-Tc-U0 itself fails acceptance (Tc ≥ 100 K coverage 0.689). U2 is therefore a candidate *first* Tc interval procedure, not an improvement.
6. **Serving (frozen rule): LightGBM-D3 points, with no confirmed compatible interval.** Interval options (a) none, (b) a separately authorised D3-U2 study, or (c) a documented departure to LightGBM-D2 + U2 are left to the researcher. (a) is recommended under the frozen rules.
7. **Post hoc supplement (descriptive).** FR-Tc (the Version 1 fractions baseline, not a finalist) improved −1.37 K. No finalist is distinguishable from it (LightGBM-D3 − FR-Tc +0.03 K [−0.58, +0.64]). At about 1,550 training compositions, the confirmed gain over Version 1 is largely fraction information. FR-Tc cannot be promoted.

## 8 December 2026 — M10B-Tc Stage A gate and confirmation freeze

1. **Tie rule.** Following the band-gap Stage B freeze precedent, the 0.10 K simplicity tie rule decides only the boundary (4th) slot. Pipelines ranked inside the cap are never displaced. A first implementation that treated everything within 0.10 K of the 4th-ranked as one tied group was corrected before the results document and freeze were written; both outcomes are disclosed. Result: E1-Tc, LightGBM-D2, XGBoost-D2, LightGBM-D3.
2. **Interval finalists.** Only U2 passes the frozen Tc-range coverage floor (0.80). U0 and CQR undercover Tc ≥ 100 K and are not finalists. They remain reported.
3. **D2 versus D1.** Stage A shows no demonstrable gain from the band-gap Matminer block over D1 (post hoc). The frozen gate still selects by improvement, so D2 pipelines are the finalists. The D1 simplification is recorded for any later serving decision only.
4. **Stop.** No confirmation-pool outcome was accessed. Stage B needs separate authorisation (proposed budget 3 h, 1 GiB).

## 8 December 2026 — M10B-Tc protocol (before any Tc fit)

1. **Band gap closed.** The researcher approved E1a with E1a-U4 intervals as the recommended Version 2 band-gap serving candidate (`a91222e`). Stage A/B evidence, Version 1 artifacts and historical results are preserved. Serving construction and application integration are separate decisions.
2. **Tc geometry.** As protocol §10: the design pool is Version 1 train+development (12,131 compositions, 2,693 systems); the confirmation pool is the consumed Version 1 test (3,033 / 672), re-folded 5 × 3 in Stage B. Stage B trains within the confirmation pool only, so its inner-fit sets are about 1,600 compositions; this is recorded as a known consequence of the frozen geometry.
3. **Descriptors.** D2 = D0 + fractions + the 30-column band-gap Matminer block. Including fractions uses Version 1's consumed-test result (fractions 9.32 K vs `magpie_safe` 9.53 K); this is disclosed. D0, D1, D2 and D3 are all searched, so no winner is preselected.
4. **Thresholds.**
   * Minimum point improvement: 0.25 K, about 2.6% of the 9.5 K Version 1 MAE and comparable to the band-gap 0.010 eV.
   * Non-inferiority margin: relative, +5% of O0-Tc's MAE in each subgroup, because subgroup errors range over an order of magnitude.
   * Interval acceptance: 90% coverage at least 0.89, with every Tc bin covered at least 0.80 (empirical, not a guarantee).
5. **Interval estimand.** Intervals target the composition-median Tc. Measurement-level coverage is descriptive, and repeated-measurement spread is reported as a separate noise floor.
6. **Budget.** Stage A is capped at 6 h wall and 1 GiB. The search size n comes from a fold-0 timing pilot by a fixed rule.

## 7 December 2026 — M10B Stage B confirmation

1. **Weighting reconciled before execution, not changed.** Fitting is record-weighted, as in Stage A. Selection, evaluation, the E1b simplex and conformal scores are composition-balanced or use the composition maximum. Recorded in the execution spec §3 before the run.
2. **Budget metering.** The protocol's 10 h wall cap is metered per worker as process time, excluding suspended time. Both workers stayed within it (6.58 h and 6.04 h). Every finalist completed in all 15 units.
3. **Seal before scoring.** All 180 prediction checkpoints were hashed and pushed (`eaf92e1`) before the frozen scorer (hash unchanged) read any label.
4. **Promotion (frozen rules).**
   * Promoted: A1-E1a, E1a, F1-D3, F1-D2 and E1b.
   * Z1 is not promoted: it fails positive-gap non-inferiority (upper bound +0.042 eV against the +0.020 eV margin).
   * Material: A1-E1a, E1a, F1-D3 and F1-D2.
   * All three E1a interval finalists pass the interval rule and are material.
5. **Post-seal supplement labelled descriptive.**
   * Zero inclusion and positive-range length were omitted by the frozen scorer, and are added as the standing instruction requires.
   * Post hoc comparisons between finalists are added without multiplicity control.
   * Neither affects promotion. The frozen scorer was left unchanged to keep its recorded hash.
6. **Serving recommendation: E1a with E1a-U4 nominal-90% intervals.**
   * A1-E1a was not preferred. Its increment over E1a (−0.005 eV, post hoc) is below the frozen 0.010 eV minimum meaningful improvement, it applies to 23% of compositions, and E1a intervals are invalid for A1-corrected points.
   * F1-D3 is statistically indistinguishable from E1a but has no confirmed interval procedure.
   * U4 is preferred for near-nominal positive and window coverage.
   * This is a recommendation only. Version 1 remains the serving model.
7. **Secondary scope deviation (researcher-approved before any secondary outcome).**
   * Element holdouts omit E1b, which saves about 20 h of laptop compute; E1b is promoted, not material, and not a serving candidate.
   * The historical anchor includes all five promoted candidates.
   * A partial E1b-inclusive holdout unit was set aside unscored, not deleted.

## 9 December 2026 — M10C.1 Version 2 serving construction
- The researcher concluded comparative model development and authorised construction of the Version 2 serving models from `6c7eddc`: R1(a) select on serving selection and refit on fit + selection; R2(b) no Tc interval; R3 remove Version 1 ensemble dispersion and predicted error scale and rebuild chemical support; R4 keep 20% calibration. Approved models: band-gap E1a with U4; Tc LightGBM-D3.
- Before fitting, the draft protocol was reconciled with the evaluated Stage B code (frozen protocol `research/M10C1_SERVING_CONSTRUCTION_PROTOCOL.md` §2): ordinary zero-retaining band-gap search (not `positive=True`), the evaluated median-imputer-with-indicators pipeline exported exactly, E1a as the mean of individually clipped members, and composition-maximum U4 calibration counted in unique compositions. Stage B performance is attributed to the evaluated procedures, not to the served bundle.
- Freeze `e48e3ec` preceded the build. All 22 construction checks passed; native parity exact. Bundle manifest SHA-256 `38c760c30ec4b5453ad7608758abc9c232c475734ccdb5e404df6c8880513481` (local only). Stopped before application integration.

## 9 December 2026 — M10C.2 Version 2 application integration
- The researcher approved M10C.1 (`572eaca`) and authorised local integration. The trusted bundle is served unchanged through the frozen M10C.1 runtime by a separate Version 2 engine and schema 2.0.0; Version 1 code, bundle and the 1.0.0 contract are kept for historical packets. Version 2 is the default generation.
- Training membership = fit + selection and calibration membership = the U4 cohort, from an identity-only reference verified against the frozen role manifests and the bundle (hash committed, identities local). Discovery eligibility policy `exclude-all-reference-known-v2` excludes both by default.
- Capability decisions follow the M10C.1 table: Version 1 dispersion, error scale, radii, classifiers and analogue correction removed (null in packets, refused as outputs); descriptive strict substitution relationships kept for band gaps; screening restricted to point and seeded random; mixed-version comparisons and exploration pairs refused; historical records reopen unchanged with an explicit "Predict again with Version 2".
- Application presentation rules (not scientific methods): support cautions for unseen elements and missing elemental descriptors (heavy at ≥ 10% of 156); wide-gap note when the point is ≥ 3 eV or the interval exceeds 3 eV; high-Tc note at ≥ 40 K. Stage B figures are shown as procedure-level evidence, never as bundle accuracy.
- Performance: batched featurisation of unique uncached formulas plus a bounded 4,096-entry exact-formula memo; values are identical to single-row featurisation (tested). The five-record structure catalogue is accepted for Version 2 only while the canonicalisation sources are byte-identical. Stopped for researcher approval.

## 9 December 2026 — M10D research communication
- Research page rebuilt as a narrative with integrated live demonstrations; the Version 1 study is preserved as a labelled archive on the page. Public aggregates follow the existing rule (cells of at least 5 compositions; no identities or formulas). Record-level frozen replay is not offered (restricted); aggregates stand in.
- Two bounded research routes added: representation (one formula, the exact D2 model input) and a labelled Version 1/Version 2 comparison (≤ 8 formulas, Version 1 only if the preserved bundle is present). Ordinary application routes and mixed-version safeguards unchanged.
- "Least familiar third" relabelled "farthest descriptor-distance third" because that tertile has lower error in this data.
- Documents generated from committed aggregates; references formatted from the verified bibliography plus two verified additions (LightGBM, XGBoost). Stopped for researcher review.
