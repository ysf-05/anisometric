# Anisometric — Milestone 8A checkpoint

30 November 2026. Initial local design prototype prepared for researcher review. Scope: M8A only. Scientific parent: `bb7e88be893f31412ec1ed51ec66e8ea990cccec`. Delivery commit and verified private push are reported in the final delivery message; this document is included in that commit.

## Delivered experience

One cohesive application lives in `apps/anisometric`. The formula-first opening combines restrained editorial typography, an unequal-coordinate brand mark and a pointer-responsive abstract lattice. The lattice is identified as branding, not chemical data or a predicted landscape. The researcher can compare light/dark appearances and forest/blue/violet accent studies. The first appearance follows the system; the initial forest accent is a provisional implementation choice. No permanent default aesthetic has been approved.

The shared shell connects Investigate, Discover, Explore, Research and an experimental shortlist. Analysis centres the material and one principal point, followed by compatible interval, compact variability/error-scale diagnostics, atomic composition, strict analogue example and progressively disclosed provenance. Tc has visible known-superconductor sampling context and explicit unsupported interval/analogue explanations.

Discovery offers a candidate editor, simple local CSV import, target range, saved budget/strategy scenarios, sortable/filterable table, linked candidate detail and projection, comparison of saved selections and a manual shortlist. Candidate selection is shared across table, graphic and exploratory views. Input and shortlist state remain in memory across navigation. CSV exports identify synthetic preview values and escape spreadsheet-active text.

Scientific interaction prototypes include all 118 verified elemental identities and positions, a selectable fraction inspector, query/anchor substitution relationships, and a display-only projection with pan, zoom, reset, supplied-value colour encodings and textual candidate alternatives. Wide analytical tables and the periodic table scroll internally on small screens. Research presents separately verified aggregate findings and the original paper/supplement PDFs, retaining primary inconclusive comparisons, harmed analogue cases, conditional coverage and retrospective screening qualifications.

## Data modes and scientific protection

Every per-material point, interval, correction, coordinate, support state and ranking is explicitly synthetic. The adapter looks up saved responses; it does not calculate predictions, scientific ranking scores, uncertainty, canonical identities or chemical analogues. Unsupported formulas receive an explanatory empty/error state with no invented output. Zn2O2 is an explicitly authored alias, not a frontend canonicalisation algorithm.

The M8A set contains **19 schema-compatible DTOs**: nine prediction responses, nine ranking scenarios and one periodic response. It is separate from the **19 unchanged original M7 envelopes**. Saved rankings cover one eight-composition pool, inclusive 0.8–2.5 eV range, budgets 1/3/5 and three strategies. Orders and displayed scores are authored illustrations. Changing to an unsupported pool/range suppresses the ranking; restore returns the compatible scenario. Sorting, filtering, overlap and display coordinate transforms are ordinary presentation operations.

Research consumes **24 exact source-bound aggregate claims**, with original populations, qualifications, status and hashes. Foundation checks verify 25,867 source records, 3,954 protected compositions across separate holdouts, 29 native models, 13/23 manuscript pages, 32 schema definitions and the historical 137-test receipt. These research totals are distinct from preview candidate outputs.

No scientific runner, training operation, protected-label loader or model is invoked by the frontend. ScientificService remains the future live boundary. Models, Python namespaces, schemas, M7 fixtures, manuscript title, scientific configurations and frozen outputs retain their existing identities and bytes. No API, external database, cloud storage, account, new dataset, public release or live prediction connection was implemented.

## Architecture and editable design

React 19.3.1, TypeScript 7.0.2 and Vite 8.4.0 use a pinned local npm lockfile. Geist/Geist Mono 5.3.0 are self-hosted with SIL OFL notices. Native SVG/CSS/React state cover current interactions. Playwright 1.65.1 is a development-only browser-check dependency. No global install or paid service was used.

- `src/brand.ts`: central name, subtitle, tagline and property presentation.
- `src/styles.css`: light/dark/accent tokens, typography, spacing, surfaces, geometry and motion.
- `src/data/adapter.ts`: explicit synthetic lookup and safe presentation/import/export boundary.
- `src/data/{fixtures,evidence,source_manifest}.json`: separate synthetic and aggregate sources.
- `src/App.tsx`, `src/session.ts`: shell, navigation and transient shared selection/pool state.
- `src/components/`: reusable controls, analysis, discovery, periodic/network/projection and editorial evidence.
- Existing `inference/schemas/v1.0.0.d.ts`: unchanged scientific contract.

Read [creative direction](DESIGN_CONCEPTS.md), [provisional design system](../apps/anisometric/DESIGN_SYSTEM.md) and [application setup](../apps/anisometric/README.md). Choices made without further researcher guidance are documented, including typography, mark, split composition, navigation, geometry and first accent study. These remain reversible.

## Run and review

From the repository root, with Node 24.12 or later in the Node 24 line:

```bash
cd apps/anisometric
npm ci
npm run dev
```

