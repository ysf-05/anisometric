# Final functional completion — combined M8D.3–M8D.4

4 December 2026. The researcher authorised one final engineering milestone and a private isolated-branch delivery, then a stop for functional review before Replit visual refinement. This checkpoint records the finished scope. Aggregate receipts bind the validated implementation; exact delivery identifiers are recorded at the end.

## Baseline and preservation

Branch: `codex/m8d4-functional-completion`, isolated worktree `/Users/yusufsami/Pythonprojects/BandGapAtlas-m8d4-functional-completion`, from completed M8D.2 gate **a0b369ec5cb17c7b451c65d446cb0c42d67ede63**. The original audit was verified against the owning code before the fixes. The [authorised final brief](MILESTONE_8D4_INSTRUCTIONS.md) supersedes earlier operational stops for this combined functional scope only.

The M8E branch/worktree remains separately preserved at `65efebf7ef032c406faff6bff4ca75797a516453`, with its source archive, original pilot, curation database, infrastructure and documentation. Its existing uncommitted audit documentation was not reset or overwritten. No curation work or external predictive evaluation resumed. The product branch starts from M8D.2 rather than merging curation code.

Frozen scientific engine/service, schemas, configurations, weights, preprocessing, calibration/quantiles, ranking parameters, candidate chemistry protocol, historical experiments/evidence, paper/SI and the reviewed renderer/catalogue/geometry remain unchanged. The integrity gate checks **701 protected baseline paths and all 33 native serving files**. Application wrappers/local storage/view state are the changed boundary. No new property/model/provider, research-model refit, recalibration, outcome-based tuning, public deployment or main merge is included.

## Completed functionality

| Area | Delivered behaviour |
| --- | --- |
| Local projects | Standard-library SQLite outside Git/static assets; explicit create/save/open/rename; research notes; recoverable delete/restore; revisions/conflicting-write detection; schema/content checksums; bounded import/export and offline recovery draft. No accounts, cloud or additional service daemon. |
| Saved investigations | Exact supplied response, original row/user/canonical identity, model/serving provenance and capture time. Reopen from shortlist/history without prediction. Each saved investigation retains its own independently selected phase/reference; changing another investigation does not replace it. |
| Shortlists | Named per-project lists, selection notes and originating range/budget/strategy/mode/pool context; canonical material identity with explicitly attached multiple source sightings; direct reopen; safe snapshot CSV/source exports; compatible comparison. |
| Candidate populations and runs | Source recipe survives navigation; original/eligible populations, aliases, exclusions, provenance, configuration, supplied rankings and engine parameters remain in the snapshot. Capture separate candidate runs before editing and reopen without inference. Production server-issued populations survive service restart; saved project source snapshots outlast their server retention. |
| Structures | Existing COD retrieval/verification and original CIF import/export retained. Selected independent record metadata and byte-exact CIF attachments can be saved in the project, independently of ordinary cache eviction. Pending/missing attachments are explicit. Saved phase/source conditions remain separate from composition predictions. |
| Material comparison | Two to four saved/shortlisted materials; same property/units/model/serving hash required. Conventional point/compatible interval, variability/error scale, composition, analogue, source/support/identity warnings and independent crystallographic metadata/conditions/checksum. No new winner score or structure-specific estimate. |
| Scientific exports | Versioned project JSON includes ordered inputs, scientific/source/eligibility packets, screening settings, saved runs/lists, notes and structural attachments. Python-safe saved prediction/ranking/shortlist CSV does not run prediction; an explicit historical-snapshot column is added. Original scientific CSV endpoints stay byte-exact. A concise Markdown summary retains scientific qualifications. Imported/recovery records remain unverified historical snapshots. |
| Explore continuity | Retained exact compatible projection/periodic packets and bounded network/display context; tab, filters, camera/colour and selection survive navigation/project save. Filters remain display-only. |
| Reliability | Scientific requests from one tab are serialised with explicit deadlines and existing generation/abort guards; abort does not claim Python cancellation. Busy/error recovery remains honest. Project operations do not acquire the scientific worker. Unavailable preference storage does not prevent live app mounting. Unsupported Tc ranking controls are absent; invalid numeric ranking inputs are stopped before scientific work. |
| Replit readiness | Complete workspace/state/ownership handoff. New `/research-preview.html` reuses Projects/Comparison components through an explicitly injected memory-only synthetic client, without scientific/project/provider APIs or restricted artifacts. Existing general and structure preview surfaces remain labelled and separate. |

## Functional audit disposition

