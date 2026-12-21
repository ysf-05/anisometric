// The browser can only report one fixed UI action. Only model responses
// contribute prediction and screening totals.
const events = new Set([
  "home",
  "investigate",
  "discover",
  "compare",
  "explore",
  "research",
  "planner",
  "projects",
  "tour",
  "example-solar",
  "example-compare",
  "comparison",
]);
const upsert = `INSERT INTO daily_usage(day,metric,actions,predictions,compositions)
 VALUES (date('now'),?,1,?,?)
 ON CONFLICT(day,metric) DO UPDATE SET
 actions=actions+1, predictions=predictions+excluded.predictions,
 compositions=compositions+excluded.compositions`;

async function increment(db, metric, valid = 0, unique = 0) {
  await db.prepare(upsert).bind(metric, valid, unique).run();
}

function optedOut(headers) {
  return headers.get("Sec-GPC") === "1" || headers.get("DNT") === "1";
}

// Independent of the model quota. Bursts can drop telemetry but cannot
// consume a visitor's prediction allowance.
let minute = 0,
  writes = 0;
export async function uiUsage({ request, env, waitUntil }) {
  const url = new URL(request.url),
    h = request.headers;
  const reply = (status) =>
    new Response(null, { status, headers: { "Cache-Control": "no-store" } });
  if (request.method !== "POST") return reply(405);
  if (
    url.origin !== env.SITE_ORIGIN ||
    h.get("Origin") !== url.origin ||
    url.search ||
    h.has("Authorization") ||
    h.has("Content-Encoding") ||
    (h.has("Sec-Fetch-Site") && h.get("Sec-Fetch-Site") !== "same-origin")
  )
    return reply(403);
  const n = Number(h.get("Content-Length"));
  if (
    h.get("Content-Type") !== "text/plain" ||
    !Number.isInteger(n) ||
    n < 2 ||
    n > 20
  )
    return reply(400);
  const action = await request.text();
  if (action.length !== n || !events.has(action)) return reply(400);
  if (env.USAGE_DB && !optedOut(h)) {
    const now = Math.floor(Date.now() / 60000);
    if (minute !== now) {
      minute = now;
      writes = 0;
    }
    if (++writes > 120) return reply(429);
    waitUntil(increment(env.USAGE_DB, action).catch(() => {}));
  }
  return reply(204);
}

const properties = new Map([
  ["experimental_bandgap_eV", "bandgap"],
  ["critical_temperature_K", "tc"],
]);

async function countResults(db, copy, discover) {
  const { mode, property_id, summary, results } = await copy.json();
  const name = properties.get(property_id);
  if (mode !== "live" || !name || !summary || !Array.isArray(results)) return;
  const {
    input_rows: n,
    valid_rows: v,
    unique_valid_compositions: u,
    invalid_rows: i,
    duplicate_valid_rows: d,
  } = summary;
  if (
    ![n, v, u, i, d].every((x) => Number.isInteger(x) && x >= 0) ||
    n !== results.length ||
    n > 128 ||
    v + i !== n ||
    !u ||
    u + d !== v
  )
    return;
  await increment(db, (discover ? "screen_" : "") + name, v, u);
}

// Consume a copy after the upstream response passes the proxy checks.
// The original response streams straight to the client, even with D1 down.
export function recordPrediction(
  { request, env, waitUntil },
  response,
  legacyProperty,
) {
  if (!env.USAGE_DB || !waitUntil || optedOut(request.headers)) return;
  try {
    const task = legacyProperty
      ? increment(
          env.USAGE_DB,
          "legacy_" + properties.get(legacyProperty),
          1,
          1,
        )
      : countResults(
          env.USAGE_DB,
          response.clone(),
          request.headers.get("X-Workspace") === "discover",
        );
    waitUntil(task.catch(() => {}));
  } catch {
    /* Analytics must never change an API result. */
  }
}
