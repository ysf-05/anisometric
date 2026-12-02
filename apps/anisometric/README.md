# Anisometric — M8C.4 integration and M8D.1 local functionality

The current branch is `codex/m8d-functional-development`, based on unified
`401d24fb225be2ae68cbaab69192a98b301d8805`. Reviewed Investigation refinement
`d27a964296a984723a3a463685f9b8dfd8379cc2` was integrated and validated first
in `e993224dd371e63ae1b8175f69070fa4f78e841a`. Dynamic crystallography follows
as a separate increment. Previous worktrees, branches and receipts are preserved.
No main merge, PR closure, deployment, public release or M8D.2 is authorised.

The lowercase Newsreader identity, initial blue accent, purple alternative,
light/dark appearances, landing wireframes, search and navigation remain intact.
The reviewed Investigation uses readable compatible interval labels, a 60/40
desktop layout, evidence-first mobile order and grouped 44px camera controls.
No additional application-wide redesign was made.

## Launch the complete application

Requires Node `>=24.12 <25`, npm, Python 3.11 in the preserved scientific `.venv`,
the existing trusted M7 native serving bundle, and the separately pinned display
parser. A clone alone cannot infer. Missing or changed scientific prerequisites
fail explicitly; do not reconstruct/refit artifacts or replace trusted hashes.

```bash
cd /Users/yusufsami/Pythonprojects/BandGapAtlas-m8d-functional-development
npm --prefix apps/anisometric ci
UV_CACHE_DIR="$PWD/.cache/uv-structures" uv pip install \
  --python /Users/yusufsami/Pythonprojects/BandGapAtlas/.venv/bin/python \
  --target .cache/structural-deps --no-deps \
  -r inference/local_crystallography/requirements.lock
python3 scripts/run_anisometric.py \
  --science-root /Users/yusufsami/Pythonprojects/BandGapAtlas --check
python3 scripts/run_anisometric.py \
  --science-root /Users/yusufsami/Pythonprojects/BandGapAtlas
```

Install dependencies before starting servers. Gemmi 0.7.5 is loaded only by the
separate structural service, not installed into the frozen scientific runtime.
The launcher verifies trusted science hashes/runtime and starts only owned children:

- Application: **http://127.0.0.1:4173/**.
- Scientific API: **http://127.0.0.1:8769**; registry `/v1/properties`.
- Structural API: **http://127.0.0.1:8770**; `/structures/v1/status`.

API status routes work for API clients; direct browser navigation is deliberately
rejected by fetch-metadata restrictions. Ctrl-C stops only this launcher's children.
Occupied ports are reported and never reclaimed. Browser origins remain exactly
loopback 4173 and 5173; no public host is enabled. Original design 5173 and prior
exploration API 8766 are independent and preserved.

`--provider granada` (default) and `--provider cod` select fixed COD destinations;
no URL is accepted. No automatic provider switch/retry occurs. `--structure-cache`
selects a dedicated directory **outside the repository**, default
`~/.cache/anisometric/structures-v1`. The active validation session instead uses
`~/.cache/anisometric/m8d1-review-cache`, keeping review data separate.
`--no-structures` explicitly runs scientific-only mode with the five offline
references; dynamic controls show service failure if used. It is not a fallback.
Scientific/structural ports are operator flags; frontend ports remain allowlisted.
Set both `VITE_SCIENTIFIC_API_PORT` and `VITE_STRUCTURE_API_PORT` for manual dev/build.

A standalone structural service needs no scientific bundle:

```bash
PYTHONPATH="$PWD/.cache/structural-deps:$PWD/src:$PWD/secondary:$PWD/inference" \
  /Users/yusufsami/Pythonprojects/BandGapAtlas/.venv/bin/python \
  -m local_crystallography --provider granada --port 8770 \
  --cache-dir "$HOME/.cache/anisometric/structures-v1"
```

For a built frontend, keep the two APIs running, stop only the owned dev frontend,
then run `VITE_SCIENTIFIC_API_PORT=8769 VITE_STRUCTURE_API_PORT=8770 npm --prefix
apps/anisometric run build` followed by `npm --prefix apps/anisometric run preview`.
Other native platforms remain unverified. No installs or downloads are automatic.

## Working workflows

| Workflow | Current local behaviour |
| --- | --- |
| Investigate | Genuine band-gap or conditional Tc response; conventional point, compatible base intervals, ensemble SD/error scale, analogues, support, warnings/provenance and shortlist |
| Structures | Five verified offline COD references; explicit composition search, multiple provisional metadata matches, actual bounded CIF verification/selection, interactive viewer and provenance |
| Local CIF | Local-only import, Python composition validation, user-supplied/unknown-rights label, verified cache and byte-exact original CIF export |
| Offline | Explicit offline metadata/verified-record access with original retrieval times; bounded private on-disk cache survives restart |
| Discover | Python CSV parsing, original rows/user IDs, canonical duplicates/errors, complete-pool supported band-gap ranges/budgets/comparisons and safe exports |
| Explore | Genuine PCA for both properties, selection/filter/pan/zoom, elemental summaries and supported compositional analogue networks |
| Navigation | Original population/row/user identity and shared shortlist; stale formula/property/source responses discarded |
| Research | Separate source-bound aggregate evidence, negative findings and manuscript/SI links |
| Shortlist | Transient session identity by property/model/canonical composition; explicit per-property Python-safe exports |

