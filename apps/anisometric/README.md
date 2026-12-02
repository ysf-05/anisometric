# Anisometric — M8D.2 materials candidate preparation and prioritisation

Current branch: `codex/m8d2-materials-discovery`, from exact published M8D.1
`cdb0de19beffe174ccb472e339b82d4c41e01370`. Previous branches, worktrees,
checkpoints and receipts remain preserved. The researcher explicitly advances
M8D.2; historical stop rules remain in their original files. Stop before M8D.3,
main merge, PR closure or public deployment. Replit remains reserved for final
frontend refinement; there is no application-wide redesign.

Discover now prepares bounded populations from COD composition metadata,
hypothetical same-main-group substitutions, verified local CIF compositions or
reviewed manual/CSV input. Python validates, canonicalises and deduplicates,
retaining all original rows/IDs/source associations. Inspect provenance and
remove candidates before submitting one complete population (maximum128) to
the unchanged ScientificService. Database records are distinct from compositions;
metadata and hypothetical suggestions do not establish experimental materials,
stability, synthesis feasibility, charge balance, structural similarity or novelty.

[Current checkpoint](../../research/MILESTONE_8D2_CHECKPOINT.md),
[methodology/provider assessment](../../research/MILESTONE_8D2_METHODOLOGY.md),
[current instructions](../../research/MILESTONE_8D2_INSTRUCTIONS.md) and
[interface ownership](REPLIT_INTERFACE.md) describe bounds, provenance, actual
validation and remaining limits. All original prediction, ranking, exploration,
shortlist and independent structural workflows remain part of the same app.

## Launch the complete application

Requires Node `>=24.12 <25`, npm, Python 3.11 in the preserved scientific `.venv`,
the existing trusted M7 native serving bundle, and the separately pinned display
parser. A clone alone cannot infer. Missing or changed scientific prerequisites
fail explicitly; do not reconstruct/refit artifacts or replace trusted hashes.

```bash
cd /Users/yusufsami/Pythonprojects/BandGapAtlas-m8d2-materials-discovery
npm --prefix apps/anisometric ci
UV_CACHE_DIR="$PWD/.cache/uv-structures" uv pip install \
  --python /Users/yusufsami/Pythonprojects/BandGapAtlas/.venv/bin/python \
  --target .cache/structural-deps --no-deps \
  -r inference/local_crystallography/requirements.lock
python3 scripts/run_anisometric.py \
  --science-root /Users/yusufsami/Pythonprojects/BandGapAtlas --api-port 8771 --structural-port 8772 --check
python3 scripts/run_anisometric.py \
  --science-root /Users/yusufsami/Pythonprojects/BandGapAtlas --api-port 8771 --structural-port 8772
```

Install dependencies before starting servers. Gemmi 0.7.5 is loaded only by the
separate structural service, not installed into the frozen scientific runtime.
The launcher verifies trusted science hashes/runtime and starts only owned children:

- Application: **http://127.0.0.1:4173/**.
- Scientific API: **http://127.0.0.1:8771**; registry `/v1/properties`.
- Structural API: **http://127.0.0.1:8772**; `/structures/v1/status`.

API status routes work for API clients; direct browser navigation is deliberately
rejected by fetch-metadata restrictions. Ctrl-C stops only this launcher's children.
Occupied ports are reported and never reclaimed. Browser origins remain exactly
loopback 4173 and 5173; no public host is enabled. Original design 5173 and prior
exploration API 8766 are independent and preserved.

`--provider granada` (default) and `--provider cod` select fixed COD destinations;
no URL is accepted. No automatic provider switch/retry occurs. `--structure-cache`
selects a dedicated directory **outside the repository**, default
`~/.cache/anisometric/structures-v1`. The active validation session instead uses
`~/.cache/anisometric/m8d2-review-cache`, keeping review data separate.
`--no-structures` explicitly runs scientific-only mode with the five offline
references; dynamic controls show service failure if used. It is not a fallback.
Scientific/structural ports are operator flags; frontend ports remain allowlisted.
Set both `VITE_SCIENTIFIC_API_PORT` and `VITE_STRUCTURE_API_PORT` for manual dev/build.

A standalone structural service needs no scientific bundle:

```bash
PYTHONPATH="$PWD/.cache/structural-deps:$PWD/src:$PWD/secondary:$PWD/inference" \
  /Users/yusufsami/Pythonprojects/BandGapAtlas/.venv/bin/python \
  -m local_crystallography --provider granada --port 8772 \
  --cache-dir "$HOME/.cache/anisometric/structures-v1"
```

For a built frontend, keep the two APIs running, stop only the owned dev frontend,
then run `VITE_SCIENTIFIC_API_PORT=8771 VITE_STRUCTURE_API_PORT=8772 npm --prefix
apps/anisometric run build` followed by `npm --prefix apps/anisometric run preview`.
Other native platforms remain unverified. No installs or downloads are automatic.

## Working workflows

| Workflow | Current local behaviour |
| --- | --- |
| Investigate | Genuine band-gap or conditional Tc response; conventional point, compatible base intervals, ensemble SD/error scale, analogues, support, warnings/provenance and shortlist |
| Structures | Five verified offline COD references; explicit composition search, multiple provisional metadata matches, actual bounded CIF verification/selection, interactive viewer and provenance |
| Local CIF | Local-only import, Python composition validation, user-supplied/unknown-rights label, verified cache and byte-exact original CIF export |
| Offline | Explicit offline metadata/verified-record access with original retrieval times; bounded private on-disk cache survives restart |
| Discover | Manual/CSV inference plus Python-reviewed COD metadata, hypothetical substitutions and cached-CIF sources; source constraints, canonical dedup/provenance/removal, complete-pool band-gap ranking/comparisons and separate source manifests |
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

