# Milestone 7 checkpoint — scientific paper and local inference foundation

29 November 2026. Completed work and actual validation are recorded below. No production frontend/API or public release.

## 1. Scientific manuscript status

Critically revised and typeset for undergraduate research-portfolio/preprint-style independent review: **4,085 source words**, excluding generated references; **13 main-paper pages**, **23 supplementary pages**. The five-objective narrative distinguishes property accuracy, chemical generalisation, error ranking, interval coverage and candidate selection. Principal investigations/results are unchanged. Neutral author metadata awaits researcher confirmation; no supervisor/affiliation/submission/acceptance is invented. Substantial AI assistance is disclosed. Private Git delivery is reported separately after remote verification.

## 2. Final title and abstract

**Learning Beyond Familiar Chemistry: Generalisation, Chemical Analogy and Predictive Reliability in Materials Informatics**

Composition-based models can estimate materials properties while failing to support reliable decisions. We distinguish property accuracy, chemical generalisation, error ranking, interval calibration and candidate-selection utility using a reported experimental band-gap benchmark and a focused superconducting critical-temperature replication. On 921 held-out band-gap compositions from 740 unseen chemical systems, Magpie-safe XGBoost achieved mean absolute error (MAE) 0.4757 eV, a 21.78% reduction relative to elemental fractions. Training-only chemical-analogue residual correction reduced eligible MAE from 0.4876 to 0.4221 eV; sparse eligibility limited the full-population improvement to 3.03%. Ensemble dispersion did not outperform predicted gap at the primary full-pool selective endpoint, although prespecified conditional comparisons favoured it. Retrospective primary-window screening returned 18 hits in twenty selections, versus 13 for midpoint ranking and 17 for direct classification. Standard nominal-90% intervals covered 90.66% with 2.0782 eV mean width and lower operational coverage. On 3,033 unseen-system Tc compositions, the descriptor advantage did not reproduce. The primary ensemble-minus-OOF-error-scale half-retention difference was +0.1056 K (conditional interval -0.2355 to 0.6407 K); within-bin comparisons were favourable. Negative global distance-error associations persisted without exact-zero temperatures. These results support conditional, objective-specific usefulness of chemical analogy and ensemble diagnostics, rather than universal representation superiority or uncertainty-guided discovery. Methods are established; the contribution is controlled empirical extension and cross-property methodological replication.

## 3. Main-paper structure

Abstract; introduction/questions; related work; provenance/estimands; representations/design; accuracy/generalisation; analogy; reliability/target mixture; conformal; retrospective prioritisation; cross-property replication; discussion/chemical interpretation; limitations; conclusions; data/code availability; contributions/AI disclosure; verified references. Approximately 4,000 words were sufficient without padding. Chemical interpretation remains distinct from physical mechanisms unsupported by the data.

## 4. Main and supplementary figures

- Figure 1: `figure_01_chemical_generalisation` (historical family G), vector PDF/SVG and 300-dpi PNG; exact sources in `research/manuscript/figure_sources.json`.
- Figure 2: `figure_02_chemical_analogy` (historical family S), vector PDF/SVG and 300-dpi PNG; exact sources in `research/manuscript/figure_sources.json`.
- Figure 3: `figure_03_conditional_selection` (historical family U), vector PDF/SVG and 300-dpi PNG; exact sources in `research/manuscript/figure_sources.json`.
- Figure 4: `figure_04_conformal_coverage` (historical family V), vector PDF/SVG and 300-dpi PNG; exact sources in `research/manuscript/figure_sources.json`.
- Figure 5: `figure_05_experimental_prioritisation` (historical family W), vector PDF/SVG and 300-dpi PNG; exact sources in `research/manuscript/figure_sources.json`.
- Figure 6: `figure_06_cross_property_accuracy` (historical family Z), vector PDF/SVG and 300-dpi PNG; exact sources in `research/manuscript/figure_sources.json`.
- Figure 7: `figure_07_cross_property_reliability` (historical family AA), vector PDF/SVG and 300-dpi PNG; exact sources in `research/manuscript/figure_sources.json`.
- Figure 8: `figure_08_primary_and_conditional_selection` (historical family AB), vector PDF/SVG and 300-dpi PNG; exact sources in `research/manuscript/figure_sources.json`.

