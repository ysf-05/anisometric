# Anisometric — final local integration (M9B)

The authoritative final worktree is `/Users/yusufsami/Pythonprojects/Anisometric-m9b-final-integration`, branch `codex/m9b-final-integration` in the private `ysf-05/anisometric` repository. It integrates functional baseline `f1d80b575df65e44dcfdb32f14b54967e72c749e` and researcher-approved design `50323adb74d4b0b42904e9e905ffec8d359d3b27`. See the [final checkpoint](../../research/MILESTONE_9B_FINAL_INTEGRATION.md) for actual checks, review captures and remaining limits. Prior branches and the deferred M8E research worktree are preserved.

## Exact local launch

**Version 2 (default, M10C.2).** The application serves the trusted M10C.1 Version 2 bundle (band-gap E1a with U4 intervals; conditional Tc LightGBM-D3) from this worktree's ignored prerequisites: `.venv-v2` (exact locks plus `lightgbm==4.7.0`), `.cache/structural-deps` (Gemmi 0.7.5), `apps/anisometric/node_modules`, and the bundle and identity-only application reference under `results/milestone10c/local/`. The launcher verifies them against the committed digests without fitting, rebuilding or acquiring artifacts.

```bash
cd /Users/yusufsami/Pythonprojects/Anisometric-m10b-predictive-science
python3 scripts/run_anisometric.py --frontend-port 4173 --api-port 8791 --structural-port 8792 --production --check
python3 scripts/run_anisometric.py --frontend-port 4173 --api-port 8791 --structural-port 8792 --production
```

Open **http://127.0.0.1:4173/**. Saved Version 1 projects open as labelled historical records and are never recalculated. `--generation v1 --science-root <checkout with .venv and artifacts/local/m7-reference-v1>` serves the preserved Version 1 bundle for historical regression only. Full record: `research/MILESTONE_10C2_VERSION2_INTEGRATION.md`.

The frontend port must be one of the two allowlisted loopback origins (4173 or 5173). Ports must be free; no existing process is reclaimed. Ctrl-C stops only owned children. Neither API enables a public host.

Project storage defaults to `~/.local/share/anisometric/projects-v1/projects.sqlite`; the bounded independent structural cache defaults to `~/.cache/anisometric/structures-v1`. `--project-store` selects a private SQLite file outside the checkout and passes it to both APIs. `--structure-cache` selects a separate private cache directory. **Never run regression tests against researcher storage.** M10C.2 QA used `~/.local/share/anisometric/m10c2-qa/projects.sqlite` and `~/.cache/anisometric/m10c2-qa`.

For a new checkout, install frontend dependencies with `npm --prefix apps/anisometric ci`; create `.venv-v2` with `uv venv --python 3.11 .venv-v2 && uv pip sync --python .venv-v2/bin/python requirements.lock inference/local_scientific_api/requirements.lock`; install the pinned parser into the ignored `.cache/structural-deps` from `inference/local_crystallography/requirements.lock`. Supply the restricted bundle and reference explicitly; never regenerate research to satisfy a missing-file error. `--no-structures` is an explicit scientific-only mode, with unavailable dynamic tools and the retained offline catalogue.

`--production` builds only local frontend assets with the selected API ports, then serves Vite preview at the same allowlisted loopback origin. No scientific artifact is rebuilt. Check-only mode never builds or starts servers. Local production-build review is distinct from public hosting, which remains outside this delivery.

## Functionality inventory

