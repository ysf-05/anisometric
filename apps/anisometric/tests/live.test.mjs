import { test } from "node:test";
import assert from "node:assert/strict";
import {
  ApiError,
  RequestGate,
  live,
  supportedStrategies,
} from "../src/data/live.ts";

function deferred() {
  let resolve, reject;
  const promise = new Promise((a, b) => {
    resolve = a;
    reject = b;
  });
  return { promise, resolve, reject };
}
test("replaced requests, late failures and invalidated unmounts cannot overwrite current state", async () => {
  const gate = new RequestGate(),
    commits = [],
    failures = [];
  const old = deferred(),
    current = deferred();
  let firstSignal;
  const a = gate.run(
    (signal) => {
      firstSignal = signal;
      return old.promise;
    },
    (v) => commits.push(v),
    (e) => failures.push(e),
  );
  const b = gate.run(
    () => current.promise,
    (v) => commits.push(v),
    (e) => failures.push(e),
  );
  assert.equal(firstSignal.aborted, true);
  current.resolve("current genuine response");
  await b;
  old.reject(new Error("late failure"));
  await a;
  assert.deepEqual(commits, ["current genuine response"]);
  assert.deepEqual(failures, []);
  const late = deferred();
  const c = gate.run(
    () => late.promise,
    (v) => commits.push(v),
    (e) => failures.push(e),
  );
  gate.invalidate();
  late.resolve("stale formula/property/pool");
  await c;
  assert.deepEqual(commits, ["current genuine response"]);
});
test("registry capability and exact window boundaries determine available controls", () => {
  const bg = {
    capabilities: ["ranking", "analogue", "classifiers"],
    windows: { primary: [0.8, 2.5], narrow: [1, 2] },
  };
  assert.ok(supportedStrategies(bg, [0.8, 2.5]).includes("classifier"));
  assert.deepEqual(supportedStrategies(bg, [1.1, 2.2]), [
    "point",
    "ensemble_penalty",
    "random",
  ]);
  assert.deepEqual(
    supportedStrategies({ capabilities: ["base"], windows: {} }, [0.8, 2.5]),
    [],
  );
});
test("live client rejects synthetic responses, wrong properties and real service errors without fixtures", async () => {
  const original = globalThis.fetch;
  try {
    for (const response of [
      { schema_version: "1.0.0", mode: "synthetic_fixture" },
      {
        schema_version: "1.0.0",
        mode: "live",
        property_id: "critical_temperature_K",
      },
    ]) {
      globalThis.fetch = async () =>
        new Response(JSON.stringify(response), { status: 200 });
      await assert.rejects(
        live.predict({
          property_id: "experimental_bandgap_eV",
          candidates: [],
        }),
        (error) =>
          error instanceof ApiError && error.code === "incompatible_response",
      );
    }
    globalThis.fetch = async () =>
      new Response(
        JSON.stringify({
          schema_version: "1.0.0",
          error: {
            code: "service_unavailable",
            message: "Verified artifacts unavailable.",
          },
        }),
        { status: 503 },
      );
    await assert.rejects(
      live.registry(),
      (error) => error.code === "service_unavailable" && error.status === 503,
    );
    globalThis.fetch = async () => {
      throw new TypeError("Failed to fetch");
    };
    await assert.rejects(
      live.registry(),
      (error) => error.code === "transport_unavailable",
    );
  } finally {
    globalThis.fetch = original;
  }
});
test("client rejects comparisons with unequal populations, budgets or incomplete input mappings", async () => {
  const original = globalThis.fetch;
  const request = {
    property_id: "experimental_bandgap_eV",
    candidates: [{ formula: "ZnO" }],
    target_range: [0.8, 2.5],
    budget: 1,
  };
  const rank = {
    mode: "live",
    property_id: request.property_id,
    candidate_pool_sha256: "same",
    requested_budget: 1,
    input_summary: { input_rows: 1 },
  };
  try {
    for (const changed of [
      { candidate_pool_sha256: "different" },
      { requested_budget: 2 },
      { input_summary: { input_rows: 0 } },
      { mode: "synthetic_fixture" },
    ]) {
      globalThis.fetch = async () =>
        new Response(
          JSON.stringify({
            schema_version: "1.0.0",
            mode: "live",
            rankings: [rank, { ...rank, ...changed }],
            comparison: { candidate_pool_sha256: "same" },
          }),
          { status: 200 },
        );
      await assert.rejects(
        live.compare(request),
        (error) => error.code === "incompatible_response",
      );
    }
  } finally {
    globalThis.fetch = original;
  }
});
