import { test } from "node:test";
import assert from "node:assert/strict";
import { onRequest } from "../functions/api/estimate.js";
const env = {
  SITE_ORIGIN: "https://site.invalid",
  MODEL_HOST: "https://ysf-05--anisometric-v2-predict.us-east.modal.run",
  MODAL_KEY: "example",
  MODAL_SECRET: "example",
};
const body = JSON.stringify({
  formula: "MgB2",
  property_id: "critical_temperature_K",
});
function send(headers = {}, bindings = env) {
  return onRequest({
    env: bindings,
    request: new Request("https://site.invalid/api/estimate", {
      method: "POST",
      headers: {
        Origin: env.SITE_ORIGIN,
        "CF-Connecting-IP": "192.0.2.13",
        "Content-Type": "application/json",
        "Content-Length": String(body.length),
        ...headers,
      },
      body,
    }),
  });
}
test("the hosting boundary fails closed before sending any formula", async () => {
  assert.equal((await send({}, {})).status, 503);
  assert.equal((await send({ Origin: "https://other.invalid" })).status, 403);
  assert.equal((await send({ "Content-Length": "257" })).status, 413);
  assert.equal(
    (await send({}, { ...env, MODEL_HOST: "https://other.invalid" })).status,
    503,
  );
});
test("the estimate response excludes private fields, rejects mismatches and bounds bursts", async (t) => {
  const row = {
    property_id: "critical_temperature_K",
    model_version: "tc-m10c-lgbm-d3-v2",
    units: "K",
    estimate: 12,
    conditional_on_superconductivity: true,
  };
  let upstream = { ...row, private: "redacted" };
  const calls = t.mock.method(globalThis, "fetch", async (url, init) => {
    assert.equal(
      url,
      "https://ysf-05--anisometric-v2-predict.us-east.modal.run/estimate",
    );
    assert.equal(init.headers["Modal-Key"], "example");
    assert.equal(init.redirect, "manual");
    assert.ok(!JSON.stringify(init.headers).includes("192.0.2.13"));
    return Response.json(upstream);
  });
  const r = await send();
  assert.deepEqual(await r.json(), row);
  assert.equal(r.headers.get("Cache-Control"), "no-store");
  upstream = { ...row, model_version: "stale" };
  assert.equal((await send()).status, 503);
  upstream = { ...row, units: "eV" };
  assert.equal((await send()).status, 503);
  for (let i = 3; i < 8; i++) await send();
  assert.equal((await send()).status, 429);
  assert.equal(calls.mock.callCount(), 8);
});