| Audit issue | Disposition |
| --- | --- |
| F1 session loss | Resolved by explicit project saves/reopening; current draft versus saved snapshot is visible. |
| F2 expiring provenance | Resolved for saved records/exports and normal production restart. Retained source service has a documented 256-population bound; source-edit operations beyond retention require a new explicit preparation, while the old project evidence remains. Standalone/test services retain their old expiry semantics. |
| F3 reset source controls | Resolved by parent-owned persisted recipe; visible controls follow the actual saved preparation. |
| F4 shortlist/structure return paths | Resolved by reopen actions and investigation-specific structure snapshots/attachments. |
| F5 one-origin selection records | Resolved by explicit additional source sightings and saved selection context/notes; canonical shortlist identity is retained. |
| F6 missing material comparison | Resolved with compatible evidence table and linked inspect/shortlist actions. |
| F7 fragmented/nonrestorable exports | Resolved by complete versioned backup/import plus snapshot scientific CSV and summary. Original source/eligibility exports remain available. |
| F8 >128-item shortlist export | Resolved through serialization of saved rows, with each row's own model/provenance. No screening limit expansion or independently ranked batching. |
| F9 repeated work/lifecycle | Resolved for previously fetched exploration and saved CSV; one-tab request coordination, deadlines and honest busy/stale handling retained. General large-pool speed improvements were not justified by the small warm audit probes. |
| F10 empty eligibility / Tc controls | Original explicit discovery/research-mode recovery preserved; unsupported Tc controls are gated and invalid numeric settings produce an actionable local error. No scientific restriction was relaxed. |
| F11 complexity | Research work is organised into projects, runs, lists and comparison; detailed pairwise strategy overlaps are behind a labelled disclosure. Operational performance/eligibility/uncertainty qualifications remain prominent. Major hierarchy/aesthetic refinement remains Replit's task. |
| F12 storage failure | Preference storage is optional. SQLite write failures/conflicts retain the previous committed project and current draft; recovery export is available without project-service access. |

Periodic-table-to-suggestion and analogue-to-new-query shortcuts, extra providers/models, a general lab notebook, expanded CIF chemistry and automatic background research are deliberately deferred. The milestone closes functional scope rather than creating another feature roadmap.

## Persistence, exports and scientific trust

`anisometric-project-v1` is a separate application contract. Scientific v1.0.0 DTOs and numerical calculations remain authoritative and unchanged. The server records actual scientific response receipts; ordinary local saves cannot introduce altered numerical packets. JSON integral-number representation is normalised for project receipt comparison only (for example, JSON `1.0` versus `1`), without modifying stored numerical values, native hashes or scientific pool IDs. Snapshot schema and original-row checks remain mandatory.

Imported/recovery projects are always unverified historical records, including copies made from an imported project. Checksums detect drift, not source authenticity or experimental validity. Import does not populate the actual-service capture ledger, deserialize models, fetch URLs or make predictions. Explicit later requests still pass through the frozen service/eligibility policy. Saved CSV includes `snapshot_status=historical_snapshot_not_reverified`; it is not a new scientific validation run. Files remain private/local derivatives unless rights are separately resolved.

The store is `~/.local/share/anisometric/projects-v1/projects.sqlite` by default. QA used a separate `~/.local/share/anisometric/m8d4-functional-qa/projects.sqlite` and `~/.cache/anisometric/m8d4-functional-qa`; tests never targeted researcher project or curation databases. Project data is separate from the 64-record / 64 MiB structural cache. No scientific input paths, artifact hashes or arbitrary provider URLs are accepted from project UI requests.

Current bounded scope: 128 original rows per complete scientific pool; 512 provider records; 16 MB server project envelope / 15.5 MB client snapshot; 256 projects including recoverable trash; 256 investigations; 64 saved candidate runs; 32 named lists and 1,024 items/list. Eight fetched exploration populations and 24 network selections are retained as bounded display caches. The production source table retains 256 server-issued populations; a project's saved evidence is independent of that eviction. Use a separate project when a limit is reached. Original predictions are never silently refreshed when opening a project.

## Validation and genuine limitations

Final results are recorded in `results/milestone8d4/validation.json` and `integrity.json`, with private raw logs/captures/outputs excluded under `results/milestone8d4/local/`. Numerical parity scripts keep their genuine outputs under their existing ignored directories and write only aggregate receipts to this milestone. Source hashes bind the validated implementation; documentation-only delivery changes do not alter those tested inputs.

Final checks passed:

| Gate | Fresh result |
| --- | --- |
| `make test` | **270 passed**, zero failures/skips, 34 warnings, 58.75 seconds |
| Frontend tests | **53 passed**, zero failures/skips |
| Complete Chrome browser suite | **97 passed**, zero retries/skips/flaky cases, 207.566 seconds |
| TypeScript / Vite build | Passed; original lazy renderer warning remains (568.31 kB minified / 141.03 kB gzip) |
| Ruff / Prettier / whitespace | Passed |
| Frozen integrity | **701 protected baseline paths** and **33 native serving files** unchanged; scientific safeguards byte-exact |
| Legacy HTTP/scientific CSV parity | **7 cases / 828 numerical values**, full equality and exact legacy CSV |
| Eligibility parity | **2 modes / 343 values**, full equality, exact CSV and empty/stale error handling |
| Prepared-population parity | **3 populations / 497 values**, exact whole-population prediction/ranking/CSV/source manifests |
| Exploration parity | **6 cases / 1,527 values**, exact after the existing disclosed private-anchor redaction |
| Total numerical parity | **3,195 values; maximum absolute difference zero** |
| Actual process restart | Project and server-issued source population reopened exactly without inference/provider calls |
| Real crystallographic provider | **Passed**: 18 metadata matches, one actual independently parsed CIF, exact offline/export/reconversion |
| Real COD candidate sourcing | **Unavailable in the final live checks**: HTTP 503 `provider_unavailable`; a direct fixed-count-endpoint diagnostic independently reproduced an SSL handshake timeout. No replacement population or automatic provider switch/retry. Bounded structure lookup succeeded separately. Provider-dependent availability remains a limitation; deterministic source regressions and retained/offline project workflows passed. |

