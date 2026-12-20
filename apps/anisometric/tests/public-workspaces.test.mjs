import { test } from "node:test";
import assert from "node:assert/strict";
import { onRequest } from "../functions/api/[[path]].js";
const origin = "https://site.invalid";
const env = {
  SITE_ORIGIN: origin,
  MODEL_HOST: "https://ysf-05--anisometric-v2-predict.us-east.modal.run",
  MODAL_KEY: "example",
  MODAL_SECRET: "example",
};
const send = (path, headers = {}) =>
  onRequest({
    env,
    request: new Request(origin + "/api/" + path, {
      method: "POST",
      headers: {
        Origin: origin,
        "CF-Connecting-IP": "192.0.2.25",
        "Content-Type": "application/json",
        "Content-Length": "2",
        ...headers,
      },
      body: "{}",
    }),
  });
test("public API excludes projects, arbitrary routes and missing or oversized requests", async (t) => {
  const calls = t.mock.method(globalThis, "fetch", () => {
    throw Error();
  });
  for (const path of [
    "projects/v1/list",
    "v1/properties",
    "v1/evidence",
    "other",
    "structures/v1/status",
  ])
    assert.equal((await send(path)).status, 404);
  assert.equal((await send("structures/v1/search")).status, 403);
  assert.equal(
    (await send("v1/predictions", { Origin: "https://other.invalid" })).status,
    403,
  );
  assert.equal(
    (await send("v1/predictions", { "Content-Length": 2100001 })).status,
    413,
  );
  assert.equal(calls.mock.callCount(), 0);
});
test("structure sessions stay on the isolated worker and client headers are discarded", async (t) => {
  const calls = t.mock.method(globalThis, "fetch", async (url, init) => {
    assert.equal(init.redirect, "manual");
    assert.equal(init.headers.Cookie, undefined);
    assert.notEqual(init.headers["X-Visitor"], "192.0.2.25");
    return Response.json(
      { ok: true },
      { headers: { "Set-Cookie": "private" } },
    );
  });
  const session = "a".repeat(64);
  for (const path of [
    "structures/v1/search",
    "discovery/v1/manual",
    "v1/predictions",
    "v1/discovery/eligibility",
  ]) {
    const out = await send(path, { "X-Session": session, Cookie: "ignore" });
    assert.equal(out.status, 200);
    assert.equal(out.headers.get("Cache-Control"), "no-store");
    assert.equal(out.headers.get("Set-Cookie"), null);
    const [url, init] = calls.mock.calls.at(-1).arguments;
    const science = path.startsWith("v1/");
    assert.equal(
      url,
      (science
        ? env.MODEL_HOST
        : env.MODEL_HOST.replace("predict.", "specimens.")) +
        "/" +
        path,
    );
    assert.equal(init.headers["X-Session"], science ? undefined : session);
  }
});
test("redirects and infrastructure failures do not leak error pages", async (t) => {
  t.mock.method(globalThis, "fetch", async () =>
    Response.redirect("https://example.invalid/secret"),
  );
  const response = await send("v1/predictions");
  assert.equal(response.status, 503);
  assert.doesNotMatch(await response.text(), /secret/);
});
