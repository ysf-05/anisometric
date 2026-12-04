> **Current application status:** the final Anisometric M8D.3–M8D.4 functional milestone is on isolated private branch `codex/m8d4-functional-completion`. See [application launch/use](apps/anisometric/README.md), [functional checkpoint](research/MILESTONE_8D4_FUNCTIONAL_COMPLETION.md), and [Replit design handoff](apps/anisometric/REPLIT_FINAL_FUNCTIONAL_HANDOFF.md). External validation/curation remains deferred in its preserved research branch; scientific evidence and frozen models remain unchanged. No main merge or deployment is implied. Historical milestones follow.

# BandGapAtlas

**Learning Beyond Familiar Chemistry: Generalisation, Chemical Analogy and Predictive Reliability in Materials Informatics**

Can chemical knowledge improve the accuracy, generalisability and reliability of ML-guided materials discovery using reported experimental band-gap data? The project connects composition–property understanding, generalisation, chemical analogy and uncertainty-aware discovery. Applications follow the evidence.

**Status: M8D.2 adds bounded materials candidate sourcing, hypothetical suggestions and provenance-aware population review on `codex/m8d2-materials-discovery`, from published M8D.1 `cdb0de19beffe174ccb472e339b82d4c41e01370`.** Frozen scientific methods, models, schemas, artifacts and historical evidence remain unchanged. Previous branches/worktrees are preserved. No main merge, PR closure, public deployment/release or M8D.3.

## Anisometric — complete local application

Worktree: `/Users/yusufsami/Pythonprojects/BandGapAtlas-m8d2-materials-discovery`.
Application: **http://127.0.0.1:4173/**; scientific API: **http://127.0.0.1:8771**;
independent structural/candidate API: **http://127.0.0.1:8772**.
Use the preserved scientific runtime/bundle without copying or reconstructing artifacts.
Install the separate display parser into an ignored directory:

```bash
cd /Users/yusufsami/Pythonprojects/BandGapAtlas-m8d2-materials-discovery
npm --prefix apps/anisometric ci
UV_CACHE_DIR="$PWD/.cache/uv-structures" uv pip install \
  --python /Users/yusufsami/Pythonprojects/BandGapAtlas/.venv/bin/python \
  --target .cache/structural-deps --no-deps \
  -r inference/local_crystallography/requirements.lock
python3 scripts/run_anisometric.py --science-root /Users/yusufsami/Pythonprojects/BandGapAtlas \
  --api-port 8771 --structural-port 8772
```

See [launch and workflows](apps/anisometric/README.md),
[current instructions](research/MILESTONE_8D2_INSTRUCTIONS.md),
[checkpoint](research/MILESTONE_8D2_CHECKPOINT.md),
[candidate methodology/provider assessment](research/MILESTONE_8D2_METHODOLOGY.md)
and [interface ownership](apps/anisometric/REPLIT_INTERFACE.md).
Discover supports documented COD composition metadata, verified cached CIF
compositions, hypothetical same-group suggestions and existing user/CSV inputs.
Python retains source associations, canonicalises/deduplicates, applies explicit
constraints/limits, and prepares one complete reviewable population for unchanged
frozen inference/ranking. Source provenance follows Investigation, Explore and
shortlists, with separate manifests accompanying Python scientific CSV exports.
Source records are not new materials discoveries or guaranteed experimental
materials; suggestions establish no charge balance, stability, synthesis
feasibility, structural similarity or novelty. Tc discovery remains unavailable.
Independent crystallography, Research evidence and all existing scientific
qualifications persist. Explicit synthetic development modes stay separate;
no failure activates fixtures or a substitute candidate source.

## Independent review amendment to M8D.2

