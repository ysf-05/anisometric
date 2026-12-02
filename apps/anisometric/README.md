# Anisometric — Milestone 8C.3 unified local application

`codex/m8c-unified` combines live exploration delivery
`c255595b920369744172f17ca435e48421b6a481` with reviewed crystal-viewer delivery
`34a43a04cf11c9a85b1756027e69c0c76f3447cb`, preserving both original branches
and worktrees. The genuine Investigation workspace now places the actual lazy
3D viewer beside live prediction/evidence. Explore, Discover, Research and the
session shortlist remain part of the same application. No service or renderer
failure activates synthetic values. Main and PRs #1/#2 remain open/unmerged.

The lowercase Newsreader identity, blue starting accent, purple choice,
light/dark appearances, wireframes, search and navigation remain unchanged.
ScientificService, engine logic, models, v1.0.0 schemas, scientific evidence and
historical checkpoints/receipts remain frozen. This is private local integration,
not deployment, public release or permission to advance to M8D.

## Launch the complete application

Authoritative integrated worktree:
`/Users/yusufsami/Pythonprojects/BandGapAtlas-m8c-unified`.
It uses **http://127.0.0.1:4173/** and scientific API port **8767**.
The original design checkout/5173 service and original workstream branches are
preserved. The prior Codex-owned Explore dev process was stopped to reuse its
already-allowlisted 4173 origin; its worktree and 8766 API remain intact.
No new browser origin or public host is enabled.

Use Python 3.11 in the preserved scientific `.venv`, Node `>=24.12 <25`, npm,
the existing native serving bundle and the independently trusted M7 receipt.
A fresh clone alone cannot perform inference. Missing/changed artifacts or
incompatible runtimes fail explicitly; do not refit, reconstruct or weaken a
trusted digest. No restricted artifact copies are needed for this launcher.

```bash
cd /Users/yusufsami/Pythonprojects/BandGapAtlas-m8c-unified
npm --prefix apps/anisometric ci
python3 scripts/run_anisometric.py \
  --science-root /Users/yusufsami/Pythonprojects/BandGapAtlas
```

Run `npm ci` only before starting the frontend. The launcher uses Python standard
library tooling (Python 3.11+); actual science always runs in the operator's pinned
`.venv`. It verifies the scientific bundle/runtime before starting the API, checks
that both ports are free, waits for its trusted registry and starts Vite strictly
on loopback. **Ctrl-C stops only the child processes it started.** Occupied ports
are reported, never reclaimed by killing another process. `--frontend-port` accepts
only the existing allowlisted 4173/5173 origins; `--api-port` is operator-only.

Prerequisite verification without servers:

```bash
python3 scripts/run_anisometric.py \
  --science-root /Users/yusufsami/Pythonprojects/BandGapAtlas --check
```

If dependencies are absent in the operator environment, follow its existing
pinned setup and `inference/local_scientific_api/requirements.lock`; the launcher
installs nothing and never reconstructs artifacts. On this Mac, OpenMP is read
from that scientific root's `.cache/openmp/libomp/23.1.6/lib`. Other native
platforms remain unverified.

Manual two-terminal equivalent, if preferred:

```bash
# Terminal 1, in the unified worktree
cd /Users/yusufsami/Pythonprojects/BandGapAtlas-m8c-unified
export PYTHONPATH="$PWD/src:$PWD/secondary:$PWD/inference"
export DYLD_FALLBACK_LIBRARY_PATH="/Users/yusufsami/Pythonprojects/BandGapAtlas/.cache/openmp/libomp/23.1.6/lib${DYLD_FALLBACK_LIBRARY_PATH:+:$DYLD_FALLBACK_LIBRARY_PATH}"
/Users/yusufsami/Pythonprojects/BandGapAtlas/.venv/bin/python -m local_scientific_api \
  --bundle /Users/yusufsami/Pythonprojects/BandGapAtlas/artifacts/local/m7-reference-v1 \
  --trusted-manifest-sha256 4555d86e8366a14b826956133f400b90da9452f5057ecc9bb9e01b356cc40f25 \
  --port 8767
```

