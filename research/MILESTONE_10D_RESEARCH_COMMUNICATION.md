# M10D — Interactive research experience and scientific publication

9 December 2026. Branch `claude/m10d-research-communication`, from the approved Version 2 application `74bdf00`.

**What this is.**
- A rebuilt Research page that tells the investigation as one narrative. Its interactive demonstrations use genuine live Version 2 inference, frozen aggregate evidence and publication-safe aggregates of the training data.
- A 10-page Version 2 paper, a 9-page supplement and an exactly two-page research brief, all generated reproducibly from committed aggregates.
- A consolidated claim-to-evidence inventory.
- Proportionate refinements to the wider application.

**What this is not.**
- No model was refitted or recalibrated, and no prediction changed.
- No new property model, dataset, evaluation criterion or comparative experiment was added.
- Nothing was deployed or merged, and the paper was not submitted.
- Restricted records, predictions and models remain local.

## 1. Concept and narrative

The page continues the homepage's visual language: paper ground, navy ink, Newsreader display type, Geist Mono labels and hairline wireframe geometry. Its signature artifact is a **chemical landscape**. It is a rotatable hairline-wireframe surface built from the real (aggregated) training compositions in the Version 2 display projection. It appears quietly in the opening, as the homepage polyhedra do, and in full in Act 01, where visitors place any formula on it through the live service.

| Section | Claim led with | Live / interactive element |
|---|---|---|
| Opening | "Learning beyond familiar chemistry." Four headline figures with their qualification beside them | Ambient landscape (decorative, aggregate data) |
| 01 Problem | New materials live where data is thin | Landscape explorer: band gaps or superconductors, density or median colouring, live placement of formulas, element-coverage periodic table, distributions and complexity |
| 02 Act I · Representation | Chemistry has to become numbers | Formula → composition → the actual 156-number D2 model input (20 descriptors shown against training 5–95% ranges) → live E1a and Tc predictions; Stage A representation ladders for both properties |
| 03 Act II · Generalisation | A fifth less error, in every test | Stage B explorer: 17 populations, three metrics, seven procedures with repeat ranges; 15 fold–repeat unit strip; method design disclosed on demand |
| 04 Act III · Two properties | Superconductivity learns something else | The same explorer for Tc (Tc ranges and families); high-Tc underprediction; fractions-only parity |
| 05 Act IV · Reliability | Knowing how wrong a prediction might be | **Uncertainty lab**: U4 geometry driven by the real quantiles (slider, 80/90/95%, group switch at 0.1 eV), live interval for any formula, coverage–width map of four procedures across levels and populations. **Screening lab**: frozen retrospective precision by window, budget and procedure, plus a live screen of the visitor's pool drawn against the target window. **Analogue lab**: live substitution constellation with Version 2 predictions and the independently sourced crystal structure of any member, through the existing crystallography pipeline |
| 06 Act V · Laboratory | Test the models yourself | **Prediction laboratory**: live Version 2 beside the preserved Version 1 (≤ 8 formulas, dedicated research route), or a set of up to 64 formulas evaluated against references the visitor supplies (absolute error per row; MAE, RMSE, bias and median absolute error only for two or more rows; in-training rows excluded by default) |
| 07 Conclusions | What the evidence supports | Four contributions; a dedicated "Where it stops" section; documents; open directions; disclosure; the preserved Version 1 study as a labelled archive |

**Evidence kinds are labelled where they appear.** The laboratory opens with a four-way key (live inference · frozen evaluation · your reference · seen in training). Every frozen chart names its stage and population. Stage B is always qualified as pre-registered internal confirmation on previously examined data, describing the evaluated procedures, not the accuracy of the served bundle. Limitations are concentrated in the conclusions, with essential qualifications kept beside the claims they qualify.

## 2. Data used and safeguards

| Source | Use on the page | Safeguard |
|---|---|---|
| Committed aggregate tables (M10B Stage A/B, Tc Stage A/B, M10C receipts) | Results explorers, ladders, coverage map, screening evidence, headline figures | Copied into `apps/anisometric/src/data/researchV2.json`; source hashes in `results/milestone10d/research_aggregates_receipt.json` |
| Local training data (Version 2 support arrays, training identities, labels) | Landscape cells, element coverage, label distributions, complexity, descriptor quantiles | Reduced to aggregates by `scripts/m10d_build_research_aggregates.py`. Every published cell describes at least 5 compositions (443 band-gap and 163 Tc compositions sit in withheld cells). No identity, formula or record is published (tested) |
| Live Version 2 service | Placement, representation, predictions, intervals, relationships, screening | Existing trusted bundle and routes. Two new bounded research routes (below). Requests serialised per tab and started only when a demonstration scrolls into view |
| Preserved Version 1 bundle | Labelled live comparison in the laboratory | Loaded read-only, only if present, for the research route. The ordinary application still refuses Version 1 model versions (tested) |

