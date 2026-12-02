# Anisometric — local scientific integration (M8B)

Default mode uses the frozen Python `ScientificService` on loopback. Local code
and validated checkpoints only; no deployment, publication or main merge.
The approved wordmark, accents, themes, wireframes, central search and navigation
are retained. Research evidence remains separately source-bound.

Start the existing trusted bundle from the repository root (never rebuild it
automatically). Install only the optional transport validation dependencies:

```bash
uv pip install --python .venv/bin/python -r inference/local_scientific_api/requirements.lock
PYTHONPATH=src:secondary:inference \
DYLD_FALLBACK_LIBRARY_PATH="$PWD/.cache/openmp/libomp/23.1.6/lib" \
.venv/bin/python -m local_scientific_api \
  --bundle artifacts/local/m7-reference-v1 \
  --trusted-manifest-sha256 4555d86e8366a14b826956133f400b90da9452f5057ecc9bb9e01b356cc40f25
```

The digest comes from the independently committed M7 receipt. Never derive a
replacement digest from an untrusted manifest. The API binds only
`127.0.0.1:8765`, serves no files, accepts browser origins only at
`http://127.0.0.1:5173` and `http://127.0.0.1:4173`, and limits one scientific
worker, 128 complete input rows and bounded request bodies. Missing artifacts
or incompatible runtime leave it explicitly unavailable. No automatic export,
reconstruction or refit is attempted.

In a separate terminal use Node 24.12+ within 24.x:

```bash
cd apps/anisometric
npm ci
npm run dev
```

Open **http://127.0.0.1:5173/**. Investigate requests one formula; Discover
accepts formulas or CSV (`formula` and optional `user_id`). All genuine query
outputs, browser traces and restricted derivatives stay under ignored
`results/milestone8b/local/`. Shortlist exports are explicit local downloads.
No candidate lists are persisted to browser storage. Appearance alone persists.

Synthetic mode requires **http://127.0.0.1:5173/?mode=synthetic#home**, also linked
from Personalise. It has a separate labelled application/state and is never a
fallback. Existing M8A descriptions below are a historical design record.

## Historical M8A setup and design record

# Anisometric — local M8A design prototype

One editable React application, built on the completed BandGapAtlas scientific framework. This milestone is a design preview. **All per-material values, PCA coordinates, residual examples and candidate rankings are explicitly invented fixtures.** Research pages use separately source-bound, saved aggregate evidence. No Python inference transport, production API, hosted service, external candidate database or new scientific calculation is implemented.

The researcher-approved M8A.1 landing prototype puts the product identity and
formula search first, with abstract unequal-coordinate branding and a visible
synthetic boundary before secondary actions. Blue is the provisional starting
accent for this review; purple is the alternative. Analysis and
discovery layouts, scientific fixtures and adapter semantics are unchanged.

The researcher-selected lowercase `anisometric.` identity uses fixed Newsreader
serif typography. There are no font or punctuation switches. The appearance
panel, titled Personalise, is the single appearance control: sun/moon symbols
switch light/dark, with blue and purple accents below. A short descriptor
sits beneath the name; the upper tagline is removed. Landing gaps follow an
8 px rhythm, with related copy closer together than the search/action groups.

The abstract wireframes use perspective-projected decorative geometry,
cross-ribs and three curved connections. Drag each form independently to turn
it; keyboard users can focus either form, use arrow keys to rotate and Home
to reset. Hover/focus highlights a form without stopping ambient rotation;
direct manipulation gently turns its neighbour in response. Accent-coloured
currents travel along the ribs and stronger connections, and through the main
serif title. Visible interaction instructions and developer-facing shell copy
are removed; screen-reader instructions and scientific qualifications remain.
Property selectors show Electronic band gap (eV) and Critical temperature (K).
Pause, search focus, hidden-tab and reduced-motion handling stop ambient
motion. Explicit manual rotation remains available while paused or under
reduced motion. On narrow screens the forms move below the primary content.
They represent no material, structure, scientific relationship or prediction.
The synthetic notice by search and all analytical warnings remain.

## Run locally

From the existing repository root:

```bash
cd apps/anisometric
npm ci
npm run dev
```

Open **http://127.0.0.1:5173/**. The server binds loopback only and refuses a busy port. Vite supplies React hot reload. Stop with Ctrl-C. Node 24.12 or later within the Node 24 line is the tested configuration (actual development runtime: 24.20.0). No global installation is required.

Useful local routes share one session and one application:

- `http://127.0.0.1:5173/#home` — formula-first entry.
- `http://127.0.0.1:5173/#analysis` — saved material analysis, default ZnO.
- `http://127.0.0.1:5173/#discover` — authored candidate-screening scenario.
- `http://127.0.0.1:5173/#explore` — linked projection, elements and substitutions.
- `http://127.0.0.1:5173/#planner` — transient manual shortlist.
- `http://127.0.0.1:5173/#research` — verified aggregates, qualifications and PDFs.

```bash
npm test             # adapter/scientific honesty tests; no inference
npm run build        # TypeScript + production-bundle validation; not deployment
npm run format:check
npm run test:browser  # isolated headless installed Chrome; never your active profile
npm run preview      # optional built preview: http://127.0.0.1:4173/
```