```bash
# Terminal 2
cd /Users/yusufsami/Pythonprojects/BandGapAtlas-m8c-unified/apps/anisometric
VITE_SCIENTIFIC_API_PORT=8767 npm exec vite -- --host 127.0.0.1 --port 4173 --strictPort
```

The registry is **http://127.0.0.1:8767/v1/properties** for API clients such as
curl. Direct browser navigation to API routes is deliberately rejected by
fetch-metadata checks. Host/protocol remain fixed; only the API port is frontend
operator configuration. Set it during both dev and build. To review a built
application, stop only the owned dev frontend, keep its API running, then run:

```bash
VITE_SCIENTIFIC_API_PORT=8767 npm --prefix apps/anisometric run build
npm --prefix apps/anisometric run preview
```

## Live workflows and independent structure display

| Workflow | Current local behaviour |
| --- | --- |
| Investigate | Genuine band-gap or conditional Tc predictions; conventional point, compatible base intervals, ensemble SD, predicted-error scale, composition, strict analogues, support, warnings/provenance and shared shortlist |
| Integrated viewer | Verified ZnO, GaAs, MgB2 and two TiO2 records; camera/site/visibility/representation/repetition/source controls, independent metadata and an honest unavailable state for other compositions |
| Discover | Python-parsed CSV/batches, original rows/IDs, canonical duplicates/errors, complete-pool band-gap ranges/budgets/comparisons and Python-safe CSV exports |
| Explore | Genuine PCA for both properties, pan/zoom/colour/filter/selection, periodic counts/fractions/training availability and band-gap analogue networks with declared privacy redaction |
| Shared navigation | Exact source population, input row and user ID preserved between Discover/Explore/Investigation; edits and late responses cannot restore stale results or sites |
| Research | Separate source-bound aggregate evidence, including negative findings; manuscript/SI links |
| Shortlist | Transient session identity keyed by property/model/canonical composition; explicit per-property Python-safe exports |

Only five independently attributed COD records are bundled: ZnO 2300450,
GaAs 9008845, MgB2 1526507, rutile 9009083 and anatase 5000223. Association metadata
is generated/verified by `scripts/verify_milestone8c3_catalogue.py` through the
frozen property's Python formula validator, bound to the trusted serving digest
and catalogue/source hashes. JavaScript only matches returned property/canonical
identity strings. Equivalent original rows/IDs stay unchanged. This is an
explicit curated composition association, not a general structure resolver.

Structure is not predicted or used as a model input, and need not correspond to
the original training measurement. No structure-specific property, phase stability,
synthesis feasibility, bonding or coordination is inferred. TiO2 record selection
makes no scientific request and changes no prediction/interval/shortlist. The
anatase record's **573.15 K / 300 °C** qualification is always visible. Missing
catalogue entries do not imply that no structure exists elsewhere. CIF notices,
references, occupancy defaults and source conditions are retained.

The display controls/metadata and Three.js renderer load on demand after a valid
prediction needs the display. Unmatched inputs never load the renderer. Display
module/WebGL failures leave numerical evidence and source information usable.
The >500 kB renderer warning is retained; see checkpoint for measured sizes and
performance limits. No unnecessary renderer-library replacement was introduced.

## Scientific and development boundaries

Conventional base intervals do not transfer to analogue-corrected points.
Ensemble SD is variability, not calibrated uncertainty or a success probability.
Tc remains conditional known-superconductor regression: no superconductivity
detector, calibrated Tc interval, analogue correction/classifier or Tc ranker.
Supported ranking windows come from the registry. Arbitrary band-gap ranges are
exploratory and do not inherit retrospective precision. Comparisons always use
one complete validated population; the browser does not chunk and rerank it.
PCA is display space, not physical space or calibrated confidence. Element
frequencies are not importance. Analogue relationships are composition-only.

