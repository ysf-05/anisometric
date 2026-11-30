import { test } from "node:test";
import assert from "node:assert/strict";
import {
  fixtures,
  lookupPreview,
  samplePool,
  savedRanking,
  parseCandidateInput,
  exportShortlist,
  safeCsv,
  evidence,
} from "../src/data/adapter.ts";
const BG = "experimental_bandgap_eV",
  TC = "critical_temperature_K";
test("explicit fixture mode; all saved responses remain synthetic", () => {
  assert.equal(fixtures.fixture_mode, "synthetic_fixture");
  for (const response of Object.values(fixtures.predictions))
    assert.equal(response.mode, "synthetic_fixture");
  for (const response of Object.values(fixtures.rankings))
    assert.equal(response.mode, "synthetic_fixture");
});
test("supported lookup preserves exact saved values and never predicts an absent formula", () => {
  const saved = lookupPreview("ZnO", BG);
  assert.equal(saved.ok, true);
  assert.deepEqual(saved.response, fixtures.predictions.ZnO);
  assert.equal(lookupPreview("Fe2O3", BG).ok, false);
  assert.equal(lookupPreview("ZnO", TC).ok, false);
});
test("empty, malformed, oversized and variable inputs receive no invented outputs", () => {
  for (const formula of [
    "",
    "ZnO0",
    "Xx2O",
    "Zn1-xO",
    "ZnO".repeat(1000),
    "<script>alert(1)</script>",
  ])
    assert.equal(lookupPreview(formula, BG).ok, false);
});
test("only explicitly saved formula-unit alias is recognised", () => {
  assert.deepEqual(lookupPreview("Zn2O2", BG), lookupPreview("ZnO", BG));
  assert.equal(lookupPreview("Zn3O3", BG).ok, false);
});
test("Tc is conditional and has no inherited band-gap interval", () => {
  const response = lookupPreview("MgB2", TC);
  assert.equal(response.ok, true);
  assert.equal(response.response.units, "K");
  assert.deepEqual(response.response.results[0].uncertainty.intervals, []);
  assert.equal(response.response.results[0].point.analogue_corrected, null);
});
test("saved ranking requires exactly the authored pool and range", () => {
  assert.ok(savedRanking("ensemble_penalty", 3, samplePool, [0.8, 2.5]));
  assert.equal(savedRanking("ensemble_penalty", 3, samplePool, [1, 2]), null);
  assert.equal(savedRanking("ensemble_penalty", 3, ["ZnO"], [0.8, 2.5]), null);
  assert.equal(
    savedRanking("ensemble_penalty", 2, samplePool, [0.8, 2.5]),
    null,
  );
  assert.equal(savedRanking("random", 3, samplePool, [0.8, 2.5]), null);
});
test("saved budget switches preserve complete orders and unique populations", () => {
  for (const strategy of ["point", "ensemble_penalty", "classifier"]) {
    const small = savedRanking(strategy, 1, samplePool, [0.8, 2.5]),
      large = savedRanking(strategy, 5, [...samplePool].reverse(), [0.8, 2.5]);
    assert.deepEqual(
      small.rankings.map((x) => x.canonical_id),
      large.rankings.map((x) => x.canonical_id),
    );
    assert.equal(large.rankings.filter((x) => x.selected).length, 5);
    assert.equal(large.candidate_compositions, 8);
  }
  assert.ok(savedRanking("point", 3, [...samplePool, "Zn2O2"], [0.8, 2.5]));
});
test("local candidate-list and simple CSV import preserve errors and supported identities", () => {
  assert.deepEqual(parseCandidateInput("ZnO\nGaAs\nZnO").formulas, [
    "ZnO",
    "GaAs",
    "ZnO",
  ]);
  assert.deepEqual(
    parseCandidateInput("user_id,formula\na,ZnO\nb,GaAs").formulas,
    ["ZnO", "GaAs"],
  );
  assert.ok(parseCandidateInput("formula,formula\nZnO,ZnO").errors.length);
  assert.ok(parseCandidateInput('formula,user_id\n"ZnO",x').errors.length);
  assert.ok(parseCandidateInput("x".repeat(12001)).errors.length);
});
test("shortlist CSV unambiguously labels invented values and escapes spreadsheet-active strings", () => {
  const row = structuredClone(fixtures.predictions.ZnO.results[0]);
  row.original_formula = '=WEBSERVICE("unsafe")';
  const csv = exportShortlist([row]);
  assert.match(csv, /SYNTHETIC DESIGN PREVIEW/);
  assert.match(csv, /'=WEBSERVICE/);
  assert.equal(safeCsv(" +SUM(A1)"), '"\' +SUM(A1)"');
});
test("periodic identities are complete and chemical graph contains no measurements", () => {
  assert.equal(fixtures.periodic.elements.length, 118);
  assert.equal(
    new Set(fixtures.periodic.elements.map((x) => x.atomic_number)).size,
    118,
  );
  const row = fixtures.predictions.ZnO.results[0];
  assert.equal(row.analogue.experimental_anchor_values_exposed, false);
  assert.ok(!JSON.stringify(row.network).includes("anchor_gap"));
});
test("research evidence is explicitly separate, source-bound and retains primary inconclusiveness", () => {
  assert.equal(evidence.mode, "verified_aggregate_evidence");
  assert.ok(
    evidence.claims.tc_primary_low.value < 0 &&
      evidence.claims.tc_primary_high.value > 0,
  );
  for (const claim of Object.values(evidence.claims)) {
    assert.equal(claim.source_sha256.length, 64);
    assert.equal(claim.wording_supported, true);
  }
});
test("invalid lookup and unsupported controls do not mutate saved scientific DTOs", () => {
  const before = JSON.stringify(fixtures);
  lookupPreview("Fe2O3", BG);
  savedRanking("point", 3, ["Xx"], [0, 9]);
  assert.equal(JSON.stringify(fixtures), before);
});