The build includes public aggregate manuscript PDFs imported from existing approved output paths. It includes no models, raw records, private reference arrays or genuine per-query outputs. `dist/` and `node_modules/` are ignored.

## Review the core journey

1. Open Personalise in the header. Compare light/dark using the sun/moon symbols and blue/purple accents; the serif wordmark stays fixed. Initial appearance follows your system unless a previous local choice exists. Try each decorative form with drag or arrow keys; Home resets its orientation. Hover keeps the forms moving, and dragging one gently influences the other.
2. Open a saved band-gap formula: ZnO, GaAs, CdSe or TiO2. Other band-gap fixtures also exist for ZnS, In2O3, ZnSe and CdS. Zn2O2 is an explicitly saved alias for the ZnO preview; there is no JavaScript canonicalisation algorithm.
3. Inspect the illustrative point, base-compatible interval, composition and strict-substitution example. Expand technical evidence when useful. Select an element in the periodic table.
4. Switch property to critical temperature and open MgB2. The known-superconductor sampling qualification is visible; no Tc interval is manufactured.
5. Enter Fe2O3 or any unsupported input. The interface must state that no saved preview exists and must show no invented result for it.
6. Open Discover. The fixed example pool contains eight compositions. Budget 1/3/5 and three strategy controls switch **authored saved scenarios**, not live calculations.
7. Select a candidate from the table or projection; the selected identity is shared with the detail panel and Explore. Sorting/filtering are display operations only.
8. Edit the pool or import a small local simple CSV. Unsupported pools/ranges produce explicit limitations. Restoring the exact example enables the saved screen. User IDs are not retained by this formula-only prototype; full identifier/CSV semantics remain in the Python service.
9. Add candidates to the manual shortlist and export a clearly labelled synthetic-preview CSV. The shortlist and candidate input live in memory only; only appearance preference is stored locally.
10. Read the actual scientific evidence. Primary nulls, adverse analogue outcomes, conditional coverage and retrospective limits are retained.

## Source boundaries

| Layer | Location | Responsibility |
| --- | --- | --- |
| Frozen scientific engine | `inference/bandgap_engine`, outside this workspace | Authoritative future scientific calculations; unchanged |
| Existing application contract | `inference/schemas/v1.0.0.json` and `.d.ts` | Scientific DTO semantics; unchanged |
| Fixture adapter | `src/data/adapter.ts` | Explicit saved lookup, scenario compatibility, transient input/export formatting |
| Invented fixtures | `src/data/fixtures.json` | Clearly labelled design-only values; never a live fallback |
| Aggregate evidence | `src/data/evidence.json` | Exact selected M7 claims, populations, qualifications and source hashes |
| Application state | `src/App.tsx` | Navigation, selections, appearance and shortlist |
| Scientific views | `src/components/` | Layout and interactions, not scientific algorithms |
| Visual system | `src/styles.css`, `src/brand.ts` | Replaceable tokens, typography, geometry, motion and naming |

No synthetic response may be relabelled `live`. M8B should replace the adapter boundary with calls to `ScientificService` through a thin local API after design approval. Production code must not silently fall back to fixtures.

Offline fixture/evidence regeneration and schema validation, from the repository root:

```bash
.venv/bin/python apps/anisometric/scripts/prepare_preview.py
.cache/paper-venv/bin/python apps/anisometric/scripts/validate_preview.py
```

Regeneration reads only existing public synthetic envelopes and approved aggregate receipts, never model/reference/raw paths. Additional M8A numbers and ranking orders are explicitly authored inventions; `source_manifest.json` records their inputs. The nineteen M8A DTOs (nine prediction examples, nine ranking scenarios, one periodic response) are separate from the original nineteen unchanged M7 fixture envelopes.

## Editing and review

Read [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) and the repository's `research/DESIGN_CONCEPTS.md`. Change brand metadata in `src/brand.ts`, colour/spacing/geometry/motion in CSS tokens, and composition in the view components. Keep scientific warnings, units and source distinctions intact. A cosmetic revision must not touch the inference engine or frozen results. Save a Git checkpoint before a major redesign.

Geist and Geist Mono are locally bundled under SIL OFL 1.1; exact notices ship in `public/FONT_LICENSES.txt`. The application's MIT code licence does not clear dataset/model/service or Anisometric naming rights. No public deployment is authorised.

The wordmark serif study adds one unmodified self-hosted Newsreader WOFF2
asset (from `@fontsource-variable/newsreader` 5.3.0), with its full SIL OFL
notice in `public/fonts/NEWSREADER-LICENSE.txt`. It adds no npm runtime
dependency or external font request. Body text, formulas and scientific values
retain the original fonts.

Browser checks use Playwright with a fresh non-persistent headless Chrome context for each test. They use the installed Google Chrome channel; there is no connection to the researcher's active Chrome profile or tabs. On another machine, install Google Chrome from its official source or deliberately configure a separately installed Playwright Chromium runtime. Screenshots are actual browser renders, not generated mockups. Tests cover 1440×1000 and 390×844 viewports; cross-browser and production accessibility/security certification remain future work.

