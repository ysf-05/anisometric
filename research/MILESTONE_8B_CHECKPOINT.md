# Milestone 8B — local scientific integration

**Completion confirmed, 2 December 2026:** M8B is complete within its local
scientific-integration scope. The completion verification/private delivery section
at the end supersedes the earlier local-only delivery status below. M8C and the
crystal viewer remain unstarted.

2 December 2026. The researcher's explicit M8B instruction supersedes the M8A
stop boundary for local implementation only. No merge, PR closure, deployment,
public release or subsequent milestone is authorised.

## Design consolidation

Started from a clean checkout of `design/8a1-replit`, exactly the reviewed PR #1
head `495549d1d4b186a341f07a5bb6babcbd90778264`. Fetched origin; `main` remained
`81a6babe11f698139226f26ffdc4fb7b08f31c62`. No newer changes existed on either
reference. Isolated branch: `codex/m8b-local-integration`. PR #1 stays open.

Preserved lowercase Newsreader identity, blue starting accent, blue/purple,
light/dark, abstract wireframes, search and navigation. View changes now clear
transient search-focus quieting independently of the deliberate pause setting.
Browser regression covers keyboard submission, home and hash navigation,
explicit pause and reduced-motion preferences.

New browser-computed contrast evidence covers both accents/themes and landing
and workspace surfaces, including landing overrides and conservative gradient
endpoints. It found muted text at 4.498:1 on light secondary surfaces; darkened
that semantic token slightly. Existing M8A receipts and review images remain
unchanged. New evidence: `results/milestone8b/design_contrast.json` and
`design_integrity.json`. This is text contrast verification, not a full
accessibility certification.

Consolidation preserves all existing nonapplication tracked paths except the
`.gitignore` append for private M8B outputs. Fixture adapter/bytes and aggregate
evidence are identical to baseline. All 33 serving-file hashes match the
independently committed M7 receipt. The pinned runtime loads the genuine registry
without reconstruction or fitting. Restricted query outputs stay in ignored
`results/milestone8b/local/`.

## Increment 1 — genuine prediction boundary

Design consolidation revision: `21f5010`. Added a separate
`inference/local_scientific_api` package; no existing scientific-engine file is
changed. Default browser mode is live. Explicit `?mode=synthetic` activates the
preserved development application; transport failures never do so. Research
reads the unchanged aggregate evidence directly, separately from fixture data.

Single and complete batch prediction now use the verified registry/model and
service responses, preserving user IDs, canonical duplicate mappings, individual
formula errors, warnings, unavailable outputs and provenance. CSV parsing and
spreadsheet-safe exports execute in Python. Selection and shortlists use
service-returned property/model/canonical identities, with no fixture lookup.
Loading, unavailable and failure states are visible. Edited input discards old
outputs; generation/abort guards reject late responses. Client abort does not
cancel an in-flight Python calculation.

Actual increment checks: 12 HTTP tests passed (exact direct-service agreement,
CSV/error/identity handling, capability limits, safe exports, missing-service and
failure redaction, host/origin/static isolation, body/workload limits and busy
worker); 13 frontend tests passed; 3 genuine-browser workflows passed; TypeScript
and production build passed. Browser workflows exercise genuine single/batch,
conditional Tc, malformed and mixed CSV, duplicates/user IDs, live selection,
shortlist export and an unavailable registry. No scientific experiment was rerun.

## Increment 2 — ranges, budgets, comparisons and safe exports

The live discovery workflow delegates every ranking and comparison to Python.
Exact target windows come from the registry; arbitrary ranges offer only the
service-supported exploratory midpoint, dispersion and seeded random controls.
Classifier and strict/pure analogue rules are explicitly unavailable outside
the evaluated windows. Tc ranking is explicitly unavailable in the UI and the
HTTP service returns the authoritative `unsupported_screening` error. No Tc
interval, detector or high-Tc discovery claim is introduced.

Comparisons submit the same complete original pool once, including duplicate
and invalid input rows. Python validates/canonicalises it and returns unique
orders, scores/components, budget flags, diversity, paired overlaps and one pool
hash. The browser checks matching population hashes, budgets and input counts;
it does not calculate scientific scores, canonicalisation, features, analogues
or uncertainty. Conventional points and strategy-specific points remain separate.
Classifier scores are not calibrated membership probabilities.

Candidate detail, Explore's composition context and manual shortlist use returned
identities/results. Opening a batch material retains the original service row
and user ID instead of substituting a fixture or an unrelated single-query ID.
Selections are keyed by property/model/canonical identity. Explicit shortlist
exports group by property, re-request the frozen model in Python and use its
spreadsheet-safe exporter/provenance. Input edits, view changes and unmounts
invalidate late successes/failures and pending exports. Abort does not preempt
Python; a busy worker can return a real 429 until it finishes.

