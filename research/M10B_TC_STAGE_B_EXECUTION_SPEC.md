# M10B-Tc Stage B execution specification

8 December 2026. Written and committed **before any Stage B model was fitted and before any confirmation-pool outcome was read**.

* Authorisation: the researcher's approval of the Tc Stage A delivery `78204f4c978335c2ae404f3e9c0a9060c7067025` and of the frozen Stage B confirmation (budget 3 h wall, 1 GiB).
* Freeze: [M10B_TC_STAGE_B_FREEZE.md](M10B_TC_STAGE_B_FREEZE.md). Criteria: `configs/m10b_tc.json` (`stage_b_promotion`), unchanged. Execution constants and the serving rule: `configs/m10b_tc_stage_b.json`.
* Runner: `scripts/m10b_tc_stage_b.py`. Scorer: `scripts/m10b_tc_stage_b_score.py`. Tests: `tests/test_m10b_tc_stage_b.py`.

## 1. Pre-execution verification

`scripts/m10b_tc_stage_b.py verify` wrote `results/milestone10b/tc/stage_b/receipt_verify.json`. It read identities, roles, measurement lineage (identity columns only), label-free features and receipts. **No Tc value was read.** Every check passed:

| Check | Result |
|---|---|
| Tc configuration, D2 block and partition manifest hash to the freeze receipt | ✓ |
| Frozen protocol text (everything before the appended erratum) hashes to `7907c1cd…` | ✓ |
| Engine, Stage A engine, protocol module, config, freeze receipt, gate decision, selection and pilot hash to the values in the freeze document §7 | ✓ |
| Point finalists, interval finalists and E1 members equal the Stage A gate decision (tie-rule interpretation retained; membership unchanged) | ✓ |
| Search size n = 40 equals the Stage A pilot choice | ✓ |
| Version 1 identities, roles, lineage and feature caches hash to the Version 1 manifests; canonical identities unique | ✓ |
| Partition manifest regenerates exactly from identities alone | ✓ |
| Stage B rows are exactly the confirmation pool; no design composition in any Stage B role | ✓ |
| In every unit, every chemical system has one role; each repeat's outer folds partition the 3,033 compositions once | ✓ |
| Repeat seeds 20261221–23; inner seeds follow `repeat_seed + 1000 × (fold + 1)` | ✓ |
| Confirmation pool: 3,033 compositions, 672 systems, 4,395 measurements; every composition has lineage, and lineage counts equal identity measurement counts; source positions unique | ✓ |

**Unit sizes:**

* inner fit 1,481–1,596 compositions;
* selection 347–440;
* calibration 470–599;
* outer test 606–607 compositions in 133–135 systems.

**Label-free composition proxies (confirmation pool):** Cu∧O 1,539; other 1,242; Fe∧(pnictogen|chalcogen) 252.

**D2.** The block has 385 missing values, the same block Stage A used; the tree learners handle them natively.

### 1.1 Information boundary, responsibilities and inference (reviewed)

* **Labels.**
  * `load_tc(("confirmation",))` attaches labels to confirmation-pool compositions only.
  * Each unit then receives a **masked copy**: outer-test composition labels are NaN and outer-test measurements are removed.
  * `run_unit` refuses data that still carries any outer-test label.
  * Tested in `test_unit_mask_removes_outer_labels_and_measurements` and `test_run_unit_refuses_unmasked_data`.
* **Responsibilities.**
  * Inner fit trains every model, OOF residual model, scale model and quantile model.
  * Inner selection chooses hyperparameters.
  * Inner calibration sets conformal quantiles only.
  * The outer test is only predicted.
  * The D3 correlation filter uses inner-fit D2 rows only.
  * Distance tertiles are label-free.
* **Composition identity.**
  * Targets are composition medians.
  * Each composition is predicted once per repeat, by a model that never saw its chemical system.
  * The scorer re-checks outer identities against the stored canonical identifiers.
* **Inference.**
  * Repeat-averaged, with weight 1/3 per repeat; measurement rows weigh 1/3 each.
  * Paired chemical-system block bootstrap over the 672 systems, with shared draws, B = 2,000, seed 20261214.
  * Holm over the four point finalists, one-sided α = 0.025.

### 1.2 Geometry clarification (erratum E1 to the Tc protocol)

The Tc protocol §2 said Stage B trains within the confirmation pool "as in band-gap Stage B". That comparison is wrong:

* **Band-gap Stage B** trained each outer fold on the design pool **plus** the other four evaluation folds.
* **Tc Stage B** trains **only within the confirmation pool**, as the frozen configuration and manifest specify.

The geometry is kept unchanged. The erratum is appended to the protocol, and the frozen text above it is byte-identical and hash-verified.

**Implications:**

* Stage B inner-fit sets of about 1,550 compositions are about a quarter of Stage A's and about a tenth of all 15,164 Tc compositions.
* Stage B errors therefore describe a **small-data, system-held-out** regime, not the accuracy of a serving model trained on all Tc data.
* The comparison against O0-Tc is paired and fair.
* An advantage confirmed at this scale is evidence that the improvement is real. Its size at serving scale is indicated only by Stage A, which is exploratory.