Open **http://127.0.0.1:5173/**. Vite provides hot reload, binds loopback and refuses a busy port. Stop any existing instance before reinstalling dependencies or launching another. Hash routes include `#home`, `#analysis`, `#discover`, `#explore`, `#planner` and `#research`. Optional production-bundle preview: `npm run build && npm run preview`, then **http://127.0.0.1:4173/**. This is local preview, not hosting.

Try ZnO or GaAs; choose critical temperature and MgB2; enter Fe2O3 to inspect absent-fixture handling. Explore the default eight-candidate discovery pool, budgets, strategy comparison, linked selection and manual shortlist/export. Compare themes and accents using the header controls. Review the research evidence separately.

## Actual validation

Final results are recorded in `results/milestone8a/`:

| Check | Actual result |
| --- | --- |
| Existing scientific suite, `make test` | **137 passed**, 0 failures/skips; 37.58 s console time; 18 upstream warnings (17 Matminer defaults, one missing He electronegativity) |
| Frontend adapter/render tests, `npm test` | **13 passed**, 0 failures/skips; 566.494334 ms reported duration |
| Isolated headless Chrome workflows | **6 passed**, no retries, no page errors; 12.6 s console time |
| Schema/evidence/history validator | 19 DTOs, 24 aggregate bindings, **484 byte-identical historical paths**, original `.gitignore` plus exact authorised append |
| Local scientific serving bundle | All **33 file hashes** unchanged, including 29 native models; no refit or parity re-experiment |
| TypeScript/production bundle | Pass, including browser test/config typing; Vite build 396 ms on final post-install check |
| Formatting and Python lint | Pass; scientific namespaces and new app scripts checked |
| Semantic text contrast | **30 pairs pass** across two appearances × three accents; minimum 4.841:1 |
| Reproducible install/audit | `npm ci` succeeds; current npm audit reports **0 vulnerabilities** |
| Startup/resource checks | Eight resources HTTP 200; loopback binding checked; direct private raw path outside app root denied |

Browser cases cover appearance/accent switching, unsupported formula state, keyboard submission, supported analysis and interval compatibility, shortlist CSV download, conditional Tc boundaries, candidate/chart coordination, budgets/strategies, filtering, pool restoration, simple CSV input, periodic/network interaction, projection pan/zoom/colour, evidence/PDF links, 390px overflow, keyboard horizontal scrolling, focus/skip link and reduced motion. Desktop viewport: 1440×1000; small viewport: 390×844. Fresh non-persistent Chrome contexts never attach to the researcher's tabs/profile. The researcher explicitly authorised isolated Playwright after the in-app browser connection failed and native Chrome collided with active tabs.

**12 actual full-page screenshots** in [screenshots/](milestone8a/screenshots/) were visually inspected: light/dark landing, band-gap analysis, conditional Tc, discovery, periodic table, analogue network, chemical space, research evidence and three mobile views. `screenshots.json` binds image dimensions/hashes; `visual_review.json` records inspection scope and corrections. These are browser renders, not generated mockups.

Early implementation checks caught font import/type issues; browser checks exposed ambiguous control labels and mobile table-label overflow. These were corrected. Projection point selection, SVG title rendering and Tc capability wording were also corrected. A post-install run against the already-running pre-install Vite process failed to render (two failures, one interrupted, three unrun); restarting the owned server yielded the final six-case pass with unchanged application code. No test timeout or scientific assertion was weakened. npm warns about an optional fsevents install script lacking allowScripts coverage; no blanket approval was added. Browser runner emits a harmless NO_COLOR/FORCE_COLOR warning. The contrast checker was corrected to apply each selector's theme/accent cascade; final receipts use the corrected checker.

Timings describe actual checks and bundle construction, not responsiveness or concurrency guarantees. No exhaustive accessibility certification, cross-browser coverage, GPU animation benchmark or independent usability study is claimed.

## Limitations and next review

This is an initial interactive design prototype. Simple CSV import supports a formula column; supplied IDs are not retained, with an explicit warning. Full scientific CSV semantics belong to the existing Python service. No arbitrary formula prediction or arbitrary-range screening is simulated. Only appearance preferences persist locally; candidate input and shortlist are transient. Advanced brushing, large graphs, full interval controls and richer comparison interactions remain later work.

Model/data/service distribution rights, public Anisometric naming clearance and author metadata remain unresolved as documented in M7. MIT code licensing does not settle them. No restricted records, real per-query derivatives, bundles or credentials belong in frontend assets or this delivery.

Researcher review should begin with the landing composition, backdrop and wordmark, then appearances/accents, analytical density, uncertainty hierarchy and candidate workflow. Preserve a Git checkpoint before substantial redesigns. **Stop here for researcher review. Do not begin M8B or treat the provisional aesthetic as approved.** A future approved live adapter must delegate to ScientificService through a thin local transport and must never fall back silently to fixtures.
