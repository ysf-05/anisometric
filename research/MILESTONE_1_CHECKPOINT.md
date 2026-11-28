# Milestone 1 research checkpoint — 28 November 2026

**Foundation and dataset audit complete; modelling has not started.** The complete core investigation is feasible with the scope qualifications below. Stop here for researcher review before Milestone 2. The protocol remains a review draft, and the custom splits are prospective feasibility assignments rather than formal model results.

## 1. Dataset identity and actual statistics

Official Matminer retrieval of `matbench_expt_gap`, Matbench v0.1: **4,604 rows × 2 columns**, independently counted. SHA-256 agrees with the installed official metadata:

`783e7d1461eb83b00b2f2942da4b95fda5e58a0d1ae26b581c24cf8a82ca75b2`

Source: Zhuo, Mansouri Tehrani & Brgoch (2018), DOI 10.1021/acs.jpclett.8b00124; Matbench: Dunn et al. (2020), DOI 10.1038/s41524-020-00406-3. Raw retrieval date/time, schema and index lineage are retained locally. `research/provenance.md` documents the chain; dataset-specific redistribution conditions remain unresolved.

- Valid rows: 4,604; invalid formulas, missing fields, negative gaps and nonfinite targets: **0 each**.
- Exact duplicate excess rows: 0; equivalent canonical compositions: **4,601**.
- Reported zero labels: **2,450 (53.21%)**; positive labels: **2,154**.
- All-label range: 0.00–11.70 eV; mean 0.976 eV; median 0.00 eV.
- Positive-label range: 0.02–11.70 eV; mean 2.086 eV; median 1.93 eV.

These are downloaded reported labels, not independently verified measurement ground truth.

## 2. Integrity and target review

**Three equivalent-composition conflict groups** survive upstream curation: Cu1.8S/Cu9S5 (2.30/0.00 eV), In1.5Cu0.5Se2.5/In3CuSe5 (1.24/0.60 eV), and Te0.5Se0.5/TeSe (1.00/1.58 eV). All source records remain intact. The schema cannot explain their phases, conditions or possible transcription differences. Canonical grouping keeps each pair in one role.

Six records exceed the >10 eV review trigger and are retained; see the fluoride/oxide list in `provenance.md`. A cited exploratory spot check also flags the AlAs zero label as inconsistent with conventional bulk semiconductor parameters (`target_review.md`). No target was corrected or removed. This finding strengthens the case for cautious benchmark-label language and source-level investigation before external candidate claims.

## 3. Chemical coverage

There are **81 elements** and **3,705 chemical systems**. Arity: 1,041 binaries, 2,287 ternaries and 1,276 quaternaries; no elemental or >4-element rows in this table. **3,215 systems contain only one record**. Most frequent elements: O (1090), Se (676), S (652), Te (418), Cu (390), Ga (371); these counts overlap.

Family tags are explicit composition proxies: III–V means one group-13 and one group-15 element; II–VI means Zn/Cd/Hg with O/S/Se/Te; MX2 means one Pymatgen transition metal and one S/Se/Te in a 1:2 ratio; oxygen+metal means oxygen with at least one metal, including mixed-anion cases. No confirmed structure or semiconducting character is assigned.

| family                            |   records |   zero_gap_records |   primary_window_records |
|:----------------------------------|----------:|-------------------:|-------------------------:|
| oxygen_and_metal                  |      1076 |                596 |                      106 |
| MX2_transition_metal_chalcogenide |        28 |                  2 |                       15 |
| III-V_binary                      |        12 |                  2 |                        3 |
| II-VI_binary                      |         3 |                  0 |                        2 |

III–V and II–VI are too sparse for robust family-level comparative claims. Some familiar illustrative materials are absent. All 54 size-eligible element holdouts are listed in `element_holdout_feasibility.csv`; no element-holdout models or calibrated intervals have been run.

## 4. Operational semiconductor windows

| Window | Inclusive range (eV) | Records | Fraction of all records | Fraction of positive records |
|---|---|---|---|---|
| broad | 0.5–3.0 | 1,461 | 31.73% | 67.83% |
| narrow | 1.0–2.0 | 655 | 14.23% | 30.41% |
| primary | 0.8–2.5 | 1,099 | 23.87% | 51.02% |

These are nested populations and must not be added together. The primary population supports a retrospective screening experiment. None of these ranges is a universal transistor requirement.

## 5. Matched substitution feasibility

Strict one-element, same-group substitutions with unchanged atomic fractions yield **1,289 unordered pairs**, **1,518 distinct compositions**, **1,298 systems** and **524 graph components** (largest: 18 materials). The components are not proven independent experimental units. F-block substitutions and trivial pure-element matches are excluded.

There are 1,026 positive/positive pairs, 212 zero/zero pairs and 51 mixed pairs. Median absolute reported gap change is **0.30 eV**, IQR 0.04–0.82 eV, maximum 7.50 eV. Three pairs touch ambiguous composition nodes; descriptive medians and original delta bounds are saved. Signed differences are oriented by canonical ID, not an assumed physical trend.

| Prospective regime | Test analogue coverage | Training pairs per fold | Distinct training endpoints | Minimum training pair systems | Minimum training graph components |
|---|---|---|---|---|---|
| chemical_system | 20.24%–24.05% | 311–348 | 476–519 | 419 | 190 |
| random_composition | 20.52%–22.50% | 321–369 | 485–514 | 449 | 196 |

Anchors belong to the training role only; development/calibration/test labels cannot supply anchor information. The available data support a **simple analogue baseline**. Fold support exceeds the proposed count gate for considering delta learning, but that gate was written after this descriptive audit and is not a power analysis. Residual correction and delta learning remain conditional extensions, with substitution imbalance, positive-gap support and training-only OOF design still to review. Availability does not establish predictive improvement.

