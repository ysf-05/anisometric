# BandGapAtlas

**Learning Beyond Familiar Chemistry: Generalisation, Chemical Analogy and Predictive Reliability in Materials Informatics**

Can chemical knowledge improve the accuracy, generalisability and reliability of ML-guided materials discovery using reported experimental band-gap data? The project connects composition–property understanding, generalisation, chemical analogy and uncertainty-aware discovery. Applications follow the evidence.

**Status: Milestone 4 complete; independent scientific review required before Milestone 5.** This is AI-assisted research software, not a peer-reviewed study. Reserved calibration constructed frozen constant-scale quantiles only. No protected test prediction, empirical test coverage or retrospective screening has been run.

## Milestone 4 development findings

Strict-analogue OOF residual correction lowers eligible composition-balanced MAE from **0.4415 to 0.4099 eV** (random) and **0.4281 to 0.3922 eV** (grouped), using selected strengths 0.25/0.5. Full-pool gains are only **1.35%/1.58%** because strict coverage is about 21%. **Paired system and graph intervals include zero:** these selected-development gains are inconclusive. Pure strict analogues beat metric-matched generic single neighbours, but neither beats conventional XGBoost. Generic residual correction selects α=0 in both workflows.

Ensemble dispersion ranks base-model errors much better than chemical distance: Spearman **0.766/0.785**, versus nearest-fraction distance **−0.200/−0.282**. Retaining the lowest-dispersion half gives MAE **0.121/0.135 eV**. Predicted gap alone is a strong simpler control; within-bin diagnostics show additional ensemble ordering. Ensemble mean point MAE nevertheless worsens. Adaptive intervals are narrower, but both candidates fail the predeclared acceptance rule; **constant-width conformal remains selected**. Delta learning is deferred because fixed OOF fitting populations fail pair-support gates.

See the [Milestone 4 checkpoint](research/MILESTONE_4_CHECKPOINT.md), [learning notes](research/MILESTONE_4_LEARNING.md), [supplementary protocol](research/protocol_milestone4.md) and [frozen method specification](results/milestone4/final_method_freeze.json). All comparisons are exploratory development evidence. Reserved calibration uses 754 records / 753 unique compositions only to construct quantiles after the method freeze; it supplies no independent coverage result.

![Uncertainty risk–coverage comparison](results/milestone4/figures/P_risk_coverage.png)

## Historical Milestone 3 development findings

On **174 identical development records (173 compositions / 136 systems)**, removing same-system training support increases XGBoost/Magpie-safe MAE from **0.425 to 0.522 eV**, a **0.097 eV** increase (95% paired system-block interval **0.033–0.164 eV**). Three composition-count-matched controls preserving that support give **0.425–0.442 eV**. Remaining training-distribution differences limit causal interpretation.

Removing electronic descriptors raises grouped-development MAE by **0.0315 eV**; periodic removal adds **0.0219 eV**. Most individual ablation intervals overlap zero. Magpie has lower absent-element MAE than fractions in **nine of ten** workflow/element comparisons, with a copper exception and substantial oxygen failures. Absolute accuracy and exclusion penalties are reported separately.

**All six chemical-distance indicators have negative overall distance–error correlations in both workflows.** Keeping the closest half worsens risk for every measure. Target-mixture diagnostics help explain the association, but these distances are not validated reliability gates. The preserved Ridge failure (MAE **9.578 eV**, maximum error **5,202 eV**) becomes numerically stable under one documented training-only scale-floor sensitivity (MAE **0.716 eV**).

See the [Milestone 3 checkpoint](research/MILESTONE_3_CHECKPOINT.md), [supplementary protocol](research/protocol_milestone3.md), [learning notes](research/MILESTONE_3_LEARNING.md), [post-result analysis notes](research/milestone3_analysis_notes.md) and [future analogy design](research/MILESTONE_4_ANALOGY_DESIGN.md). **All results are exploratory development evidence; protected predictive outcomes remain untouched.**

![Controlled chemical-system familiarity](results/milestone3/figures/G_controlled_generalisation.png)

## Historical Milestone 2 development findings

On custom development partitions, XGBoost with 126 permitted Magpie descriptors gives record MAE **0.503 eV** (random-composition development, 587 records) and **0.490 eV** (system-grouped development, 569 records). These outcomes were used in model selection and are exploratory. Different development populations prevent attributing their difference solely to chemistry shift. The random development set already contains **413/586 compositions with unseen chemical systems**.

Positive-gap MAE is higher than zero-gap MAE: **0.645 versus 0.365 eV** in random development and **0.606 versus 0.392 eV** in grouped development for this baseline. Ridge has a major extrapolation failure under random development, especially with the combined representation; it is retained and investigated, not hidden. Chemical descriptors help the stronger nonlinear baselines relative to elemental fractions in these experiments; combining representations is not universally better. There is no demonstrated analogue-assisted gain or discovery claim.