All are manuscript-sized redraws of saved aggregates, with negative findings retained. Historical figures remain byte-identical. Supplementary methods/table views point to full original aggregate tables and historical figure families; no restricted per-record plot was shared.

## 5. Scientific claim audit

`research/SCIENTIFIC_CLAIM_AUDIT.md` reviews central empirical, methodological, chemical and originality claims with sources, populations, primary/secondary status and qualifications. `claim_values.json` binds 94 used manuscript result tokens to saved aggregate selections/derivations (95 available values). No scientific outcome evaluation is repeated. Primary ensemble contrasts remain inconclusive; conditional findings never replace them; sparse analogy gains, harms, classifier competitiveness and adaptive rejection remain explicit.

## 6. Literature corrections and access

The bibliography copy retains existing verified records. Current publisher-deposited metadata lookup confirms **12 titles**; **7 current requests were rate-limited (HTTP429)** and retain prior verified metadata, with no invented fresh access. The proceedings source has official metadata rather than a fabricated DOI. `research/manuscript/literature_audit.json` records exact statuses. Important author/publisher pages were rechecked; full-text availability and inspected sections are separated from abstract/indexed snippets and metadata.

Closely overlapping Chen–Ye work remains acknowledged. Ramakrishnan provides general correction precedent, not validation of this exact experimental analogue method. ACS indexed SI distinguishes experimental gaps and calculated zero-gap information; curated per-zero origin remains unresolved. The manuscript therefore strengthens reported-label language. Same-group relationships and descriptor ablations do not establish structures or mechanisms. No new-reference novelty claim or additional dataset acquisition.

## 7. Compiled PDF and editable source paths

Main source: `research/manuscript/main.template.md` and generated `main.md`, bibliography `references.bib`; reproducible compiler `scripts/compile_manuscript.py`; canonical output `output/pdf/BandGapAtlas_Research_Paper.pdf` and byte-identical `research/manuscript/BandGapAtlas_Research_Paper.pdf`. `make paper-setup; make manuscript` uses an isolated locked ReportLab/pypdf/PyMuPDF toolchain, embedded STIX fonts and native vector overlays. Every final page was rendered/visually inspected; text bounds, glyphs, links and figures checked. Repeat compilation is byte-identical on this environment.

## 8. Supplementary information

`research/manuscript/supplementary.md`, `supplementary_tables.json`, `table_source_manifest.json`; output `output/pdf/BandGapAtlas_Supplementary_Information.pdf` and byte-identical suggested-path copy under manuscript source. Ten methodological sections and **19 complete relevant aggregate-table views / 707 rows** cover baselines/ablations/familiarity/elements/Ridge, analogy/graphs, reliability/retention, all windows/budgets, conformal and Tc estimands/controls. Full original machine-readable CSV columns/subgroups remain linked and hashed. No raw records or fitted artifacts enter the PDF delivery.

## 9. Inference architecture

Standalone namespace `inference/bandgap_engine`, outside frozen scientific directories. Modules: artifacts, schemas/errors, formulas/features, engine, support/analogues, ranking/comparison, visualisation, CSV, typed service, explicit fixtures and CLI. `ScientificService` is the application boundary; transport/frontend remain absent. Normal requests import no experiment runners, fit nothing, deserialize no pickle and read no protected raw/evaluation CSV. Metadata/numerical outputs are independent of layout, colours or chart libraries.

## 10. Versioned property registry

`inference/property_registry.json` and `engine.registry()` describe `experimental_bandgap_eV` / `bandgap-m5-system-v1` and `critical_temperature_K` / `tc-m6-system-v1`. Entries bind units/estimands, source/licence/attribution/raw/research/serving hashes, model version/native hashes, feature names/order/table signature, preprocessing, ensemble, calibration compatibility, training-reference identity, windows/capabilities, required warnings and runtime. There are two genuinely trained properties, not placeholder frontend labels.

