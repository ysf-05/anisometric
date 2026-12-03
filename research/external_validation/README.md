# External band-gap feasibility pipeline — M8E.1A only

The current researcher instruction authorises source/rights/provenance investigation,
permitted local acquisition, identity overlap and a seeded pilot. **No external
prediction, error/coverage/ranking evaluation, model loading/refit, recalibration,
protected-outcome analysis or application feature change is implemented here.**

Baseline is the completed M8D.2 gate `a0b369ec5cb17c7b451c65d446cb0c42d67ede63`;
branch `research/m8e1-external-validation`. The audit plan was committed before
acquisition in `b5bc33e`; it is an application-independent feasibility plan, not
an evaluation preregistration. This folder and its new tests are separate from
frozen `src/`, `secondary/`, `inference/` and the Anisometric app.

## Prerequisites and offline reproduction

Use the preserved Python3.11 `.venv` and unchanged requirements lock. No package,
API credential, cloud service or global install was added. Private original
identity/split files must already be present with their committed checksums.
A clone alone does not contain them; missing/mismatched files stop the audit,
without reconstruction, model export or downloads of original benchmark data.

```bash
cd /Users/yusufsami/Pythonprojects/BandGapAtlas-m8e1-external-validation
export PYTHONPATH="$PWD/src:$PWD/secondary:$PWD/inference"
.venv/bin/python -m pytest -q tests/test_external_feasibility.py
.venv/bin/ruff check research/external_validation tests/test_external_feasibility.py
.venv/bin/ruff format --check research/external_validation tests/test_external_feasibility.py
.venv/bin/python research/external_validation/pipeline.py \
  --archive results/milestone8e1a/local/dong_cole_v1.zip \
  --science-root /Users/yusufsami/Pythonprojects/BandGapAtlas \
  --local-output results/milestone8e1a/local/audit-review \
  --summary-output results/milestone8e1a/local/identity-review.json
.venv/bin/python research/external_validation/verify_integrity.py \
  --science-root /Users/yusufsami/Pythonprojects/BandGapAtlas \
  --output results/milestone8e1a/local/integrity-review.json
```

Choose fresh output names for each run: source bytes, local reviews and historic
receipts are never overwritten. Current retained identity run is `audit-committed`;
aggregate evidence under `results/milestone8e1a/` identifies the final tested code,
input/archive/member hashes, exact source order and seeded position digest.

## Explicit, permission-gated network steps

Only if the retained archive is absent and the same version/licence remains
available, acquire the specified public deposit:

```bash
.venv/bin/python research/external_validation/acquire.py --online \
  --destination results/milestone8e1a/local/dong_cole_v1.zip
```

The Figshare DOI/version and file31781996 must match. Dataset **and file-specific**
landing-page JSON-LD must explicitly say MIT before retrieval. The old v2 API
licence object is empty, so its field is not treated as permission. Both evidence
responses are retained locally and hashed. Source-size/transfer-MD5 checks and
local SHA-256 identify the exact archive; MD5 is not a substitute for frozen
scientific trust. The filename's `v2` is not a Figshare version: the deposit is
`10.6084/m9.figshare.14079863.v1`. Code archive/MongoDB contents are not executed.

`network.py` allows only documented HTTPS destinations, public DNS, bounded bytes,
socket/deadline/redirect counts and the exact observed Figshare artifact redirect.
No cookies, credentials or automatic retries. On this date Figshare redirects that
file to a specific Cloudflare R2 object. Other objects/hosts remain refused; any
future hosting change requires inspection. The first request refused that redirect. Its public Location metadata was
inspected before adding only the exact host/object. That refusal and subsequent
source-route failures remain in local logs; unknown destinations stay refused.

An optional explicit ten-source DOI/OA-route probe uses only **public external
source DOIs** from the seeded pilot. It never sends private benchmark identities,
formula lists, scientific outputs or source excerpts:

```bash
.venv/bin/python research/external_validation/provenance_probe.py --online \
  --pilot results/milestone8e1a/local/audit-committed/pilot_researcher_review.json \
  --local-output results/milestone8e1a/local/source-probe-review \
  --summary-output results/milestone8e1a/local/source-probe-review.json
```

