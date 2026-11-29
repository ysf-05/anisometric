# Release readiness — Milestone 7

29 November 2026. Local inference and manuscript preparation are implemented; the repository remains private. No public model distribution, hosting, frontend, external catalogue acquisition or contact with rights holders was performed or authorised. This is an evidence inventory, not a legal opinion. The exact M6 assessment is preserved [here](milestone7/archive/M6_RELEASE_READINESS.md).

## Current shareability and unresolved decisions

| Item/use | Current evidence | Delivery / remaining question |
| --- | --- | --- |
| Original engine/code/docs | Existing MIT code licence; separately attributed dependencies | Authorised private code delivery; public release still needs explicit approval and applicable notices |
| Manuscript/SI/aggregate figures | Original traceable narrative, saved aggregate results, suppressed tiny outcome groups | Permitted private PDFs/source/aggregates; neutral author metadata and AI assistance disclosed; no submission/acceptance claim |
| Band-gap raw rows/reference identities/measurements | Matbench/Matminer attribution to Zhuo et al.; source-specific redistribution/model/service rights unresolved | Keep raw/record derivatives/experimental-reference displays restricted locally; no inferred grant from software MIT |
| UCI superconductivity package | Official UCI464 identifies CC BY 4.0; creator/DOI/source and licence legal code rechecked | Attribution/link/notices/change disclosure remain; raw/record derivatives still excluded under this delivery scope |
| Original SuperCon observations | UCI/author text identify upstream origin; per-record reference/pressure/phase absent | Source-chain permission/provenance not independently settled; do not infer certification from “public” accessibility |
| Native serving bundles | Existing frozen fits exported without predictive refit, preserved preprocessing and parity | UBJ/NPZ/reference/manifest bundle remains ignored; model distribution and hosted-use review separate from code licence |
| New query outputs | Genuine calculations on supplied formulas, cohort/support warnings | Local demonstrations stay ignored; no public experimental-anchor lookup or inherited performance guarantee |
| User candidate uploads | Transient local processing and explicit safe exports | Future hosting needs access/retention/deletion/privacy and request-isolation review; no account/cloud store now |
| External databases | None integrated or acquired | Source/API/attribution/redistribution/computed-vs-experimental review before any future connector |

The UCI entry credits Kam Hamidieh (2018), *Superconductivty Data*, DOI 10.24432/C53P47, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The bundle/registry retain source, credit and adaptations (canonicalisation, median fitting where applicable, roles/features/models/inference). Cite the paper separately. Preserve the full applicable terms; do not imply creator/institutional endorsement. This stated package licence is not a warranty resolving every upstream observation or public-service question.

Direct [ACS source access](https://doi.org/10.1021/acs.jpclett.8b00124) remains restricted; publisher-indexed abstract/supporting-information descriptions are accessible. Availability of a supporting spreadsheet is not a separate established redistribution/service grant. Its description distinguishes experimental gaps and calculated zero gaps, without assigning each curated zero's origin. No additional source dataset was downloaded. [Matbench's software MIT licence](https://github.com/materialsproject/matbench/blob/main/LICENSE) is not treated as a grant for all upstream measurements. No external inquiry was sent.

## Features, dependencies, native runtime and document tools

`results/milestone7/notice_audit.json` records actual installed versions, licence metadata and notice-file hashes. M6's broader dependency audit remains unchanged. Matminer uses a modified BSD notice; Pymatgen MIT; XGBoost Apache-2.0 metadata; scikit-learn/pandas/SciPy use BSD-family notices; NumPy has component-specific terms; Matplotlib has its actual version-specific agreement. These are inventories, not a completed redistribution notice bundle.

Magpie elemental tables are pinned by file signatures and associated package attribution. Their availability does not establish a separately reviewed table-by-table source chain. Preserve relevant Ward/Matminer attribution and packaged notices; resolve any required table/value rights before shipping a public bundle.

The exact extracted LLVM23.1.6 `LICENSE.TXT` was located and read, correcting the earlier inventory's uncertainty about local notice availability. It identifies Apache 2.0 with LLVM Exceptions; the [official versioned text](https://github.com/llvm/llvm-project/blob/llvmorg-23.1.6/LICENSE.TXT) was checked. Hash/path are in the audit. A complete native-binary component/notices review remains, and the runtime is not publicly redistributed here.

Paper tooling is isolated in `.cache/paper-venv` with `paper/requirements.lock`. ReportLab metadata identifies BSD, pypdf BSD-3-Clause, jsonschema MIT, and PyMuPDF dual AGPL3/commercial licensing. They are local document-generation/QA tools, not added scientific inference dependencies or a hosted service. No paid licence/service is used or public-service compliance inferred. Embedded Matplotlib-converted STIX fonts carry SIL OFL1.1; the actual notice is copied into manuscript source. Do not conflate these tooling/font terms with source-data rights.

## Artifacts, portability and operational readiness

The serving receipt inventories 29 native principal/member/classifier models and two numerical reference archives, together with source/feature/provenance/evidence metadata. All bundles remain excluded from Git. Native export follows the [official XGBoost model-I/O distinction](https://xgboost.readthedocs.io/en/stable/tutorials/saving_model.html): preserve trained model state separately from Python snapshots and preprocessing. Full local parity—not an assumed format guarantee—enables the converted artifacts.

Base/member/SD/scale/distance parity is exact on both complete reference populations. Strict correction and intervals differ only at floating round-off. Native classifier scores match trusted original pipelines exactly; shorter historical float32 CSV decimals require the stated value tolerance while complete ranks/selections remain exact. Original pickle artifacts, guards and all scientific outputs are unchanged.

This does not establish complete automatic M1–M6 fresh-clone reconstruction or independent-platform feature/runtime behaviour. Packaging requires existing private reference artifacts and fails when they are absent or inconsistent. New tiny-stoichiometry ambiguity is an explicit legacy-parser error, not silent identity merging. No predictive model was refitted; historical unit tests still include their small synthetic estimator checks. PCA is a separate training-only display transform.

Actual local startup/warm/component/RSS measurements are in `results/milestone7/benchmarks.json`; the checkpoint reports final values. Limits are supported locally, not HTTP latency, concurrent capacity or production web-security claims. No server/frontend exists yet. The new verifier preserves the closed historical inventories and exact archived M6 document bytes rather than editing old receipts to accept later scope.

## Viable release approaches for later review

Potential paths are code/aggregate research publication with locally reconstructed references, local-only inference, a public application using separately cleared models, restricted experimental-reference display, or hosted operation after explicit rights clearance. These are options for a later decision, not grants already obtained. Reconstructing weights does not itself settle source/model/service rights.

Before a public release: independent manuscript/authorship review; resolve source/anchor/model/service permissions; assemble dependency/font/native notices; validate supported clean-install/portable operation or state exact limits; build/test the future API and privacy/isolation controls; validate scientific claims and frontend behaviour; secure explicit publication/hosting approval. M8A starts with researcher-led design direction. M7 ends after verified private delivery.