**http://127.0.0.1:4173/crystal-preview.html** remains the independent historical
viewer design harness with explicitly synthetic property values. It is not the
unified scientific application. **http://127.0.0.1:4173/?mode=synthetic#home**
explicitly activates the separate labelled synthetic development app. Neither
is a failure fallback or a source of live numerical values.

Only appearance persists in browser storage. Scientific inputs/shortlists use
transient session memory. Genuine query outputs, screenshots/traces and private
derivatives remain ignored under `results/milestone8c3/local/`; historical runs
remain in their own ignored trees. Commit no private model/reference artifacts,
raw records, credentials or genuine output files. The attributed public CIFs
are separate permitted display metadata, not restricted scientific records.

The API serves no repository/files. Existing host/origin/fetch-metadata checks,
2,100,000-byte JSON limit, 2,000,000-byte CSV limit, 128-original-row HTTP pools,
eight connection handlers, one scientific worker and socket bounds are unchanged.
Browser abort discards results but cannot terminate Python work; real 429 busy
responses can occur until it finishes. No fabricated progress or automatic retry
hides failures. Model paths/hashes stay in operator configuration, never bodies.

## Verification and review

Use the launcher environment or export PYTHONPATH/OpenMP as above. With the
integrated services running:

```bash
make test
make lint
npm --prefix apps/anisometric test
VITE_SCIENTIFIC_API_PORT=8767 npm --prefix apps/anisometric run build
npm --prefix apps/anisometric run format:check
ANISOMETRIC_BASE_URL=http://127.0.0.1:4173 VITE_SCIENTIFIC_API_PORT=8767 \
  ANISOMETRIC_RESULTS_DIR="$PWD/results/milestone8c3/local/browser-review" \
  npm --prefix apps/anisometric run test:browser
.venv/bin/python scripts/verify_milestone8c3_catalogue.py
.venv/bin/python scripts/verify_milestone8c3_unified.py \
  --application-port 8767 --output results/milestone8c3/local/exploration-review.json \
  --private-output results/milestone8c3/local/exploration-private-review.json
.venv/bin/python scripts/verify_milestone8b_api_parity.py \
  --application-port 8767 --output results/milestone8c3/local/prediction-review.json \
  --private-output results/milestone8b/local/m8c3-prediction-private-review.json
```

Browser tests use fresh isolated headless Chrome contexts, not the user's active
profile. Genuine screenshots remain local. No Safari/Firefox, physical-device,
comprehensive accessibility, public-release rights, multi-user production or
cross-platform inference certification is claimed. No protected experiment is
rerun. Existing reconstruction-integrity tests compare scratch inputs but refit
no models and overwrite no original receipts.

See the [unified checkpoint](../../research/MILESTONE_8C3_UNIFIED_CHECKPOINT.md),
[current instructions](../../research/MILESTONE_8C3_UNIFIED_INSTRUCTIONS.md),
[Replit interface](REPLIT_INTERFACE.md), [viewer handoff](CRYSTAL_VIEWER_HANDOFF.md),
[structure sources](public/structures/README.md) and
[release readiness](../../research/RELEASE_READINESS.md).
Stop for researcher review: no main merge, PR closure, deployment or M8D.

## M8C.4 Investigation/viewer design review

The researcher approved the creative direction and a first workspace pass on
`design/m8c-creative-refinement`. The existing `/crystal-preview.html` now
demonstrates wider evidence, readable interval graphics, evidence-first mobile
reading order and compact unavailable states using labelled synthetic values.
The actual shared viewer has grouped larger controls, a supplied-lattice
orientation key and refined light-appearance contrast.

The Codex-owned live containers and outer Investigation layout are unchanged.
The prototype's layout/interval changes require Codex coordination before live
adoption. This is not a completed live-page redesign or a fallback mode.
See [the refinement handoff](INVESTIGATION_REFINEMENT_HANDOFF.md) for exact scope,
portable loopback review commands, test results, integration steps and limits.