## 6. Verified literature findings

Thirteen references have publisher-deposited titles, authors, dates and DOIs verified through Crossref and primary pages, with access limitations recorded in `literature_review.md`. Magpie descriptors, nearest-neighbour controls, chemical holdouts, conformal prediction and delta correction all have prior literature.

Chen & Ye (2026), DOI [10.1016/j.commatsci.2026.115027](https://doi.org/10.1016/j.commatsci.2026.115027), already combines chemistry-shift controls, Magpie/XGBoost and uncertainty evaluation on the exact dataset. Borg et al. (2023), DOI [10.1039/D2DD00113F](https://doi.org/10.1039/D2DD00113F), studies discovery performance with it. Frame these parts as replication/extension. The precise analogue comparison is a potential empirical contribution, with novelty still unestablished. Direct full-text access was restricted for some sources; no full-text conclusion is claimed from an abstract.

## 7. Environment and repository status

- CPython **3.11.17**, macOS-26.5-arm64-arm-64bit; `.venv` only. Shell-default Python 3.15 was not used.
- Matminer 0.9.3; Pymatgen 2026.10.24 / core 2026.10.31; NumPy 2.4.6; pandas 2.3.3; scikit-learn 1.9.1.
- Exact transitive versions in `requirements.lock`; setup and editable install tested. Full-dataset Magpie generation is deferred; the installed 132-feature preset passes formula-level compatibility/missingness tests. XGBoost runtime has not yet been tested.
- Local Git repository initialised on `main`, no remote, push or publication. No author name/email is configured; the local milestone commit is pending the requested identity. No invented author identity is used.
- Latest full audit duration: 3.28 seconds on the warm environment; this is an audit timing, not model training or first-install timing.

## 8. Files created

Implemented `data.py`, `chemistry.py`, `audit.py`, `analogues.py`, `splits.py`, `visualisation.py`, `cli.py`; project-specific `AGENTS.md`; pinned environment files and Makefile; `configs/audit.json`; four test files. Generated raw provenance, audited rows, coverage/family/system tables, conflicts, review flags, pairs/delta bounds, prospective role manifests and analogue availability; aggregate JSON and environment/code/output hashes. Record-level derivatives remain local/ignored by Git.

Research documents: protocol, bibliography/metadata, literature synthesis, provenance/target reviews, decisions, limitations, research log, learning notes and this checkpoint. README and original-code MIT licence created. Two scientific figures exported as 300-dpi PNG and vector PDF/SVG, with captions; layouts inspected visually. No empty future modelling/notebook/app scaffold, final paper or synthetic performance figures were created.

## 9. Executed checks and actual outcomes

- **22 tests**, 0 failures, 0 errors, 0 skipped; latest suite duration 1.61 seconds. Local JUnit report saved.
- Tests cover formula equivalence/order/multiples, distinct stoichiometry/system identity, invalid formulas/targets and retained lineage, family rules, duplicate conflicts, inclusive windows, raw-file corruption without overwrite, strict pair eligibility and endpoint restrictions, graph support, four-role separation/group integrity, fixed-seed/label-independent roles and matching, descriptor determinism/missingness, saved summary/configuration/code/output checksums.
- `make setup`, `make reproduce`, `make smoke`, `make figures`, `make lint`, `make test` completed successfully. Setup/download initially encountered sandbox network restrictions; authorised network execution completed them. A setup rerun initially rejected an existing environment; `--allow-existing` made the target idempotent and the corrected command was tested.
- Repeat complete audit: **21 derived outputs byte-identical**, including figures and split tables; changing run timestamps/durations excluded. Saved in `reproducibility.json`. This checks deterministic reproduction on this environment, not independent-machine reproduction.
- No model tuning, predictive evaluation, uncertainty calibration or screening was executed.

## 10. Decisions, limitations and proposed amendments

Decisions: preserve every raw row; group equivalent compositions; retain zeros/outliers; keep strict chemistry eligibility; use separate roles; keep raw/record-level files local; defer unearned novelty claims. Full rationale and alternatives: `DECISIONS.md`.

For review before modelling: (1) retain conflicting labels with composition-balanced evaluation and a prespecified conflict-exclusion sensitivity; (2) keep sparse families descriptive; (3) adopt the four-role allocation and freeze split/configuration hashes after review; (4) frame the contribution around replication plus analogue-focused empirical comparison; (5) describe targets as reported dataset labels, with unresolved chemical plausibility. The draft protocol defines primary MAE, hypotheses H1–H5, windows/budgets, feature/model comparisons, uncertainty/statistical methodology and extension gates.

Blockers/limits: per-record phase/measurement provenance is absent; redistribution conditions unresolved; some full texts unavailable; Git author identity pending. These do not block continued local core research after protocol review. No public release, institutional endorsement, new-material discovery or device suitability is established.

## 11. Recommended next implementation steps

After researcher review, freeze the amended protocol and role manifests. In Milestone 2, generate/cache fraction and Magpie features with a complete feature manifest; audit missingness; implement training-only preprocessing; fit median/Ridge/forest/XGBoost/neighbour baselines under fixed budgets; save row predictions and verify metrics/parity figures. Review the close prior paper's methods/code where access allows. Keep residual/delta extensions and external screening deferred.

**Feasibility assessment:** the complete-dataset generalisation, uncertainty and retrospective screening core is feasible. A strict analogue baseline is supported by measured availability. Semiconductor-family breadth and label fidelity require narrower claims; analogue correction/delta learning remain conditional. The Milestone 1 implementation stops here for review.
