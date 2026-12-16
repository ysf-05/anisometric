# D · Anisometric release candidate

**16 December 2026 · Ready for private review. Public release remains on hold.** The CV address still points to a private repository. No public site or remote inference service was launched. No public link has been inserted into the README.

| Review | Outcome |
|---|---|
| A · [Baseline](baseline.md) | Latest main matched `7bf6a2774eb9801c5e7243955639eabaca670f5f`. Genuine Version 2 ran before changes. The branch, original main and a private bundle preserve rollback. |
| B · [Interface](../../apps/anisometric/src) and [editable documents](../../paper/README.md) | The live workspaces, aggregate research entry and publication tools are ready to review. The original PDFs remain authoritative for the previous edition. No revised prose is approved. |
| C · [Permissions](permissions.md) and [hosting](hosting.md) | Static builds verified locally. Deployment configuration is inert. The history, individual outputs, hosted inference and papers require separate decisions. |
| D · [Research overview](../../README.md) | Matched results, evaluation limits, current aggregate screenshots, contribution disclosure and reproduction instructions are visible before technical detail. |

## Suggested review

1. Open the [two-page brief](../../output/pdf/Anisometric_Research_Brief.pdf). In the review site, switch the opening graph to critical temperature. Inspect the fractions-only result and compare it with the selected method.
2. In Landscape, turn the surface with the arrow keys and select an element. Compare its frequency in both studies. Open Intervals and inspect coverage above 3 eV. These interactions use precomputed evidence and work without a scientific service.
3. In the authorised live workspace, investigate a composition. Select an element on the fraction inspector. Check the interval endpoints and inspect the independently sourced structure. Follow a chemical analogue when available. Structure selection has no effect on the composition prediction.
4. Predict a small pool in Discover. Follow a diamond to its source row, inspect the target count before screening and compare it with eligibility and ranking. In Explore, filter by element and inspect linked projections and relationships. A common composition or a short distance provides no guarantee of performance.
5. Compare compatible materials, change the reference for fraction differences and reopen a saved project. Project inventory is local. Public review offers browser-local notes only. The aggregate experience cannot access the operator’s project database.

[Overview capture](../assets/review.png) · [Landscape capture](../assets/atlas.png). Live before/after images and browser traces stay in the separate private QA directory. Do not attach them to public issues.

## Verification record

| Check | Result and limits |
|---|---|
| Scientific continuity | No changes under the original results, PDF, configuration, inference, primary or secondary model trees or figure directory. Both frozen aggregate JSON inputs unchanged. The original held-out selectors and source digests matched. Five CIFs and eight composition/property associations verified. No refit, recalibration, new model or regenerated evaluation. |
| Python 3.11 | With authorised bundles and local application references, **350 passed, 16 skipped**, 48 warnings. Skips comprised eleven input/freeze checks, three Tc input checks, one missing parity table and one feature-cache check. Exact engine/native tests for both properties passed. Clean installation without private artefacts ran **274 passed, 92 skipped**, two warnings. Skipped historical tests are unverified. |
| Frontend | Node 24, clean npm install, **89 passed**, formatting, TypeScript, production and research builds, and Python aggregate extraction check passed. npm reported zero known vulnerabilities at install time. Full build has a large lazy viewer chunk. |
| Browser journeys | **122 passed** in a complete five-minute Chrome run with one worker, no retries and a 60-second ceiling. Genuine local services and disposable storage were used for live journeys. Structural lookup used retained CIFs or deterministic provider fixtures. Synthetic and fault-injection cases were separate. Production example, registry, workspace and research checks also passed. Standard ports were occupied, so QA used an isolated loopback origin on 5273 and matching test configuration. No production CORS expansion. |
| Viewports and resilience | Inspected light/dark captures at 1440, 820 and 390 px. Additional 320 px, keyboard, reduced-motion, formula suggestions, crystal controls, WebGL failure, empty pools, source failures, incompatible models, late responses, reload and project recovery checks ran. A stalled registry read showed connecting, timed out to unavailable, then recovered on retry. Tests cover representative contrast and accessibility behaviour, without full accessibility certification. |
| Anonymous build | Both distributions ran on a nested HTTP path. Clean Chromium, WebKit and Firefox profiles opened the review build at 1440, 820 and 390 px, including direct fragments, refresh, navigation, local notes isolation and PDF checks. An additional storage-denial check passed. The aggregate-only test includes 320 px and zoom checks. No outside API access, keys or private inputs. These are local browser engines, not hosted or physical device trials. |
| Publication | The unedited source rebuilt an 11-page manuscript, two-page brief and eight-page supplement. Text and page renderings matched on all 21 pages. PDF bytes can differ. Word inspection found four tables, two native equations and eight figures in the manuscript plus one table and two figures in the brief. Rendered Word copies were inspected. Pagination may vary in Microsoft Word. A deliberate numerical edit in a temporary copy of each source failed verification. |
| Lint | Changed Python files pass Ruff. The broader scan reports 15 pre-existing findings in untouched files, including import ordering, two unused imports and a zip strictness warning. Historical source hashes were preserved. |
| Delivery | [Local performance measurements, cost comparison and deployment rehearsal](hosting.md). No remote cold-start, load, memory, billing or parity measurement. No claim of external validation or verified public uptime. |

