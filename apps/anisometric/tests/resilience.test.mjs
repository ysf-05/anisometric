import { test } from "node:test";
import assert from "node:assert/strict";
import { niceScale } from "../src/components/chartScale.ts";
import { live, friendlyError } from "../src/data/live.ts";
import { predictionProblem } from "../src/data/predictionGuard.ts";
import {
  DRAFT_KEY,
  hasWork,
  loadDraft,
  saveDraft,
} from "../src/data/sessionDraft.ts";
import { defaultExploration, defaultRecipe } from "../src/data/projects.ts";

const row = (extra = {}) => ({
  row_index: 0,
  user_id: "single",
  original_formula: "ZnO",
  canonical_id: "O:1/2|Zn:1/2",
  warnings: [],
  error: null,
  point: { base: 3.42 },
  uncertainty: {
    intervals: [
      { lower: 2.1, upper: 4.7, level: 0.9, compatible_point: "e1a" },
    ],
  },
  ...extra,
});
const body = (results = [row()], extra = {}) => ({
  schema_version: "2.0.0",
  mode: "live",
  property_id: "experimental_bandgap_eV",
  model_version: "v2",
  units: "eV",
  summary: { input_rows: results.length, valid_rows: results.length },
  provenance: {},
  results,
  ...extra,
});

test("niceScale returns promptly for non-finite and extreme bounds", () => {
  for (const [low, high] of [
    [0, NaN],
    [NaN, NaN],
    [0, Infinity],
    [-Infinity, Infinity],
    [-1e308, 1e308],
    [0, 1e300],
    [0, "abc"],
    [0, 5e-324],
    [1e15, 1e15 + 1],
    [3.4, 3.4000000000000004],
  ]) {
    const started = Date.now();
    const scale = niceScale(low, high);
    assert.ok(Date.now() - started < 200, `${low}, ${high} took too long`);
    assert.ok(scale.max > scale.min, `${low}, ${high} has no extent`);
    assert.ok(scale.ticks.length <= 6);
    assert.ok(
      [scale.min, scale.max, ...scale.ticks].every(Number.isFinite),
      `${low}, ${high} produced a non-finite axis`,
    );
  }
  assert.ok(niceScale(0, 4.72, Infinity).ticks.length <= 6);
  assert.ok(niceScale(0, 4.72, 0).ticks.length >= 2);
});

test("a well-formed prediction passes and malformed ones are named", () => {
  assert.equal(predictionProblem(body(), 1), null);
  assert.equal(
    predictionProblem(
      body([
        row({
          error: { code: "invalid_formula", message: "No." },
          point: null,
          canonical_id: null,
        }),
      ]),
      1,
    ),
    null,
  );
  const broken = [
    null,
    [],
    "text",
    body("not a list"),
    body([null]),
    body([]),
    body([row(), row()]),
    body([row({ point: null })]),
    body([row({ point: { base: "3.4" } })]),
    body([row({ point: { base: NaN } })]),
    body([row({ point: { base: 1e308 } })]),
    body([row({ point: { base: -4 } })]),
    body([row({ original_formula: { nested: true } })]),
    body([row({ warnings: null })]),
    body([row({ error: { code: {}, message: [] } })]),
    body([row({ row_index: 7 })]),
    body([row({ uncertainty: { intervals: "none" } })]),
    body([
      row({ uncertainty: { intervals: [{ lower: 5, upper: 1, level: 0.9 }] } }),
    ]),
    body([
      row({
        uncertainty: {
          intervals: [
            { lower: 8, upper: 9, level: 0.9, compatible_point: "e1a" },
          ],
        },
      }),
    ]),
    body([row()], { units: null }),
    body([row()], { summary: null }),
  ];
  for (const value of broken)
    assert.equal(
      typeof predictionProblem(value, 1),
      "string",
      JSON.stringify(value),
    );
});

