# External frozen-model evaluation protocol — draft, not executed

M8E.1A,3 December2026. This is a proposed later study for researcher review, **not
an evaluation authorisation, preregistered confirmatory result or executed analysis**.
No external prediction, model fit, recalibration, protected-outcome analysis or
external screening result was produced. The current feasibility cohort is not
human-confirmed and cannot yet enter this study.

## Question, model and scope

Test how the existing frozen composition-only band-gap model transfers to
independently verified experimental measurements, separating measurement/source,
temporal, composition and chemical-system independence. Keep the original
benchmark, primary endpoints, manuscript, splits, trained weights, preprocessing,
reference sets, analogue strengths, clipping rules, quantiles and ranking parameters
unchanged. No external outcome may choose a dataset, model, feature set, hyperparameter,
threshold, calibration or generation rule by observed predictive accuracy.

The proposed primary serving model is `bandgap-m5-system-v1`, schema1.0.0, trusted
M7 manifest SHA-256
`4555d86e8366a14b826956133f400b90da9452f5057ecc9bb9e01b356cc40f25`.
The33 serving files match existing receipts. Historical chemical-system base and
fractions XGBoost plus without-electronic/without-periodic pickles also exist and
match registered hashes, checked by bytes only. Fractions/ablations are **not**
served by the current native API; a later trusted local evaluator/compatibility
check would be required. No conversion or deserialisation is done now. If an
artifact/runtime later fails, report the missing comparison; do not refit it.
Other historical model families have not been cleared for external execution by
this availability check. No new learned comparator is implied.

## Cohorts and independence

The identity reference is the entire original4604-row/4601-canonical benchmark
and its checksum-bound primary chemical-system roles. Fitting-system familiarity
uses the actual2359 fitting compositions/1897 systems, separately from the full
3705 benchmark systems. Canonical policy stays legacy-rational-1e8 with current
bounded syntax/precision guards. No new similarity threshold merges compositions.

- **A:** known benchmark compositions with independently established new measurements.
  Report the original role and measurement independence separately. Exclude from
  the primary transfer endpoint; a fresh article does not prove a new measurement.
- **B:** benchmark-unseen compositions within familiar fitting chemical systems.
- **C:** benchmark-unseen compositions within unseen fitting chemical systems.
  Distinguish systems present only in original held-out roles from systems absent
  from the entire benchmark.

Primary proposed population is **B+C**, after provenance and estimand eligibility,
with B and C also reported separately. None is called novel materials discovery.
Temporal primary membership requires original new measurement publication from
2019 onward, attributable to that work, not just a post2018 citing article, database
release or extraction date. Earlier independently verified B/C measurements may
form a separately labelled non-temporal external sensitivity cohort. A known
composition may have a new measurement; an unseen formula may have only a quoted
old value. Keep all four independence axes in the local manifest.

The original benchmark lacks a complete public per-measurement source chain.
Known-A measurement independence may therefore remain unresolved even after a
new source is read; do not infer it from different labels or paper titles. Original
formula/source associations and near-duplicate diagnostics must be reviewed, never
silently merged or selected using model outputs.

## Proposed primary estimand and eligibility

For review, propose a deliberately comparable **positive bulk optical-absorption
band-gap** population: fully specified undoped inorganic crystalline bulk material,
explicit single-crystalline sample/phase, absorption or reflectance determination
with the source's extraction model retained, source-described ambient/room conditions,
and independently traced new measurements. This narrows the heterogeneous original
reported-gap target; it is not asserted to be exactly the historical estimand.
The researcher must approve this comparability choice before any evaluation freeze.
If the primary population cannot be constructed, stop or approve a new protocol
before looking at errors; do not quietly relax it to reach the requested count.

Required primary record evidence: raw formula and exact composition, numeric
positive singleton value and original unit, original experimental publication/DOI
and date, primary sample/measurement locator, method, source phase/form and stated
conditions, measured-versus-quoted/calculated decision and permissions. Preserve
original records and normalizations separately. No units, pressure, temperature,
phase or stoichiometry are invented. A missing condition cannot be replaced by
an assumed room-temperature/ambient value. Ranges, ambiguous assignments and
uncertain upstream composition dictionaries remain outside the strict primary
population until resolved from original evidence.