## 2. Stage A reproduction dry run

`scripts/m10b_tc_stage_b.py dryrun` ran Stage A outer fold 0 through the Stage B unit code. It used the design pool only, with outer-test labels masked, and compared the result with the Stage A checkpoints. Receipt: `receipt_dryrun.json`.

**Result: exact reproduction.**

* The maximum absolute difference is **0.0 K** for every prediction of O0-Tc, FR-Tc, XGBoost-D2, LightGBM-D2, LightGBM-D3 and E1-Tc, across selection, calibration and outer test.
* The same configuration is selected in every search, and the D3 columns are identical.
* Every U0/U2/U3 interval bound at 80/90/95% is identical (0.0 K).
* This includes E1-Tc-U2, whose OOF residuals are now formed from the member OOF predictions rather than refitted.
* The Stage B code path therefore implements the Stage A pipelines exactly, and it does not use outer-test labels. Runtime was 9.5 min.

## 3. Execution

* **Units.** u = 5 × repeat + fold, 15 units, 2 workers (even and odd units), with 4 threads per tuned fit. O0-Tc and FR-Tc use 2 threads, as frozen.
* **Steps per unit** (9 hash-bound checkpoints, each bound to code, configuration, freeze receipt and protocol-prefix hashes, the unit and the step):
  * `geometry`: roles, outer identities, D3 columns and fraction-L1 distance;
  * `O0_Tc` and `FR_Tc`;
  * `T_xgb_D2`, `T_lgbm_D2` and `T_lgbm_D3`: 40-configuration searches with seed 20261208 + fold;
  * `E1_Tc`: the clipped mean of the two D2 members, with no refit;
  * `oof`;
  * `intervals`: U0, U2 and U3 at 80/90/95% on O0-Tc, LightGBM-D2 and E1-Tc.
* **Reuse of identical computations.**
  * E1-Tc reuses its members' fitted models and predictions.
  * Its OOF residuals are the clipped mean of the members' OOF predictions. These use the same folds, seeds and fits that `fit_spec` would refit, so they are mathematically identical (confirmed by the dry run).
  * CQR quantile models are shared between LightGBM-D2 and E1-Tc, because they use the same descriptor set, as in Stage A.
* **Budget.** A wall-time cap of 3 h per worker, metered from the checkpoint step times. Disk is checked at the seal against 1 GiB.
* **No outcome-driven change.** A unit is rerun only after a documented technical failure, with the configuration unchanged.

## 4. Seal and scoring

1. `seal` hashes every checkpoint into `receipt_seal.json` and records completeness (15 units × 9 steps), compute hours and local bytes. The receipt is **committed and pushed before scoring**.
2. The scorer refuses to run unless:
   * the seal is complete;
   * the seal is committed at HEAD with identical bytes;
   * every checkpoint still matches its hash.
3. Only then does it load confirmation outcomes. It writes aggregate tables, figures, `decision.json` and `report_manifest.json`.

The scorer was smoke-tested end to end on synthetic data before this freeze. An independent recomputation of the repeat-averaged composition-median and measurement-weighted deltas matched exactly.

**Scoring rules.** These are the frozen amendment §8 rules. Where the amendment left a detail open, it is fixed here **before outcomes**:

* **Point promotion.** All of the following:
  * Δ ≤ −0.25 K;
  * Holm-adjusted one-sided 97.5% bound < 0;
  * every non-inferiority population passes, meaning the 95% paired upper bound is below 5% of O0-Tc's MAE in that population.
* **Non-inferiority populations.** These use composition-median MAE, except the first:
  * measurement-weighted MAE over all measurements;
  * Tc < 10 K;
  * Tc ≥ 77 K;
  * Cu∧O;
  * Fe∧(pnictogen|chalcogen);
  * other;
  * the farthest distance tertile.
* **Small populations.** A population with fewer than 30 compositions per repeat is "not evaluable". That counts as not passed.
* **Point materiality.** Composition-median relative change ≤ −5% **and** measurement-weighted relative change ≤ −5%, each with the 95% upper bound < 0.
* **Interval acceptance (90%).**
  * Repeat-averaged coverage ≥ 0.89.
  * Every Tc bin (0–10, 10–30, 30–60, 60–100, ≥ 100 K) with at least 30 compositions per repeat has coverage ≥ 0.80.
* **Interval against O0-Tc-U0.** Acceptance, plus coverage within 1.5 points and a mean-width paired 95% upper bound < 0.
* **Interval materiality.** Assessed only for a procedure that beats the reference. It needs either:
  * width ≤ −10% with the upper bound < 0; or
  * high-Tc coverage gain ≥ 5 points, with the 95% lower bound > 0 and no increase in high-Tc mean width (point estimate).
