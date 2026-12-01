# Anisometric — provisional design system, M8A

This is an initial reviewable direction, not a final aesthetic or default theme. All decisions can change after researcher feedback. One application and one component set support both appearances and all accent studies.

## Visual premise

A restrained computational instrument with an editorial entry point. The landing experience gives typography and formula input priority. An asymmetric coordinate lattice suggests relationships in representations; it is explicitly abstract branding, not a physical structure or scientific property landscape. Analytical views trade the landing's whitespace for divided columns, compact figures, aligned numerical tables and contextual detail.

The provisional mark is a skewed coordinate figure with unequal triangular planes. It avoids atom or AI iconography. The lowercase wordmark is `anisometric.` by default; the researcher can compare it without a full stop. Naming, subtitle and tagline are centralised in `src/brand.ts`; `public/mark.svg` supplies the matching tab mark. The name does not imply directional/anisotropic prediction. Public naming clearance remains outstanding.

## Typography

Geist Variable for controls, narrative and chemical formulas; Geist Mono Variable for numerical values, axes and technical metadata. Both are self-hosted local WOFF2 files under SIL OFL 1.1. Full notices accompany the app. Neither font requires an external font request.

Wordmark studies use self-hosted Newsreader Variable (editorial serif), Geist
(modern sans) or Geist Mono (technical mono), selectable in the existing
researcher controls. Only the wordmark changes family; scientific values and
interface text keep their established typography. Newsreader defaults to a
restrained serif study, not a final identity decision. Its unmodified Latin
weight-variable WOFF2 comes from `@fontsource-variable/newsreader` 5.3.0, under
SIL OFL 1.1; the full notice is in `public/fonts/NEWSREADER-LICENSE.txt`.
Asset SHA-256: `62981321d9a3cc7a61a73792729043703fd6112da86e8ec848bb57f088578757`.

Base body size is 16 px and respects browser zoom. The principal landing heading is fluid, approximately 56–112 px on desktop and 40–72 px on smaller screens, with a smaller 34–64 px range for the wider mobile mono study. Workspace headings are about 32–44 px; material identities have their own prominent formula scale. Regular controls and important labels should remain at least 14 px. Smaller text is limited to secondary captions, provenance and compact periodic atomic numbers. Numerical displays use tabular monospace. Formula digits render as subscripts with a full plain-formula accessible label.

## Appearance and colour

Semantic CSS variables are the source of truth:

- `--bg`, `--surface`, `--surface-2`: document, controls and secondary surfaces.
- `--fg`, `--muted`: primary and secondary text.
- `--line`, `--line-strong`: grouping, rules and control boundaries.
- `--accent`, `--accent-text`, `--accent-wash`, `--on-accent`: primary action, selection and quiet emphasis.
- `--chart`: scientific emphasis; visual encodings derive from approved/synthetic numerical outputs only.
- `--warning`, `--warning-bg`: contextual scientific and preview information.

Light landing uses mineral blue-grey surfaces, darker blue-ink text, a white search surface and a restrained blue wash. Dark retains its deep charcoal-green foundation. Analytical surfaces are unchanged. Three provisional accent studies are forest, scientific blue and restrained violet. Dark accents are deliberately lighter than their light-theme counterparts. Status and scientific meaning must never rely on colour alone.

Initial appearance follows `prefers-color-scheme`, then the locally remembered choice. The M8A.1 preview starts with the blue accent as a provisional review study, replacing M8A's forest starting point; this is not approval of a permanent default. Accent controls are tucked into the researcher design panel, not a large production settings feature.

## Geometry, spacing and components

Use an 8 px spacing rhythm and thin rules. Most analytical sections are divided surfaces rather than collections of equal cards. The base control radius is 7 px, while scientific tables remain largely rectilinear. The workspace max width is 1,352 px. Navigation, buttons, selectors, formula rendering, headings, notices and empty states are reusable primitives.

The main prediction receives one prominent numerical display. SD/error scale are compact secondary rows. The compatible interval is a horizontal range around the conventional point. Correction has its own diamond position; it does not inherit the base interval. Elemental fractions are horizontal composition bars. Technical provenance expands below the main interpretation.