The live candidate-source failure and explicit operator diagnostic/recheck attempts are retained alongside the successful structure smoke; they are not suppressed or converted to a success claim. The source/provider error path remains a working, tested application state.

 Earlier targeted checks already demonstrated real project reopen, unchanged point values, selected polymorph retention, saved screening/exploration reuse without scientific POSTs, exact local-CIF byte export with structural API unavailable, two-tab stale-write rejection, multiple source sightings, named lists, compatible/mixed-property comparisons, imported/tampered backup handling, recoverable deletion and synthetic preview isolation. An actual launcher stop/restart preserved a project and a server-issued source population exactly, without inference/provider calls for reopening.

Initial failures were retained locally and corrected: a too-coarse queue blocked a newer query behind an abandoned browser response; packet receipt equality needed JSON integer/float representation handling; source-provenance adjacency and newly capability-gated/validated UI expectations were reconciled without weakening scientific assertions; narrow synthetic preview overflow and per-investigation phase selection were fixed. A test launcher/frontend race motivated `ANISOMETRIC_REQUIRE_RUNNING=1` and waiting for launcher readiness. The first Python attempt lacked the local OpenMP path, and the first full new-worktree run lacked ignored historical audit/split CSV prerequisites. Existing original inputs were installed byte-for-byte rather than regenerating research. The legacy reconstruction regression wrote an auxiliary receipt through an initially shared local-results link; subsequent runs used a private copy of writable legacy test prerequisites. No original model, metric or outcome artifact was replaced. Existing regression suites include temporary smoke/fit/reconstruction integrity tests; they are not new research-model fitting/evaluation runs.

Limitations remain: composition-only ambiguity, unverified prospective/external performance, historical subgroup undercoverage, hypothetical suggestion utility unverified, unknown stability/synthesis, restricted rights, unsupported disorder/occupancy/CIF formats, one scientific worker across tabs, explicit manual project saves, bounded local storage and private runtime prerequisites. Saved work/exports require the local project API process but not a working provider or new model execution; recovery JSON is browser-only. The existing large lazy-renderer chunk warning remains. Chrome/macOS is the verified environment; no clean Linux/other-browser, multiuser/cloud, absolute latency, exhaustive accessibility/security or scientific discovery-performance claim is made.

## Launch and design handoff

See [current launch/use instructions](../apps/anisometric/README.md) and [complete Replit handoff](../apps/anisometric/REPLIT_FINAL_FUNCTIONAL_HANDOFF.md). With installed trusted prerequisites:

```bash
cd /Users/yusufsami/Pythonprojects/BandGapAtlas-m8d4-functional-completion
python3 scripts/run_anisometric.py --science-root /Users/yusufsami/Pythonprojects/BandGapAtlas --api-port 8771 --structural-port 8772
```

Application `http://127.0.0.1:4173/`; scientific API `127.0.0.1:8771`; independent structure/source API `127.0.0.1:8772`. Use `--project-store` and `--structure-cache` to select private isolated QA locations. Check-only mode validates existing prerequisites without refit/reconstruction; invalid in-repository project locations fail. Ctrl-C cleans up only owned children; existing occupied ports/processes are not reclaimed.

The complete Replit handoff inventories every workspace, interactions, scientific hierarchy, components, loading/error/unavailable/import states, mobile behaviour, required scientific text, protected integration boundaries and all three explicit preview surfaces. No remote Replit task/message was sent. Stop for final functional review before comprehensive visual refinement; no further major functional/scientific milestone, external curation/evaluation, main merge, PR closure or deployment is initiated.


## Validated implementation and delivery

- Exact validated implementation: **7fa489423264dd051290f9206aeb34ffde8ae3be**.
- Private branch: **`codex/m8d4-functional-completion`**; original baseline **`a0b369ec5cb17c7b451c65d446cb0c42d67ede63`**.
- The following delivery commit adds only this final checkpoint binding, operational stop note and aggregate validation/integrity/parity/provider-availability receipts. Its exact SHA is Git HEAD on this branch and is reported in the delivery response; source hashes bind the implementation above without a self-referential commit hash.
- Before delivery, remote main remained `81a6babe11f698139226f26ffdc4fb7b08f31c62`; the preserved external-validation branch remained `65efebf7ef032c406faff6bff4ca75797a516453`. Existing Git author identity was used. No PR operation, main merge, Replit message or deployment was performed.
- Only the isolated private branch is pushed. Genuine predictions, source records/CIFs, local research/project/curation data, screenshots/traces, logs, caches, native models and credentials remain excluded.
- **Stop here for final functional review.** Comprehensive Replit visual refinement is the next separately reviewed activity, not a new functional/scientific milestone.
