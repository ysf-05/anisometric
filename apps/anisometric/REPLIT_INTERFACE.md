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

## M8C.2 live exploration coordination update

The researcher now authorises Codex's live Explore work only; Replit independently
owns the viewer and investigation-layout proposal. This supersedes the prior
M8B-only stop boundary for live exploration, not for the viewer. No Replit branch
is merged or implemented by this workstream. StructureDisplayState stays exact.

Codex adds LiveExplore.tsx, components/exploration/* and data/exploration.ts.
Shared-file overlaps are LiveApp.tsx (population source/selected row/navigation),
LiveDiscovery.tsx (row-index identity and Explore entry), data/live.ts (thin
clients and operator loopback port), playwright.config.ts and server.py (three
routes). LiveAnalysis.tsx, shared styles.css, branding/backdrop/fonts and the
structure contract remain untouched to limit overlap with Replit's layout work.
A future merge must preserve the live context/source, original row/user IDs,
selectedRowIndex, complete-pool semantics, request guards and explicit modes.
Do not replace these with a fixed fixture pool or a single-compound viewer state.

New POST /v1/projections delegates to ScientificService.project; POST
/v1/analogue-networks delegates to ScientificService.network with only declared
privacy redaction of pure-copy values; POST /v1/periodic-summary consumes a
ScientificService-validated base response through existing Engine.periodic_table.
Request fields are property_id, candidates and optional model_version only.
Frozen DTOs/service/engine stay unchanged. No scientific calculation is recreated
in JavaScript. The exploration network excludes pure-copy measurements and
training row positions; graph identities/formulas are composition metadata only.

Viewer integrations must continue to use separate verified StructureDisplayState
metadata. Neither PCA coordinates, elemental counts, strict substitution edges nor
landing wireframes establish a crystal structure. A viewer should not initiate
scientific requests or mutate the live scientific selection/request state.

Isolation: the original design checkout and 5173/8765 processes remain untouched.
The separate worktree can use VITE_SCIENTIFIC_API_PORT=8766 and dev port 4173,
which is already an allowed browser origin. The default 8765 API endpoint and
5173 frontend behaviour remain compatible; no public host is configurable.

## M8C.3 unified integration — current boundary

The researcher now explicitly authorises integration of reviewed viewer commit
34a43a04cf11c9a85b1756027e69c0c76f3447cb into scientific-exploration commit
c255595b920369744172f17ca435e48421b6a481 on codex/m8c-unified. The two original
branches/worktrees and both open PRs are preserved. Earlier no-integration rules
above remain historical, superseded only for this reviewed local integration.

LiveAnalysis now uses the approved large structure/narrow prediction composition.
It lazy-loads CuratedCrystal behind a display error boundary; CrystalViewer still
lazy-loads the unchanged Three.js renderer. Live numerical evidence remains usable
when display loading or WebGL fails. No synthetic harness component or values
enter the live workspace. LiveApp passes only appearance plus the existing live
response/selected row; scientific request ownership and generation guards remain.

New curatedCatalogue.ts performs exact property/canonical-ID lookup against
curatedStructures.json. The latter is generated and checked by the frozen Python
formula validator for both properties, pinned to the trusted serving digest and
catalogue/source hashes. The catalogue's five reviewed records, CIF bytes, display
contract and renderer source remain unchanged. A curated composition association
is not a unique-structure resolver, measurement linkage or a scientific model input.
Record switching owns display state only and initiates no scientific request.

Local ports: integrated application 4173, its API 8767; the independent design
harness is /crystal-preview.html and labels its property values synthetic. The
new standard-library launcher accepts operator scientific-root/ports, validates
prerequisites without refitting or copying artifacts, starts bounded loopback
services and cleans up only its own processes. Origins/hosts are not widened.
The previous Codex-owned 4173 dev process was replaced; original worktrees and
the design 5173/exploration API 8766 services were retained.

No further viewer branch/main merge, PR closure, deployment or M8D is implied.
See research/MILESTONE_8C3_UNIFIED_CHECKPOINT.md and the application README.

## M8C.4 / M8D.1 current functional ownership

The researcher's functional-development brief supersedes earlier milestone stops
only for reviewed refinement integration and dynamic crystallography. Codex owns
substantive application engineering now; Replit is reserved for a comprehensive
frontend/design pass after the planned functionality. No remote Replit task,
message, deployment or new aesthetic redesign is part of this delivery.

Current application is loopback4173, scientific API8769 and independent
structural API8770 on `codex/m8d-functional-development`. Reviewed refinement
`d27a964296a984723a3a463685f9b8dfd8379cc2` was integrated into genuine Investigation
and verified before dynamic work in `e993224dd371e63ae1b8175f69070fa4f78e841a`.

Codex owns `inference/local_crystallography/`, `src/data/structures.ts`,
`DynamicStructures.tsx`, `CuratedCrystal.tsx` integration, source/context/selection
request gates, cache/import/export and launcher. The separate structural contract
is `anisometric-structures-v1`; scientific v1.0.0 DTOs remain unchanged. Future
presentation work receives supplied `StructureDisplayState` and provenance.
It must not fetch scientific data, canonicalise formulas, invent geometry, change
model inputs, replace selected records after stale requests or blend synthetic
and live results. Manual camera/coordinate transforms remain display-only.

Structural routes (POST `/structures/v1/`): `search` accepts formula/property plus
optional offline/refresh/limit; `records` accepts exact COD ID or opaque verified
record key; `cache` lists matching local records; `import` accepts bounded local
CIF base64 and a path-free display filename; `export` returns original verified
CIF bytes for a key. GET status exposes only capabilities/limits. Model paths,
scientific targets, trusted hashes, arbitrary paths and URLs are never accepted.
New cache/CIF/private outputs are not frontend static content or Git assets.
Source selection changes no prediction, interval, source-population or shortlist.
Source/conditions/rights qualifications remain visible. Unsupported files and
provider/cache failures must remain honest errors. Stop before M8D.2.

## M8D.2 current ownership and source-population boundary

The researcher explicitly advances materials candidate preparation on
codex/m8d2-materials-discovery from cdb0de19beffe174ccb472e339b82d4c41e01370.
Codex owns substantive functional engineering. Replit remains reserved for final
frontend refinement; no remote task or aesthetic redesign is part of this work.

Current application4173, frozen scientific API8771, independent sidecar8772.
The new `anisometric-discovery-v1` routes share the sidecar's fixed provider,
pacing/worker/security/cache, while scientific `/v1` and structural `/structures/v1`
contracts/ownership remain separate. GET `/discovery/v1/status`; POST routes
`manual`, `generate`, `documented`, `cached`, `review`, `export`. Source inputs are
bounded composition constraints/explicit recipes; review/export reference only
server-retained source population IDs and original row/canonical IDs. No body
can assert arbitrary provenance, provide model paths, target measurements or URLs.
The sidecar imports the frozen formula policy, not scientific models/catalogues.

Codex owns `local_crystallography/discovery.py`, the server's new dispatch,
`src/data/discovery.ts`, `CandidateSources.tsx`, LiveDiscovery/LiveApp provenance
integration, request gates and export state. Python prepares canonical identities,
source deduplication and stable evaluated row IDs; JavaScript presents supplied
values and selections only. Prepared populations enter existing ScientificService
as one complete <=128-row candidate list. No property/scoring logic moves to JS.
No independent batch ranks are combined. Source parameter/pool/property changes
invalidate pending inference/ranking/export and stale source responses.

The independent source-population ID tracks provenance; scientific pool hashes
track frozen ranking populations. They are not interchangeable. Python prediction/
ranking CSVs stay unchanged; source manifests are separately returned by the
sidecar and joined by user_id/canonical_id. Original user IDs/formula aliases and
multiple COD records survive in source associations. Provenance follows source
response objects through Investigation/Explore and saved shortlist entries;
manual unsourced entries are labelled user input in shortlist manifests.
No numerical scientific result is accepted in candidate-preparation bodies.

A later viewer/design pass consumes supplied display-only structural metadata and
read-only candidate provenance. It must not infer a phase/site from a suggestion,
change models, treat a source label as verified experimental evidence, call a
ranking score a success probability, or create synthetic/source fallbacks.
No source record, file or private prediction becomes a public/static Git asset.
Stop before M8D.3, merge, PR closure or deployment.

## Independent review1 amendment — application identity/evidence policy

Researcher authorisation3December2026 advances the same M8D.2 branch from3772c3c,
not M8D.3/M8E. Protocol/config freeze2e45ea5 precedes generator amendment code;
the original implemented generator is explicitly not called preregistered.

Codex owns the new application wrapper `local_scientific_api/discovery_review.py`
and client `src/data/eligibility.ts`. ScientificService/Engine, existing scientific
DTOs/scores/native artifact bytes remain authoritative and unchanged. New separate
contract `anisometric-discovery-review-v1`: POST `/v1/discovery/eligibility`,
`/v1/discovery/comparisons`, `/v1/discovery/exports/rankings`. Only caller-supplied
<=128 rows are reviewed; there is no listing/searchable identity catalogue.
Default discovery excludes fitting/evaluated/other benchmark-known and unresolved/
invalid identities. Counts, original-to-filtered row mapping, flags and review SHA
are explicit; comparisons/export recheck the same reviewed complete list. An
empty/stale review errors, never substitutes a pool. Existing `/v1` endpoints remain
unchanged research primitives; explicit UI research mode retains original invalid
row reporting and all valid unique compounds. Original predictions stay visible
if review is unavailable, with rankings disabled.

`ReviewEvidence.tsx`/`review1Evidence.json` present source-selected historical
aggregates separately from point/interval inference. Compatible base interval
regime lookup is presentation only; no calibration or scientific computation moves
to JavaScript. Old evidence fixtures/receipts and primary endpoint definitions
remain untouched. New generator helper uses only the frozen version/hash-bound
existing periodic table; passed heuristics never establish oxidation assignment,
charge balance, stability, structure, novelty or prospective performance.

Replit's later refinement must preserve visible subgroup sample sizes/coverage/
width/shift caveats, identity/mode/population acknowledgement, unavailable states,
source distinctions and all scientific request ownership. No hidden filtering,
new data/model/quantile, external source fallback or public deployment. Stop before
M8D.3/M8E; the latter is a feasibility document only.


## Final M8D.3–M8D.4 functional boundary — 4 December 2026

The researcher's final functional-development brief supersedes earlier operational stop boundaries for this combined milestone only. See [complete final design handoff](REPLIT_FINAL_FUNCTIONAL_HANDOFF.md). It inventories every workspace, states, mobile behaviour, scientific text and ownership. New local project contracts are application-only; scientific engine/schemas/parameters/artifacts remain frozen. Replit can refine all workspaces using the three explicitly labelled preview surfaces without restricted artifacts. No Replit work, main merge, public deployment or further scientific/functional expansion starts automatically. Stop for final functional review first.
