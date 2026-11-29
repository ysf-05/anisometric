# Milestone 8 handoff — design-led application development

M7 delivers a local scientific foundation and manuscript, not a frontend or production API. Begin M8A with the researcher: visual references, distinct concepts, information architecture and scientific interaction prototypes, then approval of a concrete direction before extensive implementation. No final application palette, font, theme or page layout has been chosen. The paper's academic styling is separate.

## Actual architecture and entry points

The scientific reference implementations under `src/bandgap_atlas` and `secondary/bandgap_superconductivity` remain frozen. `inference/bandgap_engine` is the independent inference layer: schemas/errors; bounded formulas and fixed features; allowlisted native artifacts; prediction/uncertainty; support and dynamic analogues; ranking/comparison; visualisation data; CSV; typed service; CLI. `ScientificService` is the application boundary. A future API supplies transport/limits/serialization, not duplicated chemistry or model logic. Frontend changes can reorganise every view without changing these calculations.

Local setup and verification:

```bash
make setup
make inference-bundle
make inference ARGS='registry'
make inference ARGS='predict --formula ZnO --formula GaAs'
make inference ARGS='predict --property critical_temperature_K --formula MgB2'
make inference ARGS='rank --formula ZnO --formula GaAs --formula TiO2 --range 0.8 2.5 --budget 2'
make inference ARGS='compare --formula ZnO --formula GaAs --formula TiO2 --budget 2'
make inference-demo
make inference-parity
make verify-application-schema
```

Setup preserves pinned scientific dependencies and installs locally. Bundle packaging requires existing privately preserved research artifacts; a completely automatic clean-clone reconstruction of all M1–M6 models/inputs is not verified. Native conversion is not a predictor refit. Do not bypass a missing/changed reference or weaken a checksum. Operator configuration supplies the local bundle directory and independently trusted digest; user request bodies cannot choose model paths.

Python invocation:

```python
from bandgap_engine.__main__ import local_engine
from bandgap_engine.service import ScientificService

service = ScientificService(local_engine())
result = service.predict({
    'property_id': 'experimental_bandgap_eV',
    'model_version': 'bandgap-m5-system-v1',
    'candidates': [{'user_id': 'a', 'formula': 'ZnO'}],
    'requested_outputs': ['base', 'ensemble', 'analogue', 'intervals', 'support'],
    'interval_level': 0.9,
})
```

For a separately configured installation, construct `Engine(bundle_directory, expected_manifest_sha256=trusted_digest)` directly. Normal requests must never call experiment runners, reconstruction, fitting or model export. `local_engine()` is a checkout-oriented operator helper, not a user-controlled file upload.

## Property registry and capability boundaries

`experimental_bandgap_eV` / `bandgap-m5-system-v1`: frozen primary single-model point, twelve members/mean/sample SD, strict alpha=0.5 training-OOF correction, pure strict control/fallback, two distances, OOF predicted-gap scale, standard base intervals at 80/90/95%, explicitly secondary adaptive diagnostic, three trained window classifiers and supported band-gap ranks.

`critical_temperature_K` / `tc-m6-system-v1`: composition-median reported Tc under known-superconductor sampling, twelve-member diagnostics, own training distances/error scale and display PCA. No superconductivity detection, calibrated Tc interval, Tc analogue correction/classifier or validated high-Tc discovery ranking.

Registry responses bind data attribution, raw/research/serving hashes, features/order/table signature, canonicalisation, preprocessing, runtime, ensemble, calibration compatibility, training references, windows, limitations and licensing. Do not add a property option that lacks a real trained/validated entry. Every future refit needs its own version/validation/calibration; it cannot inherit consumed-holdout results.

## Stable schemas and proposed thin routes

Use `inference/schemas/v1.0.0.json` definitions and generated `v1.0.0.d.ts`; Python requests live in `bandgap_engine.schemas`. Schema validation covers all synthetic states and seven genuine response kinds. Preserve version, mode, property/estimand/units, required versus nullable fields, reasoned unavailability, warnings, errors and provenance. Do not silently repurpose a calibrated interval, classifier or score field after a redesign.

| Proposed route (not implemented) | Scientific call |
| --- | --- |
| GET /v1/properties | service.registry() |
| POST /v1/predictions | service.predict(request) |
| POST /v1/rankings | service.rank(request) |
| POST /v1/comparisons | service.compare(request) |
| POST /v1/projections | service.project(request) |
| POST /v1/analogue-networks | service.network(request) |
| POST /v1/periodic-summary | engine.periodic_table(property_id, compatible_response) |
| GET /v1/evidence/{section} | service.evidence(section), dictionary-allowlisted section |

The transport must validate request bodies, map `RequestError` consistently and add its own tested web protections. No HTTP code exists yet. Avoid exposing filesystem paths, raw models, training tables or experimental records. Source references in evidence are relative public aggregate paths/hashes, not hidden target tables.

## Scientific data for ambitious interactions

Periodic data cover all 118 elements, Pymatgen identity/group/period/block metadata, property-bound training counts, candidate frequencies and fractions. No arbitrary elemental-importance score exists.

