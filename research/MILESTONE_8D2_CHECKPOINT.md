# M8D.2 materials discovery completion checkpoint

2 December 2026. The researcher explicitly authorised M8D.2 in the supplied brief
and completed sections8–11. Local functionality is implemented and validated;
stop for researcher review before M8D.3, main merge, existing PR closure,
public/multi-user deployment or release. Replit remains reserved for later final
frontend refinement. No new training, frozen-experiment regeneration or scientific
method/model/schema changes were performed.

## Exact lineage and review boundary

- Branch: `codex/m8d2-materials-discovery`.
- Exact fetched/published M8D.1 baseline: `cdb0de19beffe174ccb472e339b82d4c41e01370`.
- Main functional implementation: `e66f832e0338c4cb45e28630754b61eddf1ed013`.
- Final functional source and mobile-control regression: `1987c4e76f1f8520db71ab8a823e02eb3fec0930`.
- Later delivery commit adds only this checkpoint, current instruction links and
  new aggregate receipts. Final Git head identifies that receipt commit; receipts
  bind the exact clean functional source and tested input hashes above.

The isolated worktree is
`/Users/yusufsami/Pythonprojects/BandGapAtlas-m8d2-materials-discovery`.
All older worktrees/branches remain intact, including M8D.1 at cdb0de1, unified
M8C.3 at401d24f, Explore atc255595 and viewer/design at34a43a0. Main remains
81a6babe11f698139226f26ffdc4fb7b08f31c62. The private repository was rechecked;
PR1 remains open/unmerged at495549d, PR2 open/unmerged at34a43a0. No newer
published M8D.1 delivery was substituted. Only the new discovery branch is pushed.

The previous Codex-owned M8D.1 launcher was verified by parent PID/cwd and stopped
to reuse allowlisted frontend4173. Earlier design5173 and exploration8766 remain
independent. No browser origin/host restrictions were broadened. Current app:
**http://127.0.0.1:4173/**; scientific API **http://127.0.0.1:8771**; independent
structural/candidate API **http://127.0.0.1:8772**. Active review cache is separate
at `~/.cache/anisometric/m8d2-review-cache`; normal launcher default remains the
existing private `~/.cache/anisometric/structures-v1`.

## Delivered workflows and provenance

Discover retains direct manual/formula/CSV prediction, per-row errors and original
user IDs. The optional Python preparation workflow now supports:

- Documented COD composition metadata using included/excluded elements, exact
  system and distinct-element bounds. Count preflight refuses >512 records;
  at most512 metadata rows/2MB are retrieved. No automatic pagination/bulk CIF
  download. Invalid/flagged metadata, exclusions, records, unique compositions,
  merged equivalents and explicit candidate-limit truncation are distinct counts.
- Deterministic hypothetical same-main-group whole-species substitutions from
  one explicit seed, preserving stoichiometric ratios. Groups1,2,13–17 only,
  at most8 explicit replacements, no combinatorial stoichiometric enumeration.
- Independently parsed/validated local cached CIF compositions, distinguishing
  database records from user files and their unknown rights/experimental status.
- Optional manual/CSV validation/deduplication preserving every original formula,
  row index and user ID in source associations, including canonical aliases and
  explicit invalid-row reporting. Direct unprepared manual inference is preserved.

Authoritative frozen Python validation supplies all identities. Canonical
composition deduplication precedes the explicit1–128 unique limit, retaining all
associated source IDs, references/DOIs, original formulas/IDs, retrieval times,
rights/checksum/verification qualifications. Provider metadata is not experimental
or structural proof. Matching actual cached CIF composition is a separate status.
Generated formulas remain hypothetical; no chemical validity, charge balance,
stability, synthesis feasibility, shared structure/phase or novelty is claimed.
No external property/outcome fields or private training catalogue enter sourcing.

Users review provenance and remove candidates before inference. Server-side
review retains original evaluated row IDs and parent source-population lineage.
The browser submits exactly that complete list once to the unchanged
ScientificService, then verifies returned original IDs/formulas/canonical rows.
Registry-supported target ranges, budgets, strategies and comparisons all use
the same complete validated population. No independent batch ranks are combined.

Investigation/Explore links and saved shortlist entries retain source provenance
from the actual response/row. Structure selection remains independent display
only. Python scientific CSV exports stay unchanged; a separate server-returned
population/shortlist source JSON manifest accompanies them. Join `user_id` plus
`canonical_id`; retain scientific model/pool hash separately from source population
ID. Manifests preserve original pre-dedup user IDs/aliases and all source records.
No client numerical results are accepted as source provenance. Expired source
manifests fail explicitly; no substitute is fabricated.