Search sends only the investigated composition to the operator-selected COD host.
Metadata labels are provisional; CIF composition must match expanded occupied
sites and any declared formula through frozen Python validation. Equivalent
formulas work without JavaScript chemistry. Matches are ordered by COD ID, never
ranked for stability or relevance. Select an individual record to verify/view it.
No search occurs automatically on prediction. The source selector changes no
scientific request, point, interval or shortlist.

Only ordered full-occupancy small structures are supported. Partial/unknown
occupancy, disorder, CIF2/mmCIF, modulated/superspace, multi-block/save-frame,
missing/ambiguous symmetry, inconsistent formulas/cells and excessive resources
are explicitly rejected. Missing occupancy columns use the documented dictionary
default with a visible qualification; missing cells/symmetry are never invented.
The original bytes, uncertainties/notices, supplied reference/conditions, source,
retrieval time, SHA-256 and conversion version are retained. Display coordinates
are symmetry-expanded and wrapped by Gemmi, never relaxed or re-refined.

A failed structure lookup/import/cache or renderer leaves a successful property
prediction usable. Provider 429/timeout/error is shown; no hidden retries or
fixture substitution. Previous metadata retained after a failed refresh is
explicitly labelled as previous, with its original time. Offline access is an
explicit action, not an undisclosed replacement for a failed online operation.

## Scientific, security and ownership boundaries

`ScientificService` remains the sole scientific authority. Engine, preprocessing,
models, v1.0.0 schemas, frozen evidence and serving artifacts are unchanged.
Conventional base intervals do not transfer to corrected points. Ensemble SD is
variability, not calibrated uncertainty or probability. Tc is conditional
known-superconductor regression: no detector, interval, classifier or ranker.
Ranking capabilities come from the registry; comparisons share the complete
validated population. PCA is display space; element frequency is not importance;
analogue relationships remain composition-only. Private anchor measurements
remain redacted from network transport under the existing policy.

Structure is separate display metadata, not predicted or used as model input,
and may not correspond to a training measurement. No structure-specific property,
phase stability, synthesis feasibility, bonding or coordination is inferred.
Local CIFs go only to the loopback parser/private cache, never to COD or another
external service. User rights/publication permission remain unverified.

The independent structural contract is `anisometric-structures-v1`; it changes
no scientific DTO. Fixed HTTPS destinations, safe redirects, one worker, eight
bounded handlers, byte/site/symmetry/timeout limits, conservative 10-second
provider spacing and a 64-record/64-MiB cache are documented in the
[provider investigation](../../research/MILESTONE_8D1_STRUCTURAL_PROVIDERS.md).
Neither API serves repository files, private records, models or arbitrary paths.
The cache is private local data, not a static directory or shared-user service.
[Codex/Replit ownership](REPLIT_INTERFACE.md) reserves scientific/structural
transport, adapters, canonical selection and request state for Codex; Replit's
later design pass consumes supplied display-only metadata.

Live is default. `?mode=synthetic#home` explicitly activates the separately labelled
development app. `/crystal-preview.html` remains the historical design harness
with synthetic property values. Neither supplies values to live mode or activates
on failure. Only appearance persists in browser storage; scientific inputs and
shortlists remain transient. CIF cache persistence is separate and explicit.

## Verification and handoff

For local tests, the existing ignored scientific inputs must be available; their
absence is a prerequisite blocker, never permission to regenerate them. In this
validated worktree they are mounted from the preserved scientific checkout.
With the complete application running:

```bash
export PYTHONPATH="$PWD/.cache/structural-deps:$PWD/src:$PWD/secondary:$PWD/inference"
export DYLD_FALLBACK_LIBRARY_PATH="$PWD/.cache/openmp/libomp/23.1.6/lib"
make lint
make test
npm --prefix apps/anisometric test
VITE_SCIENTIFIC_API_PORT=8769 VITE_STRUCTURE_API_PORT=8770 npm --prefix apps/anisometric run build
npm --prefix apps/anisometric run format:check
ANISOMETRIC_BASE_URL=http://127.0.0.1:4173 \
 ANISOMETRIC_RESULTS_DIR="$PWD/results/milestone8d1/local/browser-review" \
 npm --prefix apps/anisometric run test:browser
.venv/bin/python scripts/verify_milestone8d1_integrity.py --application-port 8769 \
 --output results/milestone8d1/local/integrity-review.json \
 --private-output results/milestone8d1/local/integrity-private-review.json
.venv/bin/python scripts/verify_milestone8b_api_parity.py --application-port 8769 \
 --output results/milestone8d1/local/api-review.json \
 --private-output results/milestone8b/local/m8d1-api-private-review.json
```

Provider regression uses deterministic test-only local responses and retained,
attributed CIFs, while scientific browser predictions remain genuine. No provider
network request is part of ordinary regression. Explicit real-provider smoke:

```bash
.venv/bin/python scripts/smoke_crystallography.py --online \
 --output results/milestone8d1/local/provider-review.json \
 --private-output results/milestone8d1/local/provider-private-review.json
```

Raw predictions, downloaded/user CIFs, cache, browser screenshots/traces and logs
stay ignored/local. New aggregate receipts preserve historical evidence instead
of overwriting it. The [checkpoint](../../research/MILESTONE_8D1_CHECKPOINT.md)
records exact revisions, actual checks, known limits and review status. The
renderer size warning remains visible. Stop for researcher review before M8D.2.
