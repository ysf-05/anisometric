# BandGapAtlas research instructions

## Current authorisation — M10B Stage A, 6–7 December 2026
- Stage A comparative model development, on `claude/m10b-predictive-science` from the approved M10B.1 commit `5531a09`. The researcher approved the grouped design/confirmation geometry, the frozen thresholds, project-local LightGBM/CatBoost in a separate `.venv-m10b`, Tier 1 and a bounded Tier 1b. They deferred Tier 2 neural models, TabPFN and text-trained embeddings. Their decisions are recorded in the pre-experiment amendment `research/M10B_STAGE_A_AMENDMENT.md` (`cacca83`).
- Delivered: `research/MILESTONE_10B_STAGE_A_RESULTS.md`, the prepared finalist freeze `research/M10B_STAGE_B_FREEZE.md`, code, tests, and aggregate tables, figures and receipts under `results/milestone10b/stage_a/`. Record-level predictions stay in the ignored `results/milestone10b/local/stage_a/`.
- **Stop for researcher review. Do not run Stage B, the historical anchor or the element holdout.** Do not replace serving models, update the application, website or Research section, or begin Tc. Additional datasets, multi-fidelity, structure-aware models and neural experiments are separate future decisions.

## Previous authorisation — M10B.1, 6 December 2026
- M10B.1 predictive science audit and model improvement protocol, on `claude/m10b-predictive-science` from M10A `d5e99310464a488d1097976181c6ba111534d389` (private `ysf-05/anisometric`; isolated worktree `Anisometric-m10b-predictive-science`). The original investigation and serving models are preserved as Version 1.
- Deliverables: `research/MILESTONE_10B1_SCIENTIFIC_AUDIT.md`, `research/M10B1_LITERATURE_REVIEW.md`, the frozen protocol `research/protocol_m10b.md` (v1.1) with `configs/m10b_protocol.json`, and identity-only partitions (`results/milestone10b/freeze_receipt.json`). Commit and push permitted documentation, code and aggregate evidence to this branch only. **Stop for researcher review before any comparative experiment.**
- The band gap comes first; Tc is assessed separately and runs only under a later amendment. Design uses only the original train+development pool. Calibration+test is a re-partitioned confirmation pool, not independent or external validation. Historical results (0.4757, 0.7155, 2.6483 eV; 90.66 / 83.96%) are preserved references, not optimisation targets.
- Do not replace serving models, update the application, website or Research section, or alter historical results. No data extension, Dong–Cole ground truth, computed / experimental conflation or unlinked COD attachment. No restricted or record-level data to external services. No dependency installation, main merge, PR closure or deployment without authorisation.

## Previous authorisation — M10A, 6 December 2026
- Product corrections on `claude/m10a-product-corrections` from M9C `795558f43ffa1bee5c693f5d67afc28ae7e6e4ad`: complete element colour system, working comparison journey, clearer chemical-analogue presentation, and layout corrections to Discover, Explore, Investigation and Research (formatting only). Record: `research/MILESTONE_10A_PRODUCT_CORRECTIONS.md`. Landing page preserved. No models, calibration, experiments, design overhaul, deployment, main merge or PR closure. Stop for researcher approval.

## Previous authorisation — M9C, 5 December 2026
- The researcher authorises M9C user-experience and product refinement on `claude/m9c-user-experience` from M9B baseline `9c430f690b17f24b84a777c9a5c7d2307368f512`. Record: `research/MILESTONE_9C_USER_EXPERIENCE.md`.
- Scope: formula autocomplete from a permitted local catalogue (no benchmark records, labels or membership; no per-keystroke provider requests), concise copy, redesigned Investigation hierarchy, automatic deterministic structure selection over the existing bundled/cache/COD pipeline (offline option, bounded requests, explicit refresh, exact saved selections), a lightweight guided first-use journey, four-stage Discover, workspace consistency and completion of the Anisometric rebrand in user-facing surfaces.
- Preserve the approved visual identity, frozen scientific code/models/calibration/schemas/descriptors, historical outcomes, Python services, TLS/provider policy and protected identifiers/paths. Present limitations contextually; do not conceal them or relabel ensemble SD as calibrated confidence.
- Commit/push only to the private `ysf-05/anisometric` branch `claude/m9c-user-experience`. No main merge, PR closure, public deployment, new models/experiments or external curation. Restricted artifacts, genuine outputs, projects, cache, captures and logs stay local. Stop for researcher approval.

