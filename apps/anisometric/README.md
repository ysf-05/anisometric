# Anisometric — Milestone 8C.2 live scientific exploration

M8C.2 extends the validated M8B baseline
`6d4b25be9cd95be0bb743a1cd94ace679dc81c97` on
`codex/m8c-live-explore`. Investigate, Discover and Explore call the frozen
Python scientific boundary through bounded loopback HTTP using the existing
v1.0.0 schemas. Live mode is the default; failures never activate fixtures.
Replit independently owns the future crystal viewer/layout proposal. Main,
PR #1 and that separate workstream are unchanged; stop before M8D.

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
cd /Users/yusufsami/Pythonprojects/BandGapAtlas-m8c-live-explore
uv pip install --python .venv/bin/python -r inference/local_scientific_api/requirements.lock
export PYTHONPATH=src:secondary:inference
export DYLD_FALLBACK_LIBRARY_PATH="$PWD/.cache/openmp/libomp/23.1.6/lib${DYLD_FALLBACK_LIBRARY_PATH:+:$DYLD_FALLBACK_LIBRARY_PATH}"
.venv/bin/python -m local_scientific_api \
  --bundle artifacts/local/m7-reference-v1 \
  --trusted-manifest-sha256 4555d86e8366a14b826956133f400b90da9452f5057ecc9bb9e01b356cc40f25 \
  --port 8766
```

Wait for `http://127.0.0.1:8766; ready`. The digest above is the independently
committed M7 receipt's value, not a freshly calculated replacement. Missing or
changed artifacts/runtime leave the service explicitly unavailable (503); the
startup diagnostic identifies the blocker. No automatic rebuild/refit occurs.

Terminal 2 — frontend:

```bash
cd /Users/yusufsami/Pythonprojects/BandGapAtlas-m8c-live-explore/apps/anisometric
npm ci
VITE_SCIENTIFIC_API_PORT=8766 npm exec vite -- --host 127.0.0.1 --port 4173 --strictPort
```

Open **http://127.0.0.1:4173/**. Stop owned foreground processes with Ctrl-C. If
a port is already occupied, reuse the verified service or stop its existing
owned process; neither server silently selects another port. Stop the frontend
before reinstalling npm dependencies, then restart it.