For an existing compatible Chromium executable, run
`ANISOMETRIC_BROWSER_EXECUTABLE=/absolute/path/to/chromium npm run test:browser`.
Otherwise the Google Chrome channel remains the default. Browser screenshots
now go to ignored `results/milestone8a/local/screenshots/`, preserving the
committed M8A review images. The landing regression also checks 320 px reflow,
early search/disclosure placement, bounded pointer response, focus quieting and
reduced motion. Keep the app on loopback if preview access cannot be verified
as private; do not expose repository content through a public endpoint.

The semantic text-token contrast check can be repeated from the repository root with `.venv/bin/python apps/anisometric/scripts/validate_contrast.py`. It checks all six provisional appearances against WCAG text ratios, not complete accessibility certification. Restart the dev server after `npm ci`; a process retaining pre-install dependency state can fail to render even when installation and build succeed.

## M8A.1 completion and Codex handoff

The researcher provisionally approved the current landing design. Preserve the
lowercase Newsreader `anisometric.` wordmark, current blue starting accent,
asymmetric animated wireframes and currents, central formula search, refined
navigation and existing light/dark appearances. No further aesthetic changes
are included in this handoff.

The Milestone 8A baseline is
`81a6babe11f698139226f26ffdc4fb7b08f31c62`. The approved visual implementation is
`3b69e2f14c20f5d3105e58dfdc6a2942f8b77618`; subsequent handoff edits only update
documentation. The isolated design branch is `design/8a1-replit`, targeting
`main`. Review the final PR head before continuing in Codex; do not assume a
merge has occurred.

All baseline-to-handoff changes stay under `apps/anisometric`. The scientific
engine, frozen artifacts, schemas, fixture adapter and fixture bytes,
source-bound research evidence, historical review images, dependency manifest,
lockfile and Vite configuration remain unchanged. Newsreader is a bundled,
licensed static asset, not a new runtime dependency.

The application requires no Replit SDK, account, environment variable or hosted
service. From a normal repository checkout, use Node 24.12 or later within the
24.x line, then `cd apps/anisometric`, `npm ci` and `npm run dev`.
Development remains strictly `127.0.0.1:5173`; built preview remains
`127.0.0.1:4173`, both with strict port selection. No public binding, deployment
or production backend is part of this work.

Verification on the approved source:

- Node 24.20.0 on macOS: 13 frontend tests, TypeScript, production build and
  formatting checks passed.
- Node 24.23.0 with Chromium on Linux: all 11 browser workflows passed on a
  byte-matched frontend snapshot, using loopback without a public endpoint.
- Browser coverage includes 1440×1000 desktop, 390×844 mobile and 320 px landing
  reflow; light/dark and blue/purple choices; pointer, keyboard and touch shape
  control; linked geometry; themed currents; pause, search-focus and
  reduced-motion handling; and existing scientific fixture workflows.

Known limitations: the Desktop macOS sandbox could not launch an automated
Chromium process because of Mach bootstrap permissions; this was not an
application test failure. Safari, Firefox, physical mobile devices and complete
accessibility/security certification have not been verified. The prototype
still displays explicit synthetic per-material fixtures, not live inference;
the research view retains separately verified aggregate evidence. Public
naming, deployment readiness and data/model rights remain outside this approval.

The next planned workstream is an interactive 3D crystallographic structure
viewer and refinement of the material investigation workspace. Neither is
implemented or authorised to begin by this handoff. Do not merge automatically,
publish, deploy, alter the scientific engine or begin the next milestone.

## M8B live workflows and verification

After prediction, Discover compares supported strategies on one complete
validated population. The exact registry windows enable the evaluated rules;
arbitrary band-gap ranges expose exploratory midpoint/dispersion/random rules
only. Budgets count unique canonical compositions. Service-returned complete
orders, score components, selection overlap, pool hashes and errors are shown.
A classifier score is not a calibrated membership probability. Tc ranking stays
explicitly unavailable. Band-gap base intervals remain attached to their
compatible conventional point; ensemble SD is model variability, not calibrated
uncertainty. Tc stays conditional on known-superconductor sampling.

Batch material inspection preserves the returned row and user ID. Shortlists
use property/model/canonical identity and export separately by property. Export
recomputes through the frozen service using the saved input/model request; it
does not accept browser-supplied predictions. CSV includes provenance and safe
text escaping. Candidate edits and navigation invalidate late responses.

With the local API running, verification is:

```bash
# Repository root
make test
make lint
.venv/bin/python scripts/verify_milestone8b_integrity.py
# apps/anisometric
npm test
npm run build
npm run format:check
npm run test:browser
```

The consolidated design contrast receipt is preserved separately from the
current integration receipt (`results/milestone8b/integration_contrast.json`).
The rendered check covers both accents/themes, landing/workspace surfaces and
conservative landing gradient endpoints. Browser tests reuse the existing
loopback development server when available and use isolated headless Chrome,
never the researcher's active profile. See [the coordination boundary](REPLIT_INTERFACE.md)
and [local checkpoint](../../research/MILESTONE_8B_CHECKPOINT.md).
