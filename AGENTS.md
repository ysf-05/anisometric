# BandGapAtlas research instructions

## Scope and milestones
- Working title: BandGapAtlas: Chemistry-Aware Machine Learning for Reliable Materials Property Prediction and Discovery.
- Investigate chemistry, generalisability, chemical analogy and uncertainty using reported experimental band gaps; let evidence determine applications.
- Current scope: The researcher explicitly authorises M8E.1B.0 researcher-led curation workflow only on research/m8e1-external-validation from completed M8E.1A delivery 277f5ccd743503920153545da2f5d63847386996. Preserve all scientific/application source, artifacts, historical experiments, feasibility decisions and the original seeded100-record pilot. Prepare a lightweight local first20 review interface, permitted bounded evidence assistance, explicit human adjudication, persistence/audit/time/progress and documentation/tests. No confirmations on the researcher's behalf, full-cohort construction, external predictions/evaluation, fit, recalibration, scientific conclusion changes, main merge, PR closure or deployment. The attached latest M8E.1B.0 researcher request supersedes earlier operational stop boundaries only for this curation scope; all scientific safeguards remain.
- Current curation operations: `research/MILESTONE_8E1B0_CURATION_WORKFLOW.md` and `research/RESEARCHER_CURATION_GUIDE.md`. Stop with the first20 workflow ready for genuine researcher verification.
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
- No paid services, global installs, public publication or destructive changes without authorisation. The M8E.1B.0 request authorises validated curation code/documentation/tests and aggregate-only progress/integrity evidence pushed to the existing private origin on research/m8e1-external-validation; all acquired records, extracts, local researcher tables and restricted identity references remain excluded. New downloaded/provider/user structures, their cache, genuine predictions, screenshots, private scientific artifacts and credentials remain local/excluded. No main merge, PR closure, public deployment/release or M8D.3. Do not invent a Git identity.