## Materials discovery workflow

1. In Discover choose a target band-gap range and budget; supported ranking
   strategies still come from the scientific registry.
2. Choose a candidate source. Manual/CSV input continues to work directly;
   optional **Prepare candidate population** validates/deduplicates it first.
   COD needs included elements or an exact chemical system. Generated suggestions
   need a valid seed, one species to replace and explicit same-main-group targets.
   Verified local CIF mode uses only separately validated cached files.
3. Apply inclusion/exclusion, exact-system/count constraints and a unique-composition
   limit. Prepare, review the source counts/provenance/errors/truncation, and remove
   unwanted rows. No inference is triggered by sourcing. New parameters or manual
   edits clear obsolete results; there is no source-failure fallback.
4. **Predict candidate pool** evaluates exactly the reviewed population. Compare
   supported strategies on that same complete population, inspect a candidate in
   Investigation/Explore, and add it to the shared shortlist. Source provenance
   follows the original response/row, without making structures model inputs.
5. Export the Python scientific CSV and **population provenance JSON** as separate
   local files. Join by `user_id` and `canonical_id`; original pre-dedup rows/IDs,
   record IDs, formula aliases, references, retrieval/hash/rights qualifications
   remain in each candidate's source list. Ranking CSV retains its scientific
   `pool_hash`; the manifest has a separate source `population_id`. Shortlists
   have a corresponding **Export shortlist provenance JSON** action.

COD queries first request the documented count; above512 records they stop and
ask for narrower constraints. Up to512 metadata rows/2MB are retrieved in one
query, no invented pagination or bulk CIF download. Deduplication precedes the
1–128 candidate limit; any truncated unique compositions are counted explicitly.
COD-ID order is not a scientific ranking. Metadata searches and actual cached
CIF validation are distinct, including each original retrieval time/checksum.
Only whitelisted bibliographic/composition metadata enters preparation, never
external band gaps, outcomes or protected training labels.

Suggestions replace one complete element species while retaining stoichiometric
ratios; supported groups1,2,13–17 only. No stoichiometric enumeration, transition/
f-block/noble-gas substitution, site selection, charge-balance filter or novelty
search is implemented. These mechanisms were assessed separately and omitted
where they would require unestablished assumptions. The mechanism changes no
strict analogue eligibility or residual correction.

Candidate preparation uses the separate `anisometric-discovery-v1` contract at
`/discovery/v1/` on the structural sidecar, sharing its fixed provider, pacing,
worker and bounded permitted-metadata cache. It loads no scientific models or
training catalogue. Reviewed populations are transient (16 snapshots, one-hour
TTL or service restart). Export the source manifest during the session; expired
manifests give an explicit error while existing scientific CSV inference remains
usable. Generated/user populations are not persisted to disk by the application.
Only permitted COD metadata is cached locally. Sources and predictions are never
silently replaced or combined with synthetic results. Materials Project remains
an assessed future provider, with no account, credentials, package or API call.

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
VITE_SCIENTIFIC_API_PORT=8771 VITE_STRUCTURE_API_PORT=8772 npm --prefix apps/anisometric run build
npm --prefix apps/anisometric run format:check
ANISOMETRIC_BASE_URL=http://127.0.0.1:4173 \
 ANISOMETRIC_RESULTS_DIR="$PWD/results/milestone8d2/local/browser-review" \
 npm --prefix apps/anisometric run test:browser
.venv/bin/python scripts/verify_milestone8d2_integrity.py --application-port 8771 \
 --output results/milestone8d2/local/integrity-review.json \
 --private-output results/milestone8d2/local/integrity-private-review.json
.venv/bin/python scripts/verify_milestone8b_api_parity.py --application-port 8771 \
 --output results/milestone8d2/local/api-review.json \
 --private-output results/milestone8b/local/m8d2-api-private-review.json
```

Provider regression uses deterministic test-only local responses and retained,
attributed CIFs, while scientific browser predictions remain genuine. No provider
network request is part of ordinary regression. Explicit real-provider smoke:

```bash
.venv/bin/python scripts/smoke_crystallography.py --online --port 8772 \
 --output results/milestone8d2/local/provider-review.json \
 --private-output results/milestone8d2/local/provider-private-review.json
```

Raw predictions, downloaded/user CIFs, cache, browser screenshots/traces and logs
stay ignored/local. New aggregate receipts preserve historical evidence instead
of overwriting it. The [checkpoint](../../research/MILESTONE_8D2_CHECKPOINT.md)
records exact revisions, actual checks, known limits and review status. The
renderer size warning remains visible. Stop for researcher review before M8D.3.

Additional prepared-population parity (with both APIs running):

```bash
.venv/bin/python scripts/verify_discovery_parity.py --scientific-port 8771 --source-port 8772 \
 --output results/milestone8d2/local/discovery-parity-review.json \
 --private-output results/milestone8d2/local/discovery-parity-private-review.json
.venv/bin/python scripts/smoke_discovery.py --online --port 8772 \
 --output results/milestone8d2/local/real-provider-review.json \
 --private-output results/milestone8d2/local/real-provider-private-review.json
```

The second command is a separately labelled real-provider smoke, never ordinary
regression. Run scientific parity and browser suites sequentially against the
single scientific worker. Test providers are deterministic local doubles; actual
scientific browser values still come from the frozen engine.
