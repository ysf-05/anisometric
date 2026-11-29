# BandGapAtlas platform specification

Milestone 6 design, 29 November 2026. **Proposed application; no frontend, API service or deployment has been built.** The scientific reference implementations and their protected results are distinct from a production inference engine. This specification is for M7/M8 review, not evidence that a platform currently operates.

## Purpose and scientific boundary

Help a researcher turn a stated objective and a supplied candidate list into traceable property predictions, chemical-support diagnostics and an experimental shortlist. Support students with explanations of what the model estimates and where evidence ends. Composition alone does not establish crystal structure, stability, synthesis feasibility, toxicity, superconducting behaviour, transport or device suitability.

Band-gap prediction and the three retrospectively evaluated screening windows are the initial reference capabilities. The critical-temperature model is a separately evaluated candidate capability for materials already reasonably situated in the known-superconductor sampling context. Beating a dummy predictor is necessary evidence of utility, not sufficient approval for arbitrary novel-query deployment. Independent review must assess protected error, domains and intended use. Superconductivity detection, superconductivity discovery ranking and calibrated Tc intervals are unsupported.

The starting workflow is:

1. Choose the supported property and explain the research objective.
2. Enter formulas or upload a candidate list.
3. Validate/deduplicate compositions and identify training/evaluated/novel identities.
4. Return real predictions, available uncertainty outputs, chemical support and provenance.
5. Choose a supported ranking rule and budget; compare lists and diversity.
6. Export the selected candidates and the settings needed to reproduce the calculation.

Nothing in this workflow generates arbitrary formulas and presents them as viable compounds. Default candidate sourcing is user-supplied material lists. The application should load validated artifacts and infer without executing any training or experimental evaluation runner.

## A. Individual material prediction

Show canonical composition and parser version, units, conventional prediction and model/dataset version. For band gaps, optionally show the frozen strict correction and its contribution, eligible training analogue, ensemble SD, standard base-model interval, fraction/descriptor distances and meaningful domain warnings. Display **base interval** beside **base point**; do not relocate its endpoints around the corrected point. Show “unavailable” for unsupported uncertainty outputs rather than manufacturing them.

For Tc, label the estimand “median reported critical temperature in a known-superconductor dataset.” Report Kelvin, single-model prediction, optional ensemble mean as a different point method, ensemble SD and OOF-predicted error scale as separate diagnostic quantities. No interval or probability of superconductivity is available. Missing metadata and the inability to establish superconducting behaviour should be visible before interpreting a novel query.

Known training compositions must be clearly marked. Their reported measurements are a separate lookup, where rights permit, and their model prediction is in-sample. Previously held-out/evaluated compositions must also be identified; their individual display is subject to data rights. “Novel in this dataset” does not mean newly discovered in the literature. Do not silently use a composition as its own measured/residual analogue.

## B. Candidate ranking and discovery

Band-gap modes:

| Mode | Scientific reference | Constraint |
| --- | --- | --- |
| Conventional midpoint | Absolute distance of base prediction from target midpoint | Retrospectively assessed for inclusive 0.8–2.5, 1–2 and 0.5–3 eV |
| Strict-corrected midpoint | Same ranking of the frozen corrected point | Base fallback; sparse analogue coverage; some corrections harm |
| Direct classification | Three fixed window-specific classifiers | Only the three trained windows; score is not a calibrated probability |
| Ensemble penalty | Midpoint distance + 2 × raw ensemble SD | Lambda selected on development; same frozen rule across evaluated windows |

The validated budgets were K10/20/50 on one common finite protected pool. Historical precision values describe that experiment, never a guarantee for a user's pool. Arbitrary targets/budgets can later use explicitly exploratory midpoint/dispersion functions, but cannot inherit the reported 90% precision or a newly invented classifier. No superconductivity ranking is validated by M6; numerical Tc prediction alone cannot establish a superconducting candidate pool.

Compare lists with identical canonical pools and budgets, show overlap, selected systems/elements, pairwise fraction diversity and uncertainty/anchor distributions. A diversity preference would be a **new strategy** requiring separate evaluation; do not retrofit it into the existing validated penalty while retaining its performance claims. Source-measurement disagreement stays visible; a revealed ambiguous candidate is not removed/replaced to improve success counts.

## C. Chemical analogue explorer

Explain the same-group, non-f-block, one-element substitution and preserved-fraction rule. Show the anchor-selection metric and correction contribution, support counts, unavailable-anchor fallback and the provenance of any displayed measured value. Do not infer common phase, structure, oxidation state, mechanism or synthesis route. The reference residual is training-only, grouped OOF; it is not a residual fitted on that anchor's own system.

Only band-gap correction has protected supporting evidence. The superconductivity optional experiment was gated before test; a failed gate means no Tc analogue-assisted prediction capability. A future independently approved analogue experiment would receive a distinct version and scientific status.

## D. Chemical-space exploration

