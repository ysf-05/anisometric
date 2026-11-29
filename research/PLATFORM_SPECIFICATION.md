# BandGapAtlas platform specification — implemented foundation

Milestone 7, 29 November 2026. The local scientific inference foundation is implemented. No production API, frontend, hosted application, account system or final application aesthetic exists. The exact approved M6 design remains in [its archive](milestone7/archive/M6_PLATFORM_SPECIFICATION.md).

The purpose is to turn user-supplied compositions and an experimental objective into traceable predictions, support diagnostics and comparable shortlists. The interface should become a polished scientific instrument, but chemistry and inference remain independent of its visual structure. Composition alone does not establish phase, stability, synthesis, toxicity, transport or device suitability.

## Actual architecture

| Layer | Implemented scope | Future boundary |
| --- | --- | --- |
| Frozen research | Unchanged source, fits, evaluation commitments and aggregate results | Consumed outcomes never become tuning data |
| Scientific engine | `inference/bandgap_engine`: formula/feature handling, native artifacts, prediction, support/analogues, intervals, ranking, CSV and projections | No fitting or protected-label access during requests |
| Application boundary | `ScientificService`, typed Python requests, versioned JSON Schema and TypeScript declarations | Future transport delegates these calculations |
| API transport | Proposed thin routes only | M8; no FastAPI server implemented |
| Interactive frontend | Functional module plan and explicit development fixtures | M8A chooses design; M8B-D implement/refine |

Operator-supplied trusted bundle configuration is separate from request fields. `make inference-bundle` packages existing artifacts locally; `make inference-demo` writes genuine ignored examples. The [contract](INFERENCE_CONTRACT.md), [demo](INFERENCE_DEMO.md) and [handoff](MILESTONE_8_HANDOFF.md) provide exact interfaces and commands.

## Functional modules, not fixed pages

**Predict:** single/batch band-gap and conditional-Tc predictions, available ensemble/error-scale diagnostics, base-compatible intervals, clear identity/support flags and provenance. Known-training queries are in-sample, with correction disabled. Unsupported outputs have explicit reasons.

**Discover:** user candidate pool, inclusive target ranges, unique-composition budgets and deterministic comparison of midpoint, corrected/pure analogue, trained-window classifier, SD penalty and seeded random strategies. The frozen penalty is midpoint distance plus 2×raw SD. Arbitrary ranges support exploratory midpoint/penalty/random comparisons; no incompatible classifier or high-Tc ranker is invented. Historical precision never becomes a guarantee for a user's pool.

**Explore:** verified periodic metadata, candidate membership/fractions, training element availability and dynamic strict substitution graphs. Graph edges preserve fractions, same group and non-f-block rules, with distance/selected-anchor metadata. No graph layout, structure or mechanism is implied. Measurement-derived analogue outputs remain restricted local references.

**Chemical Space:** new-query projection through a separate training-fitted, fixed 2-D PCA of robust-scaled permitted descriptors. Coordinates, predictions and optional diagnostics are returned, not a preselected chart. Two-dimensional proximity is not confidence. No protected outcome fits the projection, and no projection enters prediction or ranking.

**Experimental Planner:** deduplication with original row mappings, candidate comparisons, list overlap, system/element diversity, score decomposition and explicit exports. Diversity is descriptive; a new diversity-weighted score would need separate scientific evaluation. Invalid rows remain explicit rather than silently disappearing.

**Research:** professionally typeset paper/SI, application-readable actual aggregate tables and source hashes, method/capability explanations, positive and negative findings. The frontend can request evidence sections instead of manually duplicating scientific numbers.

These modules can be combined or reorganised during design review. No page layout, navigation arrangement, chart library, colour system or typography is fixed by this specification.

## Supported science and interpretation

Band-gap primary inference: frozen system-trained base, twelve members/sample SD, strict alpha=0.5 grouped-OOF correction, pure strict control/fallback, training distances/error scale, standard 80/90/95% base intervals and explicitly secondary adaptive diagnostics, three window classifiers and supported ranks. Intervals never move around corrected/ensemble points. Classifier scores, SD and error scales are not calibrated individual success probabilities.

Tc: separate median-reported-temperature base/ensemble, SD, distances, OOF temperature-error scale and display projection. No superconductivity detector, calibrated interval, correction, classifier or validated discovery ranking. Known-superconductor sampling, pressure/structure metadata limits and measurement disagreement remain visible.

Identity flags are separate: training, previously evaluated cohort, new to dataset, familiar system, unseen elements and numerical coordinate support. None certifies reliability or literature novelty. The historical band-gap parser's tiny-stoichiometry precision limitation is an explicit error rather than silent merging.

## Interaction and development readiness

Local limits are 1,000 candidates, 2,000 formula characters, nesting 20 and 2 MB CSV; measured timings and memory are in `results/milestone7/benchmarks.json`. Progressive requests can fetch base/projection or optional ensemble/analogue/network diagnostics. The first future backend should remain one bounded CPU worker; concurrency, hosting, upload privacy and web security need M8 testing. Current requests retain no candidate state unless the user explicitly exports.

Nineteen synthetic interface states are versioned separately from genuine local model examples. A fixture banner/mode must be explicit; live failures cannot fall back to invented predictions. The [design-system brief](DESIGN_SYSTEM_BRIEF.md) leaves visual direction to the researcher. M8A must agree concepts and reusable design tokens before extensive frontend implementation, followed by functional delivery, researcher-led revisions and scientific interaction/accessibility polish.

User-supplied lists remain the initial candidate source. No external catalogue, arbitrary candidate generator or database connector was acquired. Computed external properties must never be relabelled as experimental labels. Public hosting, model distribution and experimental-reference display require the [release assessment](RELEASE_READINESS.md) and explicit future approval. Stop after M7 review.
