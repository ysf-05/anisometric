import { test } from "node:test";
import assert from "node:assert/strict";
import {
  checkPopulation,
  checkPopulationPrediction,
  discovery,
  originForRow,
} from "../src/data/discovery.ts";
const context = {
  method: "single-main-group-species-substitution-v1",
  seed: "GaAs",
  replace_element: "Ga",
};
function pool() {
  return {
    contract: "anisometric-discovery-v1",
    property_id: "experimental_bandgap_eV",
    population_id: "population_" + "a".repeat(64),
    context,
    summary: { population_size: 1 },
    candidates: [
      {
        formula: "AlAs",
        user_id: "candidate-0001",
        canonical_id: "Al:1/2|As:1/2",
        sources: [
          {
            kind: "hypothetical_suggestion",
            source_id: "test",
            original_formula: "AlAs",
            qualification: "Hypothetical only.",
          },
        ],
      },
    ],
  };
}
test("prepared populations require unique Python identities and bounded source records with no property labels", () => {
  assert.equal(checkPopulation(pool()).candidates.length, 1);
  for (const mutate of [
    (p) => (p.contract = "synthetic"),
    (p) => (p.property_id = "critical_temperature_K"),
    (p) => (p.summary.population_size = 2),
    (p) => p.candidates.push(p.candidates[0]),
    (p) => (p.candidates[0].sources[0].kind = "invented"),
    (p) => (p.candidates[0].sources[0].source_url = "http://private/file"),
    (p) => (p.candidates[0].sources[0].point = 1),
    (p) => (p.candidates[0].sources[0].band_gap = 2),
    (p) => (p.population_id = "path"),
  ]) {
    const value = pool();
    mutate(value);
    assert.throws(() => checkPopulation(value));
  }
});
test("genuine prediction agreement checks the entire ordered population and original IDs", () => {
  const source = pool(),
    row = {
      original_formula: "AlAs",
      user_id: "candidate-0001",
      canonical_id: "Al:1/2|As:1/2",
      error: null,
    };
  const value = {
    mode: "live",
    property_id: source.property_id,
    summary: { input_rows: 1 },
    results: [row],
  };
  assert.equal(checkPopulationPrediction(value, source), value);
  for (const mutate of [
    (v) => (v.mode = "synthetic_fixture"),
    (v) => (v.results[0].user_id = "other"),
    (v) => (v.results[0].canonical_id = "other"),
    (v) => (v.summary.input_rows = 128),
    (v) => v.results.push(row),
    (v) => (v.results[0].error = { code: "failure" }),
  ]) {
    const bad = structuredClone(value);
    mutate(bad);
    assert.throws(() => checkPopulationPrediction(bad, source));
  }
  assert.equal(
    originForRow(source, row).candidate.sources[0].kind,
    "hypothetical_suggestion",
  );
  assert.equal(
    originForRow(source, { ...row, original_formula: "GaAs" }),
    undefined,
  );
});
test("source client stays on loopback and rejects a response for another seed or source review", async () => {
  const original = globalThis.fetch;
  const requests = [];
  try {
    globalThis.fetch = async (url, options) => {
      requests.push([url, JSON.parse(options.body)]);
      return new Response(JSON.stringify(pool()), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    };
    await discovery.generate(
      "GaAs",
      "Ga",
      ["Al"],
      {},
      128,
      new AbortController().signal,
    );
    assert.match(
      requests[0][0],
      /^http:\/\/127\.0\.0\.1:\d+\/discovery\/v1\/generate$/,
    );
    assert.equal(requests[0][1].property_id, "experimental_bandgap_eV");
    await assert.rejects(
      discovery.generate(
        "GaP",
        "Ga",
        ["Al"],
        {},
        128,
        new AbortController().signal,
      ),
      /seed/,
    );
    await assert.rejects(
      discovery.review(pool(), [], new AbortController().signal),
      /Review response/,
    );
  } finally {
    globalThis.fetch = original;
  }
});
test("provider and preparation failures stay failures without any fixture substitute", async () => {
  const original = globalThis.fetch;
  try {
    globalThis.fetch = async () =>
      new Response(
        JSON.stringify({
          error: { code: "query_too_broad", message: "Narrow query." },
        }),
        { status: 422 },
      );
    await assert.rejects(
      discovery.documented(
        { include: ["O"] },
        128,
        false,
        false,
        new AbortController().signal,
      ),
      /Narrow query/,
    );
    globalThis.fetch = async () => {
      throw Error("offline");
    };
    await assert.rejects(
      discovery.generate(
        "GaAs",
        "Ga",
        ["Al"],
        {},
        128,
        new AbortController().signal,
      ),
      /Manual discovery/,
    );
  } finally {
    globalThis.fetch = original;
  }
});
test("provenance exports cannot silently substitute another population", async () => {
  const old = globalThis.fetch;
  try {
    globalThis.fetch = async () =>
      new Response(JSON.stringify(pool()), { status: 200 });
    await assert.rejects(
      discovery.export(
        "population_" + "b".repeat(64),
        new AbortController().signal,
      ),
      /selected source population/,
    );
    await assert.rejects(
      discovery.export(pool().population_id, new AbortController().signal, [
        "other",
      ]),
      /selected source population/,
    );
  } finally {
    globalThis.fetch = old;
  }
});