| Workspace | Finished behaviour |
| --- | --- |
| Home | Formula autocomplete from a local hand-curated catalogue of familiar compounds (keyboard/ARIA combobox; no benchmark labels or membership; no keystroke leaves the browser), arbitrary formula entry, and three live starting journeys: investigate ZnO, compare GaAs/GaN, screen candidates for a 1.1–1.8 eV target. |
| Investigate | Material header (formula, verified catalogue name, plain benchmark-status chip with exact definition on demand); predicted value, nominal-90% interval chart, model spread (ensemble SD), typical error near this value (OOF error scale) with on-demand definitions; contextual historical reliability line (operational 0.8–2.5 eV regime when applicable); explicit disagreement notice when the related-material adjustment differs by ≥0.1 eV; composition bar, chemical analogues, next steps; full technical/provenance detail in disclosures (or expanded by the Personalise detail setting). |
| Independent crystallography | Automatic lookup starts in parallel with the prediction: bundled attributed references first, then local cache, then bounded COD search and verification through the unchanged trusted pipeline, using the deterministic `anisometric-structure-selection-v1` policy (see below). Compact progress/unavailable states, "Why this structure?", ranked alternatives, polymorph switching, local CIF import/export and provenance. Offline-only preference; saved selections reopen exactly with no automatic fetch. A structural selection never changes the composition estimate. | Element colours: Jmol convention for 109 elements (pymatgen data), approved tones kept, deterministic distinctness guard; renderer, legend and site inspector share one palette.
| Discover | Four stages: objective (property, target range with examples, budget), materials (typed/CSV input plus COD metadata, heuristic hypothetical suggestions and verified cached CIF compositions), screen (complete-pool frozen inference, benchmark-identity eligibility, explicit research mode, strategy comparison), compare and shortlist (ranked order, budget, exports, saved runs). Tc remains manual conditional regression only. |
| Explore | Supplied live chemical-space projection, periodic summary and compositional analogue network; original row selection, display filters, pan/zoom/colour, fixed-anchor context and explicit transfer to Discover. Display filters never change the screening pool. |
| Shortlists | Named lists, selection notes, source sightings, saved investigations/runs, reopen without recalculation and historical Python-safe CSV/provenance exports. |
| Compare | "Compare materials" opens Compare with the current investigation selected; "Add a material" predicts another formula live (autocomplete; invalid, duplicate, equivalent-composition and mixed-model inputs refused; saved results never recalculated). Two to four compatible saved investigations/shortlist items on a shared-axis interval chart, essential evidence rows and a technical comparison disclosure (identities, fractions, structural conditions/checksums, model/serving artifacts, limitations). No winner score; mixed properties/versions are blocked. Guided GaAs/GaN start when empty. |
| Projects | Explicit create/save/rename/open; research notes; retained source populations, selected CIF attachments and fetched exploration packets; saved JSON/summary, browser-only recovery draft, bounded unverified import, recoverable delete/restore and conflict handling. |
| Research | Source-bound aggregate findings including primary nulls, operational subgroup accuracy/coverage, limitations and local manuscript/SI PDF access. |
| Appearance / accessibility | Approved serif/Geist visual system, light/dark and blue/purple choices, keyboard controls, visible focus, reduced motion and bounded mobile scientific tables/plots. |

## Automatic structure selection (M9C)

When a formula is submitted, structure lookup runs alongside — never ahead of — the prediction. Policy `anisometric-structure-selection-v1`, implemented only in the frontend orchestration over the existing structural API:

1. Exact composition only. The structural service already admits only exact-composition, non-theoretical, non-duplicate COD entries; the trusted parser rejects disordered/partial-occupancy and unsupported CIFs, and the record's canonical identity must equal the prediction's.
2. An attributed bundled reference for this composition is used first, with no network request.
3. Otherwise cached COD metadata/records are read locally; only if none exist (and offline-only is off) is one bounded COD search made (existing 24-hour metadata cache, 10-second provider pacing, TLS and destinations unchanged).
4. Up to 24 returned records are ranked: measured near room temperature (273–313 K) first, then no reported temperature, then non-ambient; named phase and dated reference preferred; already-verified local records next; lowest COD ID last. At most three new CIFs are downloaded per lookup (five verifications in total). A verified CIF reporting non-ambient temperature or pressure (>1000 kPa) is used only if no ambient candidate verifies, and is labelled.
5. Provider failure ends the lookup with a compact message; no other provider and no substitute structure is used. A local "worker busy" response (for example after rapid formula switching) is waited for, bounded to about 50 seconds, before any provider request.

The policy is a documentation/conditions preference. It does not establish phase stability, accuracy or a link to the measurement behind the predicted value. The chosen record, its reasons and the policy identifier are saved with the session/project; reopening never searches again unless the user asks.

## Saving, backups and recovery

Investigate or prepare/screen first. Capture investigations or candidate runs that must remain distinct; use **Projects → Create project from session**, then **Save project** after changes. Saves are manual. Opening a project restores historical outputs without new prediction or provider refresh. A selected CIF becomes cache-independent only after its status confirms original bytes attached and the project is saved.

Export saved project JSON for the complete versioned snapshot: ordered inputs, source/eligibility packets, configurations, numerical responses, selected structures/CIF bytes, model/artifact identities, notes, runs and lists. Import creates a separate **unverified historical** project; it does not overwrite another, load models, fetch sources or authenticate measurements. Checksums detect drift, not authenticity. **Export current recovery draft** works in the browser even when project storage is unavailable. Export before changing organisation or reaching a bound. Saved CSV uses unchanged Python serialization with `snapshot_status=historical_snapshot_not_reverified`; legacy scientific CSV remains byte-exact.

A conflicting save preserves the losing draft and existing committed project. Reopen the latest saved state deliberately, retaining a recovery export first if needed. Deletion is recoverable through the project library. Provider failures do not invalidate saved numerical output or attached CIF bytes. New inference/source refresh is always explicit.

## Workload and service bounds