### Laboratory checks

Version comparisons require matching property, row count, original formula, row index and user ID. Both estimates must be finite and error-free for a paired average. The default excludes rows without confirmed absence from both training sets. The explicit inclusion switch changes the population. A single reference shows absolute error. Property and mode changes discard pending responses. Tests cover a lost baseline row, conflicting ID, membership, supplied references and delayed replies. Live paired requests for both properties returned both versions and separate membership indicators. The Tc serving holdout is construction evidence only.

The [reference registry](../../apps/anisometric/src/data/labExamples.ts) keeps citations separate from supplied measurements. The six Tc examples match [Kittel, table 2](https://122.physics.ucdavis.edu/course/cosmology/sites/default/files/files/Superconductivity/Kittel_Ch10_Superconductivity.pdf#page=6). Sample conditions are unspecified there. See Ioffe’s 300 K entries for [GaAs](https://www.ioffe.ru/SVA/NSM/Semicond/GaAs/bandstr.html), [Si](https://www.ioffe.ru/SVA/NSM/Semicond/Si/bandstr.html) and [wurtzite GaN](https://www.ioffe.ru/SVA/NSM/Semicond/GaN/bandstr.html), the [ZnO room temperature review](https://pmc.ncbi.nlm.nih.gov/articles/PMC13656181/), [thin-film CdTe](https://docs.nlr.gov/docs/fy06osti/38954.pdf#page=3) and [bulk MgO optical value](https://pmc.ncbi.nlm.nih.gov/articles/PMC10481257/). References illustrate condition-dependent values. They cannot validate the final serving models.

### Failures and corrections

An early Python run lacked the historical reference. Supplying the authorised reference resolved those failures. The first long browser run passed 116 of 121 with a shorter timeout. Investigation found a reopened project losing its Explore tab, a confusing compatibility alert, obsolete wording checks and a timed-out late-response test. The affected checks passed in a targeted rerun and the subsequent full suite. A Firefox reload focus issue was corrected. The separate development research URL needed an empty PDF manifest and now renders without documents. A clean macOS setup initially rejected the current Homebrew bottle. The installer now retrieves the original digest directly and checks both the archive and runtime. The private live service still rejected three of four simultaneous calls in each measured burst.

## Decisions before publication

1. Review both editable documents, author contributions and publication permissions. Approve final text, figures and specific PDF hashes separately.
2. Confirm which sources, aggregate subsets, reference extracts and images can be released. Decide whether to authorise a clean repository at the existing address with the current repository retained as a private archive. No visibility or repository changes are implied.
3. Approve a specific static release and host only after reviewing the export. Treat model distribution, server use and individual outputs as three separate requests for rights. If remote inference is permitted, approve a bounded staging trial, then require measured parity, privacy, reliability and cost controls before public access.
