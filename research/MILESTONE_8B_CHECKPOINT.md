# Milestone 8B — local scientific integration

2 December 2026. The researcher's explicit M8B instruction supersedes the M8A
stop boundary for local implementation only. No merge, PR closure, deployment,
public release or subsequent milestone is authorised.

## Design consolidation

Started from a clean checkout of `design/8a1-replit`, exactly the reviewed PR #1
head `495549d1d4b186a341f07a5bb6babcbd90778264`. Fetched origin; `main` remained
`81a6babe11f698139226f26ffdc4fb7b08f31c62`. No newer changes existed on either
reference. Isolated branch: `codex/m8b-local-integration`. PR #1 stays open.

Preserved lowercase Newsreader identity, blue starting accent, blue/purple,
light/dark, abstract wireframes, search and navigation. View changes now clear
transient search-focus quieting independently of the deliberate pause setting.
Browser regression covers keyboard submission, home and hash navigation,
explicit pause and reduced-motion preferences.

New browser-computed contrast evidence covers both accents/themes and landing
and workspace surfaces, including landing overrides and conservative gradient
endpoints. It found muted text at 4.498:1 on light secondary surfaces; darkened
that semantic token slightly. Existing M8A receipts and review images remain
unchanged. New evidence: `results/milestone8b/design_contrast.json` and
`design_integrity.json`. This is text contrast verification, not a full
accessibility certification.

Consolidation preserves all existing nonapplication tracked paths except the
`.gitignore` append for private M8B outputs. Fixture adapter/bytes and aggregate
evidence are identical to baseline. All 33 serving-file hashes match the
independently committed M7 receipt. The pinned runtime loads the genuine registry
without reconstruction or fitting. Restricted query outputs stay in ignored
`results/milestone8b/local/`.

## Increment 1 — genuine prediction boundary

Design consolidation revision: `21f5010`. Added a separate
`inference/local_scientific_api` package; no existing scientific-engine file is
changed. Default browser mode is live. Explicit `?mode=synthetic` activates the
preserved development application; transport failures never do so. Research
reads the unchanged aggregate evidence directly, separately from fixture data.

Single and complete batch prediction now use the verified registry/model and
service responses, preserving user IDs, canonical duplicate mappings, individual
formula errors, warnings, unavailable outputs and provenance. CSV parsing and
spreadsheet-safe exports execute in Python. Selection and shortlists use
service-returned property/model/canonical identities, with no fixture lookup.
Loading, unavailable and failure states are visible. Edited input discards old
outputs; generation/abort guards reject late responses. Client abort does not
cancel an in-flight Python calculation.

Actual increment checks: 12 HTTP tests passed (exact direct-service agreement,
CSV/error/identity handling, capability limits, safe exports, missing-service and
failure redaction, host/origin/static isolation, body/workload limits and busy
worker); 13 frontend tests passed; 3 genuine-browser workflows passed; TypeScript
and production build passed. Browser workflows exercise genuine single/batch,
conditional Tc, malformed and mixed CSV, duplicates/user IDs, live selection,
shortlist export and an unavailable registry. No scientific experiment was rerun.