Explicit exclusions from that primary population: calculations/DFT, source-reused
numbers lacking an independently identified experiment, variable or unresolved
composition, molecular/organic–inorganic hybrid labels without an explicit allowed
inorganic composition, doped/size-engineered systems without a separately defined
protocol, thin films, nanoparticles/quantum dots, amorphous samples, incomplete
phase/form/method/conditions and unresolved permissions. Do not interpret an
exclusion as chemical impossibility or a zero label as proof of metallicity.

Retain separately defined stress strata: thin films; powders/polycrystalline or
unknown form; specialised chalcohalide/perovskite/nitride families; non-ambient or
unknown conditions; fundamental/photoemission versus optical gaps; PL/emission
versus absorption; direct/indirect/Tauc assumptions; uncertain polymorphs; zeros
and ranges; non-temporal independent records. Do not pool these into the primary
endpoint or use an excitonic/temperature correction invented for comparability.
Report counts and why a stratum is unsupported rather than fabricating metadata.

## Curation, deduplication and provenance

A researcher must check the original article/table/figure and follow quoted
references to the actual measuring work. Extraction-level agreement with a sentence
is not sufficient. A separate human-verification field cannot be set by an NLP,
LLM or automated source-location check. Preserve conflicting judgements, missing
fields, reviewer/date, primary locator and rights decisions. Permit a second
reviewer to audit a prespecified seeded subset and all ambiguous cases; actual
independent reviewers are not yet engaged or claimed.

Define a measurement entity by original experiment/source, sample identifier or
precise location, phase/form/conditions, method and reported datum. Merge only
verified repeated mentions of that same measurement; retain the complete citation
chain and all source rows. Numeric equality, DOI/composition/value fingerprints
or formula aliases alone do not prove duplicate measurement. Different genuine
measurements remain distinct even for one formula. Do not select the datum closest
to a prediction, discard disagreements, average ranges or substitute a polished
compilation median without retaining its underlying measurements.

Freeze one target-free canonical composition list and the deduplicated measurement
manifest. For composition c with m_c qualifying independent measurements, primary
absolute error is the mean of all m_c absolute errors for its one frozen prediction;
then weight each composition equally. This respects composition-only predictions
without pretending phase/measurement variability is modelled. A per-composition
median-label analysis is a separately labelled sensitivity, not the primary
estimand. Report measurement, source-publication, composition and system counts.
No invented measurement uncertainties or precision-based weights.

Planning targets: preferred300–500 benchmark-unseen compositions and≥100 systems;
minimum150/50 for deciding whether a useful pilot study exists. These are resource
and diversity targets, **not formal power calculations**. Propose at least30
independent original measuring publications and no source dominating>10% of
compositions; these are reviewable design targets, not evidence of independence.
Report concentration before outcome analysis. If these targets cannot be met,
record the shortfall rather than adding unsuitable records.

## Commit predictions before outcome analysis

After separate M8E.1B approval and a final frozen protocol, lock eligibility,
source/rights decisions, identity cohorts, source/split assignments, method/form
strata and complete-population hashes **before predictive error inspection**.
Keep the curated targets in a separate local outcome file. Scientific requests
carry only formulas, IDs and frozen model/capability choices. Do not send outcomes,
private benchmark references or literature extracts externally.

Generate target-free predictions and complete-population rankings through the
existing authoritative Python service/evaluator only. Save immutable outputs in
an ignored local archive, commit their hashes plus protocol/pool/model/runtime
manifests to the private repository before outcome analysis, and retain the
actual private artifacts locally. Do not publish restricted record-level outputs
merely to make a Git commitment. A second researcher can verify the commitment.

This is **not complete researcher blinding**: curation sees experimental values,
checks positivity/ranges and may resolve conflicting labels. Record which values
and earlier descriptive source counts were seen. The safeguard is a fixed model,
eligibility without predictive-accuracy selection, and target-free commitment
before analysing its external errors—not a claim of unseen labels to all curators.
No external-data pipeline or current app mode automatically performs this stage.

## Exact proposed endpoint hierarchy

One primary endpoint; subsequent endpoints are ordered secondary/descriptive and
must not replace the historical paper's definitions.

1. **Primary:** composition-balanced conventional-point MAE in eV for the strict
   positive B+C primary population: (1/C) sum_c[(1/m_c) sum_j |frozen_base(c)-y_cj|].
   Retain fixed nonnegative clipping; no recalibration of point predictions.
2. **Paired representation comparison:** difference between frozen Magpie-base
   and frozen fractions-XGBoost composition-balanced MAEs on the **identical**
   eligible composition/measurement list. Report paired per-composition differences
   and common coverage; failures cannot silently change one model's estimand.
