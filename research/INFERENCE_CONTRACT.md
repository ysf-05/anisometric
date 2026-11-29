# Proposed property-specific inference contract

Milestone 6 design, 29 November 2026. This specifies M7 work; it is **not an implemented API or deployed prediction service**. Research experiment runners are reference implementations, not the public application interface.

## Registry requirements

Every versioned property entry must bind: property ID/display name/unit; target estimand; dataset/source/licence and raw hashes; canonicalisation/parser version; exact feature names/order/table checksums; preprocessing; trusted artifact paths/hashes; fitted training identity hash; fixed point model; optional correction/anchor provenance; ensemble members/seeds and ddof; error-scale definition; calibration method/point compatibility; evaluated screening rules/windows/budgets; scientific status/domain limits; software/runtime compatibility and required warnings. Adding a new entry requires real training/evaluation, rather than a new frontend label.

| Field | `experimental_bandgap_eV` | `critical_temperature_K` |
| --- | --- | --- |
| Display/unit | Reported experimental band gap / eV | Median reported superconducting critical temperature / K |
| Training source | Matbench `matbench_expt_gap`, source Zhuo et al. | UCI 464, Hamidieh; SuperCon-derived known-superconductor sample |
| Research version | M5 primary chemical-system workflow; bind `results/milestone5/method_freeze.json` | M6 frozen property workflow; bind `results/superconductivity/method_freeze.json` |
| Identity | Original rational-fraction band-gap parser/policy; do not change validated anchor identities silently | Exact decimal rational wrapper; no tolerance-based identity merging |
| Features | Fixed Magpie-safe 126, excluding six GSbandgap statistics; fractions 118 for support diagnostics | Same feature ordering/tables, generated independently; own training references/preprocessing |
| Principal point | Frozen single XGBoost depth 6/200 trees, nonnegative output | Fresh property-specific XGBoost, same fixed architecture; predicts composition median Tc |
| Preprocessing | Model's fitted training median imputer/indicator policy | Separate fitted training median imputer/indicator policy |
| Analogue correction | Frozen strict alpha 0.5; grouped OOF residual reference; base fallback | Unavailable when M6 gate fails; never inherit band-gap residuals/alpha |
| Ensemble | Twelve original system-bootstrap members, seeds 20261210–21, sample SD | Twelve separate Tc system-bootstrap members, same seed policy, sample SD |
| Error-scale diagnostic | Original OOF predicted-gap bins/floor, separate from SD | Training-OOF predicted-Tc quantile bins, min 50, global fallback, floor 1 K |
| Intervals | Primary standard levels 80/90/95% for **base point only**; original M4 quantiles | Unavailable; M6 has no calibration population or conformal study |
| Adaptive interval | Secondary pretest-frozen M5 diagnostic only, explicitly labelled; original M4 rejection retained | Unavailable |
| Screening | Midpoint, strict-corrected midpoint, three direct classifiers, midpoint +2×SD | None validated; no superconductivity discovery classifier/ranker |
| Evaluated windows/budgets | Inclusive 0.8–2.5,1–2,0.5–3 eV; K10/20/50, one retrospective pool | No validated Tc target windows or discovery budgets |
| Required scope warning | Composition/label/phase limitations; protected finite-pool results do not guarantee novel-query performance | Known-superconductor sampling; composition and predicted Tc do not establish superconductivity; missing pressure/structure metadata |
| Rights status | Raw/derived measurement and hosted-service/model rights unresolved | UCI CC BY 4.0 with credit/licence/change disclosure; underlying provenance/service/model review still required |

An engine version must distinguish a research reference from a later deployment refit. A refit using more labels needs a new ID, new training provenance, appropriate calibration and separate justification of performance claims. It cannot inherit the original held-out metrics merely because the algorithm name is unchanged. Test outcomes consumed in M5/M6 are never new tuning data.

## Inputs, validation and identity status

Accept chemical formula strings or a batch with user-supplied identifiers. Validate property/method/version before featurisation. Retain the original input and canonical mapping, reject unknown elements, negative/nonfinite coefficients, unsupported unspecified variables/charges/hydrate syntax, excessive length and malformed nesting without code execution or heuristic completion. M7 should deliberately test zero coefficients/alternative notations and report compatibility decisions; do not silently change a frozen property parser. Proposed initial limits: 1,000 upload rows, 2,000 characters/formula; these require measured engine tests. No new dependencies are installed in M6 for input services.

Different identity statuses must be explicit:

| Status | Interpretation |
| --- | --- |
| Training composition | In-sample point prediction; known measurements, where display permitted, are a distinct lookup |
| Previously evaluated composition | Belongs to a known development/calibration/test cohort; metrics are population summaries, not an individual guarantee |
| New to dataset, represented elements | Out-of-sample query with composition-only assumptions; not necessarily novel to the literature |
| Unseen elements/outside feature support | Diagnostic warning; models may parse but have little relevant learned support |
| Invalid/unsupported input | Structured error tied to that row; no invented prediction |

