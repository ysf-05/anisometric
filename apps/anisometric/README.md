# Anisometric on your computer

Investigate one formula, compare two to four materials or screen a list against a target band gap. Projects and predictions stay on your computer. Optional structure searches contact the Crystallography Open Database (COD). Choose offline lookup to use only local references.

[Research brief](../../output/pdf/Anisometric_Research_Brief.pdf) · [Interface demo](../../README.md#explore-locally) · [Research paper](../../output/pdf/Anisometric_V2_Research_Paper.pdf)

## Run the full application

Live predictions require a trusted local model bundle and its matching application reference. These restricted files are supplied separately. The [launcher](../../scripts/run_anisometric.py) specifies the required locations and verifies both files before starting. If they are missing, use the interface demo.

<details>
<summary>Set up a provisioned checkout</summary>

Use Node.js 24.12 or newer in the 24.x series and Python 3.11. From the repository root, install frontend dependencies with `npm --prefix apps/anisometric ci`. Create `.venv-v2` with `uv venv --python 3.11 .venv-v2 && uv pip sync --python .venv-v2/bin/python requirements.lock inference/local_scientific_api/requirements.lock`. Install the pinned parser into the ignored `.cache/structural-deps` from `inference/local_crystallography/requirements.lock`.

Use free loopback ports. The frontend accepts 4173 or 5173. Pass `--project-store` and `--structure-cache` with private paths outside the repository to isolate a test session. Use `--no-structures` to disable the structural service while retaining the built-in catalogue.

</details>

Run the prerequisite check first, then start the application from the repository root.

```sh
python3 scripts/run_anisometric.py --frontend-port 4173 --api-port 8791 --structural-port 8792 --production --check
python3 scripts/run_anisometric.py --frontend-port 4173 --api-port 8791 --structural-port 8792 --production
```

Open [Anisometric](http://127.0.0.1:4173/). Press Ctrl+C in the terminal to stop the services started by this command.

## Read an estimate

An estimate uses the ratios of elements in a formula. A crystal structure shows one independently sourced example. Changing the structure leaves the prediction unchanged. Phase, pressure, processing, stability and synthesis feasibility require other evidence.

A prediction interval describes coverage across comparable materials. It cannot assign a probability to a single material. For known superconductors, the critical temperature estimate has no calibrated interval.

## Compare and screen

Use **Compare** to see compatible estimates for the same property. Historical results reopen as saved. Predict their formulas again to compare them with new estimates.

In **Discover**, choose a target range and experimental budget. Candidates are ordered by distance from the midpoint, with a reproducible random order for comparison. Discovery mode excludes training and calibration compositions. A shortlist helps plan tests and cannot establish novelty.

## Save your work

Choose **Projects → Create project from session**, then **Save project** after edits. Saves are manual. To retain a selected structure independently of the cache, confirm its original CIF is attached before saving.

Export a project as JSON for a complete backup. Importing creates a separate unverified historical project. A conflicting save preserves your draft. Use **Export current recovery draft** before reopening the latest saved copy. Deleted projects can be restored from the library.

<details>
<summary>How crystal references are selected</summary>

1. Exact composition only. The structural service already admits only exact-composition, non-theoretical, non-duplicate COD entries; the trusted parser rejects disordered/partial-occupancy and unsupported CIFs, and the record's canonical identity must equal the prediction's.
2. An attributed bundled reference for this composition is used first, with no network request.
3. Otherwise cached COD metadata/records are read locally; only if none exist (and offline-only is off) is one bounded COD search made (existing 24-hour metadata cache, 10-second provider pacing, TLS and destinations unchanged).
4. Up to 24 returned records are ranked: measured near room temperature (273–313 K) first, then no reported temperature, then non-ambient; named phase and dated reference preferred; already-verified local records next; lowest COD ID last. At most three new CIFs are downloaded per lookup (five verifications in total). A verified CIF reporting non-ambient temperature or pressure (>1000 kPa) is used only if no ambient candidate verifies, and is labelled.
5. Provider failure ends the lookup with a compact message; no other provider and no substitute structure is used. A local "worker busy" response (for example after rapid formula switching) is waited for, bounded to about 50 seconds, before any provider request.

The policy is a documentation/conditions preference. It does not establish phase stability, accuracy or a link to the measurement behind the predicted value. The chosen record, its reasons and the policy identifier are saved with the session/project; reopening never searches again unless the user asks.

</details>

<details>
<summary>Input, storage and service limits</summary>

- One scientific POST worker; 128 original rows per complete pool. Browser abort does not terminate Python work. Busy/429 and timeout states remain explicit.
- COD sourcing: fixed operator-selected HTTPS host, count first, maximum 512 records/2 MB, then canonical deduplication before the 1–128 composition limit. No bulk CIF acquisition, arbitrary URLs, hidden retries, provider switching or synthetic fallback.
- Suggestions: one whole-species replacement at unchanged stoichiometric ratios, supported main groups 1, 2, 13–17 and frozen tabulated compatibility checks. No charge/stability/synthesis/novelty certification.
- Projects: 16 MB server envelope / 15.5 MB client snapshot; 256 projects including trash; 256 investigations, 64 candidate runs, 32 named lists and 1,024 items/list. Eight fetched exploration populations and 24 network selections are retained as bounded display caches.
- Production source storage retains the latest 256 server-issued populations; saved projects retain their own evidence after eviction. Preparing/removing a source population requires an available retained reference. Standalone structural services without project storage use 16 transient populations with a one-hour TTL.
- Structural cache: 64 records / 64 MiB; only ordered full-occupancy small CIFs in supported formats. Disorder, partial/unknown occupancy, ambiguous/missing cell or symmetry, CIF2/mmCIF, multi-block and excessive-resource inputs fail explicitly. Gemmi expands/wraps supplied geometry; no relaxation or refinement occurs.

</details>

## Check a local installation

Run `npm --prefix apps/anisometric test` and `npm --prefix apps/anisometric run build` from the repository root. Always use separate test storage. Keep local models, source records, projects, predictions and captures outside Git.
