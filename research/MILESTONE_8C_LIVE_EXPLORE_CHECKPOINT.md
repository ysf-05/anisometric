# Milestone 8C.2 — live scientific exploration checkpoint

Completed locally on `codex/m8c-live-explore`; stop for researcher review.
The implementation and verification revisions are recorded in the new aggregate
receipts under `results/milestone8c/`. This is private branch delivery, not
scientific revalidation, deployment or approval to advance to M8D.

## Authority, exact baseline and isolation

The supplied M8C.2 request authorises live scientific exploration from exactly
`6d4b25be9cd95be0bb743a1cd94ace679dc81c97` (completed M8B). The branch was
created from that commit, without importing another implementation or merging.
Worktree: `/Users/yusufsami/Pythonprojects/BandGapAtlas-m8c-live-explore`.
The original checkout remains clean on `design/m8c-crystal-viewer` at the M8B
baseline; its existing 5173/8765 services were preserved. This worktree uses
already-allowlisted browser origin 4173 and a separate API process on 8766.
Host/origin restrictions were not widened. Only an operator-selected loopback
API port is configurable; protocol and host cannot be supplied by requests.

At the final pre-delivery remote inspection, main remained
`81a6babe11f698139226f26ffdc4fb7b08f31c62`, PR #1's design branch remained
`495549d1d4b186a341f07a5bb6babcbd90778264`, and the M8B branch remained
`6d4b25be9cd95be0bb743a1cd94ace679dc81c97`. No newer remote changes were
imported. The approved design head is already an ancestor of M8B. GitHub metadata
confirmed the existing origin `ysf-05/BandGapAtlas` is private. No main merge,
PR close, Replit merge, deployment or viewer implementation is authorised here.

## Functional delivery

Investigate, Discover and Explore share the actual source population and selected
original row/user ID. Explore explicitly selects Investigate or Discover, rather
than silently preferring a saved batch. Edits invalidate copied populations and
late responses. An explicit transfer into Discover preserves every original
input, including canonical aliases and invalid formulas. Session shortlists keep
the existing property/model/canonical identity semantics and Python-safe exports.

Live Explore now provides:

- Training-fitted display-only PCA for both properties: selection, hover details,
  pan/zoom controls and keyboard interaction, supplied conventional-point or
  ensemble-SD colours, shortlist rings, chemical-system/element display filters,
  original-alias selection and linked detail. No invented points or surfaces.
- All 118 verified elements, selected-composition fractions, complete unique-pool
  candidate frequencies/counts, fitting-population availability/counts and
  metadata-only same-group context. Counts are not importance or reliability.
- Genuine strict band-gap composition analogue relationships, fixed model-selected
  anchor, substitutions, preserved fractions, descriptor RMS/fraction-L1 distance
  diagnostics and applied correction. Inspecting another edge never selects a
  different scientific correction. Tc networks remain explicitly unsupported.
- Visible loading, empty, invalid-input, unavailable, busy and failure states;
  explicit retry and generation guards for pool/property/selected-query changes.
  Live mode never activates or combines synthetic fixtures. Development fixtures
  remain in the separately activated labelled `?mode=synthetic` application.

Conventional points retain only their compatible intervals; corrected points do
not inherit them. Ensemble SD is variability, not calibrated uncertainty. Tc
remains conditional regression, with no detector or invented intervals/ranker.
PCA is not physical space or confidence. Composition relationships establish no
shared structure, phase, mechanism or oxidation state. Research evidence remains
separate, source-bound and includes the preserved negative findings.

## Scientific transport and privacy

Three bounded POST routes use frozen v1.0.0 DTOs:

| Route | Existing authoritative operation |
| --- | --- |
| `/v1/projections` | `ScientificService.project` |
| `/v1/analogue-networks` | `ScientificService.network`, followed by declared privacy redaction |
| `/v1/periodic-summary` | `ScientificService.predict` base-only validation, then existing documented `Engine.periodic_table` |

ScientificService has no periodic wrapper; this uses the existing engine method
without changing scientific source or schemas. Requests contain property,
candidates and optional installed model version only. The exploration network
route deep-copies the service result, nulls measurement-derived `pure_strict`,
marks experimental anchor values unexposed and states that policy. Relationships,
distances and applied correction remain exact. No training positions, private
anchor measurement records, reference files or model files are transported.
Existing prediction/ranking/export routes remain unchanged.

Existing byte/row/connection/socket/worker bounds, loopback-only binding,
host/origin/fetch-metadata checks, structured errors and path redaction remain in
force. There is no static repository/artifact server. Missing bundles, runtime
mismatch and service failures stay unavailable; no refit or serving-bundle
reconstruction occurs. Heavy scientific calls run sequentially. StrictMode mount
probes are cancelled before starting work, while real in-flight Python calls
retain the existing non-cancellable worker semantics.

## Actual checks and corrections

The final tested source is identified by hashes in the aggregate receipts; raw
logs, query values, screenshots and traces stay ignored/local.