Substitution graphs return query and eligible training nodes, formula/identity, same-group replacements, preserved shared fractions, distances and selected-anchor edges. Graph layout is open. No structural, phase or mechanistic equivalence follows. Experimental-anchor measurements and pure-copy outputs are restricted local derivatives; do not expose them publicly without clearance.

Projection responses return fixed training-only PCA coordinates, model/provenance, query identities/systems, point/SD/analogue metadata and display-only status. The engine does not refit the projection for each upload, and it does not claim projection proximity is reliability. The frontend can overlay selected flags by canonical identity using the ranking response. Never change model inputs to make a plot attractive.

Prediction fields support compatible interval bars, member-value displays, diagnostic comparisons and range annotations. Members are model outputs, not a calibrated predictive density. Ranking fields support score decomposition, complete orders, selected/unselected states, overlap, system/element diversity and budget comparisons. These are layout-free data; chart/graph libraries and interaction designs remain open.

`engine.evidence(section)` serves actual saved aggregate accuracy, generalisation, analogy, risk, conformal, screening and cross-property tables. Source hashes and population/status metadata accompany values. UI displays should select correct rows rather than manually copying rounded numbers or dropping negative findings.

## Fixtures and genuine examples

Nineteen deterministic envelopes under `inference/fixtures/v1/` cover successful predictions, conditional Tc, analogue eligibility/fallback, known training, unseen element, unsupported interval/window, invalid/mixed input, ranking/comparison, PCA, periodic/network data and empty/error states. Every envelope identifies invented values as `synthetic_fixture`; its payload follows the live schema. `load_synthetic_fixture(name)` is an explicit development call, never a live fallback.

Genuine examples are generated by `make inference-demo` into ignored `results/milestone7/local/demo/`. The receipt commits only filenames/hashes/status. Do not copy real model/record derivatives into shared synthetic fixtures. A future fixture mode needs an explicit banner and separate activation. The working application must use live models by default and show actual failures.

The [demonstration guide](INFERENCE_DEMO.md) includes single, batch, malformed, known/new, dynamic-analogue, deduplicated shortlist, strategy comparison, safe CSV, projection and network commands. These examples are calculations, not discoveries or favourable experimental validations.

## Performance, limits and interaction recommendations

Actual cold/warm stage measurements and process RSS are in `results/milestone7/benchmarks.json`; the checkpoint reports the final values. Hardware is Apple M2/macOS arm64/Python 3.11.17. Three fresh processes distinguish startup from constructor load; warm stages have three recorded repeats. Memory is process-lifetime peak RSS, not incremental model allocation. No cross-platform, HTTP-latency, concurrency or hosting-capacity guarantee is established.

Limits are 1,000 input rows, 2,000 formula characters, nesting 20, IDs 128 characters, CSV 2 MB. Start with a single bounded CPU worker. Features dominate larger batches; model prediction itself is cheaper. Use honest loading states, allow base/projection requests before optional ensemble/network diagnostics where useful, and avoid fake percentage progress. If future requests split a pool into chunks, final rankings must wait for the complete validated pool and preserve canonical deduplication and identical comparison populations.

No persistent prediction cache is needed in M7. Any later cache must bind model/property/parser/feature versions and respect candidate privacy. Current requests retain no user lists unless explicitly exported. Spreadsheet-active text is escaped; valid numerical values remain numerical. Hosted upload access/retention/deletion, concurrency, authentication and web-security review remain future work.

## Design-led delivery sequence

M8A: collaboratively review the paper/evidence, user tasks and scientific warnings; develop visual directions, information architecture, interaction prototypes and a reusable design system. The [design-system brief](DESIGN_SYSTEM_BRIEF.md) lists required token/component decisions without choosing them. Researcher approval precedes extensive implementation.

M8B: implement a thin local transport and the agreed live Predict/batch workflow first, then range/budget/ranking comparisons and export. Use the typed service throughout. Establish working loading/error/empty states and provenance early.

M8C: researcher-led screenshot and interaction reviews, targeted Codex revisions and stable Git checkpoints before major redesigns. Navigation, composition and page structure may change substantially while engine contracts remain stable.

M8D: deepen periodic/analogue/PCA interaction, scientific charts, experimental planning, accessible alternatives, keyboard/screen-reader support, reduced motion, responsiveness and measured performance. Scientific clarity and accessibility take precedence over decorative animation.

Functional modules are Predict, Discover, Explore, Chemical Space, Experimental Planner and Research. They are capabilities, not committed routes or page layouts. Do not prematurely lock styling, theme, navigation, component library or animation direction.

## Testing and release requirements

Preserve all historical science. Re-run targeted numerical parity when the engine/bundle changes; UI-only redesign must not alter scientific output. Test single/batch identity, strict ties/fallback/self-protection, interval compatibility, unsupported Tc outputs, classifier windows, pool/budget equality, schema/fixture compatibility, exports and honest failure states. The current full suite, schema and parity receipts are the baseline, not a production-web test certificate.

Before any public service or distribution: resolve source/anchor/model/service rights; review Magpie/native/dependency notices; validate clean-install or explicitly constrain supported environments; implement/test request limits/privacy/isolation; secure explicit release authorisation. The [release assessment](RELEASE_READINESS.md) remains the governing inventory. No external database or arbitrary candidate generator follows automatically. Stop after M7; the next substantive work is collaborative M8A design.