`apps/anisometric/REPLIT_INTERFACE.md` reserves the scientific transport, live
adapter, request state and integration for Codex. The independent
`structureDisplay.ts` contract supplies a default unavailable state and requires
verified, separately attributed display-only crystallography if later supplied.
No viewer, structure provider, new dataset, external acquisition or remote Replit
change was implemented or requested through a tool. No structure follows from
composition, analogue relationships, PCA or the abstract wireframes.

## Final checks and receipts

- `make test`: **151 passed**, no failures/skips; 25 upstream warnings. This
  includes all 137 pre-existing scientific tests and 14 new transport tests.
  Final console time: 62.40 s. No frozen experiment, model export or refit ran.
- `npm test`: **17 passed**, no failures/skips (13 preserved tests plus four
  live-client/capability/request-generation tests).
- `npm run test:browser`: **23 passed**, no retries, skips or flaky successes.
  Includes genuine requests, malformed/mixed CSV, duplicate identities/user IDs,
  batch detail identity, safe exports, registry failures, capability boundaries,
  equal-population comparisons, delayed responses, desktop/mobile layout and
  the preserved synthetic design/motion workflows.
- TypeScript/production build, formatting, `make lint` and `git diff --check` pass.
- Browser-resolved contrast: **112 checks**, both accents/themes, landing and
  workspace surfaces, minimum **4.636:1** against normal-text AA. The original
  consolidated `design_contrast.json` is preserved; current colours and CSS hash
  are separately recorded in `integration_contrast.json`. Historical M8A
  receipts, source-bound evidence and research screenshots are unchanged.
- The integrity verifier confirms **516 existing nonapplication baseline paths**,
  **13 protected application paths**, and **33 serving-file hashes** unchanged.
  This includes the scientific source, engine, schemas, frozen research,
  experimental results, protocols/checkpoints, fixture adapter/data/evidence,
  dependency manifests/lockfile, branding assets and backdrop. Only optional
  transport validation packages were added to the existing local Python env;
  all pinned scientific runtime versions still match the serving manifest.
- Five genuine browser screenshots (landing, desktop analysis/discovery and
  mobile analysis/discovery) were inspected. Restricted screenshots, traces,
  CSVs and query results remain ignored under `results/milestone8b/local/`.
  Shareable receipts contain only check summaries, dimensions, filenames/hashes
  and code/environment metadata, never the material outputs.
- Loopback app/font requests returned 200. Direct Vite filesystem requests for
  the private bundle, private query outputs and Git metadata returned 403. The
  scientific server serves no static files. Both active listeners are on
  `127.0.0.1` (frontend 5173, API 8765). The existing frontend server was reused;
  no researcher application/profile was replaced.

Checks exposed a registry-lock race during development mount probes, a restart
bind error and long live provenance hashes overflowing mobile. Registry reads
now avoid the inference lock, local closed sockets permit restart, bind errors
are structured, and long identifiers/hashes wrap with tables scrolling inside
the page. Earlier failing runs are not claimed as passes. One earlier design
browser run also timed out; the final unchanged timeout/retry policy passed all
23 workflows. No assertion, checksum or scientific requirement was weakened.

## Limitations and stop boundary

This is one local scientific integration, not production hosting or a release.
HTTP accepts at most 128 complete input rows (the engine's independent maximum
remains 1,000), one scientific POST at a time, 2,100,000 serialized JSON bytes and
the existing 2 MB CSV limit. Socket I/O has a ten-second timeout; running model
work is not forcibly cancelled. No production latency/concurrency, hostile-host
isolation, authentication or multi-user privacy/security certification is claimed.
The verified installation depends on the existing private serving bundle,
independently trusted digest, pinned Python 3.11 runtime and local OpenMP setup.
No automatic clean-clone reconstruction, refit or cross-platform guarantee exists.

Only appearance persists; input and shortlists are session memory. Exports
recalculate from the saved input/model request and remain restricted local
derivatives. Fine-grained periodic/PCA/network interaction, a structure viewer,
physical mobile devices, Safari/Firefox, comprehensive accessibility review and
all subsequent milestones remain outside this checkpoint. Source/anchor/model/
service permissions, public naming and release restrictions remain as recorded
in `RELEASE_READINESS.md`. The original scientific protocol and historical logs
are byte-identical; these new operational decisions are recorded here separately.

Final remote recheck: main and PR #1 remain at their reviewed revisions; the PR
is open and unmerged. No commits were pushed, main merged, PR closed, deployment
performed or public content published. Stop for researcher review.

## Exact local revisions and changed paths

