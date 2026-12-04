# Researcher guide: first 20 external-measurement curation

This is the M8E.1B.0 researcher workflow, not an evaluation interface. It uses the existing seeded 100 pilot and permits adjudication of records 1–20 in their original draw order. The real database starts with20 pending, zero human reviews and zero confirmed measurements. Records21–100 remain retained and locked. All scientific decisions are yours; the assistant has not made confirmations for you.

## Start or resume locally

On the authorised machine, the prepared input, source cache and initial database already exist. Do not initialise again or replace a database to resume.

```sh
cd /Users/yusufsami/Pythonprojects/BandGapAtlas-m8e1-external-validation
PYTHONPATH=src:secondary:inference:. .venv/bin/python -m research.curation.server serve \
  --db results/milestone8e1b0/local/researcher-first20/reviews.sqlite --port 8781
```

Open **http://127.0.0.1:8781/**. Use that exact host; `localhost`, LAN hosts and cross-origin API access are rejected. If already running, open the URL. Ctrl-C stops this tool. Restarting opens the same database and pauses outstanding timers; it does not reset reviews. Existing Anisometric application servers are separate and unchanged. No additional dependencies were installed.

The 4 December launch adds a **Prepared review brief** for each original record,
in the same first20 order. Read its provisional assessment, reasons, measurement/
composition context, remaining checks and attributed source summaries before
adjudicating. Exact matching paragraphs and their references are displayed for
the two permission-checked cached articles. Other records retain their original
extraction and available bibliographic/source-preview evidence; missing primary
passages or measurement details remain explicitly unresolved. Bibliographic
metadata cover19 source DOIs; one record has no DOI. No complete primary-source
verification of all20 is claimed. Notes distinguish optical analysis of measured
spectra from purely theoretical calculations and keep background values,
property/formula associations and original experimental provenance separate.

Briefs live in a separate ignored, checksum-bound `assistance/` packet beside the
existing database. They are bound to its immutable source snapshot, original
pilot checksum and ordered20 identities; a mismatch fails visibly. They never
change the pilot/source snapshot, fill adjudication fields, save a draft, confirm
the cutoff or create a human decision. Their proposed-date recommendations are
conditional on your choice of temporal criterion. Opening the page starts at
record1. **Study setup** and **Submit my adjudication** remain explicit human
actions; no notes are approvals.

The database and cached sources live under ignored `results/milestone8e1b0/local/`. Treat these files as private research data, including exports. Back up that directory locally with the server stopped. Do not add it to Git, upload screenshots/extracts to external AI tools or publish records.

## Review a record

1. Open **Study setup** and enter your identity or researcher role. The proposed **inclusive 1 January2019 cutoff** comes from the earlier draft and remains unconfirmed until you acknowledge it. Confirm an agreed cutoff before eligible adjudications. The cutoff locks after the first submitted decision action; resolve it first. Confirmation establishes a study criterion, not any observation's eligibility.
2. Work through the existing order. Inspect the original extraction and source-article DOI/date. Those are leads: a source article may quote an older experiment or report a calculation. Benchmark absence and a recent article date do not establish independent measurement. The displayed identity membership pertains to the provisional extraction; a corrected formula may change it.
3. Follow the DOI to a lawful source, or use **Show licensed local original text** when available. The local viewer shows plain text with licence and original XML hash. Use your browser's Find command. Exact extracted-sentence locations and article references are provisional leads. A sentence in Background does not identify a newly measured value. Trace to the original experiment and record its actual section, table, figure, page and reference chain. Do not bypass access controls. No cached text does not establish a paywall or invalidity.
4. **Copy extracted fields into draft** saves typing for formula/value/units. It supplies provisional fields only: it never answers criteria, fills the original measurement DOI/date or confirms a record. Formula counts converted by the frozen identity policy remain provisional; resolve ambiguous composition, phase or doping notation against the source. Ranges do not acquire invented midpoints. Native unit labels remain visible; record the verified original units explicitly.
5. Answer every applicable evidence criterion yes/no/unknown. Supply the verified composition, original measurement DOI and first-report date, value/units and available method/transition/sample/phase/temperature/pressure. Keep missing fields blank; the source panel explicitly marks unavailable metadata. Never assume ambient conditions. Dates accept YYYY, YYYY-MM or YYYY-MM-DD, preserving source precision. Eligible requires a positive finite singleton and date precision establishing the cutoff; this is the draft primary-population criterion, not a diagnosis that zero labels are metals.
6. Assess duplicate **measurements** separately from duplicate compositions. Potential canonical-composition associations are suggestions only. If establishing a duplicate, choose its retained pilot target and explain the shared experimental provenance. All 100 record numbers are selectable as targets, but values outside the first 20 remain locked. Self-links/cycles are rejected; neither row is merged or deleted. Unreviewed target records do not themselves become confirmed.
7. Choose **eligible**, **excluded**, **uncertain**, **access blocked** or **pending**. Eligible requires every evidence criterion yes, a distinct-measurement judgement and verified formula/value/units/original DOI/date. Missing method or sample metadata must be discussed in your comparability/provenance judgement, not invented. Blocked access remains unresolved, rather than scientific ineligibility by default. Record reasons, source/access locations and relevant error tags. The software cannot establish that you actually inspected the source.
8. Check the record-specific human attestation and click **Submit my adjudication** only when it is your judgement. The checkbox resets after loading/saving a record. The tool never submits a review automatically. You may revise a decision; prior versions stay in the audit trail. A pending submission does not count toward20 completed reviews. Drafts remain separate from the last adjudication and never count as confirmation.