**Frozen held-out replay.** Record-level held-out predictions are restricted, so replay is implemented honestly through aggregates (explorers, unit strips, coverage map), not by exposing records. The laboratory states this.

**New routes** (`inference/local_scientific_api/server.py`), Version 2 service only:
- `POST /v1/research/representation`: one formula. It returns the exact band-gap D2 input row (deterministic from composition; no labels) with an explicit non-attribution qualification.
- `POST /v1/research/version-comparison`: 1–8 formulas. It returns Version 2 (schema 2.0.0) and, when loaded, Version 1 (schema 1.0.0) predictions, each validated against its own contract, under a contract that states they are trained on different populations.

## 3. Verified headline figures

All match the committed tables (`tests/test_m10d_research.py::test_headline_claims_match_committed_tables`; full bindings in `research/M10D_CLAIM_EVIDENCE_INVENTORY.md`):

- **Data:** 4,604 band-gap records (4,601 compositions, 3,705 systems), and 21,263 Tc measurements (15,164 compositions, 3,365 systems). Together these are 25,867 source records, not deduplicated across datasets.
- **Band gap, Stage B:**
  - overall MAE 0.460 → 0.368 eV (−20.0%; 95% CI of the paired difference [−0.113, −0.071]);
  - fixed window 0.708 → 0.561 eV (−20.8%);
  - oxides 0.836 → 0.623 eV, halides 0.942 → 0.648 eV;
  - 15 of 15 units improve.
- **Band-gap intervals:**
  - mean nominal-90% width 1.971 → 1.512 eV;
  - coverage 90.3% → 90.7%;
  - fixed-window coverage 82.7% → 89.3%.
- **Tc, Stage B:**
  - MAE 12.09 → 10.76 K (−11.1%), measurement-weighted 11.51 → 10.28 K;
  - R² 0.71 → 0.77;
  - 14 of 15 units improve;
  - fractions-only 10.72 K (post hoc difference +0.03 K [−0.58, 0.64]).
- **Local timings (not guarantees):** 117 ms for a new composition, 5 ms repeated, 0.37 s for a 128-row batch, 1.77 s for a 1,000-row in-process batch.

One correction made during this work: "least familiar third" was relabelled **farthest descriptor-distance third** throughout. In this dataset that tertile has *lower* error, because it is rich in reported zeros, so "least familiar" would have misled.

## 4. Documents

Generated by `scripts/m10d_build_figures.py` and `scripts/m10d_build_documents.py`, in the isolated `.cache/paper-venv` (`paper/requirements.lock` plus `paper/requirements-m10d.lock`). Every number comes from `scripts/m10d_evidence.py`.

| Document | Pages | Content |
|---|---|---|
| `output/pdf/Anisometric_V2_Research_Paper.pdf` | 10 | Abstract; introduction; data and estimands; methods (representations, models, grouped evaluation, split-conformal U4 with equations, metrics and inference, serving construction); results (representation, band-gap confirmation, Tc, intervals, screening and analogues, failure modes); discussion; limitations; conclusions; reproducibility; contributions and AI-assistance; 15 references. 7 figures, 4 tables |
| `output/pdf/Anisometric_V2_Supplementary_Information.pdf` | 9 | Tables S1–S9: full band-gap population × procedure MAE, interval coverage and width at all levels, screening, Tc populations, element holdouts, serving configurations, U4 half-widths, latency, the bound claim inventory |
| `output/pdf/Anisometric_Research_Brief.pdf` | **2** | Editorial brief in the Anisometric identity: motivation, three questions, scale, chemical landscape, method, findings, two-property contrast, calibrated uncertainty, representation ladders, the instrument, qualifications |

