# M8D.2 candidate preparation: methodology, providers and limits

2 December 2026 local implementation record, following the researcher's M8D.2
brief. This is application functionality using frozen inference, not a new
confirmatory experiment, scientific discovery claim or model-development regime.
The baseline is published M8D.1 cdb0de19beffe174ccb472e339b82d4c41e01370.

## Provider assessment

The official [COD REST documentation](https://wiki.crystallography.net/RESTful_API/)
describes `/cod/result`, JSON and count outputs, required `el1`…`el8`, excluded
`nel1`…`nel4`, and `strictmin`/`strictmax` distinct-element bounds. Those parameters
also appear in the reachable [Granada search form](https://qiserver.ugr.es/cod/search.html).
The app uses those documented constraints, with no pagination parameter assumed.
The Granada footer states public-domain/CC0 dedication and asks for original-author
acknowledgement. This does not grant rights to journal articles or certify
experimental correctness. Direct wiki browsing was unreliable; indexed official
documentation and the actual mirror interface were inspected. No broad database
scrape or source property acquisition was performed.

The separately labelled real-provider smoke used exact Zn/O plus excluded C:
**21 metadata records →3 unique canonical compositions**,18 equivalent record
associations retained, zero rejected rows/truncation. Offline candidates and the
exported source manifest matched exactly. This is bounded observed availability,
not an uptime, catalogue-completeness, phase or experimental-material guarantee.
Complete responses and resulting source populations stay ignored/local.

[Materials Project's API guide](https://docs.materialsproject.org/downloading-data/using-the-api/getting-started)
requires an account API key for its supported client. Its
[FAQ](https://docs.materialsproject.org/frequently-asked-questions) describes core
properties as computed data; the
[electronic-structure methodology](https://docs.materialsproject.org/methodology/materials-methodology/electronic-structure)
describes calculated band gaps and their limitations. Therefore MP compositions
could be a future separately attributed computed-structure source, with explicit
versions/conditions and rights review. No MP account/key/client/dependency,
network data query or redistribution grant is introduced here. Current terms
pages were not successfully retrieved, so detailed redistribution obligations
remain unresolved. MP is explicitly unavailable as a current provider. Its
computed gaps must never become labels or selection targets for this experimental
band-gap workflow by implication.

## Four distinct source kinds

1. **User composition**: manually entered or Python-parsed CSV formulas. Optional
   preparation retains each original row index, formula and supplied user ID.
   Direct manual/CSV inference remains unchanged, including per-row errors and
   visible canonical duplicates; it does not require the candidate sidecar.
2. **COD composition metadata**: record ID, reported formula, bibliographic
   reference/DOI, source URL, original retrieval time, rights/qualification and
   metadata-response checksum. Metadata labels are provisional. Canonical
   validity does not establish an experimental material or valid CIF.
3. **Independently validated cached CIF composition**: actual M8D.1 parser/cache
   integrity and occupied-site formula checks have succeeded. Distinguish COD
   records from user CIFs; the latter retain unknown-rights/experimental-status
   qualifications. Searches can identify an actual matching cached COD ID/checksum
   separately from unverified metadata, without silently downloading CIFs.
4. **Hypothetical suggestion**: explicit deterministic seed/substitution recipe,
   method version, source/target element species and original generated formula.
   No database occurrence, novelty, experimental status, chemical validity,
   charge balance, stability, structure, synthesizability or phase is established.

The sidecar uses an allowlist of formula/bibliographic/record metadata, discarding
external property/outcome fields before preparation/cache. It loads no serving
bundle, raw measurements or private training catalogue. No external outcome is
used to filter/rank candidates or tune methods. An existing `known_training`
warning returned during genuine inference remains a model qualification, not an
exportable private catalogue. No protected label is read to design a candidate.

## Generation mechanism assessment

Implemented method: `single-main-group-species-substitution-v1`.
A researcher supplies one valid2–6-element seed, a species present in that seed,
and1–8 explicit replacements. The selected **entire species** is replaced once
per target while retaining exact relative stoichiometry. Supported periodic
groups1,2,13–17 only; replacements must have the same group and be absent from
the seed. A supplied atom position/oxidation state/crystal site is not available,
so this is a composition-species operation, never structural-site substitution.
Frozen Python fractions/validation establish identity, and deterministic integer
formula formatting preserves ratios. Targets are sorted; canonical duplicates
are merged only after authoritative validation. Same inputs give the same
candidate identities, formulas, source recipes and population hash.

Same-main-group substitution is defensible as a small, explicit compositional
heuristic for testing related elemental choices. It does **not** establish
isovalence, charge balance, structural similarity, stability or synthetic access.
Even main-group substitutions can be chemically inappropriate; no generated row
is silently promoted to a documented material. Actual frozen applicability/support
warnings remain visible after inference. User-chosen inclusion/exclusion/exact
system and distinct-element bounds apply before population truncation.

Assessed and omitted:

- Transition/f-block and noble-gas substitutions: broad same-group analogy can
  conceal diverse valence/chemistry; unavailable in this narrowly assessed method.
- Arbitrary stoichiometric variants: ratio changes need a separately justified
  chemistry/oxidation-state policy; no unconstrained enumeration or silent
  charge-balance assumption.
- Automatic oxidation-state/charge filters: ambiguous states and missing phase/
  coordination evidence would risk false chemical-validity claims.
- Crystal-site substitution, prototype copying, inferred bonds/polyhedra and phase
  transfer: no structural-site evidence supplied; composition matching is insufficient.
- Multi-seed combinatorial enumeration, cross-source stacking and novelty search:
  omitted to keep explicit bounded recipes and interpretable source populations.

The existing strict-analogue eligibility and residual correction are untouched.
This heuristic is not a new analogue method or evidence of improved discovery.

## Population identity and review

All parsing/canonicalisation is delegated to frozen `validate_formula(..., BANDGAP)`.
COD wrappers/space-separated labels are formatted in Python and revalidated.
Both metadata-derived and generated compositions are independently syntax/identity
validated; provider labels are never trusted as canonical identities. Constraints
are exact supported element symbols, at most8 included/4 excluded, optionally an
exact1–6-element system, and
1–6 distinct-element bounds. Conflicting/unknown/duplicate constraints fail.

Provider records are sorted by COD ID, **not chemical/scientific relevance**.
Invalid/unparseable/flagged theoretical/error/duplicate metadata is counted and
qualified separately. Valid formula aliases merge by canonical composition,
retaining every associated provider/user/generation source and original identity.
Stable evaluated `candidate-0001` IDs refer to unique composition rows; they do
not overwrite original user IDs stored in source associations. User removals
retain original prepared IDs/order rather than renumbering; provenance includes
the parent population and explicit removal count. Empty populations stay empty.

A `population_<sha256>` identifies the ordered prepared composition/provenance/
constraints/context payload. Every review is server-side against that retained
population, never client-asserted provenance. Parent populations remain immutable.
Content, source retrieval/verification or selection changes produce a different
identity; identical deterministic suggestions produce the same one. This is
separate from the frozen scientific ranking `candidate_pool_sha256`, whose
semantics remain unchanged. Hashes do not imply authenticity against a malicious
same-OS-user process; the service is local single-user, not multi-tenant hosting.

A documented count preflight stops before metadata download above512 source
records. JSON must be <=2MB and <=512 rows. Count and metadata reads are separate
provider snapshots; both counts are retained without assuming transactional
agreement. Accepted metadata must also fit the existing128kB permitted-metadata
cache entry; overly large references/populations fail with a narrowing request.
No invented page token, auto-pagination or bulk CIF download. After validation,
deduplication and filtering, the explicit1–128 unique limit is applied in source
order. Pre-limit/selected counts, merged equivalents, invalid/excluded records
and truncated compositions are visible. Source counts do not imply all materials
in a chemical system were captured. The128-row inference HTTP limit is unchanged.

Exactly the reviewed candidate list enters ScientificService once, retaining
user IDs/formulas/canonical identities. The browser verifies the complete ordered
prediction response against it. All ranking comparisons and exports use that
same complete list and budget; the browser never chunks and recombines ranks.
Removing/editing/replacing sources clears predictions, comparisons and pending
exports. Late source, prediction, ranking and export responses are invalidated.
Tc sourcing/suggestions/screening remain unavailable; conditional manual Tc
prediction remains possible. Registry-supported band-gap windows/strategies are
unchanged. Scores are not calibrated probabilities and retrospective precision
cannot be claimed for this prospective candidate pool.

## Exports, retention and failure behaviour

Scientific CSV export remains the original Python safe exporter, recalculated
through the unchanged service. A separate Python-returned source manifest contains
source population ID, all selected candidate associations/aliases, constraints,
counts, references, retrieval and qualifications. Join CSV `user_id` plus
`canonical_id` to the manifest; keep scientific pool hash/model provenance too.
Original spreadsheet-like user IDs remain inert JSON strings in source manifests;
they are not concatenated into executable spreadsheet cells. No client-supplied
scientific values enter source-export bodies. Filenames are fixed/generated.

Provenance follows the actual response object/row through Investigation, Explore
and shortlist entries. Shortlist manifests select server-retained canonical IDs
from original source snapshots; direct-manual entries are labelled user input.
No unavailable source manifest is fabricated. These are local restricted exports,
not publication permission or new scientific evidence.

Prepared populations are transient memory: at most16 snapshots,1.2MB each,
one-hour age/restart expiry. No user/generation population is persisted by the
application. Cache only permitted sanitized COD metadata using the established
private bounded cache and original timestamps; freshness24hours, explicit
refresh/offline controls. Export source manifests before expiry. An expired
manifest errors while existing genuine inference/CSV remain independently usable.

Source failures never activate manual/default/fixture populations automatically.
Manual input remains visible and can be explicitly submitted. Structural/source
worker and scientific worker are independent. The new route family shares
fixed HTTPS destinations, redirect restrictions, byte/workload/timeout limits,
conservative10-second request-start pacing and the existing sidecar lock/cache.
No automatic retries, arbitrary URLs, paths, credentials, cloud service or file
uploads to providers. Query only composition constraints, never targets,
predictions, training data or private records. Ordinary regression uses deterministic
local doubles; real-provider smoke is explicit and separately recorded.

## Remaining review decisions

This is bounded candidate prioritisation, not automated materials discovery.
Only one source recipe/population is active at a time; wider families, oxidation
reasoning, provider pagination/multi-provider integration, longer-lived projects,
public sharing and broader rights require separate assessment/authorisation.
No prospective discovery performance, hardware/browser universality, multi-user
security certification or general chemical-validity guarantee is claimed.
