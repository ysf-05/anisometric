# M8D.2 independent scientific review amendment checkpoint

3 December 2026. The authorised amendment is implemented and locally validated.
Stop for researcher review before M8D.3, M8E implementation/acquisition, main
merge, PR closure or deployment. Original M8D.2 and all earlier checkpoints,
scientific methods, results and receipts remain preserved.

## Exact revisions and scope

- Branch: `codex/m8d2-materials-discovery`.
- Reviewed published delivery: `3772c3c30e5bf5c7f16f0c6cc2e152e0e1bfdb5f`.
- Candidate protocol/configuration freeze: `2e45ea5f8eecf93f18825d1383c8e9aeea6461ac`.
- Validated implementation: `33069a64144390f0ab8d965b8aa81e9c37274d1b`.
- The subsequent delivery commit adds only this checkpoint, its instruction link
  and new aggregate receipts. Git HEAD identifies that delivery; receipts bind
  the exact implementation and source hashes, avoiding a self-referential hash.

The protocol/configuration commit preceded amended generator implementation.
Original generator v1 was already delivered and is **not** retrospectively
preregistered. No consumed protected outcomes informed these application rules.
The review ledger records independent numerical checks and distinguishes
confirmed application deficiencies, existing scientific limitations, plausible
risks and optional research extensions. Only the transmitted review amendment,
not the complete independent Claude transcript, was available.

Before delivery, origin remained at the reviewed delivery, main remained
`81a6babe11f698139226f26ffdc4fb7b08f31c62`, and PR1/PR2 remained open/unmerged at
`495549d1d4b186a341f07a5bb6babcbd90778264` and
`34a43a04cf11c9a85b1756027e69c0c76f3447cb`. GitHub now resolves the existing
repository alias to **ysf-05/anisometric**, still private; the configured origin
remains `https://github.com/ysf-05/BandGapAtlas.git`. No repository rename or remote
configuration change was made here. Only this existing integration branch is
pushed. Prior worktrees/branches and unrelated servers are preserved.

## Accepted findings and resulting behaviour

**Operational performance and uncertainty.** Original committed tables confirm
primary full-population MAE **0.4756967068 eV** (921 compositions/740 systems).
The inclusive base-predicted 0.8–2.5 eV population has **318/247**, MAE
**0.7154920942 eV**, R² **0.1885998219**; fractions MAE is **0.7074836657 eV**.
Frozen mask/join code and a read-only audit of hash-committed prediction identities
confirm the identical 318 sample/canonical pairs and composition-balanced estimand.
No labels or new outcome statistics were used for that identity audit. The small
ordering reversal is descriptive, without a new significance/superiority claim.
The original primary endpoint and full-population fractions result are unchanged.

Research, Investigate and Discover now prominently distinguish these populations.
Standard nominal-90% intervals historically covered **90.6623% overall** and
**83.9623% operationally**, with mean displayed widths **2.0782401183** and
**2.6483455860 eV**, respectively. All five displayed predicted-gap-bin figures
are checked against original aggregates. Compatible conventional live intervals
also show applicable historical bin coverage/count/width and the supplied current
interval width. Bin upper endpoints are exclusive; the operational 2.5 eV endpoint
is inclusive. Context is withheld for incompatible models, intervals, corrected
points, synthetic results and Tc. Historical subgroup coverage is secondary,
not conditional conformal calibration, an individual success probability or a
coverage guarantee under chemistry shift. No quantile or interval method changed.

**Candidate identity before ranking.** The separate application review contract
uses authoritative frozen-service flags for supplied queries only. Default
band-gap discovery excludes fitting, evaluated, other benchmark-known and invalid/
unresolved rows. The UI explicitly shows original and eligible populations,
exclusive category counts, overlapping native flag counts, original IDs/aliases,
review hash and errors. Not identified within available references never means
novel, temporally independent or chemically valid. No searchable training catalogue
or measurements are exposed. Successful full-input predictions remain usable
when review fails or the eligible population is empty.

Default comparisons and exports recheck the acknowledged review hash and use the
same complete eligible population for every strategy. Changed/reordered inputs
and empty populations fail explicitly. Eligibility JSON preserves original-to-
eligible row mappings beside the separate source manifest and scientific CSV.
Explicit unrestricted research comparison retains the prior full-input UI/legacy
route behaviour, including invalid-row placeholders; only valid unique compounds
rank. The new wrapper's research API uses its explicitly returned valid-row list.
Both behaviours preserve original user IDs and are tested; raw scientific routes
remain unrestricted research primitives. No frozen score/ranking logic changed.

**Exploratory compatibility restrictions.** Generator v2 retains bounded,
deterministic, single-species same-main-group replacement and exact relative
stoichiometry. It now requires a shared nonzero signed tabulated common oxidation
state and preserves strict tabulated Pauling ordering against unchanged species.
Hydrogen interchange, missing/tied tables and table/version drift are explicitly
unsupported; rejected targets retain reasons, and a fully rejected recipe stays
empty. Rules and source/version/hash evidence were frozen before implementation.
These are project heuristics, not established chemical validity criteria: real
compounds can be rejected and implausible ones accepted. No oxidation assignment,
neutrality solver, stability, structure, synthesis or novelty proof is claimed.
Suggestions remain exploratory, with no inherited ranking hit-rate guarantee.

**External evidence and deferred recommendations.** COD metadata, parsed CIFs,
user inputs and hypotheses remain distinct. Failed lookup does not establish
novelty; absent stability is unknown. Materials Project and empirical substitution-
frequency approaches remain assessed extensions, with no new credentials, package,
dataset, model or energy calculation. The separate M8E feasibility note covers
measurement/source/time/estimand provenance, duplicate and chemical-system overlap
screening, fixed external diagnostics, predetermined splits, Linux reproduction
and independent rights gates. No acquisition, refitting or M8E experiment occurred.

