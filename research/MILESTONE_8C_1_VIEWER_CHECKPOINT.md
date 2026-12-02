# Milestone 8C.1 — isolated crystal viewer checkpoint

2 December 2026. The researcher's supplied M8C.1 brief explicitly advances only
the viewer-design workstream beyond the completed M8B stop boundary. This is a
design review delivery, not live integration or approval of a new scientific
capability. Historical M8B instructions and receipts remain unchanged.

## Baseline and implementation

Verified a clean Mac checkout on `codex/m8b-local-integration` at exactly
`6d4b25be9cd95be0bb743a1cd94ace679dc81c97`, then created
`design/m8c-crystal-viewer`. The private origin's M8B head independently matched.
The implementation checkpoint is
`fe23d58c256b0497c6f986fe973786b7cad7834d`. The final handoff adds documentation,
the retained Three.js licence and standalone component style scoping.
The final delivery message/PR identifies that commit without a self-reference.

The separate `crystal-preview.html` entry contains a reusable, lazy Three.js
viewer and an interactive investigation proposal. It supports pointer/touch/
keyboard orbit, zoom/pan/reset, in-flow expansion, site/wireframe modes, unit
cells, element visibility, atomic inspection, optional rotation, reduced motion,
2×2×2 repetition and independently sourced TiO₂ polymorph selection.

No inferred bonds or coordination-polyhedra are shown. Site sizes are graphical,
not physical radii. The proposed workspace prominently separates independent
crystallography from explicitly invented composition-prediction fixtures.
Polymorph selection was tested not to alter prediction information.

## Sourced data

Original COD CIFs, downloaded unchanged from the Granada COD mirror:
2300450 (ZnO wurtzite, 298 K), 9008845 (GaAs zinc blende),
1526507 (MgB₂), 9009083 (TiO₂ rutile), 5000223 (TiO₂ anatase, 300 °C).
Each identifier, original reference, permission statement, condition qualification
and SHA-256 is retained in the catalogue; original CIF notices remain intact.

The mirror's explicit COD CC0/public-domain statement and record-level
scientific-community attribution notices were reviewed. Complete references
appear in the viewer and `apps/anisometric/public/structures/README.md`.
No private training records, experimental target assignments or model outputs
were used to construct these examples. Brookite was not bundled.

Gemmi 0.7.5 ran in a separate temporary tooling environment, not the scientific
`.venv`. Conversion uses supplied CIF symmetry and cell metrics only. Weighted
full-cell compositions were checked exactly: Zn₂O₂, Ga₄As₄, MgB₂, Ti₂O₄,
Ti₄O₈. Where occupancy is absent (GaAs/rutile), the CIF default of 1 is explicitly
described as a default rather than a refined result. Unknown conditions and
missing crystal-system metadata remain unknown. The retained anatase record
is not represented as a room-temperature counterpart to rutile.

## Verification

- Mac Node 24.20.0: 24 frontend/unit tests passed, including seven new source,
  contract, unavailable/invalid data, coordinate transformation and replication
  tests. TypeScript, multi-entry production build, formatting and diff checks
  passed. The local preview HTML returned HTTP 200 at the preserved loopback URL.
- The exact implementation commit was imported into the existing Linux audit
  checkout for real browser verification; no serving bundle/private outputs
  were requested, copied, opened or reconstructed.
- Linux Node 24.23.0 / Playwright 1.65.1: ten viewer workflows passed with zero
  retries. Actual rendering, source/fixture separation, no scientific API requests,
  visibility, representations, site list, replication, camera pointer/keyboard/
  zoom/pan/reset/expansion, polymorph independence, both themes/accents, missing/
  invalid/loading-failure studies, unsupported WebGL, context loss/retry,
  opt-in rotation, reduced motion and narrow/mobile touch are covered.
- After standalone style scoping, all 24 unit tests, TypeScript/build,
  formatting and the ten viewer browser workflows passed again. A separate
  browser pass also checked GaAs (64 displayed sites), MgB₂ (24), rutile (48),
  anatase (96), purple wireframe and the unavailable state. These counts are
  the supplied cell sites repeated 2×2×2, not new scientific predictions.
- The 12 preserved synthetic design/motion workflows passed. The existing
  contrast workflow passed all 112 checks. A later repeated screenshot-heavy
  serif workflow timed out under software rendering; its focused rerun passed
  unchanged in 15.5 seconds with the original browser. No timeout, retry or
  assertion was weakened, and the timeout is not reported as a pass.
- Inspected actual dark/light desktop, GaAs, MgB₂, purple wireframe,
  anatase/source detail, unavailable-state and 320px mobile captures.
  Desktop viewport: 1440×1000; mobile checks: 390×844 and 320×844.
  The browser screenshots show only this labelled synthetic-property harness
  and permitted, independently sourced structure records.

The Mac Desktop sandbox could not launch automated Chrome because its framework
library was outside the shared filesystem. The initial cloud Chromium launches
could not initialise WebGL either; the existing DOM/landing workflows and
WebGL-unavailable state worked. Diagnosis found ANGLE's XCB initialisation
required a local display. Installed browser dependencies in the existing Ubuntu
sandbox, used a local Xvfb display with TCP disabled, and enabled SwiftShader
only in the test-browser launch wrapper. WebGL2 then initialised and all ten
viewer workflows passed. No app host, security setting or runtime dependency
was changed to solve browser infrastructure.

The app remained loopback-only throughout. The remote recording service cannot
reach this private loopback route; no public endpoint was enabled for a recording.
Inspected screenshots and automated interaction checks are the evidence; no
remote recording or physical-device result is claimed.

## Preserved boundaries and honest limitations

All pre-existing scientific source, engine, schemas, frozen model artifacts,
research evidence, manuscript, fixtures, display contract, live components,
live adapter, transport, canonicalisation and scientific request ownership
remain unchanged. Original landing source, backdrop, branding assets and base
CSS are unchanged. No genuine inference value was generated for this review.

The scientific Python suite, numerical API/Engine parity and ten private-bundle
live browser workflows were not rerun for this isolated frontend work. Prior
M8B receipts remain historical evidence, not newly claimed runs. No scientific
experiment, artifact reconstruction, fitting or serving-bundle access occurred.

Safari/Firefox, physical mobile/GPU devices, exhaustive accessibility and hostile
input/security certification remain unverified. Structures were checked against
their COD records, not independently re-refined from diffraction observations.
The 567 kB minified (~141 kB gzip) lazy renderer produces Vite's normal large-chunk
warning. Occupancy/disorder/radii are not elaborate quantitative visual encodings;
supplied occupancy is exposed in text. The source coordinate uncertainties stay
in CIFs rather than being visualised. No bonding inference, polyhedra, CIF upload,
dynamic lookup/provider, WebGPU fallback or live workspace integration was added.

Integration specification: `apps/anisometric/CRYSTAL_VIEWER_HANDOFF.md`.
PR destination is `codex/m8b-local-integration`, never `main`. PR #1 must remain
open/unmerged. No merge, deployment or public access is authorised. Stop for
researcher design review.
