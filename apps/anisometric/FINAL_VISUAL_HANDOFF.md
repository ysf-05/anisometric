# M9A — final visual refinement for Codex

Repository: `ysf-05/anisometric`. Design branch:
`design/m9a-final-refinement`, from the researcher's exact functional baseline
`f1d80b575df65e44dcfdb32f14b54967e72c749e` on
`codex/m8d4-functional-completion`. This is a creative proposal, not researcher
approval of a final appearance, a merge or a release.

## Direction and delivered presentation

An editorial research instrument: Newsreader headings against precise Geist
formulas and tabular Geist Mono values, ink-blue dark surfaces, mineral-paper
light surfaces, blue rules and restrained functional emphasis. The lowercase
serif wordmark, formula-first landing, asymmetric interactive wireframes,
blue/purple selection and light/dark handling remain.

- Shared hierarchy: larger editorial workspace titles, clearer section scale,
  more deliberate column proportions, spacing, rule weights and surface levels.
- Projects: an asymmetric desktop desk with name/actions beside research notes,
  a separate import surface and a clear saved-project library. Narrow layouts
  retain natural DOM order. Existing enabled save/create state determines only
  visual emphasis; callbacks and persistence are untouched.
- Comparison: clear material headers and supplied conventional points, quieter
  evidence labels, selected material choices and a pinned evidence column inside
  the bounded horizontal table. Narrow point text remains readable.
- Discover/Explore: an instrument-like configuration strip, stronger selected-row
  treatment, clearer candidate/detail balance, framed projections and coordinated
  periodic/network surfaces. No coordinate, scale, colour mapping or ranking is
  calculated or replaced.
- Independent viewer: editorial source heading, distinct evidence surface,
  quieter illuminated scene surround, grouped camera controls and more balanced
  metadata. The Three.js renderer, geometry, sites, camera behaviour, motion,
  display contract and source records are unchanged.
- Research: editorial opening, stronger source-bound metric hierarchy and
  separated findings. Every scientific statement and qualification is preserved.
- Microinteractions: restrained primary-action lift and existing token-based
  feedback. Existing reduced-motion rules disable decorative transitions;
  wireframe/current interactions and renderer lifecycle are unchanged.
- Responsive service failure: the existing retry notice now wraps at 320px.
  It remains a genuine unavailable state, never a preview-data fallback.

## Exact integration boundary

Production changes are confined to five existing CSS files:

1. `src/styles.css`
2. `src/components/projects.css`
3. `src/components/review-evidence.css`
4. `src/components/exploration/exploration.css`
5. `src/viewer/viewer.css`

The only new executable file is `tests/browser/final-design.spec.ts`, with three
presentation regressions. No production TS/TSX, markup, callback, calculation,
transport, persistence, data contract, fixture, source record, backend, scientific
artifact, evidence, dependency, font asset or launcher configuration was edited.
Shared styling will apply to actual components when Codex integrates the branch;
this is not another parallel application or a substitute scientific workspace.

## Private local visual review

Use Node `>=24.12 <25`, then:

```sh
npm --prefix apps/anisometric ci
npm --prefix apps/anisometric run dev
```

At `http://127.0.0.1:5173` open:

- `/?mode=synthetic#home` and the existing analysis/discover/explore/research/
  planner views. Per-material values, rankings and synthetic projections are
  unchanged invented fixtures. Research aggregates retain their distinct source.
- `/crystal-preview.html`: unchanged independently attributed COD display
  references, explicitly synthetic property presentation.
- `/research-preview.html`: actual Projects/Comparison components with the
  existing injected memory-only synthetic client. No scientific/project/provider
  service access; a reload resets the synthetic records.

Do not replace an occupied server or another worktree's process. Do not broaden
hosts/origins. `/` remains live by default and reports missing services honestly.
No public endpoint, deployment or Mac worktree change was made for this pass.

## Focused verification, not a repeat scientific audit

- 53 frontend tests passed, zero failed/skipped.
- 29 distinct focused browser cases passed across targeted runs: existing
  landing/search/motion/selection/plot/viewer regressions, both accents and
  appearances, rendered semantic text contrast, 320/390px reflow, project/
  comparison preview isolation, source switching, WebGL failure and reduced
  motion. Three new cases cover the project desk, all preview workspaces at
  320px, and the retry banner with a deliberately aborted registry request.
- The existing screenshot-heavy serif/appearance case exceeded its 30s and 60s
  aggregate deadlines on this software-rendered host. It passed with a bounded
  90s CLI timeout; its source and assertions were not changed. This is not a
  claim of a clean single-run 29-case suite or a production performance measure.
- TypeScript, all three production entries, Prettier and Git whitespace checks
  passed. The existing renderer-size warning remains: 568.31kB minified /
  141.03kB gzip. The frontend SSR tests also emitted the existing HMR-port warning.
- Actual dark/light desktop and narrow preview captures were inspected.
  Chromium used local software WebGL under Xvfb. Browserbase cannot reach the
  loopback-only server; no external endpoint was enabled for a recording.

The private scientific runtime/bundle and genuine project/provider data were
neither requested nor installed. Scientific Python/API/parity/integrity suites
were not rerun; no new inference, external acquisition or research was performed.
Native Safari/mobile GPU, exhaustive accessibility and every genuine live
workspace/state remain Codex validation, not claims of this delivery. Existing
comparison strings, including long raw interval decimals, remain unmodified.

## Codex handoff

Review/merge only with researcher approval. Integrate the five style files
together so shared tokens and component treatments stay coherent. Retain current
functional markup and exact state ownership. Validate the genuine local
workspaces, long source identities, 2–4 material comparisons, provider controls,
project conflicts/recovery and 320px navigation against the private baseline.
Do not acquire/rebuild artifacts or remove scientific text to fit the layout.
No merge, main update, deployment, public preview or further feature work is
authorised by this document.
