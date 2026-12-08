# M10B-Tc Stage B confirmation freeze (prepared, not run)

8 December 2026. This is a dated amendment under the Tc protocol §§7–8, written **before any confirmation-pool outcome has been accessed**.

* Branch: `claude/m10b-predictive-science`.
* Stage A evidence: [MILESTONE_10B_TC_STAGE_A_RESULTS.md](MILESTONE_10B_TC_STAGE_A_RESULTS.md) and `results/milestone10b/tc/stage_a/`.

**Status: prepared for researcher review. Stage B is not authorised by this document and has not been run.**

* Nothing here changes the Tc protocol amendment §§1–6 or §8: populations, metrics, promotion, non-inferiority, materiality and interval criteria remain as frozen in `76d6ade`.
* No confirmation label has been read. The Version 1 Tc test outcomes from M6 are known (disclosed in the amendment §2).

## 1. Finalists (gate applied in Stage A §8)

| # | Point finalist | Stage A Δ vs O0-Tc (K) [95% CI] |
|---|---|---|
| P1 | **E1-Tc**: equal-weight mean of P3 and P2, members refit per unit | −1.09 [−1.28, −0.91] |
| P2 | **LightGBM-D2**: tuned | −1.01 [−1.20, −0.82] |
| P3 | **XGBoost-D2**: tuned | −0.97 [−1.17, −0.76] |
| P4 | **LightGBM-D3**: tuned on the inner-fit correlation-filtered D2 | −0.93 [−1.16, −0.71] |

| # | Interval finalist (90% primary; 80% and 95% reported) | Stage A coverage / width |
|---|---|---|
| I1 | **E1-Tc-U2**: learned residual scale on E1-Tc | 0.909 / 36.1 K |
| I2 | **LightGBM-D2-U2** | 0.917 / 37.6 K |

* **References:**
  * the point reference is **O0-Tc**, the Version 1 Tc estimator refit on each unit's inner fit;
  * the interval reference is **O0-Tc-U0** (constant split conformal on O0-Tc). Version 1 has no Tc intervals, so this reference is constructed in-protocol.
* **Also reported descriptively, not inference targets:**
  * FR-Tc;
  * U0 and U3 on the finalists;
  * O0-Tc-U2.

## 2. Exact Stage B pipelines

**Geometry.**

* The confirmation pool is the Version 1 Tc test: 3,033 compositions, 672 systems, 4,395 measurements.
* It is split 5 chemical-system folds × 3 repeats, seeds 20261221–20261223, with inner fit / selection / calibration of 0.65 / 0.15 / 0.20 and inner seed `repeat_seed + 1000 × (fold + 1)`.
* The manifest is already frozen in `results/milestone10b/tc/freeze_receipt.json` (`B_confirmation` rows).
* Models train only within the confirmation pool. Inner-fit sets are about 1,480–1,580 compositions.

**Labels.** Composition medians from the measurements of each unit's permitted roles. Stage B loads confirmation-pool labels only; the design pool is not used for training.

**Per-unit pipeline definitions** (unit = repeat × fold):

* **O0-Tc:** the exact Version 1 estimator (`m10b_tc.original_estimator`, seed 20261128, 2 threads) on D0, fitted on inner fit.
* **Tuned single pipelines (P2–P4):**
  * `sample_configs(family, 40, 20261208 + outer_fold, positive=True)`. The outer-fold index 0–4 is identical across repeats, as in the Stage A seed rule.
  * Fit on inner fit; select by inner-selection composition-median MAE, ties to the lower index.
  * 4 threads, nonnegative clip.
  * D3 applies the 0.98 correlation filter to the unit's inner-fit D2 rows.
* **E1-Tc:** the mean of the unit's selected XGBoost-D2 and LightGBM-D2 predictions, clipped at 0 K.
* **U2:** a 5-fold system-grouped OOF of the attached pipeline within inner fit (seed 20261205). A LightGBM scale model (31 leaves, learning rate 0.05, 400 trees, min_child_samples 20, seed 20261128) is fitted on |OOF residual| using D2, with floor 1.0 K. The calibration score is |e| / ŝ on the unit's inner-calibration compositions, k = ⌈(n + 1) × level⌉, and the lower bound is clipped at 0 K.
* **O0-Tc-U0:** constant split conformal on the unit's inner calibration.

**Descriptor sets.** FR, D0 and D1 come from the Version 1 caches, and the D2 block from `results/milestone10b/local/tc/d2_block.npy`. All are hash-bound in the freeze receipt.

## 3. Stage B decision rules (restated from amendment §8; unchanged)

**Repeat averaging.**

* Every metric is averaged over the 3 repeats per composition.
* Inference is a paired chemical-system block bootstrap over the 672 confirmation systems.
* Shared draws, B = 2,000, seed 20261214.
* Long-format rows are weighted 1 / 3 per repeat (and, for measurement metrics, per measurement).

**Point promotion.** A candidate is promoted only if all of these hold:

* composition-median MAE minus O0-Tc ≤ −0.25 K;
* Holm-adjusted (over P1–P4) 95% upper bound < 0;
* non-inferiority, with a 95% upper bound < +5% of O0-Tc's population MAE, on:
  * measurement-weighted all;
  * Tc < 10 K;
  * Tc ≥ 77 K;
  * Cu∧O;
  * Fe∧(pnictogen|chalcogen);
  * other;
  * the farthest distance tertile.