## Previous authorisation — M9B, 5 December 2026
- Final completion and verification are recorded in `research/MILESTONE_9B_FINAL_INTEGRATION.md`; final researcher approval is the delivery boundary.
- The researcher approves the final M9A visual direction and authorises final local integration/verification on `codex/m9b-final-integration`, from functional baseline `f1d80b575df65e44dcfdb32f14b54967e72c749e` and design `50323adb74d4b0b42904e9e905ffec8d359d3b27`.
- Integrate the five production CSS files, associated documentation and presentation regressions. Verify actual live workspaces and resolve confirmed proportionate defects; preserve the approved identity. No additional major features or aesthetic redesign.
- Preserve scientific code/schemas/models/calibration/candidate rules and historical results. No synthetic fallback, fitting, external predictive evaluation or curation. M8E remains deferred in its original worktree.
- Repeat applicable regression, numerical parity and artifact integrity checks using trusted local prerequisites and isolated QA storage. Recheck COD sourcing without weakening TLS or substituting providers. Keep workload bounds and explicit manual saves.
- Commit/push validated implementation and aggregate-only receipts to the existing **private `ysf-05/anisometric` repository**, preserving previous branches. Restricted artifacts, genuine records/predictions, projects, cache, captures and logs remain local/excluded. No main merge, PR closure, deployment or release. Stop for final researcher approval after the M9B completion checkpoint.

## Scope and milestones
- Working title: BandGapAtlas: Chemistry-Aware Machine Learning for Reliable Materials Property Prediction and Discovery.
- Investigate chemistry, generalisability, chemical analogy and uncertainty using reported experimental band gaps; let evidence determine applications.
- Current scope: The researcher authorises M8D.2 materials discovery on codex/m8d2-materials-discovery from exact published M8D.1 cdb0de19beffe174ccb472e339b82d4c41e01370. Preserve previous branches/worktrees, historical receipts, all frozen scientific code/models/schemas/artifacts and genuine workflows. Add bounded attributed COD composition sourcing, independently assessed deterministic hypothetical suggestions, authoritative Python validation/deduplication/provenance, review/removal, complete-population frozen-service ranking and safe source-linked exports. Preserve structure/scientific separation and unsupported Tc/classifier boundaries. No JS chemistry, training, protected experiment regeneration, model/schema changes, silent synthetic fallback, public/cloud hosting, main merge, PR closure or M8D.3. Functional utility takes priority over cosmetic changes; Replit remains reserved for later refinement. Current authority: research/MILESTONE_8D2_INSTRUCTIONS.md, including the explicitly authorised Independent Scientific Review Amendment from published 3772c3c30e5bf5c7f16f0c6cc2e152e0e1bfdb5f. Freeze the application candidate amendment before further generator changes, verify original aggregate evidence, add identity-based discovery eligibility and explicit unrestricted research mode, preserve all existing scientific logic/quantiles/artifacts/receipts. No M8D.3 or M8E implementation/acquisition.
- Use the common fold-0 chemical-system calibration/test lockbox and the amended development regimes in configs/baselines.json. Other outer folds are descriptive only; do not pool development tuning over them.
- Essential later work: baselines, grouped generalisation, ablation, analogy, conformal uncertainty, retrospective screening, report. Extensions require scientific feasibility.

## Scientific safeguards
- Never invent data, references, metrics, timings, test outcomes or completed work. Report negative results.
- Preserve raw bytes and source row order/index. Verify SHA-256 against installed Matminer metadata. Never edit raw data in place.
- Zero is a reported label, not a confirmed metal diagnosis. Retain zeros and unusual observations; flag rather than silently filter.
- Canonical equivalent compositions must stay together in all train/development/calibration/test partitions. Entire chemical systems stay together for grouped evaluation.
- Split materials before constructing training pairs. Both endpoints must belong to training. Test/calibration labels cannot inform analogue selection, preprocessing, tuning or ranking.
- Auditing labels is descriptive exploration, not a blinded confirmatory study. Freeze protocol/splits before modelling; record amendments and exploratory departures.
- Substitution matches establish composition relationships only, not shared structure, phase, oxidation state or dimensionality.
- Conformal marginal coverage assumes exchangeability; no guarantee under intentional chemistry shift. Do not convert intervals to individual membership probabilities.
- Cite verified sources and mark access limitations. No methodological novelty claim from an initial search.

## Implementation and operations
- Use `.venv` (Python 3.11), `src/bandgap_atlas` reusable logic, configuration JSON, deterministic seeds and named CSV/JSON outputs.
- Use `make test`, `make audit`, `make smoke`, `make reproduce` as documented. Add commands only when implemented and tested.
- Keep tests focused on scientific integrity, schema, identity, splits and pair eligibility. Do not suppress errors.
- Record environment, configuration, checksums, code revision and output hashes in manifests. Derived data is regenerable; do not commit raw records or record-level derivatives before redistribution terms are resolved.
- Maintain `research/protocol.md`, `DECISIONS.md`, `RESEARCH_LOG.md`, `limitations.md` and the verified bibliography.
- No paid services, global installs, public publication or destructive changes without authorisation. The M8D.2 request authorises validated code/docs/permitted aggregate receipts and narrowly required attributed test fixtures on codex/m8d2-materials-discovery, pushed to the existing private origin. New downloaded/provider/user structures, their cache, genuine predictions, screenshots, private scientific artifacts and credentials remain local/excluded. No main merge, PR closure, public deployment/release or M8D.3. Do not invent a Git identity.
