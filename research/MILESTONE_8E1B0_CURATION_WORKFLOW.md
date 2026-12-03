# M8E.1B.0 — workflow ready for researcher-led curation

Date: 3 December 2026. Branch: `research/m8e1-external-validation`. The software and local review queue are ready. **No real observations have been human-reviewed or confirmed.** The initial20-case curation outcome report is deliberately unavailable. M8E.1A's conditional go for researcher-led curation and no-go for predictive evaluation remain unchanged.

## Revisions and authorised scope

- Completed M8E.1A baseline/delivery:`277f5ccd743503920153545da2f5d63847386996`.
- M8E.1A validated implementation:`5945ca35d7bf634887f5f6efcb7a0b42768bd06d`.
- M8E.1B.0 policy/scope checkpoint before implementation:`4d444ba7783d050cb3a832f84b715cba130c2416`.
- Initial M8E.1B.0 implementation:`7e720ca3718cfb404fbf7eaa66babe9bd34be1a0`.
- Final validated implementation, including explicit unverified extractor notes/source access wording: `159c8c2693dcb77c8a186113ecad6d61a55012c6`.
- The subsequent delivery commit containing this checkpoint and aggregate receipts is identifiable with `git log -1 --format=%H -- research/MILESTONE_8E1B0_CURATION_WORKFLOW.md`; its exact hash is reported at handoff. It cannot embed its own hash.

The latest researcher brief authorises this narrow workflow beyond the earlier feasibility stop. AGENTS scope and the ignored local directory were updated explicitly. Scientific safeguards are byte-identical. Earlier policies, feasibility protocols/checkpoints, source audits, experiments, application features and receipts remain historical evidence and were preserved.

## Delivered workflow

`research/curation/` supplies a small dependency-free Python standard-library HTTP server, SQLite review store and plain local HTML/JS form. It is separate from the Anisometric scientific and structural APIs. No predictive engine or service is instantiated. The frozen Python formula validator is used only to establish canonical identity when a researcher submits an eligible verified formula; JavaScript performs presentation and interaction only.

The original seeded 100-record pilot is copied into a checksum-bound private snapshot without changing original rows/order. Reviewable IDs bind original pilot SHA256, order and source row index. Only the first 20 are editable. Records21–100 remain retained and inaccessible as review records; their opaque IDs/order can be duplicate targets. Potential exact-composition/source-value duplicate associations never merge records or establish duplicate measurement identity. No easier cases are substituted.

The interface displays original extraction/value/units/confidence, bibliographic DOI/date, cached lawful source text and sentence/reference leads where available, provisional membership/duplicate context and explicit unavailable metadata. Original measurement DOI/date, comparability and scientific eligibility remain separate human judgements. Copying formula/value/units is provisional and leaves criteria unanswered. The original source-article date is not silently treated as the measurement date. Corrected-formula membership requires renewed identity review.

Drafts, last submitted decisions, versions, times and human-confirmation flags remain separate. Each submit requires a record-specific human attestation, role, reason and supporting source/access location. Eligible additionally requires all seven evidence criteria yes, distinct-measurement judgement, a frozen-policy-supported verified formula, positive finite singleton value with units and original measurement DOI/date establishing the agreed temporal criterion. Missing method/conditions are never invented; comparability remains the researcher's responsibility. Other states preserve exclusion, uncertainty, blocked access and pending. State revisions remain audited; no review is created on the researcher's behalf.

The proposed inclusive temporal cutoff is1 January2019, from the M8E.1A draft. **It remains unconfirmed.** Researcher acknowledgement is required before eligible submissions. It locks after the first submitted decision action; settle it before adjudicating. No real setup acknowledgement has been submitted by automation.

## Evidence assistance and rights

The original first 20 contain19 distinct source-publication DOI leads. Bibliographic metadata is now cached for all 19, reusing prior evidence. Two permission-checked Creative Commons original texts are cached locally. These are source-availability counts, not verified measurement counts, original-experiment classifications or researcher source-access success rates. Failure details are counted in `source_assistance.json`; inaccessible/ambiguous evidence remains unresolved.

Collection is opt-in, bounded to the first 20's public DOIs, uses conservative pacing, existing checked HTTPS destinations/redirects,20-second socket timeout,60-second request deadline,3MB per response and no retries. Full text requires matching DOI, an OA route, explicit CC metadata and an article-licence recheck. Cached source associations, extracted sentences, all downloaded metadata/text and original XML remain ignored/private. No external request sends formulas, values, benchmark membership, reviewer decisions or private identities. No records or source text were sent to third-party AI services.