Distance zero, a close PCA projection or an eligible analogue does not certify reliability. No universal numeric distance threshold has been validated. Show distances/out-of-training-coordinate-support flags as diagnostics; distinguish them from calibrated intervals. Exact identity and approximate numerical feature resolution may differ for extremely small composition changes, which should remain distinct inputs even if floating descriptors coincide.

Self-analogue prevention is mandatory. Existing research routines reject query/training canonical overlap. For future known-training queries, the engine must either return an explicitly limited in-sample base prediction without correction, or implement/test leave-self-out anchor lookup as a newly supported inference case. It must not transfer that composition's own measured value/residual as an apparently out-of-sample correction. Batch deduplication preserves source-row mappings while giving each unique canonical candidate one budget slot.

## Proposed request and response shapes

Possible future routes (design only): `GET /v1/properties`, `POST /v1/predictions`, `POST /v1/rankings`, `GET /v1/models/{version}/provenance`. Keep the engine callable directly from Python; API transport must not contain scientific logic.

Prediction request fields: `property_id`, `model_version`, `candidates[{user_id, formula}]`, `requested_outputs`, and supported `interval_level` if available. Ranking additionally needs `target_range` or an approved objective, `strategy` and `budget`; unsupported property/strategy combinations must error instead of silently falling back to a different method.

Proposed response field types (schema, **not numerical predictions**):

```text
engine_version: string
property_id: enum
model_version: string
units: enum[eV, K]
results: list[
  user_id: string
  original_formula: string
  canonical_id: string | null
  canonicalisation_version: string
  identity_status: enum
  point: {base: number, analogue_corrected: number | null,
          ensemble_mean: number | null} | null
  uncertainty: {ensemble_sd: number | null,
                predicted_error_scale: number | null,
                interval: {lower: number, upper: number, level: number,
                           method: string, point_model_version: string} | null}
  chemical_support: {fraction_L1: number | null, robust_RMS: number | null,
                     strict_available: boolean, anchor_reference: string | null}
  provenance: {dataset_doi: string, model_hash: string, features_hash: string,
               training_identity_hash: string, configuration_hash: string}
  warnings: list[{code: string, explanation: string}]
  error: {code: string, message: string} | null
]
```

Unavailable values are null with a reason. Response metadata identifies the target estimand and scientific status, and separates known measurements from predicted outputs. Do not return a “probability of meeting the range” from raw SD, an error scale, conformal nominal level or an uncalibrated classifier score.

Ranking output: canonical candidate pool hash, score definition and units, complete deterministic rank order, selected flags, requested/achieved unique budget, window/objective, model/configuration hashes, seed where relevant, list overlap/diversity summaries and scientific-status warning. Preserve identical pools across comparisons. Arbitrary exploratory windows cannot use a classifier trained for another window or inherit historical precision. No outcome-dependent replacement/removal, and no ranking using hidden actual targets.

## Artifact and runtime compatibility

Load only allowlisted trusted files whose hashes match the approved registry. Never accept user-uploaded pickle/model files. Verify feature names/order, Magpie table hashes, property units, model/calibration compatibility and supported software environment at startup. Fail closed on mismatch; a wrong interval/reference bundle must not be silently accepted. Do not refit preprocessing, error bins, PCA, anchors or models during ordinary requests.

For the band-gap reference, a future package needs the primary base model, twelve members, three classifiers for window modes, training-only canonical/formula/reference features, OOF anchor residuals/median values where licensed, frozen scales, quantiles and provenance. Research KNN/ablation/element-control fits need not be shipped for the MVP. For Tc, base/twelve members/own distance references/error-scale model are relevant; OOF and dummy/fraction/KNN fits remain audit controls, and no analogue/interval/classifier artifacts should be invented.

The [deployment audit](../results/superconductivity/deployment_audit.json) reports actual existing file sizes and local measurements. Exact artifact availability is distinct from an implemented portable engine. M7 must test cold/warm load, single and bounded-batch inference, memory, deterministic ties, invalid rows, self-analogue protection, known-training warnings, supported interval arithmetic, request isolation and no training/data mutation. Independent-platform/fresh-complete-clone reconstruction limitations must be resolved or stated before release. M6 performs research integrity checks only, not production application tests.

## Rights and release requirements

Use the [release-readiness matrix](RELEASE_READINESS.md) before distributing bundles, displaying experimental anchors or running a public prediction service. Original code's MIT licence does not license source measurements. Dataset attribution, derivative disclosures, dependency notices and source-specific hosting/model questions remain separate. User-supplied lists require privacy/retention terms and safe exports in a future hosted implementation. Local execution is the first target; no public API/frontend/cloud deployment is authorised in M6.