## Actual validation

| Check | Result |
| --- | --- |
| `make test` | **260 passed**, zero failures/skips, 33 warnings, 50.25 s; all existing scientific/API/structural/discovery tests plus 13 review tests |
| Review Python tests | **13 passed**, 7.34 s; identities, aliases, modes, HTTP errors, missing service, empty/stale pools, exact evidence, chemistry rules/table drift |
| `npm --prefix apps/anisometric test` | **49 passed**, zero failures/skips; six new evidence/identity/adapter tests |
| Combined Chrome browser suite | **86 passed**, zero retries/skips/flaky cases, 158.962 s; all prior 78 workflows plus eight review workflows |
| TypeScript and configured Vite build | Passed with scientific port8771/structure port8772; renderer568.30 kB /141.03 kB gzip, existing size warning retained |
| Ruff / Prettier / Git whitespace | Passed |
| Frozen integrity | **680** protected baseline paths, **33** serving files, trusted manifest and scientific runtime unchanged; **36** reviewed viewer/catalogue/fixture/contract paths unchanged |
| Legacy prediction/ranking HTTP parity | **7 cases /828 numerical values**, exact responses and CSV; max difference0 |
| Exploration HTTP parity | **6 cases /1,527 values**, exact after the existing declared private-anchor-only redaction; max difference0 |
| New eligibility HTTP parity | **2 modes /343 values**, exact independently instantiated ScientificService comparisons/CSV and authoritative flags; empty/stale errors verified; max difference0 |
| Prepared source-population parity | **3 pools /497 values**, exact prediction/comparison/CSV/provenance and canonical/original IDs; max difference0 |
| Original evidence / subgroup identity audit | Exact original selectors/hashes and identical318 sample/canonical pairs; no metric recalculation or calibration |
| Launcher `--check` | Trusted hashes/runtime verified, no servers or inference started by check-only mode |
| Rendered contrast | Both accents, appearances and landing/workspace surfaces pass the existing browser checks; new receipt, historical receipts untouched |

Browser predictions are genuine scientific responses; provider regressions use
explicit deterministic test doubles. No provider data was downloaded or real-provider
smoke rerun for this amendment. Existing labelled online smoke evidence remains
historical. Live failures never activate synthetic fixtures or replace a source.
Unsupported classifier windows and Tc discovery/ranking/detection/intervals remain
unavailable; genuine conditional Tc and existing linked workflows remain usable.

The initial targeted browser run exposed a redundant research-mode selection that
could issue a second identity review while the worker was occupied. A same-mode
state guard fixed it; the original stale-response assertions remain intact. The
full-run startup attempt then collided between the launcher and Playwright's dev
server. It was interrupted and restarted after the launcher reported ready; the
final 86-case run passed against the complete owned application. A CSV test's
broad text match was corrected to inspect the actual user-ID column, retaining
its intended exclusion check. No failures or warnings are suppressed.

Environment: Mac, Python3.11.17, Node24.20.0, npm11.19.0,
Chrome158.0.8127.89; existing pinned scientific runtime, separate Gemmi0.7.5 target.
Warnings include existing scientific-library notices and the explicit missing-He
Pauling-value case. No clean Linux, other browser/device, exhaustive security/
accessibility or prospective materials-performance claim is made.

New permitted receipts are under `results/milestone8d2-review1/`. Full logs,
genuine reference/query outputs, source records, screenshots/traces, cache and
private artifacts remain ignored/local; exact source hashes and aggregate-only
counts/verification are committed. No historical receipt was overwritten and no
protected experiment, model, artifact or schema was regenerated.

## Launch and handoff

With existing authorised private scientific prerequisites and installed frontend/
separate parser dependencies, launch the complete application:

```bash
cd /Users/yusufsami/Pythonprojects/BandGapAtlas-m8d2-materials-discovery
python3 scripts/run_anisometric.py \
  --science-root /Users/yusufsami/Pythonprojects/BandGapAtlas \
  --api-port 8771 --structural-port 8772
```

Application **http://127.0.0.1:4173/**; scientific API **http://127.0.0.1:8771**;
structural/candidate API **http://127.0.0.1:8772**. The current review session adds
`--structure-cache /Users/yusufsami/.cache/anisometric/m8d2-review-cache`.
The [application README](../apps/anisometric/README.md) documents exact dependency,
check-only, build, launch and verification commands. A fresh clone alone cannot
infer; missing private prerequisites fail honestly without reconstruction/refit.
Do not start tests that compete for the single scientific worker concurrently.

[Independent review ledger](INDEPENDENT_REVIEW_1.md),
[frozen candidate protocol](M8D2_CANDIDATE_PROTOCOL_REVIEW1.md),
[M8E feasibility only](M8E_FEASIBILITY_REVIEW1.md),
[current instructions](MILESTONE_8D2_INSTRUCTIONS.md) and
[Codex/Replit interface](../apps/anisometric/REPLIT_INTERFACE.md) define the boundary.
No Replit task/message was sent; transport, live adapters, identity/request state
and API integration remain Codex-owned. Replit's later refinement consumes supplied
display/provenance metadata. No wholesale redesign or renderer change was made.

Remaining limitations include incomplete benchmark references (absence is not
novelty), retrospective subgroup diagnostics without conditional guarantees,
unvalidated generator utility/false positives and negatives, bounded COD retrieval,
expiring transient provenance, private local prerequisites and a single-user Mac
runtime. Main merge, PR closure, public deployment, M8D.3 and M8E remain unstarted.