**Additional verification:**
- **References:** 13 references are generated from the verified bibliography (`research/manuscript/references.bib`); entries absent from it are refused. Two were added after verification against authoritative records: LightGBM (NeurIPS 30, 3146–3154) and XGBoost (KDD 2016, 785–794, doi:10.1145/2939672.2939785).
- **Corrected reference:** a hand-written Chen and Ye (2026) entry had the wrong title and authors. It was replaced by the verified bibliography entry before any document was kept.
- **Fonts:** Newsreader, Geist and Geist Mono (OFL, converted from the application's own font files) and STIX are embedded.
- **Page inspection:** every page was rendered (`.cache/manuscript_v2/`) and inspected. A broken design figure, legend overlaps and brief layout collisions were found and fixed.
- **Receipt:** `results/milestone10d/documents_receipt.json` records page counts, hashes, fonts, figure hashes, references and every bound claim.

The original manuscript, supplement and every historical result are unchanged (git diff against `74bdf00` is empty for all protected paths). The authorship line carries "author metadata subject to researcher confirmation", and the contribution statement describes Codex/ChatGPT (Version 1) and Claude Code (Version 2) assistance without asserting work the researcher did not do.

## 5. Application refinements (proportionate)

- **Evidence links:** "How reliable is this prediction?" in Investigation and the screening evidence in Discover link straight to the matching Research section.
- **Tablet header:** at 761–880 px the app header overflowed on every page (pre-existing). The "Live local" label now collapses to its status dot below 900 px, and header spacing tightens at 761–860 px. No overflow remains at 320–1440 px.
- **Research requests:** Research demonstrations run only when scrolled into view and share the tab's serialised request queue. A visitor leaving Research therefore no longer meets a busy worker in Investigate. Explicit busy errors elsewhere are unchanged (tested).

The landing page, Investigation and Discover are otherwise unchanged.

## 6. Verification

| Check | Result |
|---|---|
| Python full suite | **366 passed**, 2 failed. Both need private legacy files absent from this worktree (`results/audits/rows.csv`, Milestone 5 local pickles), unchanged since M10C.2 |
| M10D tests (`tests/test_m10d_research.py`) | 12 of 12: aggregate suppression; no identities; receipt-bound sources; headline claims; representation route equals the native model input exactly; bounded routes; labelled optional Version 1 comparison; ordinary routes still refuse Version 1; document page counts, hashes and references |
| M10C.2 integration tests | 26 of 26 |
| Frontend unit tests, TypeScript, Prettier, Ruff | 59 of 59; clean; clean; clean |
| Browser suite (running app, Version 2, isolated QA storage) | **111 of 111** (three specs updated because the Version 1 evidence now lives in the labelled archive) |
| Visual QA | 39 captures: Research at desktop, tablet, mobile and dark desktop, act by act; interactions (live 95% interval, live screen, laboratory comparison, keyboard rotation of the landscape, Tc landscape with placed superconductors); preserved home and Discover. No page errors, no scientific HTTP errors, no horizontal overflow |
| Accessibility and motion | Landscape: keyboard rotation (arrow keys), text summary, reduced motion stops rotation, pauses off-screen; decorative copy hidden from assistive technology. Controls are native buttons, selects and inputs with labels; charts have text alternatives |

Screenshots are kept in `results/milestone10d/local/qa/screens/` (ignored, as they contain genuine live predictions).

## 7. Launch

As in M10C.2 (`apps/anisometric/README.md`):

```bash
cd /Users/yusufsami/Pythonprojects/Anisometric-m10b-predictive-science
python3 scripts/run_anisometric.py --frontend-port 4173 --api-port 8791 --structural-port 8792 --production
```

Then open http://127.0.0.1:4173/#research.
- The launcher passes the preserved Version 1 bundle to the research comparison when `artifacts/local/m7-reference-v1` exists; otherwise the laboratory shows Version 2 only and says so.
- Rebuild the documents with the two `m10d_build_*` scripts in `.cache/paper-venv`.
- Rebuild the page aggregates with `scripts/m10d_build_research_aggregates.py` (`.venv-v2`; needs the local bundle).

## 8. Remaining limitations

1. **Stage B scope:** all quantitative evidence is internal confirmation or exploratory development on previously examined data. The served bundle's own accuracy is not separately measured. The page and documents say so where it matters.
2. **No frozen held-out replay:** record-level replay is not offered, because held-out predictions are restricted; aggregates stand in honestly.
3. **No experimental reference values:** the laboratory provides none, because dataset labels are restricted. Visitor-supplied values are labelled unverified, and metrics over them describe only that set.
4. **Landscape:** it is a two-component display projection with light smoothing. It shows familiarity qualitatively; it is not a calibrated domain or confidence measure.
5. **COD retrieval in the analogue lab** depends on the provider (see the M10C.2 latency note); bundled and cached structures always work.
6. **Authorship metadata** and any public use of the documents need researcher confirmation. Upstream data and model redistribution rights remain unresolved.
7. **The 9-page supplement** includes the full claim inventory table, which is long; the Markdown inventory is the primary reference.

**Stop for researcher review.**