The [review ledger](research/INDEPENDENT_REVIEW_1.md) independently confirms the
operational318-composition predicted-window MAE0.7155eV/R²0.1886 and same-mask
fractions MAE0.7075eV; primary full-population MAE0.4757eV remains unchanged.
Operational standard-interval coverage83.96% and mean width2.6483eV are distinguished
from overall90.66%/2.0782eV and displayed as historical subgroup evidence, never
individual/conditional coverage guarantees. Default application discovery ranking
now excludes fitting/evaluated/other benchmark-known inputs using authoritative
service flags, with explicit population review and separate unrestricted research
mode. Generated suggestions receive frozen tabulated compatibility heuristics,
not oxidation-state/charge/stability certification. No scientific method/artifact,
quantile, historical result or v1.0.0 schema changed. See the
[review checkpoint](research/MILESTONE_8D2_REVIEW1_CHECKPOINT.md),
[frozen application protocol](research/M8D2_CANDIDATE_PROTOCOL_REVIEW1.md) and
[M8E feasibility assessment only](research/M8E_FEASIBILITY_REVIEW1.md).

## Milestone 7 paper and local inference

The [research paper](research/manuscript/BandGapAtlas_Research_Paper.pdf) and [supplementary information](research/manuscript/BandGapAtlas_Supplementary_Information.pdf) use audited saved evidence, eight separately prepared vector figure families and complete relevant numerical table views. Editable sources, verified references and source manifests are under [research/manuscript](research/manuscript/). The [claim audit](research/SCIENTIFIC_CLAIM_AUDIT.md) preserves primary inconclusive comparisons and scientific qualifications; the original M6 draft/plans are archived.

The independent [inference package](inference/bandgap_engine/) exports 29 existing XGBoost models to a private native bundle with preserved preprocessing, references and calibration. It accepts genuine formulas, returns explicit errors/warnings and supports band-gap analogue correction, compatible intervals, deterministic screening/comparison, safe CSV, periodic/network data and a separate display PCA. Tc is conditional median-temperature regression within known-superconductor sampling; no detector, interval, analogue correction, classifier or discovery ranker is provided.

Full prediction-only parity covers 921 band-gap and 3,033 Tc reference compositions, all enabled predictive capabilities, exact selected anchors, complete supported rankings and K10/20/50 identities. Ordinary inference loads no targets/experiment runners/pickle and fits no models. Raw data, references, serving bundles and genuine per-query examples remain local/ignored. Explicitly invented UI fixtures are separate from live inference, which has no fixture fallback.

```bash
make inference-bundle
make inference ARGS='predict --formula ZnO --formula GaAs'
make inference ARGS='predict --property critical_temperature_K --formula MgB2'
make inference ARGS='rank --formula ZnO --formula GaAs --formula TiO2 --range 0.8 2.5 --budget 2'
make inference-demo
make inference-parity
make verify-application-schema
make inference-benchmark
make manuscript
make verify-milestone7
```

See the [checkpoint](research/MILESTONE_7_CHECKPOINT.md), [demonstration guide](research/INFERENCE_DEMO.md), [contract](research/INFERENCE_CONTRACT.md), [versioned JSON Schema/TypeScript](inference/schemas/), [explicit synthetic fixtures](inference/fixtures/v1/), [M8 handoff](research/MILESTONE_8_HANDOFF.md), [learning notes](research/MILESTONE_7_LEARNING.md) and [release assessment](research/RELEASE_READINESS.md). `make paper-setup` installs only the isolated PDF toolchain. Packaging requires existing private reference artifacts; a fully automatic M1–M6 clean-clone rebuild and independent-platform operation remain unverified. No public model/service permission is inferred from the MIT code licence.

## Milestone 6 cross-property findings