## 11. Supported scientific capabilities

Band gaps: frozen base, twelve members/mean/sample SD, strict alpha=0.5 grouped-OOF residual assistance and pure copying/fallback, fraction/robust distances, OOF predicted-gap error scale, compatible standard 80/90/95% base intervals, explicitly secondary adaptive diagnostic, three trained-window classifiers and six ranking controls. Tc: frozen median-temperature base/member diagnostics, own distances/error scale. Both: genuine formula/batch input, cohort/support flags, query-only display PCA, periodic metadata, safe explicit exports and actual aggregate research evidence.

## 12. Unsupported capabilities

No superconductivity detector, high-Tc discovery ranker, Tc conformal interval/analogue correction/classifier, arbitrary-window calibrated classifier, corrected/ensemble-point inherited interval, individual success probability, structure/phase/stability/synthesis/toxicity/transport/device prediction, prospective discovery claim or new-pool precision guarantee. No API/frontend/cloud/account/candidate catalogue or final application aesthetic. Unsupported requested outputs return null/reasons or appropriate structured request errors, never manufactured zero values.

## 13. Local artifact packaging

**29 existing models** exported to native UBJ plus two numerical reference archives, calibration/error metadata and bound research evidence. Total local bundle **52,656,138 bytes**, excluding Python/native environment. Manifest SHA `4555d86e8366a14b826956133f400b90da9452f5057ecc9bb9e01b356cc40f25`. Serving and research hashes are distinct. Predictor weights/parameters are not refitted. Per-model imputation statistics/indicators are preserved; distance-transform materialisation matches saved state exactly. Bundles/references remain under ignored `artifacts/local/m7-reference-v1`; original pickles remain unchanged. Offline export alone reads trusted hash-verified pickles; requests never do. Repeated export verifies existing destination files rather than overwriting a changed bundle.

## 14. New-formula inference

Real supplied examples include ZnO, ZnS, CdSe, GaAs, TiO2, In2O3, MgB2 and cuprates; outputs are actual native-model calculations, not lookups or predetermined values. Integer/fractional/doped/nonstoichiometric and supported nested formulas are tested. Unknown elements/syntax, zero/negative coefficients, variables, excessive length/nesting and legacy tiny-precision loss produce structured errors. Exact identity and floating descriptor resolution are distinct; existing historical IDs remain unchanged. Equivalent formula multiples agree and retain original row mappings.

## 15. Chemical analogue inference

Dynamic signature matching supports queries absent from original dataset pair tables. Preserve one-element same-group non-f-block equal-fraction relationships; choose lowest robust RMS, then fraction L1, then canonical identity. Use frozen training-only grouped-OOF residuals and alpha=0.5. Missing anchor gives unchanged base. Known-training queries disable correction explicitly and never use a self residual. Eligible count, selected identity, replaced/replacement elements, preserved fractions, distances and signed/applied correction contribution are returned. Measurement-derived pure-copy outputs are restricted local use; no structural/mechanistic equivalence is implied.

## 16. Uncertainty and calibration compatibility

Sample SD uses exactly twelve nonnegative member outputs and ddof=1; ensemble mean remains a separate point. Frozen predicted-property error scales use training OOF bins only. Standard and secondary-adaptive 80/90/95% intervals remain attached to the compatible base model with lower clipping. Adaptive rejection is retained. Tc has no interval. Registry/response fields prevent interpreting SD/scales/classifier scores/nominal levels as calibrated individual success probabilities.

## 17. Candidate screening and ranking

Six genuine band-gap controls: midpoint, strict-corrected, pure strict, trained-window classifier, abs(base-midpoint)+2×rawSD, seeded random. Exact canonical ties/random seed and complete orders are preserved. Original inclusive windows 0.8–2.5/1–2/0.5–3 eV retain classifier compatibility; arbitrary point/penalty/random ranges are exploratory. Complete score decomposition/ranks/flags, requested/achieved unique budget, errors/mappings, pool hash, overlap and diversity are returned. Identical valid pools are compared; no outcome-based removals or new diversity score is introduced. No Tc discovery ranking.

