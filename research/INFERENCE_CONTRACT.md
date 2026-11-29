# Application-facing scientific inference contract — 1.0.0

Implemented in M7; no HTTP server or frontend. The original M6 proposed contract is preserved [here](milestone7/archive/M6_INFERENCE_CONTRACT.md). The machine-readable authority is `inference/schemas/v1.0.0.json` (Draft 2020-12 definitions), with generated `v1.0.0.d.ts` and typed Python requests in `bandgap_engine.schemas`. Use `ScientificService` as the future transport boundary.

## Property and artifact binding

| Property | Model version | Units / estimand | Capabilities and limits |
| --- | --- | --- | --- |
| `experimental_bandgap_eV` | `bandgap-m5-system-v1` | eV; reported experimental-gap benchmark labels, original retained-measurement fitting | Base; twelve members/mean/sample SD; strict grouped-OOF alpha 0.5 correction; pure analogue control; two training distances; OOF error scale; standard base intervals; explicitly secondary adaptive intervals; three classifiers; band-gap ranking |
| `critical_temperature_K` | `tc-m6-system-v1` | K; median reported Tc within known-superconductor sampling | Base; twelve members/mean/sample SD; two distances; OOF temperature-error scale; no detection, intervals, correction, classifier or discovery ranking |

Both provide training-fitted display PCA and structured elemental/candidate metadata. `Engine.registry()` returns feature names/order/table signature, exact runtime versions, native-model hashes, serving/research hashes, canonicalisation, preprocessing policy, ensemble configuration, calibration compatibility, training-reference identity hash, windows, capability lists, scientific scope and licensing. Private numerical training references and files stay in the hash-bound local bundle. Research and serving hashes are deliberately distinct.

Band-gap identities retain the original rational policy; supported syntax is bounded explicit positive decimal coefficients and nested parentheses/brackets. The wrapper rejects zero/negative coefficients, unknown elements, variables/charges/hydrate syntax, excessive length/nesting and tiny new distinctions lost by legacy rationalisation. Tc preserves exact decimal rational identities; descriptor resolution may still coincide. No heuristic completion or silent precision merge.

## Requests and responses

`ScientificService.predict(PredictionRequest) -> PredictionResponse` accepts `property_id`, `candidates[{formula,user_id?}]`, optional `model_version`, `requested_outputs` and `interval_level`. Allowed outputs are base, ensemble, members, error_scale, analogue, intervals, adaptive_intervals, classifiers, support, projection and network. Supported levels are 0.8/0.9/0.95; Tc returns explicit unavailability for intervals. Base remains the compatible required point even when optional fields are omitted.

Every response identifies schema/engine/model versions, `mode`, property, units, target estimand, requested outputs and provenance. Rows preserve original formula/ID/index, canonical identity, fractions/system, separate identity flags, point estimates, uncertainty/interval method/compatibility, support flags, analogue metadata, optional classifier scores/projection/network, unavailable reasons, warnings and errors. Invalid/unfeaturisable rows have null scientific values; valid rows remain aligned. The summary counts inputs, invalids, unique valid compositions and duplicates.

A nominal level belongs to a method/model-compatible interval, not a material's probability of success. Base intervals never calibrate a corrected point or ensemble mean. Raw SD reflects bootstrap-model variation; error scales are training-OOF bin medians. Adaptive intervals remain a secondary diagnostic with the historical rejection explicit. Tc inherits none of these band-gap calibration/anchor artifacts.

`ScientificService.rank(RankingRequest)` accepts band-gap candidates, range, budget, optional strategy/model version. The six strategies are `point`, `strict_corrected`, `pure_strict`, `classifier`, `ensemble_penalty`, `random`. Trained windows are inclusive 0.8–2.5, 1–2 and 0.5–3 eV. Arbitrary nonnegative ranges support exploratory point/penalty/random comparisons. Classifiers and other window-specific strategies cannot be silently substituted. Budgets are positive integers up to the batch limit; each canonical composition occupies one slot. Fixed-score/canonical ties and random seed 20261204 are preserved.

Ranking returns the full order, score/components/units, selected flags, requested/achieved unique budget, range/window and scientific status, input mappings/errors, identical-pool hash, candidate/selected diversity and provenance. The frozen penalty is abs(base-midpoint)+2×SD. Scores are priorities, not probabilities. Historical K10/20/50 results describe the original finite pool, never a new-pool precision promise.

`ScientificService.compare(ComparisonRequest)` predicts once and compares strategies on the same valid pool/budget, returning complete ranks, overlaps/Jaccard/shared identities and diversity. `project` returns query-only coordinates and prediction metadata; `network` returns versioned prediction rows with graph data; `Engine.periodic_table` returns Pymatgen element metadata and property-bound training/candidate counts. `evidence(table=None)` returns actual saved aggregate tables with source hashes, optionally a named section. No layout/colour/graph positioning is specified.

## Scientific safeguards and error semantics

Known-training predictions are explicitly in-sample. Their strict correction is disabled, with base fallback and no self residual. A normal out-of-training query without an anchor receives unchanged base correction fallback. Pure copying retains its frozen training-median fallback; its measurement-derived output is restricted local use. Dynamic matching works beyond a static dataset pair table and preserves distance/fraction/canonical anchor ties.

Structured request errors include unsupported property/version/output/level, batch/CSV limits, invalid request fields/budget/range/window and unavailable Tc screening. Row errors cover parsing, syntax, precision limits, invalid IDs and unfeaturisable descriptors. Warning codes distinguish property scope, known training, previous cohorts, unseen elements, missing features and numerical support. Distances and coordinate-range flags do not define calibrated confidence. Request errors never trigger fixture or model fallback.

Limits: 1,000 candidate rows; 2,000 characters/formula; nesting 20; 128-character IDs; 2 MB CSV. CSV accepts formula and optional user_id, preserves order/errors, rejects extra/duplicate columns and malformed quoting, and executes nothing. Exports escape spreadsheet-active text while preserving genuine numeric values. No implicit request persistence or cross-user storage exists.

Only operator configuration supplies bundle paths and independently trusted manifest digests. Request fields cannot select model files. Startup checks allowlisted native UBJ/JSON/NPZ files, hashes, runtime and feature compatibility; ordinary requests deserialize no pickle, fit no preprocessing/models and load no raw/evaluation CSV. Saved evidence is rechecked when loaded. Original pickles are read only by the separate offline allowlisted exporter. This is local-engine hardening, not production web-security certification.

## Compatibility and examples

Version 1.0.0 scientific fields are independent of the future design system. Future transports should expose these schemas directly and map `RequestError` to structured client responses. Incompatible fields/methods require a new contract/model version and appropriate validation; a refit cannot inherit the current held-out metrics. UI redesign does not change scientific values or methods.

Synthetic example envelopes under `inference/fixtures/v1/` name their exact schema definition and say `synthetic_fixture`. Genuine successful/failed batch examples, ranks and visualisation outputs are generated locally by `make inference-demo`; their hashes are in the public receipt and their records stay ignored. Exact executable Python/CLI examples are in [INFERENCE_DEMO.md](INFERENCE_DEMO.md). Full-population parity and schema validation receipts document tolerances and tested fields. Independent-platform and complete automatic clean-clone reconstruction remain unverified.