Candidate parameters/manual edits/property/pool changes invalidate pending source,
prediction, ranking and export responses. A failed source query does not prevent
explicit manual inference. Live never activates synthetic fixtures or switches
candidate source silently. Separate labelled synthetic development surfaces remain
unchanged. Tc sourcing/ranking/detection/intervals remain unavailable; manual
conditional Tc prediction remains supported. Conventional point/correction/base
interval/ensemble variability/score/retrospective-evidence distinctions persist.

## Independent application boundary and security

The new application layer is `local_crystallography/discovery.py`, sharing the
existing sidecar's controlled provider, conservative pacing, permitted metadata
cache, lock and HTTP security. Contract `anisometric-discovery-v1` is separate
from both frozen scientific v1.0.0 and display `anisometric-structures-v1`.
GET status; POST manual/generate/documented/cached/review/export. No scientific
models/bundle/measurements are loaded by candidate preparation. Source bodies
cannot assert arbitrary provider provenance or carry model paths, URLs, targets
or scientific predictions. Review/export select server-retained opaque population
IDs and existing row/canonical IDs. No arbitrary file/server-side URL access.

Only permitted sanitized COD metadata persists locally. User/generation/review
populations are transient:16 snapshots,1.2MB each, one-hour/restart expiry.
Metadata retains original retrieval/hash/rights,24-hour freshness and explicit
refresh/offline access. Fixed HTTPS hosts, safe bounded redirects, conservative
10-second request-start pacing, response/socket/time/workload bounds and redacted
errors are reused. No automatic retry, credential, paid dependency or cloud
service. Source failures leave genuine inference usable. Neither API serves
repository files/private artifacts. The cache remains outside the repository.

## Actual verification

| Check | Actual result |
| --- | --- |
| `make test` | **247 passed**, zero failures/skips,31 existing warnings,60.69s; includes frozen scientific/API/exploration/structural suites plus44 new discovery tests |
| Discovery targeted Python | **44 passed**,3.74s; generation/constraints/source provenance/identity/dedup/removal/expiry/security/cache/provider bounds and malformed responses |
| Frontend | **43 passed**, zero failures/skips; five new discovery contract/whole-population/source-export guards |
| Combined Chrome browser | **78 passed**, zero retries/skips/flaky cases; prior69 preserved plus9 discovery workflows |
| Final discovery/browser review | Nine discovery workflows rerun after the final committed mobile-control regression; non-overlap assertions at390/320px, original IDs/provenance and independent failures included |
| TypeScript/Vite build | Passed; existing lazy renderer568.34kB /141.06kB gzip, ordinary >500kB warning retained |
| Ruff/Prettier/Git whitespace | Passed; original upstream dependency licence is unchanged |
| Frozen integrity | **666 protected baseline paths**, all33 serving files, trusted manifest and pinned scientific runtime unchanged; reviewed viewer/source CIFs/catalogue/fixtures/contracts unchanged |
| Original prediction/ranking API parity | **7 cases /828 numerical values**, exact full responses and CSV, max absolute difference0 |
| Exploration API parity | **6 cases /1,527 values**, exact after existing declared private-anchor-only redaction, max difference0 |
| Prepared-population parity | Generated, manually deduplicated and user-reduced populations: **3 pools /497 numerical values**, exact prediction/comparison/CSV/source manifests and original/canonical IDs, max difference0 |
| Separately labelled real COD smoke |21 source metadata records,3 unique compositions,18 equivalent associations retained, zero rejected/truncated; exact offline candidates and exported provenance; no CIF downloaded or property labels used |
| Actual local browser captures | Real cached COD metadata plus3 genuine scientific rows at1440/320px; no document overflow, source qualifiers visible; final mobile ranking controls inspected |
| Launcher/runtime preflight | Passed with existing trusted bundle/runtime; no refit/reconstruction. Isolated Gemmi target remains separate from scientific Python |

Environment: Python3.11.17, Node24.20.0, npm11.19.0, Chrome158.0.8127.89 on
this Mac; pinned Gemmi0.7.5 in the existing ignored isolated target. Existing
private inputs are mounted through ignored local entries; the reconstruction
receipt has a local independent copy so tests cannot overwrite the original.
No protected experiment or scientific artifact was regenerated. Historical
receipts remain exact. Scientific package/environment locks are unchanged.