| Check | Actual result |
| --- | --- |
| `make test` | 161 passed, 31 upstream scientific-library warnings; no skips |
| Existing plus new HTTP subset | 24 passed, including 10 new exploration tests |
| `npm --prefix apps/anisometric test` | 23 passed, no failures/skips |
| Full Playwright regression | 34 passed, no failures/retries/skips, final run 56.3 s |
| `VITE_SCIENTIFIC_API_PORT=8766 npm --prefix apps/anisometric run build` | TypeScript and production Vite build passed |
| `npm --prefix apps/anisometric run format:check` | Passed |
| `make lint` and `git diff --check` | Passed |
| New independent exploration API parity | Six route/property cases, 1,527 numeric values, maximum absolute difference 0; full responses equal except the declared network privacy fields |
| Existing M8B API parity regression | Seven cases, 828 numeric values, maximum absolute difference 0; prediction/ranking CSV bytes equal |
| Rendered contrast regression | 112 checks across both accents/themes and landing/workspace surfaces passed; new receipt, historical receipts preserved |
| Frozen integrity | All 33 serving hashes and all 574 protected baseline paths unchanged; scientific safeguards and README scientific history exact |

The scientific suite includes identity/split/pair safeguards and the existing
scratch input-reconstruction roundtrip integrity test. The first run failed
three tests because the new worktree lacked preserved ignored audit/split CSVs
(158 passed). That roundtrip created two ignored local input copies, without
refitting; they were replaced by mounts of the existing original inputs. The
second complete run passed all 161. Existing private references were mounted
inside ignored real directories. The reconstruction test's writable receipt was
copied locally beforehand, so it could not overwrite the original checkout.
No protected experiments or serving bundles were regenerated.

Earlier browser runs exposed a StrictMode duplicate-request/busy interaction,
an inaccessible pan-control label and ambiguous assertions. These were fixed;
the interrupted and failed raw runs remain ignored, and are not counted as
passes. After correction all 11 Explore workflows passed, then both complete
34-test runs passed. The final run also waits for the real mobile network before
capturing it. Genuine 1440px desktop/390px mobile views were visually inspected;
plots and the periodic table scroll internally and document width stays bounded.
No full accessibility certification or physical-device verification is claimed.

## Changed files and Replit handoff

Operational docs: AGENTS.md, root/application README, this checkpoint, the new
M8C.2 instructions and the appended REPLIT_INTERFACE.md coordination update.
Transport/client: local_scientific_api/server.py, data/live.ts.
Shared navigation: LiveApp.tsx, LiveDiscovery.tsx (selectedRowIndex).
Reusable new presentation: LiveExplore.tsx, data/exploration.ts,
components/exploration/{ProjectionView,PeriodicView,NetworkView}.tsx and scoped
exploration.css. Tests: test_exploration_http.py, exploration.test.mjs,
browser/explore.spec.ts and an allowlisted-origin Playwright configuration.
Verification: verify_milestone8c_exploration.py, new aggregate receipts and one
new ignored-local rule. No dependency or lockfile changes.

Replit independently owns the crystal viewer/layout proposal. LiveAnalysis.tsx,
StructureDisplayState, shared styles, branding/backdrop/fonts, fixtures, frozen
engine/service, schemas and scientific evidence remain byte-identical. The
interface document identifies overlapping navigation/client files. Future viewer
integration must consume separate display-only structure metadata and preserve
scientific source/selection/request ownership; these visualisations cannot supply
a crystal structure. No Replit code was merged or implemented.

## Local use, limits and review boundary

Exact two-terminal commands and current URLs are in the application README:
frontend **http://127.0.0.1:4173/** and API **http://127.0.0.1:8766**
(registry `/v1/properties`, direct browser navigation intentionally rejected).
They require the preserved private bundle, trusted digest and pinned native
runtime; a clean clone alone cannot provide inference. Services remain local.

HTTP pools remain limited to 128 original rows, with one scientific worker.
Browser abort discards results but cannot terminate Python work, so a new request
can receive a real 429 until it finishes. Network drawings show at most 24 anchors;
the full eligible list remains inspectable. Projection canonical deduplication
retains the frozen method's last alias user ID; original rows remain selectable.
Safari/Firefox, physical mobile devices, clean-clone artifact provisioning,
multi-user operation, production security/performance and public-release rights
remain unverified or unresolved. The crystal viewer is intentionally separate.

Stop for researcher review. Do not merge main, close PR #1, merge Replit's branch,
deploy publicly or begin Milestone 8D.

## Exact implementation checkpoint

Validated implementation revision: `41ea0da5497314918a123a33f14d653b384d4917`. The following verification-only
commit records this checkpoint and five new aggregate receipts:
`exploration_parity_integrity.json`, `legacy_api_parity.json`, `validation.json`,
`contrast.json` and `visual_review.json` under `results/milestone8c/`.
Source hashes in those receipts bind the scientific/API/frontend/browser checks
to the implementation. The verification commit changes no executable source.
The final delivery revision and remote branch equality are reported after push.