- One scientific POST worker; 128 original rows per complete pool. Browser abort does not terminate Python work. Busy/429 and timeout states remain explicit.
- COD sourcing: fixed operator-selected HTTPS host, count first, maximum 512 records/2 MB, then canonical deduplication before the 1–128 composition limit. No bulk CIF acquisition, arbitrary URLs, hidden retries, provider switching or synthetic fallback.
- Suggestions: one whole-species replacement at unchanged stoichiometric ratios, supported main groups 1, 2, 13–17 and frozen tabulated compatibility checks. No charge/stability/synthesis/novelty certification.
- Projects: 16 MB server envelope / 15.5 MB client snapshot; 256 projects including trash; 256 investigations, 64 candidate runs, 32 named lists and 1,024 items/list. Eight fetched exploration populations and 24 network selections are retained as bounded display caches.
- Production source storage retains the latest 256 server-issued populations; saved projects retain their own evidence after eviction. Preparing/removing a source population requires an available retained reference. Standalone structural services without project storage use 16 transient populations with a one-hour TTL.
- Structural cache: 64 records / 64 MiB; only ordered full-occupancy small CIFs in supported formats. Disorder, partial/unknown occupancy, ambiguous/missing cell or symmetry, CIF2/mmCIF, multi-block and excessive-resource inputs fail explicitly. Gemmi expands/wraps supplied geometry; no relaxation or refinement occurs.

## Scientific and release limits

Composition-only estimates cannot establish phase, oxidation state, structure-specific properties, stability or synthesis feasibility. Overall historical band-gap MAE **0.4757 eV** differs from operational base-predicted inclusive **0.8–2.5 eV MAE 0.7155 eV** (same-population fractions baseline **0.7075 eV**). Nominal-90% historical interval coverage is **90.66% overall**, **83.96% operationally**. Source-bound sample sizes/widths and chemistry-shift caveats remain in the application. These descriptive results imply no individual coverage/probability or new-pool accuracy guarantee. Corrected/ensemble points do not inherit a base interval.

Ensemble SD is variability; predicted-error scale is a model estimate. Classifier/ranking scores are not individual success probabilities. Default discovery excludes available benchmark-known identities; absence from references is not novelty, temporal independence or experimental validity. Metadata, independently parsed CIFs, user inputs and hypothetical compositions remain distinct source kinds. Structural conditions and provenance are independent display evidence, with no asserted linkage to a training measurement.

Tc is conditional regression within known-superconductor sampling: it cannot detect superconductivity and has no calibrated intervals, analogue correction or discovery ranking. Independent external predictive validation remains absent. The AI-assisted study is not presented as peer-reviewed or prospectively validated discovery.

The earlier COD candidate-source SSL failure was not reproduced in the final bounded recheck: 21 metadata records yielded three canonical compositions. A separate search retrieved 18 structural matches and one independently parsed CIF. This demonstrates availability at verification time, not a provider uptime guarantee. Failures stay visible, with no TLS weakening or substitute source. The original lazy Three.js chunk warning remains; no renderer replacement is justified by the verified interactions. Native Safari/mobile GPU, other platforms/browsers, exhaustive accessibility/security, cloud/multiuser operation and absolute latency are unverified. Restricted datasets/models/derived records and exports have no general redistribution clearance. No public deployment, main merge or historical PR closure is authorised.

## Regression and review

Use isolated QA storage and wait for the launcher/Vite ready message. Private raw logs, genuine outputs and actual captures are excluded under `results/milestone9b/local/` (some legacy scripts require their existing ignored output directories).

```bash
make test
make lint
npm --prefix apps/anisometric test
VITE_SCIENTIFIC_API_PORT=8781 VITE_STRUCTURE_API_PORT=8782 npm --prefix apps/anisometric run build
npm --prefix apps/anisometric run format:check
ANISOMETRIC_REQUIRE_RUNNING=1 ANISOMETRIC_BASE_URL=http://127.0.0.1:5173 \
 VITE_SCIENTIFIC_API_PORT=8781 VITE_STRUCTURE_API_PORT=8782 \
 ANISOMETRIC_RESULTS_DIR="$PWD/results/milestone9b/local/browser-acceptance" \
 npm --prefix apps/anisometric run test:browser
.venv/bin/python scripts/verify_milestone9b_integrity.py --output results/milestone9b/integrity.json
```

Scientific prerequisites are already installed in this worktree. Legacy Python regressions include temporary synthetic/smoke fits and reconstruction assertions; writable historical prerequisites are private copies, never shared links. They do not refit the serving bundle or run new research evaluation. Run scientific parity after browser tests, sequentially against the single worker. The checkpoint records exact parity commands/results and real-provider checks separately from deterministic provider regressions.

Explicit previews remain at `/?mode=synthetic`, `/crystal-preview.html` and `/research-preview.html`. They are developer surfaces with invented property/project fixtures, never a live recovery path. The [approved visual handoff](FINAL_VISUAL_HANDOFF.md), [functional inventory/handoff](REPLIT_FINAL_FUNCTIONAL_HANDOFF.md) and [design system](DESIGN_SYSTEM.md) retain ownership and presentation context. Stop for final researcher approval after M9B; no next feature milestone is initiated.