Provider regressions use test-only deterministic local doubles over previously
permitted CIFs, never network requests. Browser scientific predictions/rankings
remain genuine frozen-service responses. Real-provider smoke is an explicit
separate `--online` command; count/query outcomes are not scientific validation.
No timings or test failures were suppressed. Initial strict type/import checks
were fixed before passing builds/tests. Browser checks exposed a wrapped-hash,
old minimum-width/select layout issue and then overlapping320px ranking controls;
scoped functional reflow and an explicit non-overlap regression address them.
No prior assertions were removed/weakened; the old structural browser fixture
only gained operator-port awareness so it still runs with the new sidecar port.

New aggregate receipts under `results/milestone8d2/` include validation, frozen/
exploration integrity, legacy API parity, prepared-population parity, real-provider
smoke, rendered contrast and changed paths. Full logs, query values, provider
records, source manifests, user CIFs, cache, screenshots/traces and credentials
remain ignored/local. New Git objects contain code/docs/aggregate hashes/counts,
not downloaded rows, structures or private predictions. Tested-source hashes
allow verification of later documentation-only receipt commits without claiming
an unknown self-referential future commit hash. No remote CI success is claimed.

## Launch, documentation and handoff

Full prerequisite/install/check/launch/test instructions are in the
[application README](../apps/anisometric/README.md). With its frontend and isolated
parser installed and the preserved private scientific environment/bundle present:

```bash
cd /Users/yusufsami/Pythonprojects/BandGapAtlas-m8d2-materials-discovery
python3 scripts/run_anisometric.py \
  --science-root /Users/yusufsami/Pythonprojects/BandGapAtlas \
  --api-port 8771 --structural-port 8772
```

Ports are explicit because launcher defaults remain the M8D.1 defaults; no
existing process is killed automatically. Ctrl-C stops only owned children.
The fresh-clone/private-runtime blocker remains explicit; no digest weakening,
artifact copying/refitting or reconstruction is a recovery path. Current review
launch additionally sets its separate `--structure-cache` path.

[Methodology/provider assessment](MILESTONE_8D2_METHODOLOGY.md),
[current authority](MILESTONE_8D2_INSTRUCTIONS.md) and
[Codex/Replit interface](../apps/anisometric/REPLIT_INTERFACE.md) document source
semantics, mechanisms assessed/omitted, identity/export/security and ownership.
Codex reserves transport/live adapters/canonical selection/request/API integration;
Replit's later refinement consumes supplied display/provenance metadata only.
No remote Replit task/message or design refinement phase was started.

## Limitations, omitted mechanisms and next review

- This is bounded candidate prioritisation, not newly discovered or validated
  materials. Metadata-only structures can include disordered/odd compositions;
  no actual CIF is downloaded merely to source candidates. A valid formula does
  not establish a chemically valid/stable/synthesizable material.
- Only one explicit source recipe is active at a time. No multi-provider/seed
  combinatorial stacking, inferred crystal-site changes, oxidation-state/charge
  filters, arbitrary stoichiometric enumeration or novelty search. Transition/
  f-block/noble-gas generation is unavailable. These are deliberate assessment
  limits, not hidden substitutions or unimplemented advertised capabilities.
- Broad COD queries are refused above512 records. No invented pagination;
  limited retrieval, metadata-reference cache bounds and explicit unique truncation
  can require narrower constraints. Counts and JSON are separate non-transactional
  snapshots; no catalogue completeness or uptime is guaranteed.
- Prepared source provenance expires after one hour/restart/16-snapshot eviction.
  Export it during the session. Existing client scientific results/CSV may remain
  usable after source export expires, with an honest provenance-export error.
  Hashes are corruption/identity checks, not multi-user authentication.
- Materials Project is future-only: API key required by its supported client,
  computed-property semantics distinct, current redistribution terms not verified.
  No MP key/account/dependency/data query or mandatory credential was added.
- Scientific limitations remain frozen: unsupported Tc screening/detection,
  intervals/classifiers/rankings stay unavailable; ensemble variability and
  scores are not calibrated success probabilities; retrospective evidence is
  not prospective performance. Structure is not model input or phase evidence.
- Mac Chrome was exercised; other platforms, Safari/Firefox, physical devices,
  exhaustive accessibility/security and prospective utility remain unverified.
  Some tall full-page Chrome captures repeated viewport tiles; viewport/element captures and DOM tests were used to inspect actual controls, without a full-page fidelity claim. The renderer-size warning persists. This is loopback single-user functionality,
  not a public/multi-user service or native-parser OS sandbox.

Recommended next step: researcher review of complete local source preparation,
provenance, bounds and genuine prioritisation. Assess any wider generation/provider/
persistence functionality separately. Do not begin M8D.3, merge main, close PRs
or deploy automatically.
