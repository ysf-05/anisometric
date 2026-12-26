import { test } from "node:test";
import assert from "node:assert/strict";
import { cachedCandidates } from "../src/data/structureSelection.ts";
import {
  bandGapExamples,
  temperatureExamples,
  exampleText,
  parseInputs,
} from "../src/data/labExamples.ts";
import { live, scientificPost } from "../src/data/live.ts";
import { metrics } from "../src/data/labMetrics.ts";
import {
  preparePlacement,
  unplottedFormulas,
} from "../src/data/researchPlacement.ts";

test("placement submits at most 12 nonempty formulas and identifies missing rows by input ID", () => {
  assert.deepEqual(preparePlacement(" ,\n"), { formulas: [], omitted: 0 });
  assert.deepEqual(preparePlacement(" ZnO ,\n GaN "), {
    formulas: ["ZnO", "GaN"],
    omitted: 0,
  });
  const entries = ["ZnO", "Zn2O2", "not valid", ...Array(10).fill("GaN")];
  const { formulas, omitted } = preparePlacement(entries.join(", "));
  assert.deepEqual(formulas, entries.slice(0, 12));
  assert.equal(omitted, 1);
  assert.deepEqual(
    unplottedFormulas(formulas.slice(0, 3), [{ user_id: "1" }]),
    ["ZnO", "not valid"],
  );
  assert.deepEqual(unplottedFormulas(["ZnO"], []), ["ZnO"]);
  assert.deepEqual(unplottedFormulas(["ZnO"], [{ user_id: "0" }]), []);
});

test("RMSE avoids overflow and underflow from squaring finite errors", () => {
  assert.equal(metrics([]), null);
  assert.equal(metrics([{ pred: 0, ref: 0 }]).rmse, 0);
  assert.equal(
    metrics([
      { pred: 4, ref: 1 },
      { pred: 0, ref: 4 },
    ]).rmse,
    Math.sqrt(12.5),
  );
  assert.equal(
    metrics([
      { pred: 0, ref: 1e200 },
      { pred: 0, ref: 1e200 },
    ]).rmse,
    1e200,
  );
  assert.equal(metrics([{ pred: 0, ref: 1e-200 }]).rmse, 1e-200);
  assert.equal(
    metrics([{ pred: Number.MAX_VALUE, ref: -Number.MAX_VALUE }]).rmse,
    Infinity,
  );
});

test("verified COD references remain available when query metadata is missing or incomplete", () => {
  const record = (provider_id, kind = "cod") => ({ kind, provider_id });
  const records = [
    record("9000002"),
    record("9000001"),
    record("9000002"),
    record("9000003", "user"),
    record("bad"),
  ];
  assert.deepEqual(
    cachedCandidates([], records).map((c) => c.id),
    ["9000001", "9000002"],
  );
  assert.deepEqual(
    cachedCandidates(
      [{ cod_id: "9000002", temperature_K: "293" }, { cod_id: "9000004" }],
      records,
    ).map((c) => c.id),
    ["9000002", "9000001"],
  );
  assert.deepEqual(cachedCandidates([], [record("9000001", "user")]), []);
});
test("both lab presets contain attributable references in matching units", () => {
  for (const examples of [bandGapExamples, temperatureExamples]) {
    const parsed = parseInputs(exampleText(examples), examples);
    assert.equal(parsed.length, 6);
    for (const [i, r] of parsed.entries()) {
      assert.equal(r.formula, examples[i].formula);
      assert.equal(r.reference, examples[i].value);
      assert.match(r.citation.url, /^https:\/\//);
      assert.equal(r.referenceError, "");
    }
  }
  assert.equal(parseInputs("GaAs", temperatureExamples)[0].reference, null);
});
test("custom references take precedence, including zero, without silently correcting invalid data", () => {
  const [known, custom, zero, invalid, unknown] = parseInputs(
    "GaAs\nGaAs, 1.32\nSi, 0\nGaN, -2\nXx",
    bandGapExamples,
  );
  assert.equal(known.reference, 1.424);
  assert.equal(custom.reference, 1.32);
  assert.equal(custom.citation, undefined);
  assert.equal(zero.reference, 0);
  assert.equal(zero.citation, undefined);
  assert.equal(invalid.reference, null);
  assert.ok(invalid.referenceError);
  assert.equal(unknown.reference, null);
});
test("switching compounds waits for dispatched work and discards stale responses", async (t) => {
  const first = new AbortController();
  let releases = [],
    calls = 0;
  t.mock.method(globalThis, "fetch", async (_url, { signal }) => {
    calls++;
    if (calls === 1)
      await new Promise((resolve) => {
        releases.push(resolve);
        signal.addEventListener("abort", resolve);
      });
    return Response.json({
      schema_version: "2.0.0",
      mode: "live",
      results: [],
    });
  });
  const previous = live.network(
    { property_id: "experimental_bandgap_eV", candidates: [] },
    first.signal,
  );
  await new Promise((resolve) => setImmediate(resolve));
  first.abort();
  const stale = assert.rejects(previous, { name: "AbortError" });
  const next = live.network({
    property_id: "experimental_bandgap_eV",
    candidates: [],
  });
  await new Promise((resolve) => setImmediate(resolve));
  assert.equal(calls, 1);
  releases[0]();
  await stale;
  await next;
  assert.equal(calls, 2);
});

test("matching measurements stay user-supplied and only bare presets are cited", () => {
  const [published, explicit, hex] = parseInputs(
    "GaAs\nGaAs,1.424\nZnO,0x10",
    bandGapExamples,
  );
  assert.equal(published.citation, bandGapExamples[0]);
  assert.equal(explicit.reference, published.reference);
  assert.equal(explicit.citation, undefined);
  assert.ok(hex.referenceError);
});

for (const route of [
  "projections",
  "periodic-summary",
  "comparisons",
  "rankings",
  "exports/rankings",
  "research/representation",
]) {
  test(`aborting ${route} keeps the worker reserved and skips cancelled queued work`, async (t) => {
    const running = new AbortController(),
      waiting = new AbortController();
    const { promise, resolve } = Promise.withResolvers();
    const signals = [];
    t.mock.method(globalThis, "fetch", async (_, { signal }) => {
      signals.push(signal);
      await promise;
      return Response.json({ schema_version: "2.0.0", mode: "live" });
    });
    const path = `/v1/${route}`;
    const first = scientificPost(path, {}, running.signal);
    const queued = scientificPost(path, {}, waiting.signal);
    await new Promise((done) => setImmediate(done));
    running.abort();
    waiting.abort();
    assert.equal(signals.length, 1);
    assert.equal(signals[0].aborted, false);
    resolve();
    await Promise.all(
      [first, queued].map((p) => assert.rejects(p, { name: "AbortError" })),
    );
    await scientificPost(path, {});
    assert.equal(signals.length, 2);
  });
}
