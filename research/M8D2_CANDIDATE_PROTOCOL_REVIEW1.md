# M8D.2 candidate protocol — independent-review amendment1

3 December 2026. This application specification is frozen in Git **before** the
amended generator is implemented. The exact machine-readable rule set is
`configs/application_candidate_review1.json`; its freeze commit precedes the
implementation commit. The original v1 generator was already implemented in
e66f832 and delivered via1987c4e/3772c3c. It was not preregistered. Protected M5
outcomes had already been consumed before either application method. This is
honest prospective freezing of an application amendment, not a blinded scientific
preregistration or independent validation of discovery performance.

Sources remain separate: provider composition metadata, independently CIF-checked
composition, user input and explicitly exploratory generated hypothesis. Preserve
COD fixed-host/count/byte/row/pacing/privacy controls,128-row inference bound,
full source associations and deterministic canonical deduplication. Metadata or
failed lookup establishes neither experimental validity nor novelty. Missing
stability metadata is unknown, not evidence of instability. No external property
labels, training catalogue or consumed outcome enters source selection/generation.

## Amended generator, fixed without outcome-based tuning

Retain one explicit seed, one entire element species and at most8 explicit
same-group replacements; preserve exact relative stoichiometry. Groups1,2,13–17
only,2–6-element seeds, replacement absent from seed. No stoichiometric enumeration,
crystal-site substitution or structural transfer.

Additional **exploratory compatibility restrictions**, not chemical proofs:

1. Hydrogen is outside the assessed substituted-species domain. Its tabulated
   positive/negative common states and bonding diversity make alkali-group
   substitution a distinct problem requiring context. This is an unsupported
   application scope, not a claim that every such compound is impossible.
2. Source and replacement must share a nonzero **signed tabulated common
   oxidation state**. Record the intersection, not an assigned oxidation state.
   If none is shared, reject that suggestion as outside the protocol. Neither
   the seed's oxidation states nor neutral charge balance is inferred.
3. Require finite tabulated Pauling electronegativities for source, replacement
   and every unchanged species. For each unchanged species, require the strict
   ordering of source-versus-partner electronegativity to remain the same for
   replacement-versus-partner. Reversal is rejected as a protocol-level change
   of the initial polarity heuristic. Equal values or missing data are unsupported.
   No arbitrary numerical difference threshold is tuned or claimed universal.
4. Use the existing pinned pymatgen2026.10.24 table, SHA-256
   b11669f8ccb0a9fe7647d9026ecbd30ee15ded7c464df828820a15768556d0aa.
   Version/table drift fails the generator explicitly. Scientific dependencies,
   models, preprocessing and inference logic remain unchanged.

These rules can reject real compounds and accept implausible ones. Table order
is not a measured bond polarity, ionic radius/coordination check or oxidation
assignment. No oxidation-state enumeration/neutrality solver, energy calculation,
phase/charge/stability/structure/synthesis/novelty certification is performed.
Missing or unsupported checks must not be displayed as verified constraints.
Accepted rows remain **hypotheses with passed tabulated heuristics**, not valid
materials. Their rankings inherit no retrospective accuracy/hit-rate guarantee.
Record each per-target rejection and rule/version evidence; do not silently remove
it. Invalid request envelopes still fail; a fully rejected recipe returns an
explicit empty population rather than a substitute.

The data meanings are documented by [pymatgen's core reference](https://pymatgen.org/pymatgen.core.html)
(`common_oxidation_states`, Pauling `X`, and guessed versus assigned oxidation
states). Current web docs are a different patch version; actual pinned package
behaviour/table bytes are authoritative for this implementation. Pauling's
[1932 paper](https://doi.org/10.1021/ja01348a011) motivates electronegativity as a
relative concept, not these particular filtering rules; full text was unavailable.
The ordering rule is this project's explicit conservative heuristic, not an
established theorem or validated materials-compatibility criterion.

## Identity and ranking policy

The frozen ScientificService's per-request identity flags supply fitting,
previously evaluated, other referenced benchmark and not-identified categories.
No catalogue listing or label is exposed. Not identified means only absent from
available reference flags, never scientific novelty or temporal independence.

Default discovery-oriented ranking excludes fitting, previously evaluated and
other benchmark-known compositions, plus invalid/unresolved identities. Display
original versus eligible rows/compositions and all exclusion categories before
ranking; keep original predictions/provenance visible. An explicit unrestricted
**research comparison** mode retains valid known compounds intentionally. No
source population is silently mutated. All strategies/export use the same
complete reviewed eligible population, original IDs, budget and acknowledged
review hash, within the128-row bound. No independently ranked batching.

This is application eligibility, not a change to scientific scores, strict
analogue eligibility, residual correction or schemas. Frozen `/v1` operations
remain numerically identical. New application envelopes declare filtered lists
and population hashes; stale/unacknowledged reviews fail explicitly. Existing
known-material investigations and manual/CSV workflows remain available.

## Evidence and validation commitments

Use source-bound original committed aggregates for overall/operational/bin
accuracy and nominal90% standard interval diagnostics. Preserve primary endpoints;
no new quantiles, outcome tuning, conditional/individual guarantees or protected
experiment reruns. A read-only committed-prediction identity audit may establish
identical subgroup populations without reading labels or recomputing metrics.

Targeted tests cover authoritative identity categories/default exclusions,
explicit research mode, counts/aliases/errors/empty/stale populations, identical
complete-pool comparisons/CSV, generation restrictions/rejections/table drift,
exact evidence selectors/bin boundaries and source distinctions. Repeat scientific,
HTTP, frontend, browser, parity and frozen-byte checks. Keep new receipts separate
and all genuine query/source outputs local/ignored. No new external dataset or
stability computation. Stop before M8D.3 and M8E.
