# Anisometric reviewer guide

## Research without the private models

From this folder, use Node 24.12 or newer within 24.x and the committed lockfile.

```sh
npm ci
npm run build:research
npm run preview:research
```

Open [the local preview](http://127.0.0.1:4190/). The browser runs the precomputed results locally. Choose **Inspect the evidence** and expand **How was this measured?** to read the population, methods and source table. Expand the file list for the original relative paths and SHA-256 digests. Sections survive reload and browser history. The comparison and uncertainty controls change which evidence is displayed. They never call a model.

The dedicated entry in `research/index.html` outputs only `dist-research/`. Serve its contents as a directory over HTTP, including under a subpath. The existing synthetic design preview remains a separate entry in the full app. See [distribution review](DISTRIBUTION_REVIEW.md) before sharing anything.

## Live Version 2

Use the [application prerequisites](README.md) in a provisioned checkout. Both the restricted model bundle and its application reference must already be present and trusted. From the repository root, choose a free permitted frontend port (4173 or 5173) and unused API ports. For a disposable session on macOS or Linux, use a private directory outside the repository.

```sh
export DYLD_FALLBACK_LIBRARY_PATH="$PWD/.cache/openmp/libomp/23.1.6/lib"
qa=$(mktemp -d)
python3 scripts/run_anisometric.py --production --frontend-port 4173 \
  --api-port 18891 --structural-port 18892 \
  --project-store "$qa/projects.sqlite" --structure-cache "$qa/structures"
```

Open [the application](http://127.0.0.1:4173/) and choose the ZnO tour next to search. The tour uses the verified bundled structure. Normal searches outside it can use the existing structural service. Switch on the offline preference before testing. The solar and comparison examples have temporary workspaces. Exiting returns to your existing session. Make an explicit save in the ordinary workspace to persist personal work.

## Checks

From this folder run `npm test`, `npm run format:check`, `npm run build`, `npm run build:research` and `npm run test:research`. The browser check uses local Chrome, or Playwright Chromium in CI, and serves the built directory under a nested path. CI installs its own browser. The optional independent check `python3 scripts/research_evidence.py` reads committed CSVs only. It checks the reviewed extract and hashes without accessing any original records. Review changes manually before using `--write` and updating the approved digest.

The private browser check needs an isolated V2 service pair on 18891 and 18892 with disposable storage. Use the production command above. If those services are already running in isolation, build with `VITE_SCIENTIFIC_API_PORT=18891 VITE_STRUCTURE_API_PORT=18892 npm run build`. Then run `ANISOMETRIC_ISOLATED_QA=1 node scripts/check-live.mjs`. It routes frontend requests to local production files in a new Chrome context at the permitted loopback origin. It never connects to a pre-existing frontend, blocks project requests, and sets offline structural lookup. Do not point it at personal storage.

For the private Python checks, from a provisioned repository root with the OpenMP path above, run

```sh
PYTHONPATH=.cache/structural-deps:src:secondary:inference .venv-v2/bin/python -m pytest -q -rs \
  tests/test_m10c2_integration.py tests/test_m10d_research.py tests/test_projects.py
```

## Five-minute researcher walkthrough

**0–1 minute · The question.** “Can composition predict the size of a material’s electronic band gap? One electronvolt is a unit of energy. A formula gives us elemental ratios. Two samples can have the same ratios and different phases. The model therefore estimates a reported property from composition, while the crystal is a separately sourced example.” In the live tour change the unit cells and point out that the number stays fixed. Without the service, show the training landscape and explain why proximity in the projection cannot indicate confidence.

**1–2 minutes · The design.** “If a model sees similar compounds on both sides of a split, good performance can be misleading. Here, all compositions with the same set of elements stay together. We compared the refitted Version 1 procedure with E1a on matching splits. Stage A explored descriptors. Stage B tested whole procedures on previously examined data.” Open **Inspect the evidence**. Five folds and three repeats give 15 related comparisons. Avoid implying independent replication.

**2–3 minutes · Reproduce the headline.** Expand **How was this measured?** Find O0 and E1a_mean for the all population in `results/milestone10b/stage_b/point_metrics.csv`. “MAE is the average size of a miss. It fell from 0.460 to 0.368 eV. Dividing the reduction of 0.092 by 0.460 gives about 20%. All 15 comparisons favoured E1a, with different improvements.” The unrounded values and paired bounds are in the source files. Run the Python check above to verify the extract against them. This reproduces the summary calculation only.

**3–4 minutes · The selection question.** Toggle the range comparison. “When the baseline would have selected a material, the errors fell from 0.708 to 0.561 eV. When we choose by reported gaps, they fell from 0.414 to 0.393 eV. That second difference has a paired 95% confidence interval spanning zero. Selecting by a value available before an experiment answers a different question from selecting by the answer.” Keep the fixed band separate from the error axis. The average counts are 610 and 425 per repeat. The paired resampling unit is a chemical system.

**4–5 minutes · What failed.** “Nominal 90% intervals covered 90.7% overall but only 75.5% above 3 eV. That is a repeated-use result. It assigns no probability to an individual prediction. For known superconductors, the selected model had a 10.76 K error versus 12.09 K for the reference. Fractions alone reached 10.72 K. The post hoc comparison leaves no clear advantage over that simple baseline.” End with the limits. Separate external evaluation, final-bundle accuracy and prospective discovery remain open.

## Proposed README links after PR 8

The root README can link to [the reviewer guide](REVIEW_GUIDE.md) using the first path below. The application README can use the second. Both existing files are left to the introduction PR.

```diff
+ [Run the standalone Research preview and follow the evidence](apps/anisometric/REVIEW_GUIDE.md)
+ [Review the precomputed results or start the live tour](REVIEW_GUIDE.md)
```
