# Anisometric — local application and isolated viewer preview

M8B implements the approved PR #1 design and genuine scientific integration on
`codex/m8b-local-integration`. It calls the unchanged Python `ScientificService`
through a loopback HTTP transport using the frozen v1.0.0 schemas. Live mode is
the default. No service failure activates synthetic fixtures. Main and PR #1
remain unchanged. The separately authorised M8C.1 viewer-design preview is now
available at **http://127.0.0.1:5173/crystal-preview.html**; it is not integrated
into the live application. See [the Codex viewer handoff](CRYSTAL_VIEWER_HANDOFF.md).

The reviewed design head `495549d1d4b186a341f07a5bb6babcbd90778264` is an ancestor
of this branch. The lowercase Newsreader wordmark, blue starting accent,
blue/purple choices, light/dark appearances, abstract wireframes, central search
and navigation are preserved. Historical design notes are in
[README_M8A_ARCHIVE.md](README_M8A_ARCHIVE.md). Current scientific restrictions
remain in [release readiness](../../research/RELEASE_READINESS.md).

## Launch the complete application

Use this existing verified checkout, Python 3.11 in `.venv`, Node 24.12+ within
24.x, the preserved private serving bundle and its independently trusted M7
receipt. The macOS commands below use the existing local OpenMP library. No
models, private references or raw data are included in the GitHub push. A fresh
clone alone cannot run inference: obtain the authorised local artifacts and
compatible runtime separately. Do not reconstruct/refit missing artifacts or
replace trusted hashes to make startup pass.

Terminal 1 — scientific API, from the repository root:

```bash
cd /Users/yusufsami/Pythonprojects/BandGapAtlas
uv pip install --python .venv/bin/python -r inference/local_scientific_api/requirements.lock
export PYTHONPATH=src:secondary:inference
export DYLD_FALLBACK_LIBRARY_PATH="$PWD/.cache/openmp/libomp/23.1.6/lib${DYLD_FALLBACK_LIBRARY_PATH:+:$DYLD_FALLBACK_LIBRARY_PATH}"
.venv/bin/python -m local_scientific_api \
  --bundle artifacts/local/m7-reference-v1 \
  --trusted-manifest-sha256 4555d86e8366a14b826956133f400b90da9452f5057ecc9bb9e01b356cc40f25 \
  --port 8765
```

Wait for `http://127.0.0.1:8765; ready`. The digest above is the independently
committed M7 receipt's value, not a freshly calculated replacement. Missing or
changed artifacts/runtime leave the service explicitly unavailable (503); the
startup diagnostic identifies the blocker. No automatic rebuild/refit occurs.

Terminal 2 — frontend:

```bash
cd /Users/yusufsami/Pythonprojects/BandGapAtlas/apps/anisometric
npm ci
npm run dev
```

Open **http://127.0.0.1:5173/**. Stop owned foreground processes with Ctrl-C. If
a port is already occupied, reuse the verified service or stop its existing
owned process; neither server silently selects another port. Stop the frontend
before reinstalling npm dependencies, then restart it.

