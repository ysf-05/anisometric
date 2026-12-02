# BandGapAtlas research instructions

## Scope and milestones
- Working title: BandGapAtlas: Chemistry-Aware Machine Learning for Reliable Materials Property Prediction and Discovery.
- Investigate chemistry, generalisability, chemical analogy and uncertainty using reported experimental band gaps; let evidence determine applications.
- Current scope: The researcher authorises M8C.4 Investigation integration and M8D.1 functional crystallographic infrastructure on codex/m8d-functional-development from 401d24fb225be2ae68cbaab69192a98b301d8805, integrating reviewed published refinement d27a964296a984723a3a463685f9b8dfd8379cc2. Verify presentation integration before adding dynamic functionality. Preserve original branches/worktrees, frozen scientific methods/models/schemas/evidence/artifacts and all genuine workflows/identities/interval/request semantics. Implement controlled independent COD search/retrieval, bounded safe Gemmi conversion, provenance, local/offline cache and local-only user CIF import/export. Structural selection must never change prediction or imply phase stability, measurement linkage or structure-specific inference. No JavaScript chemical canonicalisation, refitting, frozen experiment reruns, live-to-synthetic fallback, main merge, PR closure, public deployment/release or M8D.2. Functional utility takes priority over further cosmetic iteration. Current scope is research/MILESTONE_8D1_INSTRUCTIONS.md; stop for researcher review after validated private-branch delivery.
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
- No paid services, global installs, public publication or destructive changes without authorisation. The M8C.4/M8D.1 request authorises validated code/docs/permitted aggregate receipts and narrowly required attributed test fixtures on codex/m8d-functional-development, pushed to the existing private origin. New downloaded/provider/user structures, their cache, genuine predictions, screenshots, private scientific artifacts and credentials remain local/excluded. No main merge, PR closure, public deployment/release or M8D.2. Do not invent a Git identity.