test("the client refuses malformed 200 bodies and malformed error bodies", async () => {
  const original = globalThis.fetch;
  const request = {
    property_id: "experimental_bandgap_eV",
    model_version: "v2",
    candidates: [{ formula: "ZnO" }],
    requested_outputs: ["point"],
  };
  const reply = (value, status = 200) => {
    globalThis.fetch = async () =>
      new Response(typeof value === "string" ? value : JSON.stringify(value), {
        status,
      });
  };
  try {
    reply(body());
    assert.equal((await live.predict(request)).results[0].point.base, 3.42);
    for (const bad of [
      body([row({ point: { base: 1e308 } })]),
      body([]),
      body([row(), row({ row_index: 1 })]),
      body("results"),
      "null",
      "[]",
      "<html>gateway</html>",
    ]) {
      reply(bad);
      await assert.rejects(live.predict(request), (error) => {
        assert.equal(error.code, "incompatible_response");
        assert.doesNotMatch(error.message, /\[object Object\]|undefined/);
        return true;
      });
    }
    for (const bad of [
      { error: { code: { a: 1 }, message: ["x"] } },
      { error: "oops" },
      {},
      "not json",
    ]) {
      reply(bad, 500);
      await assert.rejects(live.predict(request), (error) => {
        assert.equal(typeof error.code, "string");
        assert.equal(typeof error.message, "string");
        assert.doesNotMatch(
          `${error.code} ${error.message}`,
          /\[object Object\]|undefined/,
        );
        return true;
      });
    }
  } finally {
    globalThis.fetch = original;
  }
  assert.match(
    friendlyError("canonical_precision_limit", "raw"),
    /fewer decimal places/,
  );
});

test("the session draft round-trips, ignores empty sessions and drops corrupt data", () => {
  const items = new Map();
  const store = {
    getItem: (key) => items.get(key) ?? null,
    setItem: (key, value) => items.set(key, value),
    removeItem: (key) => items.delete(key),
  };
  const empty = {
    version: 1,
    notes: "",
    investigations: [],
    screenings: [],
    structures: {},
    shortlistName: "Main shortlist",
    lists: {},
    shortlist: {},
    recipe: defaultRecipe(),
    exploration: defaultExploration(),
    formula: "",
    property: "experimental_bandgap_eV",
    response: null,
    analysisIndex: 0,
    discoverySession: { text: "", response: null },
    exploreSource: "investigate",
    populations: [],
    comparisons: [],
  };
  assert.equal(hasWork(empty), false);
  assert.equal(saveDraft(empty, store), true);
  assert.equal(items.size, 0);
  assert.equal(loadDraft(store), null);

  const response = body();
  const working = {
    ...empty,
    formula: "ZnO",
    response,
    notes: "check ZnO",
    shortlist: { "k:v2:ZnO": { response, row: response.results[0] } },
  };
  assert.equal(saveDraft(working, store), true);
  const restored = loadDraft(store);
  assert.equal(restored.formula, "ZnO");
  assert.equal(restored.notes, "check ZnO");
  assert.equal(restored.response.results[0].point.base, 3.42);
  assert.deepEqual(Object.keys(restored.shortlist), ["k:v2:ZnO"]);

  // Clearing the work clears the stored copy.
  saveDraft(empty, store);
  assert.equal(items.size, 0);

  for (const corrupt of ["{", "null", '{"state":{"version":9},"packets":{}}']) {
    items.set(DRAFT_KEY, corrupt);
    assert.equal(loadDraft(store), null);
    assert.equal(items.has(DRAFT_KEY), false);
  }
  const full = {
    ...store,
    setItem: () => {
      throw new Error("quota");
    },
  };
  // A save that does not fit leaves the last stored copy in place.
  saveDraft(working, store);
  assert.equal(saveDraft(working, full), false);
  assert.equal(loadDraft(store).formula, "ZnO");
  assert.equal(loadDraft(null), null);
});