Crossref bibliographic fields are leads, not permission to redistribute underlying articles; [Crossref REST documentation](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) describes the metadata service. [Europe PMC REST documentation](https://europepmc.org/RestfulWebService) describes its search/full-text mechanisms. Original M8E.1A permissions assessments remain unchanged. No paywall bypass, restricted acquisition or source-record redistribution occurred.

## Local boundary and persistence

The server binds127.0.0.1 only, enforces an exact loopback Host/Origin and session cookie plus ephemeral CSRF token, supplies no CORS access, blocks framing/remote scripts, disables caching/logging of private requests and serves only three fixed UI assets and scoped data routes. It never serves repository files or arbitrary paths. There are at most eight request worker threads, bounded bodies and socket timeouts. Mutation bodies cannot supply filesystem/model paths or scientific artifacts; bulk confirmations are unsupported. Stale versions return409; unexpected failures return a generic structured error without private paths or records. Source/user content is rendered as text, and DOI links are constructed on the fixed DOI resolver origin.

The ignored SQLite database/source snapshot, append-only hash-linked decision trail and local private exports use restrictive permissions. Integrity checking catches state/identity/population mismatches and refuses overwrite on initialise. This is a local single-user research aid, not authenticated multiuser hosting or independent proof of human identity. A local operator with file/code access can modify their environment; the trail is not externally notarised. No tunnel or proxy/public exposure is authorised.

Pause/resume and navigation preserve drafts. A bounded visible-page tool timer drops unattended heartbeat gaps and pauses on hidden pages/navigation/restart. Off-tool reading/access effort is separately human-reported with role/reason. Neither proves attention. Progress/export CLI reads do not pause an active timer. The original pilot is never updated by review actions.

## Reporting boundary

The delivered aggregate snapshot `results/milestone8e1b0/progress_ready.json` contains100 retained records,20 pending, zero drafts, zero human adjudications, zero confirmed eligible observations and zero decision/time audit events. It is a delivery snapshot, not a live count. The audit schema/database are ready; their absence of decisions is intentional.

After 20 nonpending human decisions, the local report includes fixed20-denominator counts/access success/error tags, supplied provenance completeness, verified eligible unique compositions/systems and actual recorded effort. Descriptive Wilson95 retention uncertainty explicitly acknowledges independent-observation assumptions and publication/system/duplicate dependence. It does not estimate model accuracy, composition-cohort yield or successful discovery. A remaining80-case workload estimate requires all 20 actual positive times and effort-completeness acknowledgements; otherwise it remains unavailable. No current retention, access-success, curation-rate or cohort-size conclusion is claimed.

## Actual validation

| Check | Outcome |
| --- | --- |
| New curation state/API/source tests |50 passed; synthetic inputs only |
| Earlier identity/provenance feasibility tests |26 passed |
| Synthetic Chrome browser workflows |7 passed, zero page errors; desktop/mobile reflow, local-only network, post-browser database restart |
| Existing Anisometric frontend preservation suite |49 passed in preserved completed M8D.2 worktree |
| Ruff lint/format, JS syntax and Git whitespace |Passed |
| Baseline application/research/historical tracked files |All 748 protected paths byte-exact against M8E.1A delivery |
| Native serving artifacts |All 33 files byte-exact; trusted manifest unchanged |
| Historical private scientific files |All 228 byte-exact; no deserialisation or model execution |
| Original feasibility private outputs/source archive |Prior checksum-bound outputs/archive and original seeded 100 pilot byte-exact |
| Real queue preparation/initialisation/resume |Original rows/order exact, first 20 editable, no reviews/config confirmations generated |
| Real loopback launch |HTTP200 at127.0.0.1:8781; no-store response |

The Python cases cover persistence, immutable identity/order, duplicate associations/cycles, human/cutoff gates, incomplete evidence, malformed requests, state transitions, fixed population/denominator, stale versions, timer leases/restart/reporting, private export, audit tampering, host/origin/session boundaries and bounded evidence retrieval with deterministic test doubles. Browser cases also cover safe DOI links, escaped untrusted text, provisional copy, draft navigation/reload, explicit attestation/cutoff, late timer responses, conflicting-tab saves, duplicate exclusion, blocked access, separate off-tool time, private export and narrow-screen layout. Test fixture names/labels are explicitly synthetic; automated tests cannot be pointed at the real researcher database.

Initial failures were retained locally: an HTTP-test helper shadowed its imported module; correcting the alias resolved it. Two browser runs identified narrow-screen form overflow; minimum sizing was corrected and the same reflow assertion subsequently passed. No assertion or scientific gate was weakened.

The historical260-test scientific and86-workflow application browser suites were **not rerun** for this separate curation tool; their original receipts/application code remain unchanged. No scientific numerical evaluation or new inference-parity claim is made. Existing scientific runtime versions match the prior receipt. No new dependencies were installed.

Exact commands/environment/source hashes and local log hashes are in `results/milestone8e1b0/validation.json`; artifact/pilot verification is in `frozen_integrity.json`. New evidence is separate from historical receipts.

## Run and handoff

Use [the researcher guide](RESEARCHER_CURATION_GUIDE.md) for the full review, pause/resume, source-access and reporting instructions. Current launch:

```sh
cd /Users/yusufsami/Pythonprojects/BandGapAtlas-m8e1-external-validation
PYTHONPATH=src:secondary:inference:. .venv/bin/python -m research.curation.server serve \
  --db results/milestone8e1b0/local/researcher-first20/reviews.sqlite --port 8781
```

Open **http://127.0.0.1:8781/**. The prepared workflow is already initialised; do not initialise it again. Review the first 20 in the existing order. Make the scientific decisions yourself and retain blocked/rejected records in the denominator.

Changed paths comprise scoped AGENTS/ignore additions; `research/curation/` source/policy/assets/synthetic tests; `tests/test_curation.py`; the researcher guide/this checkpoint; and four aggregate progress/source/integrity/validation receipts. No pre-existing application/engine/schema/model/manuscript/result files changed. Private records, source extracts, reference identities, researcher tables, SQLite/audit exports, genuine screenshots and credentials are excluded. A clone without the authorised local prerequisites cannot reconstruct the pilot automatically.

Stop here, ready for actual researcher verification. No full cohort construction, external prediction/errors/ranks/coverage/evaluation, fitting, recalibration, protected-test reopening or conclusion changes. No main merge, PR closure or deployment. The existing private research branch is the only authorised push destination.
