# External experimental band-gap source and permissions audit

3 December 2026; M8E.1A feasibility only. Sources were checked against original
publications, DOI-bound repositories and author/institution documentation. Reported
sizes are separate from records actually inspected. No predictive accuracy was
used to select a source. No paid/account access, author contact, restricted
acquisition or source-record redistribution occurred. Record-level data, bibliographic
responses, literature extracts and researcher tables remain ignored/local.

## Disposition of the leads

| Source and original identifier | Record-level entries actually inspected here | Reported size, not independently counted unless stated | Current disposition |
| --- | ---: | --- | --- |
| Dong & Cole2022, [10.1038/s41597-022-01294-6](https://doi.org/10.1038/s41597-022-01294-6); [Figshare14079863.v1](https://doi.org/10.6084/m9.figshare.14079863.v1) | **100236** |100236, verified against actual JSON | Useful provisional literature index; independent measurement verification still required |
| Yang et al.2023, [arXiv2311.13778v1](https://arxiv.org/abs/2311.13778v1) | **0** released measurement records; linked code/notebook inspected |39391 extractions/2733 compositions in the paper | Strong methodological lead; no usable measurement-level release/terms found in inspected linked resources; same Dong–Cole sentence corpus |
| HTEM, Zakutayev et al.2018, [10.1038/sdata.2018.53](https://doi.org/10.1038/sdata.2018.53); [10.7799/1407128](https://doi.org/10.7799/1407128) | **0** |2018 paper reports140000 internal sample entries, more than half public; not a current usable band-gap count | Public experimental thin-film stress-test lead; documented API route unavailable in this session |
| Masood et al.2023 DS2, [10.1016/j.xcrp.2023.101555](https://doi.org/10.1016/j.xcrp.2023.101555); code release[10.5281/zenodo.8177369](https://doi.org/10.5281/zenodo.8177369) | **0** |Author repository describes about500 DS2 samples; exact current record count unverified | Dataset-specific permissions and per-measurement provenance unresolved; no data download |
| Perovskite Database Project, Jacobsson et al., [10.1038/s41560-021-00941-3](https://doi.org/10.1038/s41560-021-00941-3) | **0** |Site describes initial extraction from >16000 papers; not a current inorganic-gap count | Permitted database, now on NOMAD; device/thin-film and hybrid restrictions make it a secondary stress-test source |
| Borlido et al.2019, [10.1021/acs.jctc.9b00322](https://doi.org/10.1021/acs.jctc.9b00322) | **0** measurement rows; original article inspected |472 nonmagnetic materials reported | Curated reference-chain lead, but old compilations/third-party structure rights and SI access/terms need resolution |
| Mistewicz2026 chalcohalides, [10.3390/en19040987](https://doi.org/10.3390/en19040987) | **0**; author repository metadata/README inspected |740 collected records,502 averaged/filtered compositions, eight additional examples reported | Potential specialised independent-literature lead; explicit external spreadsheet licence not established |
| Ottomano et al.2025 TCM data, [10.1039/D5DD00010F](https://doi.org/10.1039/D5DD00010F) | **0** |No acquired independent subset | Reject as an open external-gap cohort: original band-gap base is Zhuo-derived, modified data unavailable under stated confidentiality |

Zero inspected rows is not zero overlap or zero possible eligibility. No dataset
other than the permitted Dong–Cole deposit was acquired for record-level audit;
no sizes, overlap fractions or eligible counts are invented for the others.

## Dong–Cole: exact acquisition, rights and provenance

The original [article](https://www.nature.com/articles/s41597-022-01294-6) was
read through its explicitly CC-BY4.0 Europe-PMC XML mirror, PMC9065101. The
[dataset landing page](https://figshare.com/articles/dataset/Auto-generated_Database_of_Semiconductor_Band_Gaps_Using_ChemDataExtractor/14079863)
explicitly licenses both dataset and file distribution MIT. Its JSON-LD binds
that grant to DOI14079863.v1 and file31781996. The v2 API licence object is empty;
that inconsistency is recorded rather than interpreted as a licence grant or
ignored. Repository version1 is posted6 February2022. The archive filename
`Bandpgap_database_v2.zip` is an internal filename, not version2 of the DOI.
The API exposes one version in the inspected version list.

Explicit HTTPS acquisition retained23885635 original bytes. Transfer checksum
matched the published file MD5; local SHA-256 is
`47c58e1e818b8935b40511672a7bb69af7c360452211ec657d86b97e7e94a639`.
Only the original `Bandgap.json` member is parsed; no bundled code/MongoDB is
executed. Controlled destinations, bounds and exact redirect are documented in
[the pipeline README](external_validation/README.md). All source bytes are local.

The deposit is an NLP extraction index, not100236 independently confirmed
experiments. It contains raw names, upstream composition dictionaries, values/
ranges, normalized/raw units, optional temperature, extraction flags/confidence,
sentence text, publisher, DOI and notes. It has no dedicated original measurement
identifier, source-publication date, measured/quoted/calculated judgement, method,
phase, sample form or pressure. Some may be recoverable from original articles.
Extraction confidence is not evidence that a value is experimental or appropriate
for the proposed primary estimand. No licence on the index eliminates rights in
underlying publisher text or third-party source material; no sentences or original
papers are redistributed here.

Observed legacy BandgapDB flags number7656; that component cites Kiselyova,
Dudarev and Korzhuev2016 ([10.1134/S2075113316010093](https://doi.org/10.1134/S2075113316010093)),
not Zhuo2018. Observed non-legacy rows number92580. This differs from the paper's
92437 extracted-record wording; the flags overlap and are not summed as disjoint
parser outputs. No correction is made to historical sources. Both components
require measurement-level source tracing; neither is assumed independent merely
because it was compiled separately or deposited in2022.

Actual identity/schema results are below and in the new aggregate receipts.
The positive/singleton/original-name subset is only a **schema upper bound**,
not a verified experimental, bulk, temporal or independent cohort.

| Quantity | All source records | Non-legacy extraction subset | Original-name/positive-singleton/DOI/non-legacy schema subset |
| --- | ---: | ---: | ---: |
| Records |100236|92580|47652|
| Valid provisional identity records |79513|71924|47652|
| Unique canonical compositions |9511|7061|4643|
| Unique chemical systems |6310|4757|3359|
| Overlap with entire original benchmark |2145|488|455|
| Benchmark-unseen compositions |7366|6573|4188|
| Unseen compositions in familiar fitting systems (B) |619|545|376|
| Unseen compositions in unseen fitting systems (C) |6747|6028|3812|
| Systems represented by benchmark-unseen compositions |5019|4478|3082|

Original names pass frozen syntax/identity checks in61080 records. Upstream
composition counts validate in79510;18448 identities use only those supplied
normalizations. Fifteen valid name/count conflicts are unresolved. There are
88121 singleton normalized-eV records,12115 ranges,87922 positive singletons,
96208 syntactically valid source DOIs and12448 non-null temperature fields.
None of these metadata counts certifies the experimental conditions or even the
correctness of the upstream extraction. No ranges are collapsed or formulas repaired.

Entire-benchmark overlap2145 comprises1095 fitting,262 development,345 calibration
and443 protected-test compositions. These are **identity-only** comparisons with
checksum-bound original4604-row/4601-canonical metadata and primary roles; no
original labels or protected predictions were selected. Original fitting systems
number1897. Entire-benchmark systems number3705. A system familiar to the full
benchmark is not necessarily familiar to the fitted model. Exact duplicates,
reference privacy and near-duplicate diagnostics are detailed in the feasibility
report; no identity catalogue is exported.

## Yang et al.: code access does not establish a dataset release

The [original paper](https://arxiv.org/html/2311.13778v1) describes additional
LLM filtering of the **same Dong–Cole sentences**, aimed at experimental pure bulk
single-crystalline materials. Its extraction-level checks do not establish that
an article's number was newly measured rather than quoted. It also acknowledges
that missing single-sentence context can conceal thin-film provenance. It cannot
be counted as a second independent measurement collection alongside Dong–Cole.

The paper links [Google Research's matsci directory](https://github.com/google-research/google-research/tree/master/matsci).
Direct directory/API inspection found a README and40718-byte demonstration notebook,
not the39391 measurement rows or a DOI-linked per-record source release. The
README describes prompts/model-training demonstration. Root/notebook Apache2.0
code terms do not grant rights to an unidentified measurement dataset. The notebook
was inspected, not executed; no key or paid model was used. Measurement-level
source DOI/metadata availability, version and dataset-specific terms remain a
blocker in the inspected release. Author enquiry would be a later researcher
action; none was sent. Inspected overlap/eligible count: unknown, not zero.

## HTEM: independent experiments, different target domain

The [original paper](https://www.nature.com/articles/sdata201853) and
[2021 infrastructure account](https://pmc.ncbi.nlm.nih.gov/articles/PMC8672147/)
describe instrument-derived composition, processing, structural and optoelectronic
metadata with sample/library identifiers. Public release is CC-BY4.0 in the latter;
not every internal record is public. Its experimental chain is promising, but
combinatorial thin films and nearby alloy fractions require library/measurement
and chemical-system grouping. Deposition/measurement dates can help temporal
assessment; a database download timestamp cannot.

The official [API examples page](https://www.nlr.gov/research/software/htem-db-api-examples)
still points to the NREL API lineage. The documented `https://htem-api.nrel.gov/`
route failed with a URL/network error here; current API availability, public
band-gap count, version snapshot and per-record metadata were not established.
This is an observed access blocker, not evidence that HTEM has ceased to exist.
Do not substitute old internal140000-entry counts for accessible measurements.
Thin-film data belong in a separately defined stress test, not the draft bulk
primary cohort. Eligible/overlap counts and effort are unmeasured pending access.

## DS2: publication and code DOI do not settle data permissions

The [publication](https://www.sciencedirect.com/science/article/pii/S2666386423003521)
identifies JSON keyed by Materials Project structure ID and points via bit.ly/3CtJEto
to a Drive folder. That redirect was inspected without acquiring data. Its
[author repository](https://github.com/hasmasood/DomainAdaptation-CGCNN) describes
raw/processed S3 data and about500 physical-gap DS2 samples. The Zenodo8177369
metadata describes a code release, a27837669-byte archive and licence `other-open`;
it is not an explicit, verified data-specific reuse/redistribution grant. The
inspected repository root has no licence file. No archive was downloaded or code run.

Dataset version, primary measurement references, original dates/conditions and
source-specific rights remain unverified. A structure-indexed physical-gap label
may be a literature compilation; it is not automatically a new experiment, a
post2018 measurement or independent of Zhuo/older handbooks. Intended labels below
5eV also change the sampling domain. Source/structure copyright must be assessed
separately. Do not infer a public ICSD redistribution licence from a public code DOI.

## Perovskite Database: migration and scope must be respected

The [original project paper](https://doi.org/10.1038/s41560-021-00941-3) was published
13 December2021, with a2022 issue date. The current [project site](https://www.perovskitedatabase.com/)
states migration from MaterialsZone to NOMAD in2026. Its current
[licence page](https://www.perovskitedatabase.com/how-to-cite/) explicitly assigns
CC-BY4.0 to data unless otherwise noted, MIT to code. The
[download page](https://www.perovskitedatabase.com/download/) and
[maintainer's query documentation](https://fairmat-nfdi.github.io/nomad-perovskite-solar-cells-database/notebooks/perla_notebooks/query-perovskite-database.html)
provide the current NOMAD route; no obsolete access/account claim is carried forward.

This is solar-cell/device data, often thin-film and organic–inorganic hybrid.
Only explicit inorganic elemental formulas could be canonicalised; MA/FA shorthand,
variable stoichiometry and missing molecular-to-elemental definitions must not be
silently expanded. Device IDs may not identify an independent gap measurement;
many devices can reuse one source value. Current inorganic-gap counts, overlaps
and eligible-cohort size were not measured. No record acquisition was needed to
exclude this device-focused source from the draft bulk primary population.
It remains a permitted, potentially useful stress-test lead with version/entry
rights and source-level deduplication still to be checked.

## Borlido and later specialised collections

Borlido's [original article](https://pmc.ncbi.nlm.nih.gov/articles/PMC6739738/)
reports472 materials and its source-selection/phase/method limitations. Many
references are older handbooks, including Madelung2004 and BandgapDB2016; a2019
compilation is not a2019 measurement. The article is ACS AuthorChoice noncommercial
open access. The linked SI spreadsheet route/access and dataset-specific/third-party
structure terms were not sufficiently established here, so no rows were acquired.
A newer [author-produced revised benchmark](https://github.com/MaxGrossmann/mbpt_benchmark)
flags optical/fundamental and phase misclassification in parts of this lineage;
that is a caution against treating compilation labels as automatically verified.
No revised-record acquisition or independent cohort count is claimed.

[Mistewicz2026](https://www.mdpi.com/1996-1073/19/4/987) describes manually collected
chalcohalide literature gaps; the article's740-to502 aggregation is a reported
count, not this audit's count. The
[author's repository](https://github.com/KrystianMistewicz/ML-for-prediction-of-chalcohalide-energy-gap)
contains named experimental-literature spreadsheets, but its inspected root/README
has no explicit external-data licence. Article CC-BY terms are not assumed to cover
a separate GitHub spreadsheet. It was not downloaded. Source references, original
measurement dates and aggregate-versus-measurement rows require review. Even if
rights clear, the specialised family belongs in a separate stress test unless a
broader primary-population plan is explicitly approved.

The independently produced [Ottomano2025 study](https://pubs.rsc.org/en/content/articlehtml/2025/dd/d5dd00010f)
is not an open independent band-gap source: its data statement identifies the
original Zhuo band-gap base and says modified gap data cannot be publicly released
because of confidentiality. Code availability and a new paper date do not resolve
that. No restricted MPDS/ICSD/Pearson resources or unreleased records were sought.

## Source-specific effort and decision

For Dong–Cole, records/schema/identities can be audited automatically, but primary
source tracing and experimental/phase/condition verification dominate effort;
no empirical human curation time was measured. Yang needs a measurement release/
rights response before sizing. HTEM needs reachable public endpoints and a thin-film
protocol. DS2 and chalcohalides need explicit dataset permissions and source-row
schema before acquisition. Perovskite requires inorganic/device/measurement
separation and an independent stress-test plan. Borlido needs SI/source-rights
and original-measurement tracing. The Zhuo-derived confidential collection is
omitted. None has a confirmed eligible cohort size in this feasibility stage.

Recommendation and arithmetic resource scenarios are in
[MILESTONE_8E1A_FEASIBILITY.md](MILESTONE_8E1A_FEASIBILITY.md); an evaluation design
is drafted separately and **not executed**.