## 18. Batch management and safe exports

Lists and bounded CSV preserve IDs, row errors and original-to-canonical mappings. Equivalent candidates count once per budget; invalid/unfeaturisable inputs remain explicit. CSV schema is formula plus optional user_id, with malformed/duplicate/extra fields rejected. Spreadsheet-active text is escaped while genuine numeric fields remain numerical. Candidate state is transient unless explicitly exported. Local bounds are 1,000 rows, 2,000 formula characters, nesting 20, IDs 128 characters and 2 MB CSV. These are local engine bounds, not production web-security certification.

## 19. Visualisation-ready scientific interfaces

Layout-free predictions/compatible intervals/members, target/ranking components, selected states, list overlap/diversity, periodic metadata, substitution graphs and display projection coordinates are available. Aggregate research evidence is generated from actual saved tables with source hashes/population/status, served through an allowlisted section API. Frontend developers do not manually duplicate numerical findings or scientific calculations. Optional expensive diagnostics can be requested progressively; no graph/chart layout or styling is fixed.

## 20. Chemical-space projection

A separate display-only 2-D PCA is fitted to authorised unique training descriptors after the fixed robust transform, with deterministic component signs and saved mean/components/variance ratios. Query projection never refits and never reads targets. Projection is not an applicability metric, calibrated confidence or predictor/ranking input. The frontend may show only user-supplied candidates; restricted training populations are not automatically exposed. Selection flags can be joined by canonical identity from ranking outputs.

## 21. Periodic-table metadata

Pinned Pymatgen Element metadata supplies all 118 element identities/atomic numbers/groups/periods/blocks. Responses include property/version-bound training availability/counts and candidate membership/fractions/frequencies. These are counts, not invented importance scores. Candidate response/property compatibility is checked, and source/provenance remain explicit.

## 22. Chemical network structures

Nodes identify query/training-analogue roles and formulas; edges carry same-group substitution elements, preserved stoichiometry, distances and selected status. Parent prediction provenance/correction metadata binds the graph. There is no forced layout or structure/phase/oxidation/mechanistic claim. Direct measured-anchor lookup is not a public API; authorised local measurement-derived controls remain restricted.

## 23. Versioned application schemas

**32 definitions** in `inference/schemas/v1.0.0.json`, matching `v1.0.0.d.ts` and typed Python request services. Cover registry, single/batch requests/responses, ranking/comparison, graphs, projection, periodic metadata, research evidence, warning/error/provenance and exports. Required/nullable/unavailable fields are property specific. Draft2020-12 validation passes all synthetic payloads, seven genuine response kinds, requests and saved evidence. Model files/internal filesystem paths are not user request fields or response artifacts.

## 24. Development fixtures

**19 explicitly synthetic, deterministic schema-compatible envelopes** under `inference/fixtures/v1/`. Cover successful predictions, conditional Tc, analogue/fallback, known/unseen flags, unsupported outputs/windows, invalid/mixed batches, ranks/comparisons, PCA/periodic/graph and empty/error states. They identify invented numbers as `synthetic_fixture` and never scientific evidence. Explicit fixture loading is separate; no live prediction/transport path silently falls back to it.

## 25. Genuine demonstration outputs

`make inference-demo` writes actual model JSON/CSV under ignored `results/milestone7/local/demo/`, with a public hash-only receipt. Demonstrates individual/new-to-dataset/analogue/no-analogue/known-training/invalid/mixed queries, conditional Tc, equivalent identity, deduplicated shortlist, comparison, CSV, projection and graph. GaAs's actual correction is retained even though its anchor illustrates source-label limitations; no favourable prediction is manufactured. `research/INFERENCE_DEMO.md` has exact CLI/Python commands. Synthetic fixtures and genuine derivatives are not mixed.

## 26. Frozen scientific reference parity