Crossref gives bibliographic metadata/dates, not measurement dates or verified
experimental provenance. Europe PMC is a limited OA-route index, not a complete
materials-literature access test. All route failures persist; absence from it is
not a paywall diagnosis. The original ten-source probe and later explicit licensed
follow-up are distinct receipts, never replacement results. The optional
`inspect_licensed_source.py --online` consumes retained pilot, Crossref-probe and
Europe-PMC metadata, checks the same DOI and explicit CC licence, and attempts one
bounded licensed original XML retrieval. Its CLI documents required paths via
`--help`. It can identify exact sentence sections; it never confirms a human review.

## Identity and schema method

Read only selected original identity columns from checksum-bound audited metadata
and primary chemical-system active roles:4604 source rows,4601 canonical
compositions, train/development/calibration/test identities. Recompute their
identities with unchanged Python policy; verify complete role coverage/equivalent-
composition grouping. No original targets, model arrays or protected predictions
are selected. Keep both fitting-system and entire-benchmark-system familiarity.

External `Name` is retained. Validate it with existing frozen band-gap syntax/
canonicalisation. Separately serialize author-provided `Composition` counts in
plain decimal **without rounding** and validate with the same policy. Do not
extract stoichiometry from arbitrary names, invent formulas or drop tiny dopants.
Disagreeing valid name/count identities are unresolved. If only upstream-normalized
counts parse, mark the identity as provisional upstream interpretation, not a
confirmed original formula. Report original-name-only schema bounds separately.

The deposited `ElectronVolt^(1.0)` unit is its documented normalized eV representation.
Preserve singleton versus range values, zeros, negatives and missing fields; no
range midpoint or unit/temperature/pressure/method/phase is invented. A source
row index is an extraction identity, **not** an independent sample/measurement ID.
A repeated DOI/composition/value tuple only flags potential repeated mentions.
Neither canonical deduplication nor numerical equality proves measurement duplication.

Exact identity cohorts: A known benchmark composition (new-measurement independence
unverified), B unseen composition in a familiar **fitting** system, C unseen
composition in an unseen fitting system. The primary future proposal is B+C;
these are identity strata, never eligibility, novelty or temporal certification.
Near-duplicate total-variation distance uses exact elemental fractions within
the same benchmark chemical system. Its fixed bins are descriptive, not a merge,
exclusion rule, learned metric or model-based selection procedure.

The100-record uniform original-position pilot uses `random.Random(20261203)` and
retains draw order, aliases and source associations. It is **not** a uniform sample
of unique unseen compositions or papers. Lexical cues are conservative triage;
absence of calculation/quotation cues is not experimental proof. Provisional
schema candidates still require original-source review. `confirmed_eligible`
requires an independent researcher entry, evidence locator, date, provenance/
conditions and rights decision. Automation never assigns it.

## Private review material and handoff

All archives, source metadata/full text, identity indices and pilot JSON/CSV are
ignored in `results/milestone8e1a/local/`. Current review material:

- `audit-committed/pilot_researcher_review.json` and `.csv`: full retained source
  association, identity origin, exact flags, proposed identity cohort, triage and
  blank verification/conditions/source-date/reviewer fields.
- `source-probe-first/pilot_with_source_metadata.json`: the same pilot enriched
  for ten distinct source DOI routes, without changing its eligibility status.
- Source inspection directories/receipts retain attempts and any permission-checked
  text separately; no automated assessment is called independent human verification.

Review a new local annotation copy; do not edit acquired source bytes, seeded
original pilot or historical receipts. Record original measurement DOI/sample,
quoted/calculated/new-measurement judgement, method/phase/form/conditions, temporal
basis, reviewer/date, primary-source locator and permissions. Preserve disagreement
and missing metadata. No source record, restricted identity or extract is committed.
Share only aggregate counts, methods, public dataset citations and cryptographic
receipts. No external dataset is used to tune or select by predictive accuracy.

See [feasibility](../MILESTONE_8E1A_FEASIBILITY.md),
[source/permissions audit](../EXTERNAL_DATASET_SOURCE_AUDIT.md) and
[future protocol draft](../EXTERNAL_VALIDATION_PROTOCOL_DRAFT.md).
Stop before M8E.1B or any predictive evaluation.