## Pause, resume and effort

Use **Start/resume tool timer** while actively using the tool. It records bounded visible-page heartbeat time, pauses when hidden or navigating and drops gaps longer than 30 seconds. Restarting does not accrue unattended time. This is not proof of attention; it can undercount real effort. Off-tool reading, reference tracing and lawful-access work require the separate **actual source-reading/off-tool minutes** entry with your role and reason. Avoid double-counting visible-tool time. Check effort completeness only if the recorded tool plus separately reported time covers your work on that record.

**Save draft**, **Save draft and next**, **Previous** and queue navigation preserve drafts locally. **Pause timer and save draft** supports a break. Save before closing; a browser warning protects unsaved edits. Returning resumes the saved draft. Conflicting saves from another tab return a stale-version error; reload and reconcile instead of overwriting. Prefer one tab.

## Progress, reporting and private audit

The progress panel keeps a fixed20 denominator, including rejected/blocked/uncertain observations. A full report appears only after all 20 have nonpending explicit human decisions. It includes eligible/excluded/unresolved counts, researcher-recorded source access/error tags/provenance completeness, verified eligible unique compositions/systems and recorded effort. Nonempty metadata fields are *supplied completeness*, not independent metadata validation; unknown fields should remain blank. Source-access success requires your yes answer, not a successful metadata download.

Retention is record-weighted with a descriptive Wilson95 interval that assumes independent Bernoulli observations. Repeated compositions, publications and systems limit that assumption. It is not a model-performance estimate, a composition-yield confidence interval or a claim of cohort feasibility. Uncertain/blocked records remain in the denominator. The remaining80-record workload projection uses all 20 actual recorded times only when all 20 effort-completeness acknowledgements and positive times exist; otherwise it remains unavailable. All projections are preliminary.

**Save private decision audit export locally** writes the full decision/time/audit JSON beside the ignored database, never into a public download or Git path. It returns a basename and SHA256. The append-only audit stores timestamps, versions, settings acknowledgements, decisions and time actions. Its hash chain detects accidental inconsistencies; it is not external notarisation or authentication of human identity. Do not expose the loopback server through a proxy or tunnel.

For a fresh aggregate progress file (choose a new filename each time):

```sh
PYTHONPATH=src:secondary:inference:. .venv/bin/python -m research.curation.server summary \
  --db results/milestone8e1b0/local/researcher-first20/reviews.sqlite \
  --output results/milestone8e1b0/progress_after_session_01.json
```

This output excludes record identities, values, source associations, free-text decisions and reviewer names. Inspect any proposed sharing manually. The checked-in `progress_ready.json` is the delivery snapshot, not a live progress counter. Summaries/exports do not interrupt an active timer; server restart does.

## Preparation and tests for maintainers

Preparation is already completed; these commands are for a new preserved workflow after verifying prerequisites. They refuse overwrites and do not reconstruct missing original artifacts. Keep the original seeded pilot SHA256 `6e2505916fb271990266be2a8ec31da9c684358ac1aa01d8a6ef52eef517d401`.

```sh
# Optional bounded public-DOI collection; no formulas, values or benchmark IDs leave the machine.
PYTHONPATH=src:secondary:inference:. .venv/bin/python -m research.curation.evidence collect \
  --online --output results/milestone8e1b0/local/evidence_new_session
PYTHONPATH=src:secondary:inference:. .venv/bin/python -m research.curation.evidence prepare \
  --science-root /Users/yusufsami/Pythonprojects/BandGapAtlas \
  --evidence results/milestone8e1b0/local/evidence_new_session \
  --output results/milestone8e1b0/local/prepared_new_session
PYTHONPATH=src:secondary:inference:. .venv/bin/python -m research.curation.server init \
  --prepared results/milestone8e1b0/local/prepared_new_session/prepared.json \
  --db results/milestone8e1b0/local/researcher_new_session/reviews.sqlite

# Synthetic-only state/API/source tests and earlier feasibility regression.
PYTHONPATH=src:secondary:inference:. .venv/bin/python -m pytest -q \
  tests/test_curation.py tests/test_external_feasibility.py
# Synthetic-only browser suite; requires existing Playwright and installed Chrome.
PYTHONPATH=src:secondary:inference:. .venv/bin/python -m research.curation.testing.run_browser \
  --node-modules /Users/yusufsami/Pythonprojects/BandGapAtlas-m8d2-materials-discovery/apps/anisometric/node_modules \
  --output results/milestone8e1b0/local/browser_new_session
```

No browser-test URL can be configured: the harness creates its own synthetic database and ephemeral loopback server, checks its synthetic label before actions and never uses the researcher database. Do not run automated reviews against the real workflow. Do not load predictive models, evaluate external outcomes, build the full cohort or advance the scientific conclusions. Stop for researcher-led verification and review of the initial20 outcomes.