* **Descriptive only.** Acceptance is also tabulated for the non-finalist procedures (U0 and U3 on the finalists, O0-Tc-U2 and O0-Tc-U3). The formal outcome applies to I1 and I2 only.

## 5. Serving recommendation rule (frozen before outcomes)

The rule chooses only among **promoted** point finalists. If none is promoted, O0-Tc is retained.

1. **Intervals first.** A candidate whose attached 90% U2 procedure is accepted ranks before any candidate without an accepted interval. Version 2 serving needs intervals, and only E1-Tc and LightGBM-D2 carry interval finalists.
2. **Simplicity.** Among eligible candidates, prefer fewer fitted models: single pipelines come before E1-Tc. Among single pipelines, prefer the larger improvement over O0-Tc.
3. **When E1-Tc wins.** E1-Tc is recommended only if it beats the best eligible single pipeline by at least 0.25 K in composition-median MAE, with a paired 95% upper bound < 0.
4. **Interval pairing.** The recommended interval is the U2 procedure calibrated on the recommended point pipeline, if accepted.

**Other preferences:**

* D1 alternatives are not candidates.
* D3 is not preferred for having fewer columns, because it still needs the full D2 featurisation.

## 6. Hashes at execution freeze (SHA-256)

| File | SHA-256 |
|---|---|
| `scripts/m10b_tc_stage_b.py` | `594ad65565f270abc76254e2abd24af3d23eb3a34300f93e5b1b19cb08ada6f0` |
| `scripts/m10b_tc_stage_b_score.py` | `285845417a67451149775fb1a9d0a258cd6fc6a626994665aee97b572e2f6936` |
| `configs/m10b_tc_stage_b.json` | `2aefdd6a442643464fb451ba4e4e51967387e76aafe1e5683aa9cc7edefcd082` |
| `configs/m10b_tc.json` | `352f3f2527a8535599b456b68cbbcceb0f5fdd07aa1f6de23a3e2b82afa69fea` |
| `configs/superconductivity.json` | `7aefa3e7c8c04adf0c7d8a1b96ec7e4e8f837b14587a1c063e8a3f2b20c75897` |
| `src/bandgap_atlas/m10b_tc.py` | `76b61adad1bb584d25ce77d33219f6b38fe6a1e167da1cad3ff5e4a0cf83a9d5` |
| `src/bandgap_atlas/m10b_stage_a.py` | `c29331c11cb13180415272de2bf9b24b011b06b032d41fe7d9f87aa0a820e7db` |
| `src/bandgap_atlas/m10b_stage_b.py` | `4b59fcaccdc9cc3ce51e96abbac25134f3250a10a11c2c3755434dd599dd0cb0` |
| `src/bandgap_atlas/m10b_protocol.py` | `0fd242b2483b9ca5a1d3310bb555d21fc6570f338405a485de13deec8554fef0` |
| `src/bandgap_atlas/baselines.py` | `0cd43ad4f7b8fcdcf69e005331af28fb90f802ddd68de5b38512f09aab21faf6` |
| `research/M10B_TC_PROTOCOL_AMENDMENT.md` | `84f9b761c21d8e26bb3ba0860b37f7a6c79ccc79ff93ac60122b7cafc024af6a` |
| `tests/test_m10b_tc_stage_b.py` | `314f4db45a5bcb7f90de481415118b173152374519bb5df4fcc20c59ffba2baa` |
| `results/milestone10b/tc/freeze_receipt.json` | `6a099920dc6b87669d07b130fff73a742af8f87546b3c615f2ac258cc368bd03` |
| `results/milestone10b/tc/stage_b/receipt_verify.json` | `5aa09ecc65213e4d6eff13614c8999d5658337838fe1a23d335dc49291e31c52` |
| `results/milestone10b/tc/stage_b/receipt_dryrun.json` | `b76708df3e56718e8888e5e277418493d82054719b292fd98fc269519b85ccb2` |

The protocol hash above covers the file including erratum E1. Its frozen prefix still hashes to `7907c1cdc67b798c2a1ad33e6b658c8465d9a4318b6cf8c0a9a9606a336d768d`. The Stage A runner `scripts/m10b_tc_stage_a.py` checks the whole protocol file, so after the erratum it would refuse to resume. Stage A is complete, and its checkpoints and receipts are unchanged.

## 7. Execution record (appended after the run; nothing above changed)

* **Run.** 17:40–20:48 on 8 December 2026, two workers. Per-worker metered step time was 1.73 h and 1.64 h, within the 3 h cap; total compute 3.37 h.
* **Wall clock.** The machine ran on battery with Low Power Mode on, and the wall clock exceeded the metered time. At 20:35 the researcher authorised, in advance, a documented technical overrun should the cap be reached. It was not reached, and no unit was rerun.
* **Seal.** 135 checkpoints sealed and pushed in `2adb875` before scoring. Local storage is 10 MB.
* **Scorer.** Run unchanged after the seal. A post hoc descriptive supplement (`scripts/m10b_tc_stage_b_supplement.py`, FR-Tc comparisons) was written afterwards and changes no decision.
