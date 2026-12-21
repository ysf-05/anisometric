import test from "node:test";
import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";
import { onRequest } from "../functions/api/[[path]].js";
import { recordPrediction } from "../hosted/usage.js";

const origin = "https://site.invalid";
const prediction = {
  mode: "live",
  property_id: "experimental_bandgap_eV",
  summary: {
    input_rows: 4,
    valid_rows: 3,
    invalid_rows: 1,
    duplicate_valid_rows: 1,
    unique_valid_compositions: 2,
  },
  results: [
    { original_formula: "test-input", point: { base: 123.45 } },
    {},
    {},
    { error: "bad" },
  ],
};
function setup(t) {
  const db = new DatabaseSync(":memory:");
  t.after(() => db.close());
  db.exec(
    readFileSync(new URL("../hosted/usage.sql", import.meta.url), "utf8"),
  );
  const pending = [];
  const env = {
    SITE_ORIGIN: origin,
    MODAL_KEY: "test",
    MODAL_SECRET: "test",
    MODEL_HOST: "https://ysf-05--anisometric-v2-predict.us-east.modal.run",
    USAGE_DB: {
      prepare(sql) {
        return {
          bind(...values) {
            return { run: () => db.prepare(sql).run(...values) };
          },
        };
      },
    },
  };
  const context = (body, headers = {}, path = "/usage") => ({
    env,
    request: new Request(origin + "/api" + path, {
      method: "POST",
      headers: {
        Origin: origin,
        "Content-Type": "text/plain",
        "Content-Length": String(body.length),
        "CF-Connecting-IP": "192.0.2.8",
        ...headers,
      },
      body,
    }),
    waitUntil: (p) => pending.push(p),
  });
  return {
    context,
    rows: async () => {
      await Promise.all(pending);
      return db
        .prepare(
          "SELECT metric,actions,predictions,compositions FROM daily_usage ORDER BY metric",
        )
        .all()
        .map((x) => ({ ...x }));
    },
  };
}
test("UI accepts fixed labels only, without model requests or identifiers", async (t) => {
  const { context, rows } = setup(t);
  const fetch = t.mock.method(globalThis, "fetch", async () => {
    throw Error("unexpected");
  });
  for (const [body, headers, status] of [
    ["compare", {}, 204],
    ["compare", {}, 204],
    ["comparison", {}, 204],
    ["projects", { DNT: "1" }, 204],
    ["research", { "Sec-GPC": "1" }, 204],
    ["discover", { Origin: "https://other.invalid" }, 403],
    ["tc", {}, 400],
    ["screen_bandgap", {}, 400],
    ["ZnO", {}, 400],
    ['{"action":"home"}', {}, 400],
    ["x".repeat(21), {}, 400],
  ])
    assert.equal((await onRequest(context(body, headers))).status, status);
  assert.equal(
    (await onRequest(context("home", {}, "/usage?q=1"))).status,
    403,
  );
  assert.equal(fetch.mock.callCount(), 0);
  assert.deepEqual(await rows(), [
    { metric: "compare", actions: 2, predictions: 0, compositions: 0 },
    { metric: "comparison", actions: 1, predictions: 0, compositions: 0 },
  ]);
});
test("screening totals use only live, successful rows and deduplicate within a run", async (t) => {
  const { context, rows } = setup(t);
  const request = context(
    "{}",
    { "Content-Type": "application/json", "X-Workspace": "discover" },
    "/v1/predictions",
  );
  const f = t.mock.method(globalThis, "fetch", async () =>
    Response.json(prediction),
  );
  const res = await onRequest(request);
  assert.deepEqual(await res.json(), prediction);
  assert.equal(f.mock.calls[0].arguments[1].headers["X-Workspace"], undefined);
  for (const data of [
    { ...prediction, mode: "synthetic_fixture" },
    { ...prediction, summary: { ...prediction.summary, valid_rows: 20 } },
    {
      ...prediction,
      summary: {
        ...prediction.summary,
        valid_rows: 0,
        invalid_rows: 4,
        duplicate_valid_rows: 0,
        unique_valid_compositions: 0,
      },
    },
  ])
    recordPrediction(request, Response.json(data));
  recordPrediction(context("{}", { DNT: "1" }), Response.json(prediction));
  recordPrediction(context("{}"), null, "critical_temperature_K");
  assert.deepEqual(await rows(), [
    { metric: "legacy_tc", actions: 1, predictions: 1, compositions: 1 },
    { metric: "screen_bandgap", actions: 1, predictions: 3, compositions: 2 },
  ]);
});
test("a failed database write does not affect a prediction, and API errors count nothing", async (t) => {
  const { context, rows } = setup(t);
  const send = () =>
    context("{}", { "Content-Type": "application/json" }, "/v1/predictions");
  let status = 503;
  t.mock.method(globalThis, "fetch", async () =>
    Response.json(prediction, { status }),
  );
  assert.equal((await onRequest(send())).status, 503);
  status = 200;
  const req = send();
  req.env.USAGE_DB.prepare = () => {
    throw Error("database unavailable");
  };
  assert.deepEqual(await (await onRequest(req)).json(), prediction);
  assert.deepEqual(await rows(), []);
});