Plan a training-fitted PCA view of the same compatible descriptor representation, with query projections, predicted-property/SD colour, anchors and selected-list highlights. No PCA model has been fitted for an application in M6. A 2-D projection is an exploratory visual aid; proximity on the plot is not a validated confidence score. Keep visual embedding choices independent of model inputs and frozen rankings. Show quantitative descriptor distances separately and explain their property-dependent reliability.

## E. Experimental planner

Batch CSV upload requires a formula column and optional user ID; preserve upload-to-canonical mappings and identify duplicates. Propose an initial 1,000-row batch limit and 2,000-character formula limit, subject to M7 memory/latency tests. Keep one unique canonical candidate per budget slot. Display invalid formulas and partial failures explicitly; do not guess unspecified doping or silently omit rows. Exports include formula/user ID, canonical identity, property/unit, prediction methods, diagnostic SD/error scale, interval method/level where available, ranks/selected flags, warnings, model/data/configuration hashes and random seed when applicable.

Default to transient processing of user lists, with any saving/retention as a separate informed choice in the future application. Do not expose training tables, raw measurement downloads or cross-user candidate lists. CSV output will need spreadsheet-formula escaping; parsing must never execute code. These are implementation requirements for M7/M8, not completed security tests.

## Proposed architecture

| Layer | Responsibility | Milestone/status |
| --- | --- | --- |
| Existing scientific packages | Frozen research models, metrics, provenance and reconstruction reference | Implemented research code; preserve independently |
| Reusable Python inference engine | Pure parsing/features/artifact loading/prediction/ranking; property registry | M7, not implemented |
| Lightweight API, e.g. FastAPI | Validate requests, cap resources, return typed versioned responses | Later; no dependency installed now |
| React/Next.js frontend | Prediction, batch comparison, analogue/chemical-space views and export | M8, not implemented |
| Scientific charts | Clear units, counts, uncertainty definitions and accessible comparison | Later; M6 figures remain static research artifacts |
| Artifact registry | Approved property/model versions, hash-checked trusted artifacts, licences | Contract/design in M6; production registry in M7 |
| Local execution | First validated deployment target, CPU and pinned environment | Future engine validation required |
| Hosted execution | Authentication, resource isolation, privacy, observability and legal clearance | Deferred until rights/infrastructure review |

The engine must not import CLI experiment runners as its public interface, read hidden evaluation labels, refit models on requests or dynamically choose the best model from consumed test performance. Only trusted, hash-verified model artifacts may be deserialised. Registry IDs must bind features/preprocessing/units/training populations/corrections/calibration together, so incompatible pieces cannot be assembled accidentally.

The [inference contract](INFERENCE_CONTRACT.md) defines proposed requests/responses and property-specific availability. The [deployment audit](../results/superconductivity/deployment_audit.json) records actual artifact sizes/licence metadata; resource measurements are local evidence, not hosting capacity guarantees. The [release assessment](RELEASE_READINESS.md) governs outstanding rights questions. Initial implementation should use a single bounded CPU worker and measure batch latency/memory before increasing concurrency; two-thread training settings alone do not establish production throughput.

## Candidate-source readiness

User lists avoid the need to acquire or redistribute a third-party catalogue in the initial application. A future external database connector would need explicit source/record version and attribution, licence/API-terms review, rate limits, canonical deduplication, known-measurement identification and a way to preserve structural/stability context. Computed gaps in an external database must not be relabelled experimental or merged silently with the present labels. The [Materials Project documentation](https://docs.materialsproject.org/) describes a computed-materials resource; its records could supply useful context after separate approval, not automatic validation of our predictions. No external candidate pool was acquired.

## Existing interfaces and differentiation

[Garden-AI](https://garden-ai.readthedocs.io/en/latest/) already provides scientific model dissemination/invocation; [Jacobs et al.](https://arxiv.org/abs/2406.15650) combine materials predictions, error estimates and domain guidance. Materials Project supplies structure/computed-property exploration. These are useful precedents, not systems BandGapAtlas has outperformed. The proposed niche is an accessible composition-first comparison of conventional prediction, sparse experimental analogy, uncertainty-guided prioritisation and diversity, with explicit endpoint/measurement limitations. This is research translation and a particular combination of established methods, not proven software or methodological novelty.

## MVP, optional work and review gates

MVP: validated local single/batch prediction, explicit property capabilities, deterministic supported band-gap ranks, clear warnings/provenance and CSV export. Optional: interactive PCA, richer analogue browsing, diversity comparisons, approved external-source links and hosted sharing. Do not add untrained properties, unsupported classifiers or confidence claims to make the interface look complete.

M7 must implement/test a reusable engine, deterministic artifact packaging and feature compatibility, while consolidating the scientific paper. M8 may build the frontend only after that engine is approved. M9 must validate the complete scientific/software chain, rights, privacy, documentation and release conditions. No public deployment is authorised by this specification. Stop after M6 review.
