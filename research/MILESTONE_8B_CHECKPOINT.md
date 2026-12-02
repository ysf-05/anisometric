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