The [UCI Superconductivty Data](https://doi.org/10.24432/C53P47) audit retains **21,263 measurements / 15,164 canonical compositions / 3,365 chemical systems**. All targets are positive. Repeated compositions have conflicting reported temperatures, so fitting and primary evaluation use composition medians, with a separate composition-balanced measurement estimand. This known-superconductor dataset cannot train a detector of superconductivity in arbitrary compounds.

On **3,033 protected compositions / 672 unseen systems**, fixed Magpie-safe XGBoost MAE is **9.5315 K**, versus **9.3173 K** for fractions: the band-gap descriptor advantage does not replicate. Both distance indicators again correlate negatively with error despite the absence of exact-zero targets; different chemistry/curation prevent attribution solely to target distribution.

At exactly half retention, ensemble-SD MAE is **4.1735 K**, versus **4.0679 K** for the training-only grouped-OOF temperature-error scale. The primary difference is **+0.1056 K (95% system interval −0.2355 to +0.6407 K)**: no demonstrated ensemble superiority. Prespecified equal retention within predicted-temperature bins favours SD by **1.1274 K (interval −1.9420 to −0.3765 K)**; this conditional result does not replace the primary endpoint. The optional Tc analogy gate failed in one fitting population's heterogeneous “other” proxy category; no correction experiment or Tc discovery ranking was run.

See the [37-section checkpoint](research/MILESTONE_6_CHECKPOINT.md), [paper-style draft](research/report_draft.md), [learning notes](research/MILESTONE_6_LEARNING.md), [frozen protocol](research/protocol_milestone6.md), [platform specification](research/PLATFORM_SPECIFICATION.md), [inference contract](research/INFERENCE_CONTRACT.md), [release-readiness assessment](research/RELEASE_READINESS.md) and [roadmap](research/ROADMAP.md). All historical band-gap source, configurations, protocols, checkpoints and scientific outputs remain unchanged.

![Cross-property selective prediction](results/superconductivity/figures/AB_cross_property_selection.png)

## Milestone 5 protected findings

On the common **921 compositions / 740 unseen chemical systems**, the primary system-trained XGBoost/Magpie-safe MAE is **0.4757 eV**, versus elemental fractions **0.6081 eV**. Strict analogue correction lowers eligible MAE **0.4876→0.4221 eV** (13.43%); system and graph sensitivity intervals exclude zero. Only **203/921** queries are eligible, limiting the full-pool gain to **3.03%**. Pure analogue copying and ensemble-mean point prediction are worse than conventional ML.

Ensemble dispersion ranks errors better than global chemical distance, but **does not beat predicted gap alone on the primary full-pool half-retention comparison** (MAE 0.1929 versus 0.1905 eV; contrast interval spans zero). Within the prespecified operational predicted-gap window it is more informative (half-retention MAE **0.4069 versus 0.7755 eV**); bin-stratified controls support additional ordering. Target-mixture effects matter: predicted-gap rejection disproportionately keeps easy reported-zero labels.

Frozen primary-window screening finds **18/20 hits** with the ensemble penalty, **13/20** with midpoint ranking and **17/20** with direct classification. Exact random expectation is **5.23 hits**, enrichment is **3.44×**, and the uncertainty shortlist spans fewer systems (16 versus 19/20). The one-hit classifier advantage does not establish superiority on independent pools. Standard nominal-90% intervals cover **90.66%** with **2.0782-eV** mean width; operational-window coverage is lower. The separately frozen adaptive diagnostic is secondary and does not reverse its M4 rejection.

The random-development workflow is secondary on the **same** protected outcomes, not independent replication or a complete random-versus-grouped outer benchmark. This is protected held-out evaluation after earlier descriptive inspection, not prospective validation. See the [34-section M5 checkpoint](research/MILESTONE_5_CHECKPOINT.md), [learning notes](research/MILESTONE_5_LEARNING.md), [pretest protocol](research/protocol_milestone5.md), [method freeze](results/milestone5/method_freeze.json), [prediction commitment](results/milestone5/prediction_commitment.json) and [reproduction receipt](results/milestone5/reproducibility.json).

![Protected fixed-budget discovery](results/milestone5/figures/W_fixed_budget_discovery.png)

## Historical Milestone 4 development findings

Strict-analogue OOF residual correction lowers eligible composition-balanced MAE from **0.4415 to 0.4099 eV** (random) and **0.4281 to 0.3922 eV** (grouped), using selected strengths 0.25/0.5. Full-pool gains are only **1.35%/1.58%** because strict coverage is about 21%. **Paired system and graph intervals include zero:** these selected-development gains are inconclusive. Pure strict analogues beat metric-matched generic single neighbours, but neither beats conventional XGBoost. Generic residual correction selects α=0 in both workflows.

Ensemble dispersion ranks base-model errors much better than chemical distance: Spearman **0.766/0.785**, versus nearest-fraction distance **−0.200/−0.282**. Retaining the lowest-dispersion half gives MAE **0.121/0.135 eV**. Predicted gap alone is a strong simpler control; within-bin diagnostics show additional ensemble ordering. Ensemble mean point MAE nevertheless worsens. Adaptive intervals are narrower, but both candidates fail the predeclared acceptance rule; **constant-width conformal remains selected**. Delta learning is deferred because fixed OOF fitting populations fail pair-support gates.

See the [Milestone 4 checkpoint](research/MILESTONE_4_CHECKPOINT.md), [learning notes](research/MILESTONE_4_LEARNING.md), [supplementary protocol](research/protocol_milestone4.md) and [frozen method specification](results/milestone4/final_method_freeze.json). All comparisons are exploratory development evidence. Reserved calibration uses 754 records / 753 unique compositions only to construct quantiles after the method freeze; it supplies no independent coverage result.

![Uncertainty risk–coverage comparison](results/milestone4/figures/P_risk_coverage.png)

## Historical Milestone 3 development findings

On **174 identical development records (173 compositions / 136 systems)**, removing same-system training support increases XGBoost/Magpie-safe MAE from **0.425 to 0.522 eV**, a **0.097 eV** increase (95% paired system-block interval **0.033–0.164 eV**). Three composition-count-matched controls preserving that support give **0.425–0.442 eV**. Remaining training-distribution differences limit causal interpretation.

Removing electronic descriptors raises grouped-development MAE by **0.0315 eV**; periodic removal adds **0.0219 eV**. Most individual ablation intervals overlap zero. Magpie has lower absent-element MAE than fractions in **nine of ten** workflow/element comparisons, with a copper exception and substantial oxygen failures. Absolute accuracy and exclusion penalties are reported separately.

**All six chemical-distance indicators have negative overall distance–error correlations in both workflows.** Keeping the closest half worsens risk for every measure. Target-mixture diagnostics help explain the association, but these distances are not validated reliability gates. The preserved Ridge failure (MAE **9.578 eV**, maximum error **5,202 eV**) becomes numerically stable under one documented training-only scale-floor sensitivity (MAE **0.716 eV**).

See the [Milestone 3 checkpoint](research/MILESTONE_3_CHECKPOINT.md), [supplementary protocol](research/protocol_milestone3.md), [learning notes](research/MILESTONE_3_LEARNING.md), [post-result analysis notes](research/milestone3_analysis_notes.md) and [future analogy design](research/MILESTONE_4_ANALOGY_DESIGN.md). **These were exploratory development results; protected predictive outcomes were untouched at M3. M5 reports their subsequent fixed evaluation above.**

![Controlled chemical-system familiarity](results/milestone3/figures/G_controlled_generalisation.png)

## Historical Milestone 2 development findings

On custom development partitions, XGBoost with 126 permitted Magpie descriptors gives record MAE **0.503 eV** (random-composition development, 587 records) and **0.490 eV** (system-grouped development, 569 records). These outcomes were used in model selection and are exploratory. Different development populations prevent attributing their difference solely to chemistry shift. The random development set already contains **413/586 compositions with unseen chemical systems**.

Positive-gap MAE is higher than zero-gap MAE: **0.645 versus 0.365 eV** in random development and **0.606 versus 0.392 eV** in grouped development for this baseline. Ridge has a major extrapolation failure under random development, especially with the combined representation; it is retained and investigated, not hidden. Chemical descriptors help the stronger nonlinear baselines relative to elemental fractions in these experiments; combining representations is not universally better. There is no demonstrated analogue-assisted gain or discovery claim.

The [Milestone 2 checkpoint](research/MILESTONE_2_CHECKPOINT.md) contains full tables, conflict sensitivity, limitations, timings and validation evidence. See the [protocol](research/protocol.md), [learning notes](research/MILESTONE_2_LEARNING.md), [decisions](research/DECISIONS.md) and [literature synthesis](research/literature_review.md).

![Development representation comparison](results/baselines/figures/E_representation_comparison.png)

## Dataset and evaluation safeguards

The official Matbench v0.1 experimental-gap file has **4,604 records**, **4,601 canonical compositions**, **81 elements** and **3,705 chemical systems**. Its compressed bytes match installed Matminer metadata. Retain all 2,450 zero labels and three conflicting equivalent-composition groups. Composition alone does not specify structure, phase, dimensionality or measurement conditions. Labels are reported dataset values, not independently verified ground truth.

All equivalent compositions stay together. The approved evaluation amendment reserves the original chemical-system fold-0 calibration/test roles as a **common lockbox**; random and grouped development splits use only the remaining pool. Original five-fold manifests remain descriptive. The model-selection function receives train/development rows only and rejects protected IDs. Test/calibration target distributions were previously inspected descriptively. M4 constructed reserved calibration quantiles; M5 evaluates fixed protected predictions only after method and ranking commitment. Development comparisons are not official Matbench benchmark scores.

Features: fixed 118-element atomic fractions; full 132-feature Magpie cache; model input **Magpie-safe (126)** excludes six target-adjacent elemental `GSbandgap` statistics; combined input is **244**. All label-independent descriptors are cached locally in source-row order. Training-only imputation/scaling and identical small search grids support five baselines: median, Ridge, random forest, XGBoost and conventional nearest neighbours. Conventional nearest neighbours remain distinct from the strict substitution analogue methods added in M4.

Primary fits retain each measurement. Record and composition-balanced evaluation are separate; the latter gives every canonical composition equal total weight. Conflict sensitivity refits after excluding all three groups with fixed selected parameters. M5 screening freezes unique-composition candidate identities/ranking before outcome inspection; revealed conflicting memberships give optimistic/pessimistic hit bounds without removing or replacing selected candidates. The M3 supplement supersedes historical outcome-based candidate exclusion language. Windows remain operational criteria: inclusive 0.8–2.5 eV, 1–2 eV and 0.5–3 eV. A gap alone cannot establish suitability for an application.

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

M5 preserves all M1–M4 scientific hashes and keeps restricted predictions/ranks/labels/models local. Its full fixed replay reproduced ten core CSVs, two member arrays, two scalers and all twelve aggregate tables byte-for-byte. Separate isolated preparation reproduced all 90 new fitted models against frozen bytes and original fitting IDs. This verifies the current machine/environment, not independent-platform reproducibility.

```bash
make milestone5-smoke     # unlocked development-only rehearsal; ignored outputs
make milestone5-smoke-figures
make repeat-milestone5    # isolated fixed inference/statistics replay; refuses existing replay storage
make verify-milestone5-models # isolated refit/verification; refuses existing refit storage
make verify-milestone5-mutation # full in-memory label-change check; refuses existing check storage
make restore-milestone5   # verify frozen models / restore missing M5 models after exact checks
make milestone5-figures   # regenerate aggregate R–X from the original saved outcome results
make verify-milestone5   # validate frozen evidence, saved metrics, quantiles, ranks, replay and figures
```

The original one-time sequence was `milestone5-prepare`, smoke/tests, `milestone5-pretest`, `milestone5-freeze`, `milestone5-calibrate`, `milestone5-predict`, `verify-milestone5-predictions`, then `milestone5-evaluate`. Preparation and pretest verification refuse execution after the protected commitment; the first protected prediction/outcome evidence cannot be overwritten in place. Repeated evaluation is for deterministic verification in isolated storage, never test-driven optimisation. Existing completed refits can be verified without fitting again using `scripts/restore_milestone5_local.py --source results/milestone5/local/model_reconstruction` with the Makefile environment.

Restoration requires the historical M2/M4 models and M3 local development prediction/partition artifacts. Existing isolated historical reconstruction procedures provide parts of that route, but a fully automated fresh-clone M1–M5 reconstruction has not been validated. Do not rerun historical experiments in place, replace their archived receipts, remove freezes, or bypass byte checks to force reproduction. The consumed protected test cannot become a new tuning set. Independent review must approve M6, any new dataset, external candidates, application or public release.

## Sources, rights and contribution boundary

Data: [Zhuo, Mansouri Tehrani & Brgoch (2018)](https://doi.org/10.1021/acs.jpclett.8b00124), curated for [Dunn et al.'s Matbench (2020)](https://doi.org/10.1038/s41524-020-00406-3), retrieved through [Matminer](https://doi.org/10.1016/j.commatsci.2018.05.018). [Chen & Ye (2026)](https://doi.org/10.1016/j.commatsci.2026.115027) establishes closely related chemistry-shift evaluation; [Borg et al. (2023)](https://doi.org/10.1039/D2DD00113F) evaluates materials-discovery performance. These baselines are replication/extension. Strict analogy is a potential empirical contribution, with novelty unestablished. Exact attribution/access limits are in the verified bibliography and literature review.

Original code/documentation use the [MIT licence](LICENSE). UCI464 identifies its dataset as CC BY 4.0; unresolved upstream band-gap, source-chain, fitted-model and hosted-service rights remain. This software licence grants no rights to upstream data. Raw records, record-level derivatives and model files are excluded even from the authorised private GitHub push. Shared plots use aggregate bins (at least five records); metrics suppress errors for groups below ten records. No public release is authorised.

Codex implemented the pipeline and drafted research explanations under the researcher's specification. Independent researcher review is required; no institutional supervision, affiliation endorsement or independently validated new-material discovery is claimed.

## Secondary-property reproduction and frozen evidence

The new package is isolated under `secondary/bandgap_superconductivity`; it reuses fixed parsing/features and baseline architecture without altering frozen band-gap source. The source/archive hashes and attribution are in [provenance](research/superconductivity_provenance.md). No raw data, candidate identities, fitted models or record-level derivatives are committed. Aggregate UCI results retain CC BY 4.0 attribution; unresolved upstream band-gap/model/service rights preclude assuming a public-release grant.

Implemented commands, in lifecycle order on a new experiment workspace:

```bash
make superconductivity-audit          # checksum, composition/target/measurement audit and identity-only split
make superconductivity-smoke          # small real fits and development-only rehearsal
make test                            # scientific-integrity tests; changes local JUnit output
make superconductivity-pretest        # must precede preparation/freeze
make superconductivity-prepare        # fixed baselines, grouped OOF scale and 12 bootstrap members
make verify-superconductivity-preparation
make superconductivity-freeze
make superconductivity-predict        # refuses to overwrite original commitment
make verify-superconductivity-predictions # label-blocked inference check, before original outcome evaluation
make superconductivity-evaluate       # separate guarded outcome extraction; refuses existing receipt
make repeat-superconductivity         # isolated reference inference/statistics + training-only refits
make superconductivity-figures
make audit-deployment-readiness
make verify-superconductivity         # final saved-evidence, exact-count, history and source checks
```

The original pre-reveal precision amendment is archived and disclosed. Five prediction/ranking/member/anchor/block artifacts, outcomes and eight statistics tables replay byte-for-byte with original frozen models. Training-only reconstructions reproduce checked numeric state/native XGBoost buffers; Python pickle bytes vary by reconstruction route and must never replace frozen originals. A complete automatic fresh-clone M1–M6 reconstruction and independent-platform run have **not** been validated. Commands requiring historical ignored artifacts fail closed when these are absent; preserve the private reference artifacts and follow the documented reconstruction limits rather than bypassing hashes. Byte-identical inference/statistics replay uses the original frozen artifacts; the reconstruction checks separately establish the documented numerical equivalence.