Candidate tables preserve numerical alignment, explicit budget selection, a separate manual-shortlist toggle and selected-row emphasis. Candidate selection is coordinated across the table, detail panel, projection and Explore. Display sorting/filtering never changes saved ranking semantics.

## Scientific graphics

- **Backdrop:** authored layered polygon wireframes and a framing grid, with no axes, pseudo-data labels or scientific points. Slow drift and traced edges add ambient motion; pointer movement adds a bounded translation and nearer-form emphasis. It represents no compound or predictive confidence. Its accessible image description retains that distinction without visible corner captions.
- **Intervals:** conventional point, compatible bounds and explicit nominal level. No violin plot, density curve or invented individual probability.
- **Projection:** saved synthetic PCA coordinates, pan/zoom/reset, candidate labels, colour by already supplied point or SD, selected and shortlisted states. A numerical display-domain legend states saturation. Proximity is not reliability or physical position.
- **Periodic table:** all 118 verified elemental identities/positions, composition highlighting, selectable cells and an inspector. Membership/fraction is meaningful; fixture training metadata remain explicitly invented. The table scrolls within its own region on small screens.
- **Analogue graph:** query and selected anchor, replaced/replacement elements and preserved fraction. Focusable external buttons complement SVG interactions. No measured anchor values, crystal structure or mechanism is implied.
- **Strategy comparison:** saved lists and ordinary set overlap, explicitly invented. No frontend prediction, uncertainty calibration, scientific scoring or canonicalisation.

## Motion and accessibility

Use short, quiet transitions: approximately 160 ms control feedback and 240 ms content entry. The revised backdrop uses slow 26/32-second alternating drift and 16-second edge traces, with a visible pause/resume control. Search focus pauses and quiets it. `prefers-reduced-motion` removes all animation, transitions and pointer transforms and hides the unnecessary motion control.

Provide visible focus, a skip link, native labelled controls, semantic tables, textual chart summaries and named candidate buttons as an alternative to graphic points. Selection uses text, borders and icons as well as colour. Synthetic status remains in a persistent contextual bar during analytical browsing. Error states explain the prototype boundary without calling a chemically valid absent formula invalid.

Desktop/laptop composition is primary. Below 1,100 px, controls reflow; below 760 px, analysis stacks, navigation becomes a compact second row, and wide tables/periodic layouts scroll within their own regions. Scientific definitions and warnings must survive every layout change.

## Decisions for researcher feedback

Priority order: landing composition and lattice; wordmark/mark; light versus dark preference; accent direction; scientific information density; analysis/uncertainty hierarchy; candidate workflow and selection affordances; periodic table and analogue integration. All are provisional. Major visual revisions should preserve a Git checkpoint and stable DTO/scientific boundaries.

## M8A.1 landing-only review prototype

The researcher approved implementing the search-first visual proposal, not a
wholesale redesign or final palette. The landing now centres the product name,
one supporting sentence and formula search. Synthetic status precedes secondary
actions. Blue is the provisional starting accent; all three existing studies
and both appearances still share the same token system.

The refined unequal-plane mark is shared by the header and favicon. Following
researcher feedback, the backdrop uses more detailed polygon sections with
connected ribs and slow ambient motion. The coordinate grid frames a quiet
central reading area. It contains no axes, pseudo-data annotations, scientific
points or formula-dependent geometry. Mouse movement shifts the graphic by at
most 6 px horizontally and 5 px vertically and emphasises the nearer form;
pointer exit resets it. Search focus quiets and pauses the backdrop. Touch does
not trigger pointer effects. The pause control and reduced-motion preference
provide a static composition without losing content.

Landing reflow extends to 320 px without changing the analytical workspaces'
existing minimum-width policy. The synthetic disclosure remains near search
and visible on mobile. The landing's bottom captions and footer were removed
at the researcher's request; accessible
branding semantics and the synthetic notice beside search remain. Shared
scientific views, outputs, warnings and adapter interfaces are not redesigned
in this iteration.
