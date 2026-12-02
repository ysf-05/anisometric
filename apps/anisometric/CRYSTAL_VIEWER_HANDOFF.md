# Milestone 8C.1 — viewer design handoff for Codex

## Status and boundary

The researcher's explicit M8C.1 brief authorises this isolated viewer-design
workstream after M8B. It supersedes the older “do not begin M8C” stop instruction
for this workstream only. It does not authorise live integration, model changes,
public hosting, release, merging or closing PR #1. Historical instructions,
checkpoints and verified evidence have not been rewritten.

Verified clean starting branch: `codex/m8b-local-integration`.
Baseline: `6d4b25be9cd95be0bb743a1cd94ace679dc81c97`.
Design branch: `design/m8c-crystal-viewer`, targeting that M8B branch, not `main`.
Stop for researcher design review before Codex integrates the proposal.

## Local review

From `apps/anisometric`, Node 24.12+ within 24.x:

```sh
npm ci
npm run dev
```

Open **http://127.0.0.1:5173/crystal-preview.html**.
The existing application remains at http://127.0.0.1:5173/.
Both entries also build with `npm run build`; `npm run preview` serves the
same paths at `127.0.0.1:4173`. No API, bundle, external fonts, API key, Replit
runtime, account or online structure lookup is needed for the viewer harness.

The viewer is a separate HTML/React entry, not a new live mode or an automatic
failure fallback. Its property values come only from the unchanged, labelled
synthetic fixture adapter. Its crystallographic examples are independently
verified COD data, not synthetic or predicted structures. No genuine private
prediction values, serving files or restricted outputs are included.

Secure Vite loopback hosts, strict ports, filesystem restriction and disabled
source maps are unchanged. The only Vite-config addition is a second build
entry. Do not add a public endpoint to make a remote browser reach it.

## Proposed information hierarchy

The existing approved landing, Newsreader identity, base CSS, fonts, blue
starting accent, blue/purple choices and both appearances remain unchanged.

The investigation proposal has a large structure region and a narrower,
composition-only prediction/evidence column. Rules and unequal columns provide
hierarchy rather than equally weighted dashboard cards. Formula and selected
property lead; technical provenance expands below. Elemental fractions and
chemical relationships are secondary. Mobile stacks without document overflow.

The viewer presents a selected source record prominently, while stating that
changing that record does not change the prediction. Source metadata and
conditions sit below the scene. The anatase record is explicitly 300 °C, not an
ambient-temperature comparison with the unrelated rutile record.

The preview shortlist is session-only and belongs to this harness, not the live
shortlist. The “Review composition” selector is a curated study control, not a
formula-to-structure resolver. TiO₂ offers only the two verified records.
CdSe deliberately has no structure. Review-state controls exercise missing,
invalid and failed data without pretending those are actual network failures.

## Renderer decision

| Option | Assessment |
| --- | --- |
| 3Dmol.js, BSD-3-Clause | Strong scientific file support and familiar controls, but the present contract already supplies explicit sites/cell vectors. Its molecule/bond-oriented defaults would need careful restriction; custom lattice presentation is less direct. |
| Three.js 0.187.0, MIT | Chosen. Mature geometry, lighting, instancing, raycasting and maintained OrbitControls provide exact supplied-cell display transforms with substantial visual control. No general 3D engine or camera controller is rebuilt. |
| React Three Fiber, MIT | Appropriate React integration around Three.js, but an additional reconciler is not needed for one isolated on-demand scene; avoiding it keeps the ownership/cleanup boundary smaller. |

`@types/three` is pinned to 0.187.0. The full Three.js notice is retained at
`public/THREE-LICENSE.txt`. There is no runtime CIF parser: conversion is offline.
The renderer is lazy-loaded and does not enter the landing/live application.
The production 3D chunk is approximately 567 kB minified / 141 kB gzip; Vite
reports its ordinary >500 kB chunk warning. This is recorded, not suppressed.

## Reusable integration contract

```tsx
import CrystalViewer from "./viewer/CrystalViewer";
import "./viewer/viewer.css";

<CrystalViewer
  state={separatelySuppliedStructureDisplayState}
  theme={theme}
  accent={accent}
/>;
```

`state` is exactly the unchanged `StructureDisplayState` from
`src/integration/structureDisplay.ts`. `theme` is `"light" | "dark"` and `accent`
is `"blue" | "violet"`, using the existing design tokens/base CSS.
The component's control styling and screen-reader text also work outside the
harness wrapper. It owns only camera, representation, element visibility,
site selection, repetition and renderer lifecycle.

Validation requires the display-only flags, attributed/permitted source,
nondegenerate finite cell vectors, 1–512 sites, finite fractional coordinates,
element labels and finite positive occupancies no greater than 1. Unsupported
or invalid input receives an explicit non-crystal state, never a fabricated
replacement. This is display validation, not a new scientific schema or a
crystallographic quality certification.

