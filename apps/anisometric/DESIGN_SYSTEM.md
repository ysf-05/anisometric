# Anisometric — provisional design system, M8A

The researcher provisionally approved the current M8A.1 landing direction for
GitHub handoff. Preserve the lowercase Newsreader `anisometric.` identity,
blue starting accent, asymmetric animated wireframes, central formula search,
refined navigation and both appearances. Further aesthetic changes belong to
later milestones, not this handoff. One application and component set support
both appearances and the existing blue/purple choices.

## Visual premise

A restrained computational instrument with an editorial entry point. The landing experience gives typography and formula input priority. An asymmetric coordinate lattice suggests relationships in representations; it is explicitly abstract branding, not a physical structure or scientific property landscape. Analytical views trade the landing's whitespace for divided columns, compact figures, aligned numerical tables and contextual detail.

The provisional mark is a skewed coordinate figure with unequal triangular planes. It avoids atom or AI iconography. The researcher-selected wordmark is fixed as `anisometric.` in Newsreader serif. Naming and the short landing descriptor are centralised in `src/brand.ts`; `public/mark.svg` supplies the matching tab mark. The upper tagline is removed. The name does not imply directional/anisotropic prediction. Public naming clearance remains outstanding.

## Typography

Geist Variable for controls, narrative and chemical formulas; Geist Mono Variable for numerical values, axes and technical metadata. Both are self-hosted local WOFF2 files under SIL OFL 1.1. Full notices accompany the app. Neither font requires an external font request.

The selected wordmark uses self-hosted Newsreader Variable (editorial serif).
There is no font or punctuation switch. Scientific values and interface text
keep their established Geist/Geist Mono typography. Its unmodified Latin
weight-variable WOFF2 comes from `@fontsource-variable/newsreader` 5.3.0, under
SIL OFL 1.1; the full notice is in `public/fonts/NEWSREADER-LICENSE.txt`.
Asset SHA-256: `62981321d9a3cc7a61a73792729043703fd6112da86e8ec848bb57f088578757`.

Base body size is 16 px and respects browser zoom. The principal landing heading is fluid, approximately 56–112 px on desktop and 40–72 px on smaller screens. Workspace headings are about 32–44 px; material identities have their own prominent formula scale. Regular controls and important labels should remain at least 14 px. Smaller text is limited to secondary captions, provenance and compact periodic atomic numbers. Numerical displays use tabular monospace. Formula digits render as subscripts with a full plain-formula accessible label.

## Appearance and colour

Semantic CSS variables are the source of truth:

- `--bg`, `--surface`, `--surface-2`: document, controls and secondary surfaces.
- `--fg`, `--muted`: primary and secondary text.
- `--line`, `--line-strong`: grouping, rules and control boundaries.
- `--accent`, `--accent-text`, `--accent-wash`, `--on-accent`: primary action, selection and quiet emphasis.
- `--chart`: scientific emphasis; visual encodings derive from approved/synthetic numerical outputs only.
- `--warning`, `--warning-bg`: contextual scientific and preview information.

Light landing uses mineral blue-grey surfaces, darker blue-ink text, a white search surface and a restrained accent-colour wash. Dark retains its deep charcoal-green foundation. Analytical surfaces are unchanged. The two available accents are blue and purple (internal token name `violet`). Dark accents are deliberately lighter than their light-theme counterparts. Status and scientific meaning must never rely on colour alone.

Initial appearance follows `prefers-color-scheme`, then the locally remembered choice. The M8A.1 preview starts with the blue accent as a provisional review study, replacing M8A's forest starting point; this is not approval of a permanent default. The single Personalise panel contains sun/moon appearance controls and blue/purple accents; the duplicate header theme toggle is removed. Developer-facing preview labels, storage/font commentary and redundant visible interaction instructions are omitted. Scientific qualifications and accessible instructions remain. Property selectors include their units: Electronic band gap (eV), Critical temperature (K).

## Geometry, spacing and components

Use an 8 px spacing rhythm and thin rules. On the landing, the heading and descriptor are 16 px apart, the search group starts 40 px below the descriptor (32 px on mobile), examples sit 16 px below search, and disclosure/action groups are separated by 24 px. These unequal gaps express grouping rather than arbitrary distribution. Most analytical sections are divided surfaces rather than collections of equal cards. The base control radius is 7 px, while scientific tables remain largely rectilinear. The workspace max width is 1,352 px. Navigation, buttons, selectors, formula rendering, headings, notices and empty states are reusable primitives.

