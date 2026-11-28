# BandGapAtlas

**Chemistry-Aware Machine Learning for Reliable Materials Property Prediction and Discovery**

Can chemical knowledge improve the accuracy, generalisability and reliability of ML-guided materials discovery using reported experimental band-gap data? The project connects composition–property understanding, generalisation, chemical analogy and uncertainty-aware discovery. Applications follow the evidence.

**Status: Milestone 2 — development baselines complete; independent scientific review required before Milestone 3.** This is AI-assisted research software, not a peer-reviewed study. No final test evaluation, analogue correction, conformal calibration or retrospective screening has been run.

## Actual development findings

On custom development partitions, XGBoost with 126 permitted Magpie descriptors gives record MAE **0.503 eV** (random-composition development, 587 records) and **0.490 eV** (system-grouped development, 569 records). These outcomes were used in model selection and are exploratory. Different development populations prevent attributing their difference solely to chemistry shift. The random development set already contains **413/586 compositions with unseen chemical systems**.

Positive-gap MAE is higher than zero-gap MAE: **0.645 versus 0.365 eV** in random development and **0.606 versus 0.392 eV** in grouped development for this baseline. Ridge has a major extrapolation failure under random development, especially with the combined representation; it is retained and investigated, not hidden. Chemical descriptors help the stronger nonlinear baselines relative to elemental fractions in these experiments; combining representations is not universally better. There is no demonstrated analogue-assisted gain or discovery claim.

The [Milestone 2 checkpoint](research/MILESTONE_2_CHECKPOINT.md) contains full tables, conflict sensitivity, limitations, timings and validation evidence. See the [protocol](research/protocol.md), [learning notes](research/MILESTONE_2_LEARNING.md), [decisions](research/DECISIONS.md) and [literature synthesis](research/literature_review.md).

![Development representation comparison](results/baselines/figures/E_representation_comparison.png)

## Dataset and evaluation safeguards

The official Matbench v0.1 experimental-gap file has **4,604 records**, **4,601 canonical compositions**, **81 elements** and **3,705 chemical systems**. Its compressed bytes match installed Matminer metadata. Retain all 2,450 zero labels and three conflicting equivalent-composition groups. Composition alone does not specify structure, phase, dimensionality or measurement conditions. Labels are reported dataset values, not independently verified ground truth.

All equivalent compositions stay together. The approved evaluation amendment reserves the original chemical-system fold-0 calibration/test roles as a **common lockbox**; random and grouped development splits use only the remaining pool. Original five-fold manifests remain descriptive. The model-selection function receives train/development rows only and rejects protected IDs. Test/calibration target distributions were previously inspected descriptively; no predictive outcomes from these roles are computed here. Development comparisons are not official Matbench benchmark scores.

Features: fixed 118-element atomic fractions; full 132-feature Magpie cache; model input **Magpie-safe (126)** excludes six target-adjacent elemental `GSbandgap` statistics; combined input is **244**. All label-independent descriptors are cached locally in source-row order. Training-only imputation/scaling and identical small search grids support five baselines: median, Ridge, random forest, XGBoost and conventional nearest neighbours. The latter is distinct from a future strict substitution analogue model.

Primary fits retain each measurement. Record and composition-balanced evaluation are separate; the latter gives every canonical composition equal total weight. Conflict sensitivity refits after excluding all three groups with fixed selected parameters. Future screening counts unique compositions and treats disagreements about window membership as ambiguous. Windows remain operational criteria: inclusive 0.8–2.5 eV, 1–2 eV and 0.5–3 eV. A gap alone cannot establish suitability for an application.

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

After review, priorities are a training-only stability amendment, controlled descriptor ablations, strict analogue/fallback comparisons and grouped OOF residual correction where justified. Element holdouts O/S/Se/Cu/Ga are selected in advance but not executed. Conformal uncertainty and unique-composition retrospective screening, including a direct classifier, remain later work. Stop here before Milestone 3.

## Sources, rights and contribution boundary

Data: [Zhuo, Mansouri Tehrani & Brgoch (2018)](https://doi.org/10.1021/acs.jpclett.8b00124), curated for [Dunn et al.'s Matbench (2020)](https://doi.org/10.1038/s41524-020-00406-3), retrieved through [Matminer](https://doi.org/10.1016/j.commatsci.2018.05.018). [Chen & Ye (2026)](https://doi.org/10.1016/j.commatsci.2026.115027) establishes closely related chemistry-shift evaluation; [Borg et al. (2023)](https://doi.org/10.1039/D2DD00113F) evaluates materials-discovery performance. These baselines are replication/extension. Strict analogy is a potential empirical contribution, with novelty unestablished. Exact attribution/access limits are in the verified bibliography and literature review.

Original code/documentation use the [MIT licence](LICENSE). Dataset-specific redistribution rights remain unresolved; this software licence grants no rights to upstream data. Raw records, record-level derivatives and model files are excluded even from the authorised private GitHub push. Shared plots use aggregate bins (at least five records); metrics suppress errors for groups below ten records. No public release is authorised.

Codex implemented the pipeline and drafted research explanations under the researcher's specification. Independent researcher review is required; no institutional supervision, affiliation endorsement or independently validated new-material discovery is claimed.
