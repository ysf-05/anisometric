# Codex / Replit interface boundary — local M8B

2 December 2026. This is a documented coordination boundary, not a request for
remote implementation or deployment. PR #1 stays open; main is not merged.
No Replit remote changes or viewer delivery are claimed.

Codex owns `inference/local_scientific_api/`, `src/data/live.ts`, `LiveApp.tsx`,
`LiveDiscovery.tsx`, `LiveAnalysis.tsx`, live request state, canonical selection,
shortlists, scientific API contracts/transport and their integration tests.
Frozen Python, models, features, canonicalisation, analogue/uncertainty/ranking
logic and v1.0.0 schemas are unchanged. Requests never carry bundle paths,
trusted hashes, measurements or targets for fitting. Use `ScientificService`
as the sole scientific boundary. Do not implement scientific calculations in
JavaScript, change a DTO or add a fallback to fixtures.

Replit's future viewer should receive only the separate display-only contract
in `src/integration/structureDisplay.ts`. It does not consume the prediction DTO
as crystallography. The default state is explicitly unavailable. No structure
source, crystallographic provider, viewer implementation or external acquisition
is included in M8B. A formula, strict substitution, PCA coordinate or abstract
landing wireframe cannot establish a crystal structure, phase, dimensionality
or oxidation state. Any later supplied lattice/sites must have independent,
verified attribution and local-use permission; they are display metadata, never
new model inputs or scientific validation. A renderer may perform camera and
coordinate display transforms only. It must not invent a structure from a
formula or display predicted property as a structure-derived fact.

Viewer work must stay in separate viewer components and consume a supplied
`StructureDisplayState`; it must not initiate scientific fetches, mutate global
request state, canonicalise candidates or bypass the live/synthetic boundary.
Retain the approved lowercase Newsreader identity, blue starting accent,
light/dark and blue/purple, wireframes, search and navigation. No visual redesign
or viewer milestone starts automatically from this handoff.

## Current HTTP interface

All routes are on `http://127.0.0.1:8765`. The client has a fixed loopback endpoint;
model paths and trusted digest are CLI/operator configuration. No files are
served. Browser origins are exactly loopback ports 5173 and 4173. Responses use
`Cache-Control: no-store`. HTTP bodies are bounded at 2,100,000 bytes; CSV text
also has the engine's 2,000,000 byte limit. At most 128 input rows are allowed in
one complete pool. There is one scientific POST worker, at most eight connection
handlers, a four-connection listen backlog and ten-second socket I/O timeouts.
A running scientific call is not killed on browser abort; later POSTs can receive
429 `busy`. There is no queue or fabricated progress percentage.

| Route | Body / result |
| --- | --- |
| GET `/v1/properties` | Unchanged `service.registry()`; immutable metadata can be read while inference is busy |
| POST `/v1/predictions` | v1.0.0 `PredictionRequest` → exact `PredictionResponse` |
| POST `/v1/rankings` | v1.0.0 `RankingRequest` → exact `RankingResponse` |
| POST `/v1/comparisons` | v1.0.0 `ComparisonRequest` → exact `ComparisonResponse`; all strategies see one complete validated population |
| POST `/v1/candidates` | Transport envelope `{csv: string}` → `{schema_version: "1.0.0", candidates: Candidate[]}` via Python CSV reader; no inference/canonicalisation in browser |
| POST `/v1/exports/predictions` | `PredictionRequest` → Python safe CSV; explicit local download, recalculated from frozen service, not browser-supplied numerical values |
| POST `/v1/exports/rankings` | `RankingRequest` → Python safe ranking CSV with pool hash and provenance |

No projection/network/static/evidence endpoint is added by this increment.
Research continues to consume separately verified bundled aggregates. Prediction
responses may include supported composition relationships and fixed display PCA
metadata; those are not crystallographic structures.

Successful scientific responses retain their v1.0.0 fields and `mode: live`.
Errors use `{schema_version: "1.0.0", error: {code, message}}`. Invalid envelopes
are 422 `request_schema`; well-formed mixed-formula batches keep row errors in a
200 scientific response. Unsupported scientific capabilities are 422. Unknown
routes are 404; origins/hosts 403; byte/workload limits 413; wrong media 415; bad
JSON 400; busy 429; unavailable artifacts or service failures 503. Error messages
never include exception strings, private paths or records. GET never returns
query outputs. CSV parsing returns the caller's own candidate input only.

Live mode is the default; `?mode=synthetic` explicitly loads a separate labelled
development app. Appearance state may be stored locally; candidate/shortlist
state is transient. Late successes and failures are invalidated after edits and
unmounts. No mixed live/fixture result, automatic artifact reconstruction,
refitting, public exposure or release follows from this boundary.
