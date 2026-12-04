# Anisometric final functional baseline — Replit handoff

4 December 2026. This is the handoff contract for comprehensive visual refinement **after researcher functional review**. No Replit task, deployment or merge is initiated by this document. The final checkpoint in `research/MILESTONE_8D4_FUNCTIONAL_COMPLETION.md` identifies delivery and validation.

## Start without restricted artifacts

Use Node 24.12+ within 24.x, the committed lockfile and `npm --prefix apps/anisometric ci`, then `npm --prefix apps/anisometric run dev`.

- `http://127.0.0.1:5173/?mode=synthetic`: explicitly synthetic original landing, Investigation, Discover, Explore and shortlist interaction preview. Uses committed invented fixtures, never a failed-live fallback.
- `http://127.0.0.1:5173/crystal-preview.html`: separately labelled display harness with five attributed, reviewed structural references and synthetic property presentation.
- `http://127.0.0.1:5173/research-preview.html`: explicitly synthetic Projects and Material Comparison using the actual functional components with an injected memory-only project client. Supports create/save/open/rename/recoverable deletion, notes, comparison and a simulated unavailable state. No scientific, project or provider API request is made. Synthetic exports cannot be imported as genuine research projects.
- `/` defaults to live mode and honestly reports unavailable local services without the operator's private runtime/bundle. Do not remove that failure or replace it with preview data.

Committed aggregate evidence and paper/SI links can be styled without access to private queries, models, project databases, downloaded provider records or curation material. Never copy those private prerequisites into the repository or a hosted preview. The synthetic project client is explicitly injected only by `ResearchPreview.tsx`; it is not part of live request recovery.

## Workspace inventory and interactions

| Workspace | Functional interactions and information order |
| --- | --- |
| Home | Property selection, formula entry/keyboard submit, supplied examples, explicit live mode, navigation, motion preference. Property selection changes scientific capability; branding geometry remains abstract. |
| Investigate | Original formula/user identity; query/reference membership; operational historical evidence; conventional estimate with compatible base interval; separate correction/variability/error scale; independent structure; atomic fractions/analogue/support/provenance. Add/remove shortlist, capture an investigation, add to comparison, attach another source sighting, open Explore. |
| Independent structure tools | Explicit COD search/cache/offline/refresh, individual record verification/selection, local CIF import/export, bundled polymorph selection, attachment status, source/date/checksum/rights/conditions, viewer camera/site/visibility controls. No structure lookup on prediction and no phase-specific change in the predicted value. |
| Discover | Source recipe (manual/CSV, COD metadata, hypothetical substitutions, verified cached CIF); bounded population preparation/removal/source review; property and original input; prediction; benchmark eligibility and deliberate research mode; target/budget/strategy comparison; original rows and ranking; snapshot CSV/source/eligibility exports; save candidate run; linked Investigation/Explore and shared shortlist. Tc supports manual conditional predictions; sourcing/ranking controls are unavailable. |
| Explore | Select Investigate/Discover population, original row/alias selection, chemical space / periodic table / analogue network, display filters, pan/zoom/colour, fixed anchor inspection, linked investigation/shortlist, explicit transfer to Discover. Filters do not change the screening pool. Previously fetched compatible packets and display context persist with the project. |
| Shortlist | Named lists within a project; switch/create list, candidate note, original user/model/canonical identity, original selection settings and all attached source sightings; reopen supplied result/reference; remove; safe CSV and historical source manifest. Saved investigations and candidate runs can be reopened without recalculation. |
| Compare | Choose 2–4 saved investigations or shortlist records; compatible property/units/model/serving version only. Table compares base point, compatible interval/width, variability/error scale, fractions, analogue context, independent structure/reference/conditions/checksum, model/source provenance and warnings. Inspect or shortlist directly. Different references for one composition retain their own conditions and the same composition estimate; no winner score. |
| Projects | Explicit create-from-session, save, rename, open, notes, export saved JSON, current recovery draft, saved human-readable summary, bounded JSON import, recoverable delete and restore. Current draft versus last saved snapshot is explicit. Conflicting writes preserve the losing draft. Imported records remain unverified historical snapshots. |
| Research | Source-bound aggregate results, negative findings, operational subgroup context, paper/SI links and access/scientific limitations. Independent external predictive generalisation remains unverified. |
| Personalise/developer previews | Established light/dark, blue/purple and motion controls. Synthetic preview links remain developer context; live scientific mode never switches automatically. |

## Functional components and ownership