Populations are defined by the composition-median label or by label-free properties. A population with fewer than 30 compositions per repeat is reported as not evaluable, not as passed.

**Point materiality.** Composition-median MAE at least 5% lower **and** measurement-weighted MAE at least 5% lower, each with the paired 95% interval excluding zero.

**Interval acceptance and comparison (90%).** Unchanged from amendment §8:

* coverage ≥ 0.89;
* every Tc range with at least 30 compositions covered ≥ 0.80;
* against O0-Tc-U0, coverage within 1.5 points and paired 95% width interval below 0;
* materiality as defined in §8.

**Outcome.**

* If no point finalist is promoted, O0-Tc is retained and the negative result is reported.
* An interval procedure that passes acceptance but not improvement may still be the first Tc interval procedure, reported as such.
* An interval is presented only with the point pipeline it was calibrated on.

**Integrity sequence (as in band-gap Stage B).**

1. An execution specification with code and configuration hashes, committed before the run.
2. Hash-bound checkpoints.
3. A seal of every prediction file, committed and pushed **before** scoring.
4. A frozen scorer.
5. No outcome-driven modification or repeat runs.

## 4. Stage A signals Stage B is likely to test hard

* **Smaller training sets.** Inner fit falls from about 6,300 to about 1,550 compositions. Tuned models with up to 1,600 trees may gain less over O0-Tc, which has 200 trees and depth 6, on small data.
* **Fe-based compositions** are 252 in the pool, roughly 50 per fold per repeat. Non-inferiority there will have wide intervals.
* **High Tc.** All models underpredict high Tc by more than 10 K. The ≥ 77 K non-inferiority test depends on how the finalists handle the cuprate tail.
* **D2 versus D1.** The D2 finalists are not demonstrably better than D1 (Stage A §3.1). If Stage B promotes a D2 pipeline, the simpler D1 alternative is a serving consideration, not a confirmed result.

## 5. Stage B cost estimate

* **Per unit:**
  * three searches of 40 configurations on about 1,550 compositions, which should be roughly 4× cheaper than Stage A's 3.5 min per search on 6,300;
  * O0-Tc;
  * three OOF sets plus scale models for I1, I2 and the descriptive procedures.
* **Total:** 15 units on 2 workers, an estimated 1–2 h. Stage B budget proposed: **3 h wall, 1 GiB**.

## 6. Not frozen here

* Serving construction and application integration. Even if Stage B promotes a candidate, replacing the Version 1 Tc model needs separate authorisation.
* Any secondary Tc evaluation (for example, a family holdout). The Tc protocol specifies none, and none is proposed.

## 7. Code and configuration hashes (SHA-256) at freeze

| File | SHA-256 |
|---|---|
| `configs/m10b_tc.json` | `352f3f2527a8535599b456b68cbbcceb0f5fdd07aa1f6de23a3e2b82afa69fea` |
| `research/M10B_TC_PROTOCOL_AMENDMENT.md` | `7907c1cdc67b798c2a1ad33e6b658c8465d9a4318b6cf8c0a9a9606a336d768d` |
| `src/bandgap_atlas/m10b_tc.py` | `76b61adad1bb584d25ce77d33219f6b38fe6a1e167da1cad3ff5e4a0cf83a9d5` |
| `src/bandgap_atlas/m10b_stage_a.py` | `c29331c11cb13180415272de2bf9b24b011b06b032d41fe7d9f87aa0a820e7db` |
| `src/bandgap_atlas/m10b_protocol.py` | `0fd242b2483b9ca5a1d3310bb555d21fc6570f338405a485de13deec8554fef0` |
| `src/bandgap_atlas/m10b_stage_b.py` | `4b59fcaccdc9cc3ce51e96abbac25134f3250a10a11c2c3755434dd599dd0cb0` |
| `scripts/m10b_tc_freeze.py` | `76a354acedd0af8506ee389e148e1b11e68130e105a31bf4f14f7dff9c027cb1` |
| `scripts/m10b_tc_stage_a.py` | `d023a4836c344c7d6a9db8bb25920aab38c63313f39da506413e95f1586f1684` |
| `scripts/m10b_tc_stage_a_report.py` | `76810bc97979ee70aa8fc662ccf82111e8721e5393ef72ce0379c38ebc995aa0` |
| `results/milestone10b/tc/freeze_receipt.json` | `6a099920dc6b87669d07b130fff73a742af8f87546b3c615f2ac258cc368bd03` |
| `results/milestone10b/tc/stage_a/gate_decision.json` | `abccd443fa0aea6ec0cc8aa9a791ec60388399eca43666777beef12c0b39843e` |
| `results/milestone10b/tc/stage_a/selection.json` | `e907529a78415e8df6f9d2c9935b70f5a16d292aea1063b0daf3d0702a490134` |
| `results/milestone10b/tc/stage_a/pilot.json` | `6748c2d3e5d7cdb6d092f569d35f86e9c649583244cc8032a15bc3dd3afb00b8` |