The [Milestone 2 checkpoint](research/MILESTONE_2_CHECKPOINT.md) contains full tables, conflict sensitivity, limitations, timings and validation evidence. See the [protocol](research/protocol.md), [learning notes](research/MILESTONE_2_LEARNING.md), [decisions](research/DECISIONS.md) and [literature synthesis](research/literature_review.md).

![Development representation comparison](results/baselines/figures/E_representation_comparison.png)

## Dataset and evaluation safeguards

The official Matbench v0.1 experimental-gap file has **4,604 records**, **4,601 canonical compositions**, **81 elements** and **3,705 chemical systems**. Its compressed bytes match installed Matminer metadata. Retain all 2,450 zero labels and three conflicting equivalent-composition groups. Composition alone does not specify structure, phase, dimensionality or measurement conditions. Labels are reported dataset values, not independently verified ground truth.

All equivalent compositions stay together. The approved evaluation amendment reserves the original chemical-system fold-0 calibration/test roles as a **common lockbox**; random and grouped development splits use only the remaining pool. Original five-fold manifests remain descriptive. The model-selection function receives train/development rows only and rejects protected IDs. Test/calibration target distributions were previously inspected descriptively; no predictive outcomes from these roles are computed here. Development comparisons are not official Matbench benchmark scores.

Features: fixed 118-element atomic fractions; full 132-feature Magpie cache; model input **Magpie-safe (126)** excludes six target-adjacent elemental `GSbandgap` statistics; combined input is **244**. All label-independent descriptors are cached locally in source-row order. Training-only imputation/scaling and identical small search grids support five baselines: median, Ridge, random forest, XGBoost and conventional nearest neighbours. The latter is distinct from a future strict substitution analogue model.

Primary fits retain each measurement. Record and composition-balanced evaluation are separate; the latter gives every canonical composition equal total weight. Conflict sensitivity refits after excluding all three groups with fixed selected parameters. Future screening freezes unique-composition candidate identities/ranking before outcome inspection; revealed conflicting memberships give optimistic/pessimistic hit bounds without removing or replacing selected candidates. The M3 supplement supersedes historical outcome-based candidate exclusion language. Windows remain operational criteria: inclusive 0.8–2.5 eV, 1–2 eV and 0.5–3 eV. A gap alone cannot establish suitability for an application.

## Installation and reproduction

Tested locally on macOS arm64 / Python **3.11.17**, with the pre-existing `.venv` preserved. Exact Python versions are pinned in `requirements.lock`. XGBoost **3.2.0** runs with a checksum-verified LLVM OpenMP **23.1.6** runtime extracted into `.cache/openmp`, without a global installation. `make` exports its local runtime path. On other platforms the wheel needs the appropriate native runtime; cross-platform reproduction is unverified.

```bash
make setup              # local pinned Python environment and local macOS runtime
make reproduce          # checksum, audit, features, smoke, full development fits, figures, metric verification
make test               # scientific integrity tests; local JUnit report
make lint               # static checks
make audit              # complete descriptive data/split/substitution audit
make smoke              # original first-200-record audit smoke
make features           # regenerate fixed features, manifest and quality audit
make baseline-smoke     # tiny real model fits; requires feature cache
make baselines          # full development comparisons; requires audit and feature cache
make baseline-figures   # five figure families from saved verified predictions
make verify-baselines   # reproduce all local aggregate metrics from saved predictions
make reproduce-milestone3 # M3 smoke, full fixed fits, verification, supplementary analysis and figures
make milestone3-smoke   # same population/control checks with five-tree fits; ignored outputs
make milestone3         # full M3 fits; historical M2 inputs/results must already exist
make verify-milestone3  # saved-prediction metrics, hashes, lineage and historical preservation
make analyse-milestone3 # post-result target-mixture, penalty-contrast and support diagnostics
make milestone3-figures # figure families F–K from saved aggregates
make repeat-milestone3  # independent numerical rerun in an ignored output directory
```

The first retrieval needs internet. Later analysis uses cached checksum-verified raw bytes. A clean clone requires `make reproduce` to regenerate ignored inputs and record-level derivatives. `scripts/setup_openmp.py` uses Homebrew only to fetch a bottle if needed, checks its pinned hash, and extracts locally. A different future bottle is rejected rather than silently substituted. If the same approved runtime is already installed globally it remains outside this workflow. For repeated-run verification:

```bash
PYTHONPATH=src DYLD_FALLBACK_LIBRARY_PATH="$PWD/.cache/openmp/libomp/23.1.6/lib" .venv/bin/python scripts/verify_baseline_reproduction.py
PYTHONPATH=src .venv/bin/python scripts/verify_reproduction.py
```

