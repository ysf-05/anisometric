# BandGapAtlas

**Chemistry-aware machine learning for reliable screening of semiconductor compositions.**

How reliably can composition-only models predict reported experimental band gaps outside familiar chemical systems, and can measured chemical analogues improve screening under limited experimental budgets?

**Status: Milestone 1 — foundation and dataset audit. No predictive models have been fitted.** The research protocol awaits researcher review before Milestone 2. This is an AI-assisted research software project, not a peer-reviewed study.

The technological motivation is emerging semiconductor channel materials. The primary 0.8–2.5 eV window is an operational filter, not an industrial transistor specification. Composition alone cannot distinguish phases or bulk/monolayer forms, and a band gap does not establish transport, stability or manufacturing suitability.

## Verified initial findings

The official Matbench v0.1 experimental-gap download contains **4,604 records**, **81 elements** and **3,705 chemical systems**. Its compressed bytes match Matminer's published SHA-256. The audit finds **4,601 distinct scale-invariant compositions**, including **three equivalent-composition conflict groups** that require grouped handling.

- Reported zeros: **2,450 (53.21%)**, retained without assigning an experimental metallicity diagnosis.
- Primary screening window: **1,099 records (23.87%)**; narrow 1.0–2.0 eV: **655**; broad 0.5–3.0 eV: **1,461**.
- Strict same-group, single-element substitutions: **1,289 unordered pairs**, **1,518 distinct compositions**, **524 graph components**. These are not independent pair observations.
- About **20–24%** of prospective test compositions have a strict analogue in the training role; predictive benefit remains untested.
- Named binary families are sparse: **12 III–V** and **3 II–VI** records under the explicit composition definitions. Family-wide inference needs restraint.

See the [Milestone 1 checkpoint](research/MILESTONE_1_CHECKPOINT.md), [provenance audit](research/provenance.md), [protocol](research/protocol.md) and [literature review](research/literature_review.md). Numerical summaries are generated in `results/audits/`; row-level derivatives remain local.

![Audited dataset and chemical coverage](results/figures/01_dataset_coverage.png)

![Strict substitution feasibility](results/figures/02_substitution_feasibility.png)

## Installation and reproduction

Tested on Apple Silicon macOS with **CPython 3.11.17**. Use Python 3.11 and `uv`; do not use the system's default Python 3.15 for this environment. Dependencies are local to `.venv` and exact versions are in `requirements.lock`. XGBoost is deferred to the modelling milestone; its runtime has not been tested here.

```bash
make setup       # local environment and editable package; uv required
make reproduce   # official retrieval/checksum, complete audit, splits and figures
make test        # integrity/unit/integration tests; saves a JUnit report
make lint        # static checks
make smoke       # first 200 official rows, separate outputs; no scientific inference
make figures     # regenerate figures from saved complete audit
```

The first download requires internet access. Thereafter `make audit`, `make smoke` and tests use the cached verified file. For an environment without `uv`, create a Python 3.11 virtual environment and use its pip to install `-r requirements.lock`, then `pip install --no-deps --no-build-isolation -e .`. Cross-platform compatibility has not been tested. Tests that require the official audit skip explicitly if it has not been generated.

There are no benchmark, model-training, screening or application commands in this milestone. Later work will add the median/Ridge/forest/XGBoost/neighbour baselines, chemistry-aware validation, descriptor ablations, analogue benchmarks, conformal intervals and fixed-budget screening only after protocol review.

## Method and safeguards

Canonical identities use Pymatgen-parsed rational atomic fractions, preserving equivalent formula-unit multiples. Original row IDs and labels remain traceable. All equivalent compositions are grouped across training/development/calibration/test; system-held-out roles group entire element sets. Saved prospective folds are custom feasibility splits, not official Matbench leaderboard results. Preprocessing and model-selection boundaries will be enforced inside these roles.

Substitution matching uses formulas only: replace one non-f-block element by another in the same group, preserving all shared fractions and the replaced fraction. Matches do not establish shared structures or causal band-gap changes. Conformal guarantees, when implemented, will require exchangeability and will be stress-tested under chemistry shift.

[Chen & Ye (2026)](https://doi.org/10.1016/j.commatsci.2026.115027) already studies closely related chemistry-shift controls and uncertainty on this exact dataset. [Borg et al. (2023)](https://doi.org/10.1039/D2DD00113F) studies discovery performance using it. BandGapAtlas therefore frames those parts as replication and extension, with a planned analogue-focused empirical comparison. No methodological novelty is claimed.

## Repository map

- `src/bandgap_atlas/`: retrieval, chemistry, audit, substitutions, prospective splits and figures.
- `configs/audit.json`: seed, windows, roles and audit criteria.
- `tests/`: identity, invalid values, pair eligibility, split leakage, deterministic results and output checksums.
- `data/`: provenance guide; ignored immutable raw and regenerable processed records.
- `results/audits/`, `results/splits/`, `results/manifests/`: computed statistics, local row manifests and reproducibility evidence.
- `results/figures/`: 300-dpi PNG plus vector PDF/SVG.
- `research/`: protocol, verified bibliography, decisions, limitations and learning notes.

## Data, attribution and licensing

Data originate from [Zhuo, Mansouri Tehrani & Brgoch (2018)](https://doi.org/10.1021/acs.jpclett.8b00124), curated for [Dunn et al.'s Matbench (2020)](https://doi.org/10.1038/s41524-020-00406-3), accessed through [Matminer](https://doi.org/10.1016/j.commatsci.2018.05.018). Full verified references are in [references.bib](research/references.bib). Cite these upstream sources when using the data, alongside the exact BandGapAtlas code revision and dataset checksum for reproduction. A software-release citation file will follow when author identity and a release are established.

Original BandGapAtlas code/documentation use the [MIT licence](LICENSE). Dataset-specific redistribution terms remain unresolved; raw records and record-level derivatives are excluded from Git. The project's licence does not grant rights to upstream data. No public repository, remote push or external publication has been performed.

AI assistance: Codex implemented the initial pipeline and drafted documentation under the supplied research specification. The researcher must review the protocol, interpretation and any later reported results. No affiliation, supervision or institutional endorsement is claimed by this repository.
