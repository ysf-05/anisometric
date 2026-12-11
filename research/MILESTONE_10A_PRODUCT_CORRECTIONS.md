# M10A — product corrections

6 December 2026. Branch `claude/m10a-product-corrections` from M9C `795558f43ffa1bee5c693f5d67afc28ae7e6e4ad`. Presentation corrections only. **Stop for researcher approval.**

## 1. Element colours

**Defect (reproduced live).** `viewer/model.ts` coloured only Zn, O, Ga, As, Mg, B and Ti; every other element fell back to `#aab7bd`. CdSe rendered Cd and Se identically (legend: both `rgb(170, 183, 189)`).

**Fix.** `viewer/elementColours.ts` holds the Jmol default (CPK-variant) colours for 109 elements, generated verbatim from pymatgen 2026.10.24 (MIT), `pymatgen/core/ElementColorSchemes.yaml`, SHA-256 `94f27b9b14d1c3bc11d2f88f5964c748ffc7e951025263671845e5136909a8de` (the Jmol web table is JavaScript-rendered and could not be fetched). `elementTone` keeps the seven tones approved in M9A/M9B and softens other Jmol colours by a fixed 28% mix with `#b9c3c9` to match the approved muted style. `elementPalette(elements)` then guarantees CIELAB ΔE76 ≥ 28 between elements shown together: approved tones keep priority, others are processed alphabetically and, on a clash, rotated in fixed 40° hue steps (then lightness ±18) — deterministic and order-independent. Renderer materials, dark-mode emissive colour, legend/visibility controls and a new site-inspector swatch all use this one map. Geometry, occupancy, CIF data and the display contract are untouched (the integrity gate compares `validateStructure`, `cartesian` and `displaySites` byte-for-byte). Genuine COD structures checked live: CdSe (COD 9008863, Cd `#ebd39f` / Se `#ebab38`), CuInSe₂, BaTiO₃ and Cu₂ZnSnS₄.

## 2. Material comparison

**Defect (reproduced live).** "Compare materials" under *What next?* only called `saveInvestigation(true)`: the URL stayed `#analysis`, the confirmation appeared at the top of a scrolled page, and Compare then showed one material with "Choose at least two" and no way to add another.

**Fix.** "Compare materials" adds the current investigation and opens Compare with it ticked. Once included, the header button becomes "Open comparison" (keyed on the selected structure record, so distinct phase references of one composition can still be added). Compare has an **Add a material** form with autocomplete that predicts one new formula live using the property and model of the selected materials. It reports invalid formulas, the same formula, an equivalent composition (e.g. Zn₂O₂ vs ZnO), the four-material limit and mismatched model versions; saved results are never recalculated. Newly added materials use the bundled reference if one exists; no automatic structure lookup runs from Compare.

## 3. Chemical analogues

**Cause of frequent empty sections.** Not an application failure: for ZnO, Si and CdSe the frozen service returns `eligible_count: 0, fallback: true` — no training composition is a same-group, non-f-block single substitution at the same fractions. The UI previously worded this almost identically to a missing output and showed only the selected anchor even when several were eligible.

**Fix.** `AnalogueCard` separates three tiers:
1. **Strict analogues** — every eligible training anchor from the service's existing `network` output, the one used for the adjustment marked, with the adjustment value. Explicit states: eligible, none (genuine ineligibility, "a property of the data, not an error"), in training (adjustment disabled), output not returned (shows the service's `unavailable` reason; treated as an application/service issue), and Tc (not available).
2. **Chemical-system coverage** — the service's existing aggregate `familiar_system` flag only.
3. **Related familiar compounds** — from the independent suggestion catalogue: same chemical system, single element swaps (same periodic group first; single elements only same-group) or compounds containing every query element. No values, never used in prediction or correction, strict analogues not repeated; selecting one runs a new live prediction.

No training identity beyond the service's strict anchors is shown, and the strict-analogue definition and frozen correction are unchanged.

## 4. Formatting and layout (rendered review, desktop 1440, tablet 1024, mobile 390/320)

- **Discover:** the source panel's oversized "Prepare a considered population" heading and dense text replaced by one concise line keeping its qualifications; objective boxes aligned; row identifiers no longer wrap; paragraphs limited to readable widths; pairwise-overlap disclosure styled and spaced; eligibility export grouped as a link; on narrow screens both result tables become labelled stacked rows so "Add to shortlist" is reachable without sideways scrolling; step label shortened to "Shortlist".
- **Explore:** compact selected-material text; on mobile the zoom/pan controls form two even rows (cascade-order specificity fixed). The projection keeps its scrollable 600 px minimum because shrinking it made axis labels illegible.
- **Investigation:** analogue formulas no longer render in monospace; card heights no longer stretch; action alignment; viewer space reserved while a structure loads on desktop, which also removed an intermittent mis-click after layout shift.
- **Research:** formatting only — intro and finding widths, spacing above historical evidence. Content unchanged.
- Landing page untouched.

## Verification

- Frontend unit tests **59 passed** (56 + 3 new: all 109 elements coloured and every pair ΔE ≥ 28, Cd/Se, order independence, approved tones; related-compound relations; analogue states).
- TypeScript, Prettier, whitespace, Ruff pass. Python **270 passed** (34 existing warnings).
- Numerical parity **3,195 values, maximum difference 0** (`results/milestone10a/*_parity.json`).
- Integrity gate `scripts/verify_milestone10a_integrity.py`: 29 changed paths, all in presentation scope; approved CSS, protected data/transport and structure geometry functions unchanged (`results/milestone10a/integrity.json`).
- Browser, production build: **111 passed** (104 existing + 7 new: CdSe/CuInSe₂/BaTiO₃ colours with legend, rendered swatch and inspector agreement using controlled test-only P1 CIFs; investigation → populated comparison with invalid/duplicate/equivalent/autocomplete additions and no recalculation; eligible/ineligible/missing analogue states; Discover/Explore at 390 and 320 px). The M10A spec then passed three further consecutive runs.
- Not counted: a development full run found one genuine regression (the "Open comparison" state ignored the selected phase, blocking a second phase reference) — fixed; a first production full run had one intermittent failure traced to the viewer's layout shift — fixed as above.

## Limits

The mixed-model refusal in Compare is implemented and reviewed but not browser-tested (the registry cannot be varied within one session). The Jmol-derived tones are a display convention, softened for the approved style; a few elements (e.g. Fe beside O) are hue-adjusted for distinctness and so differ from the familiar CPK colour. Related familiar compounds depend on a small hand-curated catalogue. Verified on local macOS Chrome only. No model, calibration, experiment, deployment, main merge or PR closure.