Full populations: **921 band-gap and 3,033 Tc compositions**. Base, twelve members, SD, error scales and distances match exactly. Strict anchors/counts, all six supported complete ranks across three windows and K10/20/50 identities match exactly. Standard and secondary-adaptive intervals at all levels reproduce within floating round-off. Single/batch representatives agree. Native classifier outputs equal original trusted pipelines exactly. Raw/evaluation CSV/target loaders, pickle loads and estimator fits are blocked during inference. No protected outcome labels are parsed or scientific endpoints re-evaluated.

## 27. Numerical discrepancies and corrective actions

Strict correction maximum difference 8.88e-16 eV; interval difference at most 2.22e-16 eV. Historical float32 classifier CSV formatting differs by <3e-8; value tolerance is 1e-7 only for those decimals, with exact native-score and rank/identity checks. Other parity uses rtol/atol 1e-12. No material discrepancy or disabled required capability remains.

Initial package construction used a test-only identity view for training and failed on an empty transform before enabling a bundle; corrected to metadata-only source columns. An SI column name mismatch stopped compilation and was corrected. Final visual checks corrected clipped labels, reference splitting and table page-break whitespace/orphans. CSV malformed-header handling and startup feature/allowlist checks were tested. The final acceptance harness initially referenced the payload mode at envelope level; corrected to the explicit fixture_mode envelope field, then the entire acceptance command passed. Original research outputs/models/guards were never changed to obtain passing parity; no predictor was refitted.

## 28. Actual runtime and memory benchmarks

| Property | n | Warm default median / s | Peak process RSS / MiB |
| --- | --- | --- | --- |
| experimental_bandgap_eV | 1 | 0.0500 | 260.6 |
| experimental_bandgap_eV | 10 | 0.0641 | 260.6 |
| experimental_bandgap_eV | 100 | 0.1941 | 260.6 |
| experimental_bandgap_eV | 1000 | 1.2155 | 260.6 |
| critical_temperature_K | 1 | 0.0379 | 260.6 |
| critical_temperature_K | 10 | 0.0484 | 260.6 |
| critical_temperature_K | 100 | 0.2151 | 260.6 |
| critical_temperature_K | 1000 | 1.5927 | 260.6 |

Apple M2, macOS-26.5-arm64-arm-64bit, Python 3.11.17. Three fresh-process median wall startup **2.0386 s**; constructor-only median **0.3066 s**. Three warm repeats per stage measure parse/features/base/ensemble/support+analogue/projection/ranking/CSV separately; timings are not additive. Peak RSS is process-lifetime, not incremental allocation. Existing label-free compositions supply benchmark inputs; no external candidate generation or outcome scoring. Limits are local evidence, not HTTP/concurrency/capacity guarantees. No persistent prediction cache. Recommend honest loading states and progressive optional diagnostics in M8.

## 29. Security and request isolation

Independently trusted manifest digest, native/JSON/NPZ allowlist and checksums, exact runtime/feature startup compatibility, bounded inputs and no request-controlled model paths. No untrusted pickle, execution of user strings, fitting, raw target access, automatic storage or historical mutation. Source/model/reference fingerprints survive malformed requests; tampered files and changed saved evidence fail. Safe CSV keeps user text from spreadsheet execution. All synthetic fixture activation is explicit. Tests cover these local properties; production web/API/upload/authentication/privacy security remains future work.

## 30. Automated tests and actual outcomes

**137 passed**, **0 failures**, **0 errors**, **0 skipped**; suite-reported **36.646 s**. All 93 historical cases preserved plus 44 new parameterised cases. Console shows 18 warnings: pinned Matminer future imputation default and missing helium electronegativity; not suppressed. Existing unit tests include small synthetic estimator fits, not research-predictor refits. `tests.json` and archived final JUnit bind actual outcomes. Current lint/dependency checks, live demos, schema validation, full parity and PDF QA are separately verified.

## 31. Historical integrity