Optional verified phase, space group, cell parameters, reference and conditions
are separate `CrystalRecord` metadata used by the harness. They are not added
to prediction DTOs or the frozen display contract. Codex should keep that
metadata separately associated with a source record.

Do not derive any of these inputs from a formula, model output, analogue, PCA
point or landing graphic. Do not make polymorph selection a prediction request
or mutate an existing response. This branch deliberately does not modify
`LiveApp.tsx`, `LiveAnalysis.tsx`, `LiveDiscovery.tsx`, `src/data/live.ts`,
request ownership, canonicalisation, transport or scientific schemas.

## Display semantics and interaction

- Fractional sites are transformed by the supplied lattice vectors, with only
  integer translations for 1×1×1 or 2×2×2 repetitions. The source cell is not
  changed. A rigid scene rotation puts the c direction upright; camera transforms
  affect display only.
- Cell edges show periodic repetition. Sites use a half-open cell: equivalent
  atoms on upper boundaries are not duplicated for decoration. No slab, surface,
  termination, equilibrium structure, dynamics or finite crystallite is implied.
- Atomic spheres have uniform graphical size, not physical or ionic radii.
  Wireframe mode changes the same site meshes, not their coordinates. No bond,
  coordination-polyhedron or inferred chemical connectivity is drawn.
- Pointer orbit, wheel/pinch zoom, right-drag/two-finger pan, camera buttons,
  keyboard arrows, Shift+left/right pan, +/- zoom and Home reset are supported.
  Expand is an in-flow larger view, not a modal/fullscreen API permission.
  Escape collapses it; other workspace information remains in the document.
- Raycast selection and a keyboard-accessible site list share the same selection.
  The inspector reports original fractional coordinates, integer cell translation
  and supplied occupancy. Visibility uses named buttons, pressed states and
  Visible/Hidden text, not colour alone.
- Auto-rotation is off initially and opt-in. Reduced motion disables automatic
  rotation while retaining manual controls. Hidden documents suspend the loop.
  No damping or continuous loop runs when stationary. Rendering responds to
  controls, state and resize; pixel ratio is capped at 2.
- Instanced site meshes, ResizeObserver and explicit geometry/material/control/
  renderer disposal bound resource use. Display is capped to eight copies of
  the supplied cell. WebGL failure/context loss and lazy-module failure leave
  metadata and the rest of the workspace available, with retry where appropriate.

## Structural sources and reproducibility

See `public/structures/README.md` for exact COD identifiers, original references,
mirror links, permissions and conversion details. The five unmodified CIFs and
their SHA-256 values are retained; browser code never fetches an external record.

`scripts/convert_structures.py` uses an isolated Gemmi 0.7.5 environment, not the
scientific project's `.venv`. It expands CIF symmetry and computes display
lattice vectors, verifies occupancy-weighted cell counts and records source
metadata. Run the documented conversion and Prettier command to reproduce the
catalogue. No formula, lattice constant, site or missing experimental condition
was manually invented. Source rounding and default-vs-refined occupancy are
explicitly qualified. Brookite is deferred.

## Checks and limitations

The companion `research/MILESTONE_8C_1_VIEWER_CHECKPOINT.md` records actual checks,
browser environment and limitations. Review the PR's inspected app screenshots,
not generated mockups. Nothing here certifies scientific numerical parity,
production security, accessibility conformance or public redistribution rights
for the wider application. The viewer has not been integrated into live inference.

## M8C.3 integration annotation

The researcher subsequently authorised the unified workstream from the exact
completed M8C.2 head and this reviewed M8C.1 head. The historical proposal above
is now integrated on codex/m8c-unified through CuratedCrystal/LiveAnalysis, using
the actual unchanged viewer and StructureDisplayState. The independent synthetic
preview remains separate. Current launch/status documentation is the application
README; current authority is research/MILESTONE_8C3_UNIFIED_INSTRUCTIONS.md.
Explicit five-record composition associations are produced by frozen Python
canonical identities, never by JavaScript parsing or general structure lookup.
Switching a display source does not call inference or change its prediction.
The structure record remains independent of the original measurement and model.
Both original branches/worktrees and PRs remain preserved; no main merge or
release follows from local integration.

## M8C.4 first refinement annotation

The researcher approved the creative direction and first Investigation/viewer
pass on the exact unified baseline. The shared viewer now has grouped 44px camera
controls, 14px regular control text, a camera-linked supplied-lattice a/b/c key
and stronger light-appearance display contrast. Validated geometry helpers,
structure contract, source records/CIFs, repeat/selection semantics, default-off
rotation and disposal/request boundaries remain unchanged.

The existing independent preview demonstrates the proposed 60/40 evidence
balance, true evidence-first narrow-screen DOM order, readable interval labels,
visible source conditions and compact unavailable states. Those layout and
interval changes are deliberately not applied to Codex-owned live containers.
See `INVESTIGATION_REFINEMENT_HANDOFF.md` for the precise integration checklist,
actual checks and remaining private-environment limitations.