The main prediction receives one prominent numerical display. SD/error scale are compact secondary rows. The compatible interval is a horizontal range around the conventional point. Correction has its own diamond position; it does not inherit the base interval. Elemental fractions are horizontal composition bars. Technical provenance expands below the main interpretation.

Candidate tables preserve numerical alignment, explicit budget selection, a separate manual-shortlist toggle and selected-row emphasis. Candidate selection is coordinated across the table, detail panel, projection and Explore. Display sorting/filtering never changes saved ranking semantics.

## Scientific graphics

- **Backdrop:** authored perspective-projected polygon wireframes, cross-ribs, three curved connections and a framing grid, with no axes, pseudo-data labels or scientific points. Each form has direct pitch/yaw controls with a gentle linked response; the connections follow their facing edges. Depth and projection are decorative drawing operations, not a material model. It represents no compound, scientific relationship or predictive confidence. Its accessible group description retains that distinction without visible corner captions.
- **Intervals:** conventional point, compatible bounds and explicit nominal level. No violin plot, density curve or invented individual probability.
- **Projection:** saved synthetic PCA coordinates, pan/zoom/reset, candidate labels, colour by already supplied point or SD, selected and shortlisted states. A numerical display-domain legend states saturation. Proximity is not reliability or physical position.
- **Periodic table:** all 118 verified elemental identities/positions, composition highlighting, selectable cells and an inspector. Membership/fraction is meaningful; fixture training metadata remain explicitly invented. The table scrolls within its own region on small screens.
- **Analogue graph:** query and selected anchor, replaced/replacement elements and preserved fraction. Focusable external buttons complement SVG interactions. No measured anchor values, crystal structure or mechanism is implied.
- **Strategy comparison:** saved lists and ordinary set overlap, explicitly invented. No frontend prediction, uncertainty calibration, scientific scoring or canonicalisation.

## Motion and accessibility

Use short, quiet transitions: approximately 160 ms control feedback and 240 ms content entry. The backdrop slowly rotates its two forms, updating at no more than roughly 30 frames per second. Hover/focus highlights without pausing. Drag changes pitch/yaw directly and gently influences the neighbouring form in the opposite direction; this is a decorative connection, not a physical simulation. Arrow keys turn the focused form and Home resets its manual orientation. Enter/Space also reset. Accent-coloured currents follow the ribs and clearer connections, and a moving accent band passes through the main serif title. A visible pause/resume control and search focus stop ambient rotation and currents; hidden tabs suspend the geometry update loop. `prefers-reduced-motion` removes automatic motion, hides the currents and unnecessary pause control, and restores a solid title. Explicit manual rotation remains available; there is no momentum after release beyond the normal ambient rotation.

Provide visible focus, a skip link, native labelled controls, semantic tables, textual chart summaries and named candidate buttons as an alternative to graphic points. Selection uses text, borders and icons as well as colour. Synthetic status remains in a persistent contextual bar during analytical browsing. Error states explain the prototype boundary without calling a chemically valid absent formula invalid.

Desktop/laptop composition is primary. Below 1,100 px, controls reflow; below 760 px, analysis stacks, navigation becomes a compact second row, and wide tables/periodic layouts scroll within their own regions. Scientific definitions and warnings must survive every layout change.

## Decisions for researcher feedback

Priority order: landing composition and lattice; wordmark/mark; light versus dark preference; accent direction; scientific information density; analysis/uncertainty hierarchy; candidate workflow and selection affordances; periodic table and analogue integration. All are provisional. Major visual revisions should preserve a Git checkpoint and stable DTO/scientific boundaries.

## M8A.1 landing-only review prototype

The researcher approved implementing the search-first visual proposal, not a
wholesale redesign or final palette. The landing now centres the product name,
one supporting sentence and formula search. Synthetic status precedes secondary
actions. Blue is the starting accent; blue/purple and both appearances still
share the same token system. The serif wordmark is the selected direction, not
a user-adjustable study.

The refined unequal-plane mark is shared by the header and favicon. Following
researcher feedback, the backdrop uses detailed polygon sections, diagonal
ribs and curved connections, with independent direct manipulation instead of a
line travelling through the mesh. The coordinate grid frames a quiet central
reading area. It contains no axes, pseudo-data annotations, scientific points
or formula-dependent geometry. Native SVG pointer capture supports mouse,
pen and touch rotation; the hit regions stay separate from search. On mobile,
the forms sit below the main content rather than being cropped offscreen.
The pause control and reduced-motion preference provide a static composition
without losing content or keyboard/manual controls.