- Design consolidation: `21f501094f05e49143cf63d2c722a4dcff84730a`.
- Genuine single/batch increment: `ef7989a4f4524a91afb41edbd355d8fc33018547`.
- Complete implementation and tests: `a3e03dd381c938e4424e3b7d5cf7c70fc253df86`.

The following audit-only commit adds integrity/validation/visual receipts and this
revision/file inventory; it changes no application, transport or test code. Its
final SHA is reported in the delivery message. Receipts bind the implementation
revision above; no self-referential commit hash is invented.

Changed paths from the reviewed head (before the final audit-only files):

```text
M	.gitignore
M	apps/anisometric/DESIGN_SYSTEM.md
M	apps/anisometric/README.md
A	apps/anisometric/REPLIT_INTERFACE.md
M	apps/anisometric/playwright.config.ts
M	apps/anisometric/scripts/validate_contrast.py
M	apps/anisometric/src/App.tsx
A	apps/anisometric/src/LiveApp.tsx
A	apps/anisometric/src/SyntheticApp.tsx
A	apps/anisometric/src/components/LiveAnalysis.tsx
A	apps/anisometric/src/components/LiveDiscovery.tsx
M	apps/anisometric/src/components/Research.tsx
A	apps/anisometric/src/data/live.ts
A	apps/anisometric/src/integration/structureDisplay.ts
M	apps/anisometric/src/styles.css
A	apps/anisometric/tests/browser/contrast.spec.ts
A	apps/anisometric/tests/browser/live.spec.ts
M	apps/anisometric/tests/browser/prototype.spec.ts
M	apps/anisometric/tests/components.test.mjs
A	apps/anisometric/tests/live.test.mjs
A	inference/local_scientific_api/__init__.py
A	inference/local_scientific_api/__main__.py
A	inference/local_scientific_api/requirements.lock
A	inference/local_scientific_api/server.py
A	research/MILESTONE_8B_CHECKPOINT.md
A	results/milestone8b/design_contrast.json
A	results/milestone8b/design_integrity.json
A	results/milestone8b/integration_contrast.json
A	scripts/verify_milestone8b_integrity.py
A	tests/test_local_http.py
```

Final audit-only additions: `results/milestone8b/integration_integrity.json`,
`results/milestone8b/validation.json`, `results/milestone8b/visual_review.json`,
and this checkpoint update.

## Completion verification and authorised private delivery

The researcher requested a fresh completion audit, numerical API/Engine parity,
current launch/milestone instructions, and a validated private branch push.
M8B is complete within that local scope. The broader application still has the
explicit limitations below; no subsequent milestone follows automatically.

The Replit design at 495549d1d4b186a341f07a5bb6babcbd90778264 was reviewed in
the prior consolidation and remains an ancestor of this branch. Its approved
identity, accents/themes, wireframes, search and navigation remain. The design
consolidation is 21f501094f05e49143cf63d2c722a4dcff84730a; the complete live
application implementation is a3e03dd381c938e4424e3b7d5cf7c70fc253df86.
Current verification tooling, isolated test receipts and operational instructions
are committed at 2b826064a21aa1d35232de4802c342f784cc79c6.

| Workflow | Completion status |
| --- | --- |
| Investigate / single band gap and conditional Tc | Functional through unchanged ScientificService; real warnings/errors and provenance |
| Discover / complete batch and CSV | Functional with row/user identities, canonical duplicates and mixed-formula errors |
| Candidate detail / shortlist | Functional with returned identities and original batch row/user ID |
| Band-gap ranges, budgets, comparisons | Functional within registry-supported capabilities; all compared rankings use one complete validated population |
| Batch, ranking and per-property shortlist CSV | Functional, explicitly requested and exported safely by Python |
| Research | Functional, separately source-bound aggregate evidence including negative findings |
| Explore | Partial: live composition context only; richer live periodic/PCA/network interactions remain incomplete |
| Crystal viewer | Not implemented; display-only contract/default unavailable state only |

Unsupported Tc detection/interval/analogue/classifier/ranking outputs and
unsupported classifier windows remain explicitly unavailable scientific
capabilities. They are not replaced with fabricated values. Live mode never
activates synthetic fixtures on failure; synthetic mode requires explicit
?mode=synthetic activation and a separate labelled application. The live client's
synthetic-response rejection and unavailable-registry browser tests passed again.

Fresh checks on the verification source above:

- make test: **151 passed** (137 pre-existing scientific tests plus 14 API tests),
  zero failures/errors/skips, 25 upstream warnings; **70.04 s** console time.
