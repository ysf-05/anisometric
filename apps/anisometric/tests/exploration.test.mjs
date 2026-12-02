import { test } from "node:test";
import assert from "node:assert/strict";
import {
  sourceCandidates,
  explorationKey,
  checkProjection,
  checkPeriodic,
  checkNetwork,
  candidateInputCsv,
  scheduleRequest,
} from "../src/data/exploration.ts";
import { operatorEndpoint, live, RequestGate } from "../src/data/live.ts";

// Transport test doubles contain identity metadata only, not scientific values.
function population() {
  return {
    mode: "live",
    property_id: "experimental_bandgap_eV",
    model_version: "test-model",
    provenance: {
      serving_manifest_sha256: "test-manifest",
      training_identity_sha256: "test-training",
    },
    results: [
      {
        row_index: 0,
        user_id: '=first,"quoted"',
        original_formula: "ZnO",
        canonical_id: "test-composition-a",
        error: null,
      },
      {
        row_index: 1,
        user_id: "alias",
        original_formula: "Zn2O2",
        canonical_id: "test-composition-a",
        error: null,
      },
      {
        row_index: 2,
        user_id: "invalid",
        original_formula: "ZnO0",
        canonical_id: null,
        error: { code: "test_invalid" },
      },
    ],
  };
}
function projection(source) {
  return {
    mode: "live",
    property_id: source.property_id,
    model_version: source.model_version,
    provenance: source.provenance,
    display_only: true,
    points: [
      {
        canonical_id: "test-composition-a",
        user_id: "alias",
        coordinates: [0, 0],
      },
    ],
  };
}
function periodic(source) {
  return {
    mode: "live",
    property_id: source.property_id,
    model_version: source.model_version,
    training_identity_sha256: source.provenance.training_identity_sha256,
    candidate_compositions: 1,
    importance_scores: null,
    elements: Array.from({ length: 118 }, () => ({ memberships: [] })),
  };
}

test("Explore requests retain the entire original row order and user IDs, including invalid rows", () => {
  const source = population();
  assert.deepEqual(
    sourceCandidates(source),
    source.results.map((row) => ({
      formula: row.original_formula,
      user_id: row.user_id,
    })),
  );
  assert.ok(candidateInputCsv(source).includes('"=first,""quoted"""'));
  assert.equal(candidateInputCsv(source).split("\n").length, 4);
  const before = explorationKey(source);
  source.results[1].user_id = "different";
  assert.notEqual(explorationKey(source), before);
  assert.throws(
    () => sourceCandidates({ ...source, mode: "synthetic_fixture" }),
    (error) => error.code === "incompatible_response",
  );
});
test("projection guards reject changed properties, models, populations, provenance and malformed coordinates", () => {
  const source = population(),
    good = projection(source);
  assert.equal(checkProjection(good, source), good);
  for (const change of [
    { mode: "synthetic_fixture" },
    { property_id: "critical_temperature_K" },
    { model_version: "other" },
    { points: [] },
    { provenance: { serving_manifest_sha256: "other" } },
    { points: [{ ...good.points[0], user_id: "lost-ID" }] },
    { points: [{ ...good.points[0], coordinates: [NaN, 0] }] },
    { points: [good.points[0], good.points[0]] },
  ])
    assert.throws(() => checkProjection({ ...good, ...change }, source));
});
test("periodic guards bind complete canonical population and training reference without importance scores", () => {
  const source = population(),
    good = periodic(source);
  assert.equal(checkPeriodic(good, source), good);
  for (const change of [
    { candidate_compositions: 2 },
    { training_identity_sha256: "other" },
    { importance_scores: {} },
    { elements: [] },
    {
      elements: [
        ...good.elements.slice(1),
        { memberships: [{ canonical_id: "foreign" }] },
      ],
    },
  ])
    assert.throws(
      () => checkPeriodic({ ...good, ...change }, source),
      (error) => error.code === "incompatible_population",
    );
});
test("selected network requires the exact original user identity and model provenance", () => {
  const source = population(),
    row = source.results[1];
  const response = { ...source, results: [row] };
  assert.equal(checkNetwork(response, source, row), row);
  assert.throws(() =>
    checkNetwork(
      { ...response, results: [{ ...row, user_id: "other" }] },
      source,
      row,
    ),
  );
  assert.throws(() =>
    checkNetwork(
      { ...response, results: [{ ...row, canonical_id: "foreign" }] },
      source,
      row,
    ),
  );
});
test("operator configuration stays on loopback and network client rejects unsafe or synthetic responses", async () => {
  assert.equal(operatorEndpoint("8766"), "http://127.0.0.1:8766");
  for (const value of [
    "0",
    "65536",
    "https://outside.example",
    "8766/path",
    "-1",
    "1e3",
  ])
    assert.throws(
      () => operatorEndpoint(value),
      (error) => error.code === "operator_configuration",
    );
  const original = globalThis.fetch;
  try {
    globalThis.fetch = async () =>
      new Response(
        JSON.stringify({
          schema_version: "1.0.0",
          mode: "live",
          results: [{ point: { pure_strict: 1 } }],
        }),
        { status: 200 },
      );
    await assert.rejects(
      live.network({ property_id: "experimental_bandgap_eV", candidates: [] }),
      (error) => error.code === "unsafe_exploration_response",
    );
    globalThis.fetch = async () =>
      new Response(
        JSON.stringify({
          schema_version: "1.0.0",
          mode: "synthetic_fixture",
          results: [],
        }),
        { status: 200 },
      );
    await assert.rejects(
      live.network({ property_id: "experimental_bandgap_eV", candidates: [] }),
      (error) => error.code === "incompatible_response",
    );
  } finally {
    globalThis.fetch = original;
  }
});

test("development mount cleanup cancels a probe before model work starts", async () => {
  const gate = new RequestGate(),
    started = [],
    committed = [],
    failed = [];
  const cleanup = scheduleRequest(
    gate,
    async () => {
      started.push("probe");
      return "probe";
    },
    (value) => committed.push(value),
    (error) => failed.push(error),
  );
  cleanup();
  scheduleRequest(
    gate,
    async () => {
      started.push("mounted");
      return "mounted";
    },
    (value) => committed.push(value),
    (error) => failed.push(error),
  );
  await new Promise((resolve) => setImmediate(resolve));
  assert.deepEqual(started, ["mounted"]);
  assert.deepEqual(committed, ["mounted"]);
  assert.deepEqual(failed, []);
});