Optional built preview (keep Terminal 1's API running; replaces the dev frontend):

```bash
cd /Users/yusufsami/Pythonprojects/BandGapAtlas/apps/anisometric
npm run build
npm run preview
```

Open **http://127.0.0.1:4173/**. This is a local built preview, not deployment.
The API registry is at **http://127.0.0.1:8765/v1/properties**, accessible to
API clients, for example `curl --fail http://127.0.0.1:8765/v1/properties`.
Direct browser navigation to API routes is rejected by fetch-metadata checks. Both browser origins
are explicitly allowlisted; use the exact loopback IP, not a public host or
`localhost` alias.

## Functional status

| Workflow | Current local status |
| --- | --- |
| Landing, search, navigation, themes/accents and motion controls | Functional; focus lifecycle, deliberate pause and reduced-motion regressions covered |
| Investigate / single formula | Genuine band-gap and conditional Tc predictions, compatible base intervals where supported, analogue/support diagnostics, warnings/errors and provenance |
| Discover / batch and CSV | Genuine complete pools; supplied user IDs, row order, canonical duplicates and per-formula errors retained; CSV parsed by Python |
| Candidate selection and detail | Uses returned identities/results; opening batch detail preserves its original row and user ID |
| Band-gap ranges, budgets and comparisons | Genuine complete-pool rankings, score decomposition, selected/unselected state, diversity, paired overlaps and pool hashes |
| Shortlist and exports | Session shortlist keyed by property/model/canonical identity; explicit Python-safe batch, ranking and per-property shortlist CSV exports |
| Research | Separately source-bound aggregate evidence, including negative findings; manuscript/SI links |
| Explore | Partial: selected composition context is live; richer live periodic-table, PCA and network interactions remain incomplete |
| 3D crystal viewer | Separate M8C.1 design harness at `/crystal-preview.html`; not connected to live predictions |

Evaluated target windows come from the registry. Classifier and strict/pure
analogue ranking are unavailable outside those windows; arbitrary band-gap
ranges offer exploratory midpoint/dispersion/random comparisons only. These
rules do not inherit retrospective precision for a new pool. Comparisons use
one complete validated population; the browser never chunks a pool into
separately ranked subsets or computes scientific scores.

Tc is conditional on known-superconductor sampling. Superconductivity detection,
calibrated Tc intervals, Tc analogue correction/classification and Tc discovery
ranking are intentionally unsupported scientific capabilities, not hidden
unfinished outputs. Ensemble SD is model variability, not calibrated uncertainty
or a success probability. A compatible band-gap interval stays attached to its
conventional base point; analogue correction does not inherit it. Composition
relationships do not establish structure, phase, oxidation state or mechanism.

## Live versus synthetic boundary

Explicit development URL: **http://127.0.0.1:5173/?mode=synthetic#home**, also linked
from Personalise. This loads a separate labelled application/state. Its numbers
and rankings are invented; it is never activated by an HTTP, artifact, model or
validation failure. The live client rejects synthetic responses. Actual loading,
empty, unavailable and failure states remain visible. Late successes/failures
are invalidated after input/property/pool/range changes and navigation.

Only appearance persists in browser storage. Inputs and shortlists are transient
session memory. CSV export is explicit and recalculates through the saved frozen
model request in Python, preserving provenance and spreadsheet-safe text cells.
Genuine outputs, restricted derivatives, screenshots and traces remain local and
ignored under `results/milestone8b/local/`; do not add them to Git.

## Local transport limits

The API serves no files and accepts only loopback hosts and the two browser
origins above. Bodies are bounded at 2,100,000 serialized JSON bytes; CSV text has
the existing 2,000,000-byte limit. HTTP pools are at most 128 input rows, with one
scientific POST worker; the engine's independent maximum remains 1,000 rows.
There are bounded connection handlers and ten-second socket I/O timeouts.
Browser abort discards stale results but does not kill model work; a busy worker
can return 429 until it completes. No fabricated progress or fixture fallback
is shown. Request bodies cannot select model paths or trusted hashes.

No authentication, multi-user service, production performance/security
certification, clean-clone bundle reconstruction or cross-platform guarantee is
claimed. Safari/Firefox, physical mobile devices and comprehensive accessibility
review remain unverified. Source/model/service rights and public naming/release
restrictions remain unresolved. Private branch delivery is not deployment.

## Verification

With both local services running:

```bash
cd /Users/yusufsami/Pythonprojects/BandGapAtlas
make test
make lint
.venv/bin/python scripts/verify_milestone8b_integrity.py
npm --prefix apps/anisometric test
npm --prefix apps/anisometric run build
npm --prefix apps/anisometric run format:check
npm --prefix apps/anisometric run test:browser
```

For independently loaded Engine versus real HTTP numerical parity (no refit):

```bash
cd /Users/yusufsami/Pythonprojects/BandGapAtlas
export PYTHONPATH=src:secondary:inference
export DYLD_FALLBACK_LIBRARY_PATH="$PWD/.cache/openmp/libomp/23.1.6/lib${DYLD_FALLBACK_LIBRARY_PATH:+:$DYLD_FALLBACK_LIBRARY_PATH}"
.venv/bin/python scripts/verify_milestone8b_api_parity.py \
  --output results/milestone8b/local/api_parity.json \
  --private-output results/milestone8b/local/parity_outputs.json \
  --application-port 8765
```

The command verifies the running application API against a separately loaded
frozen Engine. Omit `--application-port` to start an isolated instance of the
same loopback transport instead. It compares full responses/numerical values
for band-gap/Tc predictions, rankings and comparisons,
plus byte-exact safe CSV exports. It preserves frozen experiments/receipts and
writes genuine values only to the ignored private output. This verifies the
tested transport agreement, not a new scientific validation study.

Browser tests use fresh isolated headless Chrome contexts, never the researcher's
active profile. They default to ignored `results/milestone8b/local/`. Set
`ANISOMETRIC_RESULTS_DIR` to an absolute directory under that ignored tree to
retain a separate run. An existing compatible Chromium executable can be selected
with `ANISOMETRIC_BROWSER_EXECUTABLE`. Current contrast checks cover both accents,
both themes and landing/workspace colours; historical committed receipts are not
overwritten. The build includes only code, fonts, explicit development fixtures,
verified aggregates and permitted manuscript PDFs, never private model artifacts
or genuine query outputs.

See the [completed checkpoint and verification records](../../research/MILESTONE_8B_CHECKPOINT.md),
[current milestone instructions](../../research/MILESTONE_8B_INSTRUCTIONS.md),
[design system](DESIGN_SYSTEM.md) and [Replit interface boundary](REPLIT_INTERFACE.md).
The M8B scientific integration remains unchanged. The researcher's subsequent
M8C.1 brief authorises only the isolated viewer/investigation design study.
Its explicit synthetic prediction values are separate from independently
sourced display-only crystallography. The existing scientific API is not
required for that harness, and no failure of the live app opens it automatically.
Stop for researcher design review; do not integrate, merge or deploy it.