Parent `4864c052db897ba8e40fcbef760921b7c6b2951b`; **302 pre-existing scientific paths** match their exact inventory bytes, including frozen source/configuration/protocols/tests/aggregate outputs/checkpoints. Original local model/cache/reference/commitment/outcome hashes are separately checked. Five explicitly updated draft/planning/roadmap documents retain exact M6 snapshots and Git history.

The old M6 verifier discovers checkpoint paths dynamically via Git, so later additions/explicitly updated closed-document paths are not its original scope. M7 does not edit old code/receipts or weaken guards; it validates the original fixed inventories and archived document bytes directly. Historical revisions remain replayable separately. No consumed result is retuned or rewritten.

## 32. Licensing and deployment blockers

Updated `research/RELEASE_READINESS.md` and `notice_audit.json` distinguish code/aggregates, raw records, anchors, reference arrays, fitted models and hosted predictions. UCI CC BY4.0 credit/link/changes retained; upstream band-gap/model/service and SuperCon/source-chain questions remain unresolved. Magpie table-by-table and complete native/binary notice review remain. Exact local LLVM23.1.6 Apache2-with-LLVM-exceptions and STIX OFL notices were located/read/hashed; document-tool licences are isolated from inference. No external contact/public release or restricted serving-bundle upload. These are later public-release blockers, not fabricated M7 clearance.

## 33. Updated platform specification

`research/PLATFORM_SPECIFICATION.md` now describes the implemented engine and typed boundary, supported/unsupported science, data-ready interactions, user-list-first workflows, measured local bounds and future layers. Predict, Discover, Explore, Chemical Space, Experimental Planner and Research are functional modules, not fixed pages. No final navigation/visual styling/API server is implemented. Exact M6 design remains archived.

## 34. Design-led application workflow

M8A: collaborate on creative direction, references, typography/colour, information architecture, interactions and reusable design system, then researcher approval before extensive frontend work. M8B: functional live application and thin transport. M8C: researcher-led use/screenshots, targeted revisions and stable Git checkpoints before redesigns. M8D: advanced scientific interaction, accessibility, responsiveness, motion and measured polish. `DESIGN_SYSTEM_BRIEF.md` lists decisions without selecting tokens, themes or aesthetic.

## 35. Milestone 8 handoff

`research/MILESTONE_8_HANDOFF.md` provides architecture, exact Python/CLI invocation, registry, schemas, capability boundaries, visualisation fields, synthetic/genuine inventories, proposed thin routes, limits/performance, private artifacts, warnings, rights, functional modules, design stages and testing/implementation order. M8 can start with collaborative visual design rather than additional foundational predictive implementation. No public hosting or external candidates automatically follow.

## 36. Researcher learning materials

`research/MILESTONE_7_LEARNING.md` explains the full five-objective narrative, positive/negative protected findings, cross-property scope, formula-to-model path, analogy/uncertainty/screening distinctions and application limits. Includes 30/90-second explanations, detailed technical account, 15 challenging Q&A, main-figure guide and a genuine local walkthrough. It distinguishes researcher decisions/understanding from substantial AI implementation/drafting; no manual mastery or experimental execution is invented.

## 37. Remaining limitations

Composition-only/heterogeneous labels, incomplete phase/pressure/measurement provenance, known-superconductor sampling, one allocation, dependent workflows/sources, sparse analogue harms and conditional fixed-fit intervals remain. Main primary reliability comparisons are inconclusive. Display PCA is not reliability. Legacy new tiny stoichiometries may be explicitly unsupported. Native conversion/parity is verified locally, not full automatic clean-clone or independent-platform reconstruction. Public rights, production web/security/privacy/concurrency and final authorship metadata remain for later review. No required local M7 scientific capability has an unresolved parity failure.

## 38. Recommendation for Milestone 8A and stop

Review the paper/claims, real demo and typed contracts independently. Then begin researcher-led visual concepts and interaction design, preserving scientific values and flexible module composition. Select a concrete creative direction/design system before extensive frontend implementation. Do not acquire another dataset, tune consumed outcomes, add untrained properties, build frontend/public services or fix final aesthetics in M7. Stop after authorised private delivery for independent review.
