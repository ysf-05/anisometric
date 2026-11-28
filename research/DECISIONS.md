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