Optional built preview (keep Terminal 1's API running; replaces the dev frontend):

```bash
cd /Users/yusufsami/Pythonprojects/BandGapAtlas-m8c-live-explore/apps/anisometric
VITE_SCIENTIFIC_API_PORT=8766 npm run build
npm run preview
```

Open **http://127.0.0.1:4173/**. This is a local built preview, not deployment.
The API registry is at **http://127.0.0.1:8766/v1/properties**, accessible to
API clients, for example `curl --fail http://127.0.0.1:8766/v1/properties`.
Direct browser navigation to API routes is rejected by fetch-metadata checks. The existing 5173 and 4173 browser origins
are explicitly allowlisted; use the exact loopback IP, not a public host or
`localhost` alias.

This isolated worktree uses ports 4173/8766 to preserve the original checkout
and its existing 5173/8765 processes. `VITE_SCIENTIFIC_API_PORT` is operator
configuration, validated as a port only; protocol/host stay fixed to loopback.
The default remains 8765 when this variable is absent. Set it during both dev
and production build. No model paths or hashes enter browser requests.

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
| Explore / chemical space | Genuine training-fitted display PCA for band gap and conditional Tc; candidate selection/hover, pan/zoom, supplied property or SD colour, shortlist highlights, system/element display filters and linked detail |
| Explore / periodic table | All 118 verified elements; selected atomic fractions, complete-pool unique composition frequencies, fitting-population availability and metadata-only group context |
| Explore / analogue network | Genuine band-gap eligible relationships, fixed model-selected anchor, substitutions, preserved fractions, distance diagnostics and applied correction; private measurements/pure-copy values withheld |
| 3D crystal viewer | Not implemented; only a separate display-only metadata contract/default unavailable state exists |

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

Explore explicitly selects its Investigate or Discover source. Original rows, IDs,
canonical aliases, errors, property/model and provenance remain linked. PCA uses
one point per canonical composition (the frozen method retains the last alias's
user ID); the input-row selector retains every alias. Display filters change no
prediction, ranking population or shortlist. Transferring a population into
Discover is explicit and retains the complete original inputs, including errors.
Edits invalidate copied populations and all late responses.

PCA coordinates are display coordinates, not physical positions or calibrated
confidence. Counts are not elemental importance or reliability. The network
layout is schematic. At most 24 eligible anchors are drawn; every returned
relationship remains inspectable in the accompanying list. Selecting an anchor
for inspection never changes the scientific model's chosen correction.

## Live versus synthetic boundary

Explicit development URL: **http://127.0.0.1:4173/?mode=synthetic#home**, also linked
from Personalise. This loads a separate labelled application/state. Its numbers
and rankings are invented; it is never activated by an HTTP, artifact, model or
validation failure. The live client rejects synthetic responses. Actual loading,
empty, unavailable and failure states remain visible. Late successes/failures
are invalidated after input/property/pool/range changes and navigation.

Only appearance persists in browser storage. Inputs and shortlists are transient
session memory. CSV export is explicit and recalculates through the saved frozen
model request in Python, preserving provenance and spreadsheet-safe text cells.
Genuine outputs, restricted derivatives, screenshots and traces remain local and
ignored under `results/milestone8c/local/` (historical M8B runs remain in their own
ignored tree); do not add them to Git.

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

With both local services running (export the Python environment from Terminal 1
before running the parity command):

```bash
cd /Users/yusufsami/Pythonprojects/BandGapAtlas-m8c-live-explore
make test
make lint
.venv/bin/python scripts/verify_milestone8c_exploration.py \
  --output results/milestone8c/local/review-parity.json \
  --private-output results/milestone8c/local/review-predictions.json \
  --application-port 8766
npm --prefix apps/anisometric test
VITE_SCIENTIFIC_API_PORT=8766 npm --prefix apps/anisometric run build
npm --prefix apps/anisometric run format:check
ANISOMETRIC_BASE_URL=http://127.0.0.1:4173 VITE_SCIENTIFIC_API_PORT=8766 \
  ANISOMETRIC_RESULTS_DIR="$PWD/results/milestone8c/local/browser-review" \
  npm --prefix apps/anisometric run test:browser
```

For independently loaded Engine versus real HTTP numerical parity (no refit):

```bash
cd /Users/yusufsami/Pythonprojects/BandGapAtlas-m8c-live-explore
export PYTHONPATH=src:secondary:inference
export DYLD_FALLBACK_LIBRARY_PATH="$PWD/.cache/openmp/libomp/23.1.6/lib${DYLD_FALLBACK_LIBRARY_PATH:+:$DYLD_FALLBACK_LIBRARY_PATH}"
.venv/bin/python scripts/verify_milestone8b_api_parity.py \
  --output results/milestone8b/local/api_parity.json \
  --private-output results/milestone8b/local/parity_outputs.json \
  --application-port 8766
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
`ANISOMETRIC_RESULTS_DIR` to an absolute directory under an ignored M8B/M8C local tree to
retain a separate run. An existing compatible Chromium executable can be selected
with `ANISOMETRIC_BROWSER_EXECUTABLE`. Current contrast checks cover both accents,
both themes and landing/workspace colours; historical committed receipts are not
overwritten. The build includes only code, fonts, explicit development fixtures,
verified aggregates and permitted manuscript PDFs, never private model artifacts
or genuine query outputs.

See the [M8C.2 checkpoint and verification records](../../research/MILESTONE_8C_LIVE_EXPLORE_CHECKPOINT.md),
[current milestone instructions](../../research/MILESTONE_8C_LIVE_EXPLORE_INSTRUCTIONS.md),
[historical M8B checkpoint](../../research/MILESTONE_8B_CHECKPOINT.md),
[design system](DESIGN_SYSTEM.md) and [Replit interface boundary](REPLIT_INTERFACE.md).
Stop for researcher review. Do not merge main, close PR #1, merge Replit’s viewer
branch, deploy publicly or begin M8D.


## Reviewed crystal-viewer workstream

The independent viewer delivery at `34a43a04cf11c9a85b1756027e69c0c76f3447cb`
is retained on this isolated integration branch. Its separate, explicitly
synthetic design harness remains at `/crystal-preview.html`; it is not live
inference. See [viewer handoff](CRYSTAL_VIEWER_HANDOFF.md) and the preserved
[M8C.1 checkpoint](../../research/MILESTONE_8C_1_VIEWER_CHECKPOINT.md).
The researcher now authorises M8C.3 integration; current instructions and the
unified checkpoint will document that delivery. Historical workstream stop
boundaries do not cancel this explicit authorisation.
