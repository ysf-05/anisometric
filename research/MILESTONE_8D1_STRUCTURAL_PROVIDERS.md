# M8D.1 structural provider, conversion and permissions investigation

Investigation date: 2 December 2026. This concerns independently sourced display
structures only. It adds no dataset, model inputs or new scientific experiment.

## Documented interfaces and observed availability

The COD [REST API documentation](https://wiki.crystallography.net/RESTful_API/)
describes `/cod/result` with `formula` (space-separated Hill notation) and
`format=json`, as well as element searches and other output formats. The
[query guide](https://wiki.crystallography.net/howtoquerycod/) documents persistent
`/cod/<id>.cif` retrieval and optional revision suffixes. This implementation uses
only empirical composition search and selected seven-digit IDs. Python's frozen
formula policy supplies canonical identity; a small rational-to-integer Hill
formatter prepares provider queries. Search labels are checked but remain
provisional until independently parsed occupied-site composition is checked.
Multiple records are retained; COD-ID order carries no phase preference.

The default fixed destination is the reachable
[Granada COD mirror](https://qiserver.ugr.es/cod/), whose
[search page](https://qiserver.ugr.es/cod/search.html) and
[query tips](https://qiserver.ugr.es/cod/tips.html) were inspected. The alternative
operator choice is `https://www.crystallography.net/cod`. Neither is a user URL;
there is no arbitrary fetch endpoint or automatic mirror switch. Direct access
to the main COD/wiki pages was unreliable in this session; indexed official
wiki content was available, and Granada was tested against the documented
extensionless interface. No claim that all destinations are equally reliable
or that Granada's current listing on the official mirror page was verified.

Actual low-volume Granada probes of `result?formula=O+Zn&format=json` and the
mirror's `result.php` returned 18 ZnO metadata records. Production uses the
**documented extensionless `/result`**. Available fields include formula,
record ID, cell/space group, names, authors/reference and available temperatures;
missing values remain unavailable. Bounds/schema failures are explicit errors,
including HTML/non-JSON responses. Two separately recorded real-provider smokes
verified COD 2300450 and COD 9004181, the latter outside the five retained
references. Downloaded records and complete responses remain local/ignored.
This is limited availability evidence, not an uptime or completeness claim.

No general search QPS/SLA was found in the inspected documentation. The query
guide recommends caching and 10–30-second delays for bulk CIF downloads. This
on-demand app conservatively spaces **all** external request starts by at least
10 seconds in its single worker. This is an application policy, not an invented
provider-wide guarantee. There is no bulk harvester, background fetch, paid API,
automatic retry or failure-triggered provider/fixture replacement. HTTP 429 is
reported and the operator may retry later. Searches have 24 displayed matches,
2-MB provider JSON and 512 metadata-row limits; broad responses are refused.

## Source rights and attribution

The COD mirror footer states that database content is public domain / CC0 and
asks users to acknowledge the original structural authors. Original CIF notices
and publication references are retained; this does not confer rights to the
associated journal article or establish unrestricted rights to arbitrary user
files. The five previously reviewed, attributed public references remain exact.
New CIFs and their derived coordinates/metadata are cached locally, not added to
GitHub. User imports are labelled local/user-supplied, with source rights and
publication permission explicitly unverified. No public redistribution or wider
scientific model/service release is authorised by this investigation.

## Gemmi compatibility and licence

Gemmi **0.7.5** is pinned in `inference/local_crystallography/requirements.lock`.
It is installed in the ignored `.cache/structural-deps` target, separate from the
frozen scientific `.venv` requirements/runtime. The scientific process does not
receive that target on PYTHONPATH. Source is unmodified. Primary references:

- [Stable small-structure/symmetry documentation](https://gemmi.readthedocs.io/en/stable/chemistry.html).
- [CIF parser documentation](https://gemmi.readthedocs.io/en/latest/cif.html) (latest documentation can describe later development; actual pinned behaviour is tested).
- [Pinned upstream MPL 2.0 licence](https://raw.githubusercontent.com/project-gemmi/gemmi/v0.7.5/LICENSE.txt), retained verbatim at `inference/local_crystallography/GEMMI_LICENSE.txt`.

Gemmi is MPL 2.0, not MIT/BSD. Dependency attribution/licence are retained; the
project does not change Gemmi sources. A future binary distribution/public
release would need its own packaging/licence review. This is not a certification
of arbitrary CIF or publication rights.

The actual pinned parser converted all five retained CIFs: ZnO 4, GaAs 8, MgB2 3,
anatase 12 and rutile 6 unit-cell sites. Symmetry and special-position handling
come from Gemmi. No occupancy-normalisation/relaxation/refinement is performed.
Fractional positions are wrapped and rounded for display; central CIF values,
uncertainties, ADPs and full original metadata remain in exported original bytes.

## Supported conversion and explicit rejection

CIF input must be uncompressed, strict UTF-8 CIF 1.1, one data block, maximum
1,000,000 bytes. Reject CIF2, mmCIF, save frames, superspace/modulated data,
Cartesian-only/missing fractional coordinates, unknown elements, mixed/partial/
zero/unknown occupancies, disorder, overlapping expanded sites, missing/ambiguous
symmetry, inconsistent symmetry settings/cell metrics and inconsistent declared
versus expanded formulas. Explicit finite six-parameter cells are required;
P1 and missing cells are never invented. An omitted occupancy column has the
CIF dictionary default 1 with a visible qualification; unknown supplied values
are never replaced by 1. Without type symbols, only unambiguous element labels
are accepted and qualified. Missing formula_sum is qualified and actual occupied
cell composition still checked. No guessed oxidation state, bonds or coordinates.

Limits: 128 asymmetric sites, 192 symmetry operations, 512 upper-bound expanded
sites (checked before expansion), 512 actual sites; finite cell lengths .01–1000 Å,
angles 1–179 degrees, volume between 1e-3 and 1e9 Å³; bounded fractional inputs,
metadata and parser output. The child parser has an eight-second CPU bound where
supported, twelve-second parent timeout and no network/file APIs in conversion.
It is a bounded local subprocess, **not an OS security sandbox**. Malicious
same-user code/native-library compromise is outside this single-user boundary.
Unsupported legitimate CIFs are reported honestly; no silent idealisation.

## Independent transport, cache and privacy

`local_crystallography` runs separately from `local_scientific_api`, binds only
127.0.0.1, restricts Host/Origin/fetch metadata to existing loopback origins, and
accepts no path, URL, trusted hash, model input or prediction value in bodies.
The separate `anisometric-structures-v1` contract has POST search/records/import/
cache/export and GET status. Responses bind the exact property/canonical identity;
source keys/IDs are checked in the browser. All structural failures leave genuine
scientific values untouched. Both HTTP services serve no repository/private files.

Fixed HTTPS providers only; redirects must keep host, port443, path and query,
with at most two hops. Downgrades, cross-host/credential redirects and environment
proxies are refused. Network socket timeout is eight seconds, bounded read loop
twelve seconds, no compressed-response decompression. JSON body max2.1MB, eight
handlers, one POST worker, ten-second request socket bound, bounded byte reads,
finite JSON, redacted structured errors. Aborted browser requests discard stale
results but cannot forcibly cancel already-running external/parser work. Busy
responses are honest; no queue, fake progress or retry hides them.

Cache: dedicated private directory outside the repository/static root, marker,
0700 directory/0600 atomic files, no symlink/file traversal, opaque content-bound
keys, original-byte and metadata hashes, conversion version. At most64 verified
records, 64MiB managed bytes,64 query entries/128kB each,24-hour metadata freshness.
Original retrieval times survive reuse/restart. Explicit offline mode never makes
provider requests; absent/corrupt/evicted entries produce errors. All64 entries
are searched for ID-based offline selection even though only24 are displayed.
Hash checks detect accidental corruption, not malicious rewriting by the same OS
user. No multi-user hosting, global process rate limit or public service is claimed.
Changing operator provider does not relabel cached record provenance.

Local CIF import uses bounded base64 only to this computer's loopback API, never
to a provider. Export returns the exact validated cached original bytes, with a
safe generated filename; no arbitrary file route exists. Credentials, user CIFs,
downloads, coordinates, genuine predictions, screenshots and cache stay local.
Deterministic tests use test-only local response doubles and the previously
permitted CIFs. Real-provider smoke requires an explicit `--online` command and
has separate receipts; it is never part of ordinary browser/scientific regression.
