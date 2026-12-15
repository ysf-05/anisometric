import { test } from "node:test";
import assert from "node:assert/strict";
import { ApiError } from "../src/data/live.ts";
import { runLookup } from "../src/data/structureLookup.ts";
import { structural } from "../src/data/structures.ts";

const id = (n) => String(9000000 + n);
function result(matches = [], cached = []) {
  return {
    canonical_id: "Mg:7/10|Te:3/10",
    retrieved_at: "2001-01-01T00:00:00Z",
    matches: matches.map((n) => ({ cod_id: id(n), temperature_K: "293" })),
    cached_records: cached.map((n) => ({ kind: "cod", provider_id: id(n) })),
  };
}
const packet = (temperature = 293) => ({
  record: {
    metadata: {
      conditions: [
        { tag: "_cell_measurement_temperature", value: String(temperature) },
      ],
    },
  },
});
function setup(t, local, online = result(), record = () => packet()) {
  const calls = [];
  t.mock.method(structural, "locate", async () => local);
  t.mock.method(structural, "search", async (_, offline, refresh) => {
    calls.push(["search", offline, refresh]);
    if (online instanceof Error) throw online;
    return online;
  });
  t.mock.method(structural, "record", async (_, { cod_id }, offline) => {
    calls.push([cod_id, offline]);
    return record(cod_id, offline);
  });
  const run = (offline = false, refresh = false) =>
    runLookup(
      "Mg7Te3",
      "experimental_bandgap_eV",
      offline,
      new AbortController().signal,
      () => {},
      refresh,
    );
  return { calls, run };
}

test("stale empty metadata goes through the service freshness check; retry requests a refresh", async (t) => {
  const { calls, run } = setup(t, result());
  assert.equal((await run()).reason, "no_records");
  assert.equal((await run(false, true)).reason, "no_records");
  assert.deepEqual(calls, [
    ["search", false, false],
    ["search", false, true],
  ]);
});
test("offline retries never go online or choose a private CIF", async (t) => {
  const local = result([1], [1]);
  local.cached_records[0].kind = "user";
  const { calls, run } = setup(t, local);
  assert.equal((await run(true, true)).reason, "offline_no_cache");
  assert.deepEqual(calls, []);
});
test("bundled composition skips the provider and cached records", async (t) => {
  const { calls } = setup(t, {
    ...result([1], [1]),
    canonical_id: "O:1/2|Zn:1/2",
  });
  const state = await runLookup(
    "ZnO",
    "experimental_bandgap_eV",
    false,
    new AbortController().signal,
    () => {},
  );
  assert.equal(state.status, "bundled");
  assert.deepEqual(calls, []);
});
test("verified local COD survives a provider outage, even during explicit refresh", async (t) => {
  const { calls, run } = setup(
    t,
    result([], [1]),
    new ApiError("provider_timeout", "timeout"),
  );
  assert.equal((await run()).status, "selected");
  const refreshed = await run(false, true);
  assert.equal(refreshed.status, "selected");
  assert.match(refreshed.selection.reasons.join(" "), /took too long/);
  assert.deepEqual(calls, [
    [id(1), true],
    ["search", false, true],
    [id(1), true],
  ]);
});
test("a record evicted after lookup can be downloaded again", async (t) => {
  const { calls, run } = setup(
    t,
    result([], [1]),
    result([1]),
    (_, offline) => {
      if (offline) throw new ApiError("offline_missing", "evicted");
      return packet();
    },
  );
  assert.equal((await run()).status, "selected");
  assert.deepEqual(calls, [
    [id(1), true],
    ["search", false, false],
    [id(1), false],
  ]);
});
test("a rejected cached record does not hide a valid online alternative", async (t) => {
  const { calls, run } = setup(
    t,
    result([1], [1]),
    result([1, 2], [1]),
    (_, offline) => {
      if (offline) throw new ApiError("composition_mismatch", "mismatch");
      return packet();
    },
  );
  const state = await run();
  assert.equal(state.status, "selected");
  assert.equal(state.selection.attempted, 2);
  assert.deepEqual(calls, [
    [id(1), true],
    ["search", false, false],
    [id(2), false],
  ]);
});
test("prefer ambient alternatives to a cached high-temperature CIF", async (t) => {
  const { run } = setup(t, result([], [1]), result([2]), (_, offline) =>
    packet(offline ? 823 : 293),
  );
  assert.deepEqual((await run()).packet, packet(293));
});
for (const cached of [[], [1, 2, 3]]) {
  test(`limit downloads and total attempts with ${cached.length} cached records`, async (t) => {
    const { calls, run } = setup(
      t,
      result([], cached),
      result([4, 5, 6, 7, 8]),
      () => {
        throw new ApiError("unsupported_disorder", "invalid");
      },
    );
    assert.equal((await run()).reason, "none_verified");
    const records = calls.filter(([action]) => action !== "search");
    assert.equal(records.length, cached.length ? 5 : 3);
    assert.ok(records.filter(([, offline]) => !offline).length <= 3);
  });
}
for (const code of [
  "structural_transport_unavailable",
  "provider_timeout",
  "cache_corrupt",
  "parser_failure",
  "unexpected",
]) {
  test(`${code} is not a rejected crystal`, async (t) => {
    const { calls, run } = setup(t, result(), result([1, 2]), () => {
      throw new ApiError(code, "failure");
    });
    assert.equal((await run()).status, "failed");
    assert.equal(calls.length, 2);
  });
}