- Frontend unit tests: **17 passed**, zero failures/skips.
- End-to-end Chrome browser tests: **23 passed**, zero retries, skips or flaky
  successes. Real prediction/CSV/comparison/export, stale responses, failure
  states, identities, conditional Tc, responsive views and design/motion are covered.
- Production build/TypeScript, formatting, full Python lint and diff checks pass.
- The running application API at port 8765 was compared with a **separately
  instantiated frozen Engine**: **7 cases, 828 numeric values, maximum absolute
  difference 0**. Full prediction/ranking/comparison responses match exactly;
  prediction and ranking CSV exports match byte-for-byte. An independently
  started isolated instance of the same transport also passed all seven cases.
  This is bounded transport agreement, not a new scientific validation study
  or regeneration of frozen experimental parity receipts.
- Rendered contrast: **112 checks**, minimum **4.636:1**, both accents/themes and
  landing/workspace surfaces. New run outputs are isolated; historical committed
  contrast and other receipts were not overwritten.
- Integrity: **514 frozen baseline paths**, **13 protected app paths** and **33
  serving files** unchanged. The two remaining original baseline documents,
  AGENTS.md and the root README, have explicitly authorised operational updates
  bound by exact old/new SHA-256 values. Scientific safeguards and the README's
  existing scientific result sections are byte-identical. No scientific source,
  engine, schema, experiment, model, raw data, fixture or verified evidence changed;
  no model fitting, artifact reconstruction or frozen scientific experiment ran.
- Frontend/font requests returned 200; private bundle/query files and Git metadata
  filesystem requests returned 403. Active listeners remain loopback-only:
  frontend 5173 and API 8765.

Exact commands and current status are in apps/anisometric/README.md. Historical
M8A-only application instructions are preserved in README_M8A_ARCHIVE.md.
AGENTS.md, the root README and research/MILESTONE_8B_INSTRUCTIONS.md now identify
M8B completion and prohibit automatic M8C/viewer progression. The scientific
transport/live state remains Codex-owned per apps/anisometric/REPLIT_INTERFACE.md.

Complete local launch requires the existing private bundle, trusted manifest
digest, pinned Python 3.11 runtime/OpenMP, Node 24.x and both API/frontend processes.
The application README provides exact two-terminal commands and optional built
preview commands. Active frontend: http://127.0.0.1:5173/; API base:
http://127.0.0.1:8765 (client requests only; registry /v1/properties).
Optional built preview: http://127.0.0.1:4173/, when deliberately started with
the same API. A bare clone lacks restricted artifacts; startup never rebuilds
them automatically.

Limitations remain: 128 HTTP input rows, one scientific POST worker, bounded
JSON/CSV sizes and socket I/O, no forced cancellation of running model work,
session-only candidate/shortlist state, no production/multi-user/authentication
certification, and no independent cross-platform, Safari/Firefox, physical
mobile or exhaustive accessibility certification. Richer live Explore and the
viewer remain out of scope. Source/model/service rights, public naming and all
release restrictions remain unresolved. Private branch delivery is not deployment.

Private origin visibility and PR #1/main state were checked. This final audit
commit adds the completion section and aggregate receipts only. The explicitly
authorised push targets **codex/m8b-local-integration**, keeping main and PR #1
unchanged. Its exact final SHA and verified remote push status are reported in
the delivery message; no self-referential commit hash is invented here. Genuine
values, private records/artifacts, screenshots/traces, credentials and raw test
reports remain excluded from the outgoing branch. Stop after M8B.

Completion evidence: results/milestone8b/completion-20261202T092425Z/ (integrity,
application/isolated API parity, contrast and aggregate verification). Source
and output hashes bind the actual run; genuine material values remain local.

## Verified private push

The complete implementation, current instructions and completion verification
checkpoint were pushed successfully to the existing private origin on
2 December 2026. Remote readback exactly matched
**dabe94aa4c5de18f658c6c382135ab95b9f2e8bc** on
**codex/m8b-local-integration**. All tested source hashes still matched.
The complete outgoing Git-object audit checked 66 new text blobs, found no
restricted paths, credential-pattern matches or unexpected binary blobs, and
confirmed unchanged scientific source/schemas/fixtures. Private model/record/query
outputs and credentials were excluded. Main remained at 81a6babe11f698139226f26ffdc4fb7b08f31c62; PR #1 remained open/unmerged
at 495549d1d4b186a341f07a5bb6babcbd90778264.

The delivery receipt in results/milestone8b/completion-20261202T092425Z/private_delivery.json records that observed remote state.
A final receipt-only follow-up commit adds this delivery record and is pushed to
the same private branch; its exact tip SHA is reported in the final response.
No runtime, test or scientific logic changes in that follow-up. M8C and the
crystal viewer remain unstarted; no merge, PR closure or deployment occurred.