Landing reflow extends to 320 px without changing the analytical workspaces'
existing minimum-width policy. The synthetic disclosure remains near search
and visible on mobile. The landing's bottom captions and footer were removed
at the researcher's request; accessible
branding semantics and the synthetic notice beside search remain. Shared
scientific views, outputs, warnings and adapter interfaces are not redesigned
in this iteration.

## M8B local bindings

The approved visual identity, landing, abstract geometry, themes, accents and
navigation remain. Live mode is now default; the historical fixture workspace
requires explicit `?mode=synthetic` activation. Scientific states in live views
come only from Python service responses. The existing analytical layout and
colour system present conventional versus corrected points, compatible base
intervals, diagnostic SD, returned composition relationships and provenance.
Long returned identities/hashes wrap and wide scientific tables scroll. No
structure can be inferred from the landing wireframes or composition-only
outputs. Richer periodic/network/PCA interaction and a structure viewer are
outside M8B. See `REPLIT_INTERFACE.md` for the separate display-only contract.

## M8C.4 approved creative direction — first workspace proposal

The researcher approved the direction, not yet the completed implementation.
Preserve the existing identity and refine scientific hierarchy workspace by
workspace. Investigation and the actual viewer come first; no other workspace
or landing redesign is included in this first pass.

The independent viewer preview demonstrates roughly 60/40 structure/evidence
columns. Evidence is first in DOM order and first on narrow screens. Technical
provenance is disclosed without hiding source conditions or scientific limits.
Unavailable crystallography becomes a compact state after the usable evidence,
never an invented lattice. The preview's 320px shell rule remains scoped.

The new scalar-prop interval presenter puts ticks and legend outside SVG so
their 12px caption size survives reflow. Conventional points, supplied compatible
base intervals and separate correction markers retain distinct meanings.
This presenter and layout are not wired into the Codex-owned live page yet.

The shared viewer groups camera actions separately from representation, cell
and element controls. Regular viewer controls use 14px type and camera targets
are 44px. A quiet a/b/c key follows the supplied lattice directions through the
camera, rather than suggesting orthogonal axes. Stronger light-mode cell edges
and adjusted lighting change display only, not source geometry or physical
interpretation. Rotation remains optional and reduced motion remains respected.

See `INVESTIGATION_REFINEMENT_HANDOFF.md` for the Codex integration boundary.

## M9A final visual proposal

The final functional baseline supersedes the old prototype-only state described
above. This pass refines its existing workspaces, not its scientific behaviour.
Newsreader now establishes an editorial hierarchy for workspace and section
headings. Formulas explicitly retain Geist; numbers retain Geist Mono. There is
still no user-selectable font or punctuation setting.

Dark uses ink-blue document/surface layers (`#0c1522`, `#111e2e`, `#172638`);
light uses mineral paper (`#f4f3ef`, `#fdfcf9`, `#ebece8`). Blue remains the starting
accent with accessible theme-specific values; the existing purple alternative
remains. Thin blue rules identify control regions and selection, never success
probabilities, scientific quality or a preferred material.

Projects form an asymmetric desktop desk; comparison is an evidence matrix;
Discover and Explore use precise divided instrument surfaces; Research uses an
editorial evidence hierarchy; the crystal scene has a contained display frame.
Important warnings, unknowns, provenance, source conditions and recovery actions
remain visible. Narrow screens use natural reading order and bounded table/
periodic scrolling, including a pinned evidence column in material comparison.

Existing motion and manual interactions remain. Primary actions add a restrained
one-pixel lift, suppressed by the existing reduced-motion rule. No data animation,
new chart encoding or scientific renderer change is introduced. See
`FINAL_VISUAL_HANDOFF.md` for exact file scope, rendered previews, actual focused
checks and Codex's final integration/validation responsibilities.


## M9B final integration

The researcher approved the M9A direction for final local integration. Its five
production stylesheets remain byte-exact to the approved design commit. Genuine
live workspaces are verified alongside the explicit developer previews. Two
bounded presentation corrections complete the integration: comparison prediction
values/fractions use a disclosed six-significant-figure display without changing
stored/exported values, and the COD offline checkbox stays adjacent to its label.
No renderer, scientific encoding, transport or state ownership is redesigned.
See `../../research/MILESTONE_9B_FINAL_INTEGRATION.md` for final evidence and limits.
