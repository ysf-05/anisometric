# Anisometric — final local integration (M9B)

The authoritative final worktree is `/Users/yusufsami/Pythonprojects/Anisometric-m9b-final-integration`, branch `codex/m9b-final-integration` in the private `ysf-05/anisometric` repository. It integrates functional baseline `f1d80b575df65e44dcfdb32f14b54967e72c749e` and researcher-approved design `50323adb74d4b0b42904e9e905ffec8d359d3b27`. See the [final checkpoint](../../research/MILESTONE_9B_FINAL_INTEGRATION.md) for actual checks, review captures and remaining limits. Prior branches and the deferred M8E research worktree are preserved.

## Exact local launch

Installed prerequisites: Node `>=24.12 <25`, npm, the preserved Python 3.11 scientific environment, original trusted M7 native serving bundle and pinned Gemmi 0.7.5 display parser. The final worktree already has local dependencies and ignored links to those trusted prerequisites. A clone alone cannot infer. The launcher checks hashes/runtime without fitting, rebuilding or acquiring artifacts.

```bash
cd /Users/yusufsami/Pythonprojects/Anisometric-m9b-final-integration
python3 scripts/run_anisometric.py \
  --science-root /Users/yusufsami/Pythonprojects/BandGapAtlas \
  --frontend-port 5173 --api-port 8781 --structural-port 8782 --production --check
python3 scripts/run_anisometric.py \
  --science-root /Users/yusufsami/Pythonprojects/BandGapAtlas \
  --frontend-port 5173 --api-port 8781 --structural-port 8782 --production
```

Open **http://127.0.0.1:5173/**. These ports distinguish the final version from an older functional session on 4173/8771/8772. Ports must be free; no existing process is reclaimed. Ctrl-C stops only owned children. The default launcher ports remain 4173/8769/8770; the explicit command above identifies this final version. Both frontend ports are existing allowlisted loopback origins. Neither API enables a public host.

Project storage defaults to `~/.local/share/anisometric/projects-v1/projects.sqlite`; the bounded independent structural cache defaults to `~/.cache/anisometric/structures-v1`. `--project-store` selects a private SQLite file outside the checkout and passes it to both APIs. `--structure-cache` selects a separate private cache directory. **Never run regression tests against researcher storage.** Final QA used `~/.local/share/anisometric/m9b-final-qa/projects.sqlite` and `~/.cache/anisometric/m9b-final-qa`.

For a new checkout, install frontend dependencies with `npm --prefix apps/anisometric ci`. Install the separately pinned parser into the ignored `.cache/structural-deps` using `inference/local_crystallography/requirements.lock` and the trusted scientific Python, without modifying that environment. Supply existing scientific test prerequisites explicitly; never regenerate research to satisfy a missing-file error. `--no-structures` is an explicit scientific-only mode, with unavailable dynamic tools and the retained offline catalogue.

`--production` builds only local frontend assets with the selected API ports, then serves Vite preview at the same allowlisted loopback origin. It avoids development hot reload resetting an unsaved session if the dev connection restarts. No scientific artifact is rebuilt. Without this flag the historical development launcher is unchanged. Check-only mode never builds or starts servers. Local production-build review is distinct from public hosting, which remains outside this delivery.

## Functionality inventory

| Workspace | Finished behaviour |
| --- | --- |
| Home / Investigate | Formula entry and keyboard submit; genuine band-gap or conditional Tc response; original row/user/canonical identity; conventional point and compatible base interval; ensemble variability, error scale, strict analogue context, support, warnings and provenance. |
| Independent crystallography | Five attributed offline references; explicit bounded COD search/record verification; separate selected polymorphs; local CIF import, original-byte export and saved attachments; camera/site/visibility controls, textual metadata and honest WebGL failure. A structural selection never changes the composition estimate. |
| Discover | Manual/CSV populations; COD metadata, heuristic hypothetical suggestions and verified cached CIF compositions; authoritative Python validation/deduplication/removal with all source sightings; complete-pool frozen inference, benchmark-identity review, explicit unrestricted research mode, strategy comparison and safe exports. Tc remains manual conditional regression only. |
| Explore | Supplied live chemical-space projection, periodic summary and compositional analogue network; original row selection, display filters, pan/zoom/colour, fixed-anchor context and explicit transfer to Discover. Display filters never change the screening pool. |
| Shortlists | Named lists, selection notes, source sightings, saved investigations/runs, reopen without recalculation and historical Python-safe CSV/provenance exports. |
| Compare | Two to four compatible saved investigations/shortlist items; conventional point/interval, variability/error scale, fractions, analogue context, independent structural conditions/checksum, model/source identity and limitations. No winner score; mixed properties/versions are blocked. |
| Projects | Explicit create/save/rename/open; research notes; retained source populations, selected CIF attachments and fetched exploration packets; saved JSON/summary, browser-only recovery draft, bounded unverified import, recoverable delete/restore and conflict handling. |
| Research | Source-bound aggregate findings including primary nulls, operational subgroup accuracy/coverage, limitations and local manuscript/SI PDF access. |
| Appearance / accessibility | Approved serif/Geist visual system, light/dark and blue/purple choices, keyboard controls, visible focus, reduced motion and bounded mobile scientific tables/plots. |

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
