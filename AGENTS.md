# BandGapAtlas research instructions

## Scope and milestones
- Working title: BandGapAtlas: Chemistry-Aware Machine Learning for Reliable Materials Property Prediction and Discovery.
- Investigate chemistry, generalisability, chemical analogy and uncertainty using reported experimental band gaps; let evidence determine applications.
- Current scope: Milestones 1–7 reviewed and approved; implement Milestone 8A only: one Anisometric local React/TypeScript design prototype under apps/anisometric, explicit synthetic fixtures, separate verified aggregate research evidence, provisional light/dark/accent studies and design documentation. Preserve all frozen scientific source, engine, schemas, models, results, protocols and checkpoints. No retraining, new dataset, scientific calculations in JavaScript, production API, external candidates, public release or automatic M8B progression. Stop for researcher design review.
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
- No paid services, global installs, public publication or destructive changes without authorisation. The Milestone 2–8A requests authorise a validated local commit and push of code, documentation and permitted aggregate outputs to the existing private origin; raw/record-level derivatives remain excluded. Do not invent a Git identity.