3. **Analogue correction:** corrected versus conventional points on the same
   frozen strict-eligible subset; report eligibility count, base performance on
   that subset and all-pool behaviour separately. Keep alpha0.5, anchors,
   composition-only eligibility and fallback unchanged. No shared phase inference.
4. **Intervals:** nominal90% standard interval empirical composition-balanced
   coverage and displayed width around the compatible conventional point. Keep
   frozen quantiles and clipping. Secondary80/95% and existing adaptive diagnostic
   use unchanged approved artifacts. Standard base intervals do not transfer to
   analogue-corrected points. Coverage is historical/external empirical evidence,
   never an individual probability or guaranteed conditional coverage.
5. **Reliability:** prespecified risk/retention curves for raw ensemble SD against
   fixed predicted-gap/error-scale controls using the historical coverage grid
   and tie rule. SD remains ensemble variability, not calibrated uncertainty.
   No external outcome trains a new reliability score or chooses a threshold.
6. **Operational subgroup:** base-predicted inclusive0.8–2.5eV MAE/R², paired
   representation/correction comparisons and interval coverage/width. The same
   conventional-base mask defines every method's population. Report overall and
   subgroup counts separately; small strata remain descriptive. Historical gap-bin
   endpoints and source-defined nominal levels remain unchanged.
7. **External retrospective prioritisation:** on the **same complete validated
   B+C population**, fixed0.8–2.5eV window precision@20 as the proposed primary
   screening diagnostic, with K10/50 and approved other windows secondary. Freeze
   the original point, dispersion-penalty, seeded-random and supported analogue/
   classifier strategies and parameters before outcomes. Compare all strategies
   on one population with original IDs/aliases and common pool hash. Retain
   original definite/possible membership: definite means every qualifying
   independent measurement of the composition lies inside the inclusive window;
   possible means at least one does. Precision lower/upper bounds are selected
   definite/possible counts divided by K. Preserve ambiguous identities and
   paired shared-identity cancellation under the fixed original convention; do not call scores probabilities or hits
   future discoveries. No independently ranked batch concatenation.
8. **Sensitivity:** separately report A/B/C, method, phase/form, source date,
   source-publication dependence, specialised families, near-duplicate flags,
   positivity and missing metadata strata. No selective significant result becomes
   the new primary endpoint; record negative and inconclusive comparisons.

The native Python candidate bound is1000; the app HTTP transport is intentionally
bounded at128. A future300–500-composition research ranking can use the unchanged
Python ScientificService within its1000 bound, with one complete population.
No app/transport expansion or hidden batching is proposed. If the eventual
population exceeds that bound, stop and predefine a scientifically defensible
population before outcomes; do not combine independently ranked subsets.

## Dependence and splits

Measurements within a composition, original publication and chemical system are
not independent. Before outcomes, build publication–system dependence components;
report component counts and maximum concentration. Proposed paired intervals
use2000 resamples of those prespecified blocks, seed20261203. As in the original
cautious analysis, with fewer than20 blocks or a dominant block>25% of compositions,
report descriptive estimates without pretending a stable uncertainty interval.
Any alternative multiway method needs validation and protocol approval before use.

For sensitivity across the external chemical space, predefine five descriptive
chemical-system hash partitions with seed20261203, retain all systems together
and report fixed-model outcomes for each. These are **not** five refitted models,
training-split replication or five independent experiments. The original single
protected training/evaluation split per property remains a limitation; addressing
training-split variability would require a separate approved model-development
study. Do not reopen consumed tests, tune across outer folds or redefine an
original endpoint using new or old evaluation outcomes.

## Reproduction, rights and stop conditions

A later clean Linux run would require authorised locally acquired source/benchmark
inputs, exact source/model/split hashes, pinned dependencies/native libraries,
identity/role checks, command/environment manifests and target-free commitments.
Mac byte checks are not Linux reproduction. No model/source/split-assignment rights
are conferred by making code public or data readable. Check acquisition, research
reuse, derivatives/split distribution, model use/hosting and publication rights
separately. Keep records/extracts/restricted references/private predictions local;
share permitted aggregates only. Do not acquire closed material or use a key/paywall
without the researcher separately resolving permission.

Stop before execution if original measurement provenance, permissions, comparability,
reference identity integrity, independent cohort size/diversity or historical
artifact/runtime availability is insufficient. Record missing comparisons and
negative feasibility findings. Freeze a final researcher-approved protocol and
obtain separate M8E.1B authority before **any** external model evaluation.
