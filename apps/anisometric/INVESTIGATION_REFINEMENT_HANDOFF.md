# M8C.4 — first Investigation/viewer presentation pass

The researcher approved the application-wide creative direction, starting with
Investigation and the viewer. This branch starts at unified baseline
`401d24fb225be2ae68cbaab69192a98b301d8805`, not main or a historical viewer branch.
The implementation is a workspace review proposal, not approval of a wholesale
redesign, live integration change, release or M8D.

## What is implemented

The existing `/crystal-preview.html` entry now demonstrates:

- Roughly 60/40 structure/evidence columns, with evidence first in DOM order and
  first visually on narrow screens. No CSS-only reading-order reversal on mobile.
- A compact unavailable-structure presentation below the usable evidence.
- A responsive, scalar-prop `PredictionInterval` presenter. Tick/legend text is
  HTML at fixed readable CSS sizes, not text scaled down inside a wide SVG.
  Supplied negative, zero and large bounds fit the display domain. No interval
  is calculated or calibrated. Correction is a separate marker and explicitly
  does not inherit the base interval.
- Source conditions visible without expanding technical attribution.

The shared actual CrystalViewer, also consumed by the unified application, has:

- Separate, named orbit/zoom/pan/reset-motion control groups, 44px camera targets
  and at least 14px regular viewer controls.
- Camera controls outside the canvas instead of obscuring the drawing.
- A camera-linked a/b/c orientation key. It projects the supplied cell vectors
  through the existing rigid display rotation and camera quaternion; it does not
  impose orthogonal world axes or calculate new crystallographic information.
- Stronger light-appearance cell edges and adjusted display lighting. Atomic
  positions, graphical sphere size, colours, source occupancies, repeat policy,
  validated geometry helpers and scientific interpretation are unchanged.

The approved wordmark, Newsreader/Geist typography, landing, branding wireframes,
blue/purple choices and light/dark handling are preserved. No dependency was added.

## Important: prototype versus live integration

`LiveApp.tsx`, `LiveAnalysis.tsx`, `LiveDiscovery.tsx`, `LiveExplore.tsx`, their
scientific clients, transport and request/selection ownership are unchanged.
`components/investigation.css` is also unchanged. The new layout, numerical
presenter and reading order are demonstrated in the independent design entry,
not silently patched into the Codex-owned live container.

The shared viewer changes apply wherever that actual component is consumed.
The live page still has its existing outer proportions, original interval SVG
and mobile reading order until Codex coordinates the presentation integration.
Do not describe this delivery as a completed live Investigation redesign.

The preview reads only the unchanged saved synthetic property fixtures. Its
independently sourced COD structures remain a separate display contract. No
fixture is relabelled live; no catalogue guard is bypassed; no API is called.
There is no live-to-synthetic fallback or runtime external structure retrieval.

## Codex integration checklist, after researcher review

1. Preserve the existing selected `response`/`row`, complete-pool context,
   canonical/user/row identity, shortlist callback and generation guards.
2. Keep LiveAnalysis's existing exact compatible-interval predicate:
   `standard_base`, compatible with `base`, matching `response.model_version`.
   Pass those supplied scalar values to `PredictionInterval`; do not derive a
   new interval, alter a prediction or pass a band-gap interval into Tc.
   The component imports its own small CSS file.
3. Move the existing prediction aside before the existing StructureBoundary in
   DOM order. Preserve the error boundary key, Suspense, lazy imports and exact
   CuratedCrystal props. Place structure/evidence in their desktop grid columns,
   then use the natural evidence-first order on narrow screens.
4. Port the reviewed 60/40 proportions and compact unavailable layout into the
   scoped `investigation.css`, covering both the lazy-module fallback and the
   terminal unavailable structure. Do not broadly restyle other workspaces.
5. Retain conditional Tc, SD-versus-confidence, correction-versus-base-interval,
   independent structure, source conditions and scientific limitation text near
   its evidence. Do not replace genuine output with the preview's copy or values.
6. Verify existing unified navigation, source switching, request counts, late
   response invalidation, identity/shortlist preservation, renderer failure and
   320/390px layouts in the established private local environment. Genuine
   outputs and screenshots must remain local and must not be sent to Replit.

No permission is implied to change scientific schemas, calculation, source
associations, model artifacts, evidence or local security defaults.

## Portable local review

Use Node `>=24.12 <25` and the existing application directory:

```sh
cd apps/anisometric
npm ci
npm run dev
```

Open `http://127.0.0.1:5173/crystal-preview.html`. If 5173 is occupied, do not kill
another workstream: use an operator-selected free loopback port for this
API-independent harness, or stop only a frontend you own. The genuine app still
uses its established launcher and allowlisted origins; no live API origin is
widened by this preview.

No scientific bundle, credentials, Replit runtime or external font request is
needed. The renderer is lazy-loaded and the default dev binding is unchanged.

## Actual validation

Node 24.23.0; Chromium with software WebGL under Xvfb, loopback only:

- `npm test`: 34 passed, including a new interval presentation test covering
  negative/zero/large supplied bounds, absent intervals and unchanged inputs.
- Focused Playwright: 12 passed, no retries/skips; the ten existing viewer tests
  plus two presentation regressions. Includes pointer/keyboard/touch controls,
  320/390px reflow, appearances/accents, site/representation/cell controls,
  polymorph switching, source conditions, optional motion/reduced motion,
  WebGL failure paths, labelled structural-record failure studies, basis feedback
  and no scientific requests.
- `npm run format:check`: passed.
- `npm run build`: TypeScript and both production entries passed. The lazy
  renderer chunk remains above Vite's default 500kB warning:
  568.34kB minified / 141.06kB gzip. The warning is not suppressed.

The first focused browser run passed 10/12. It exposed the preview's inherited
360px body minimum in a true 320px CSS viewport and a touch test that dispatched
outside the viewport after evidence-first ordering. A preview-scoped body rule
and explicit scroll-to-canvas in the test resolved them; assertions were not
weakened. The final full focused run passed 12/12.

The private inference bundle is unavailable here by design. Genuine inference,
live numerical parity and integrated layout changes were not tested or claimed.
No Python experiment, protected artifact, scientific fixture, source CIF,
catalogue, schema or research evidence was changed. Native Safari/mobile GPU,
comprehensive assistive-tech behaviour and production performance remain
unverified. The cloud browser tester cannot reach a loopback-only server without
an external endpoint, which is forbidden; evidence uses local Playwright
screenshots instead, not a browser recording.

Stop for researcher review of this workspace. Do not merge, close earlier PRs,
publish/deploy or begin the next workspace automatically.