- `LiveApp.tsx`: live request ownership, original row/canonical identities, research state, investigations/runs, shortlist sightings, selected independent structures, project restore and navigation.
- `data/live.ts`, `eligibility.ts`, `discovery.ts`, `structures.ts`: loopback transport, stale-response/compatibility checks and capability enforcement. Scientific POSTs from one tab are coordinated. Browser abort does not terminate Python work. Keep explicit 429/errors.
- `data/projects.ts`: versioned snapshots, packet interning, compatibility guard, project transport and downloads. `Projects.tsx` and `MaterialComparison.tsx` consume supplied state/callbacks; `projects.css` supplies functional reflow only.
- `LiveDiscovery.tsx` / `CandidateSources.tsx`: editable scientific configuration and authoritative complete populations; source recipe lives above view mounts. `LiveExplore.tsx` / `components/exploration/*`: display context and exact supplied scientific packets.
- `LiveAnalysis.tsx` / `CuratedCrystal.tsx` / `DynamicStructures.tsx`: scientific presentation versus independently attributed structure and original-CIF attachments. The existing renderer and display contract remain protected.
- Shared `ui.tsx`, `styles.css`, existing structure/exploration styles, `brand.ts`, fonts and `Backdrop.tsx` define the established identity. Prefer shared components/tokens over parallel copies of functional controls.
- Backend `inference/local_projects/` owns SQLite persistence, validation, scientific capture receipts, safe saved CSV serialization, source population retention and import qualification. Frozen `inference/bandgap_engine/`, `inference/schemas/`, scientific source/configuration/models/results remain unchanged.

Replit may refine visual composition, responsive hierarchy, legibility and shared component styling. Do not replace scientific state with a single selected formula, parse/canonicalise chemistry in JavaScript, mutate DTOs, broaden API hosts/origins or use structures as model inputs. Preserve all original rows/aliases and every complete population/hash. Coordinate changes to transport/state with the functional owner; appearance is not permission to change scientific behaviour.

## States that must remain available

| Area | Required states |
| --- | --- |
| Scientific service | Connecting; ready; registry unavailable with retry; calculating; invalid formula/row; unsupported capability; busy/429; timeout; failed response; stale result discarded. No invented progress percentage or synthetic replacement. |
| Sources | Preparing/counting; multiple provider records; metadata-only/independently parsed CIF/hypothesis/user input; empty/rejected/truncated population; source unavailable; explicit original cached/offline timestamp; retained snapshot versus new refresh; expired standalone-service reference. |
| Structures | Missing reference; provisional metadata; verifying/importing; verified record; unknown source conditions/rights; CIF attachment pending/attached/missing; unsupported occupancy/disorder/format; cache/provider failure; renderer load/WebGL/context loss with retry. Keep prediction and textual metadata usable. |
| Projects | Unsaved session; unsaved changes; saved historical snapshot; saving; storage unavailable/disk error; concurrent-save conflict; malformed/checksum/version/import failure; imported/unverified; archived/recoverable; original project retained. Recovery export remains available when the server is unreachable. |
| Comparison | Empty; fewer than two; compatible 2–4; incompatible property/units/model/artifact; missing interval/analogue/structure; independently differing conditions. Never turn unknown into zero. |

## Mobile and accessible interaction

Functional reflow is tested at 320/390 pixels alongside desktop. Use horizontal scroll inside bounded scientific/comparison tables, never document-wide overflow. Project actions wrap; notes/import fields fit; original IDs/hashes can wrap. Preserve keyboard formula submission, visible focus, accessible names, pointer/keyboard camera and plot controls, table headers and textual graph/site alternatives. Retain reduced-motion handling and renderer disposal on navigation. Refine the visible layout without changing those behaviours or the evidence order needed to understand a decision.

## Scientific text that must survive refinement

The precise layout may change, but these facts must remain clear at decisions and in exports:

- Composition-only estimates do not establish phase, oxidation state, stability, synthesis feasibility or a structure-specific property.
- Overall historical band-gap MAE 0.4757 eV is distinct from operational base-predicted inclusive 0.8–2.5 eV MAE 0.7155 eV; the same-population fractions result is 0.7075 eV. Keep population sizes/source labels and descriptive subgroup status.
- Nominal-90% historical coverage is 90.66% overall and 83.96% operationally. Keep sample sizes/widths and chemistry-shift qualifications. No individual probability or conditional coverage guarantee follows; corrected/ensemble points do not inherit a base interval.
- Ensemble SD is variability; error scale is a model estimate; classifier/ranking scores are not individual membership/success probabilities. No retrospective precision transfers automatically to a new pool.
- Default discovery excludes available benchmark-known identities; explicit research mode retains known compounds. Absence from references is not novelty, temporal independence or experimental validity. Keep exclusions, original/eligible mappings and acknowledgement/hash.
- Suggestions pass disclosed tabulated heuristics only. Metadata, independently parsed CIFs, user inputs and hypothetical compositions are different kinds of evidence.
- Conditional Tc is within known-superconductor sampling; it cannot detect superconductivity and has no calibrated Tc intervals, analogue correction or discovery ranking.
- Structural source/conditions/date/checksum/rights are independent display evidence, never predicted geometry or measurement linkage to a training label.
- Saved results are historical; import integrity is not authenticity; imported scientific/source verification remains unconfirmed. Fresh inference or source refresh is explicit. Local exports confer no redistribution permission.
- The research is AI-assisted, not presented as peer-reviewed or prospectively validated discovery. Primary null/negative findings and independent external-validation limitations remain intact.

## Completion boundary

After the final functional review, refine these existing workspaces. Do not begin new scientific or major functional milestones, introduce accounts/cloud infrastructure, expand properties/providers, access restricted artifacts, merge main or publish/deploy without a separate researcher instruction. M8E curation remains deferred in its preserved research worktree.