The baseline verifier repeats fits and checks predictions within 1e-12 tolerance, selected parameters and training IDs. Timings and pickle bytes need not be identical. Frozen input hashes are checked before repeat fits; intentional protocol amendments require a separately documented experiment version. Full numerical outputs live in `results/baselines/metrics.csv`, selected grids/timings in `search_results.json`, feature definitions in `results/features/feature_manifest.json`, and five 300-dpi PNG/vector figure families in `results/baselines/figures/`.

## Repository map and next review

- `src/bandgap_atlas/`: data identity/audit, substitutions, roles, features, baselines, evaluation and plotting.
- `configs/`: audit criteria and frozen baseline experiment settings.
- `tests/`: identity, splits, eligibility, deterministic descriptors, preprocessing boundaries, protected labels, metrics and sensitivities.
- `research/`: protocol, bibliography/access notes, decisions, limitations, learning notes and milestone checkpoints.
- `results/`: permitted aggregate summaries/manifests/figures; raw, cache, roles, models and predictions remain local/ignored.

M3 ran 127 fixed-parameter fits; a complete rerun reproduced all 22,432 prediction rows exactly on this machine. Full source/configuration/partition hashes and runtime evidence are in `results/milestone3/manifest.json` and `reproducibility.json`. The M2 protocol, baseline configuration, freeze and historical aggregates remain unchanged by hash. A post-fit sharing check extended small-population suppression to every risk field; its provenance is recorded separately without replacing fitted results. The composite M3 target uses existing validated M2 inputs. Milestone 4 addresses fresh-checkout reconstruction through isolated scratch fits and exact identity checks, preserving all archived manifests:

```bash
make setup               # when the pinned environment/runtime is not already present
make reconstruct-inputs  # reconstruct ignored raw/features/roles/M2 outputs, preserving historical evidence
make restore-milestone4  # isolated M4 refit if needed; verify frozen artifact bytes before copying missing local files
make verify-milestone4   # metrics, lineage, output hashes and historical preservation
make milestone4-calibrate # optional deterministic reconstruction of reserved calibration scores under the existing freeze
```

A fresh same-machine data destination rebuilt 71 ignored inputs and historical predictions without changing archived evidence; the M4 repeat matched all 79 frozen local artifacts byte-for-byte. Reconstruction refuses changed inputs or artifacts instead of bypassing a freeze. Independent-platform reproduction remains unverified. Run isolated `make repeat-milestone4` for numerical reruns; do not overwrite the frozen M4 experiment in place. Reserved calibration replay verifies identical quantiles/provenance and never evaluates self-coverage.

During unfrozen development the implemented targets are `make milestone4-smoke`, `make milestone4`, `make verify-milestone4`, `make milestone4-figures`, then `make milestone4-freeze` and `make milestone4-calibrate` only after development selection is complete. `make repeat-milestone4` writes into ignored storage and does not use reserved labels. All M4 settings, OOF/ensemble lineage, actual timings, repeated outputs and calibration provenance are documented in its checkpoint/manifests.

After independent review, freeze Milestone 5's confirmatory evaluation and direct-classifier/screening procedures using permitted development data only. Compare point methods on identical eligible/full test populations and evaluate frozen constant-scale intervals independently. Preserve inclusive windows 0.8–2.5, 1–2 and 0.5–3 eV and unique budgets 10/20/50. Ranking precedes hidden outcomes; conflicts yield hit bounds without candidate replacement. No second dataset, protected screening or external materials discovery is authorised by M4.

## Sources, rights and contribution boundary

Data: [Zhuo, Mansouri Tehrani & Brgoch (2018)](https://doi.org/10.1021/acs.jpclett.8b00124), curated for [Dunn et al.'s Matbench (2020)](https://doi.org/10.1038/s41524-020-00406-3), retrieved through [Matminer](https://doi.org/10.1016/j.commatsci.2018.05.018). [Chen & Ye (2026)](https://doi.org/10.1016/j.commatsci.2026.115027) establishes closely related chemistry-shift evaluation; [Borg et al. (2023)](https://doi.org/10.1039/D2DD00113F) evaluates materials-discovery performance. These baselines are replication/extension. Strict analogy is a potential empirical contribution, with novelty unestablished. Exact attribution/access limits are in the verified bibliography and literature review.

Original code/documentation use the [MIT licence](LICENSE). Dataset-specific redistribution rights remain unresolved; this software licence grants no rights to upstream data. Raw records, record-level derivatives and model files are excluded even from the authorised private GitHub push. Shared plots use aggregate bins (at least five records); metrics suppress errors for groups below ten records. No public release is authorised.

Codex implemented the pipeline and drafted research explanations under the researcher's specification. Independent researcher review is required; no institutional supervision, affiliation endorsement or independently validated new-material discovery is claimed.
