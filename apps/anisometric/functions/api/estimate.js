// Only this route is sent to Pages Functions. Secrets are production bindings.
const models = {
  experimental_bandgap_eV: "bandgap-m10c-e1a-v2",
  critical_temperature_K: "tc-m10c-lgbm-d3-v2",
};
const headers = {
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
};
function fail(status) {
  return Response.json(
    { error: "Estimate unavailable" },
    {
      status,
      headers: {
        ...headers,
        ...([429, 503, 504].includes(status) ? { "Retry-After": "60" } : {}),
      },
    },
  );
}
// Per-isolate early limit, supplemented by the gateway's single-worker quota.
const recent = [];
function admit(visitor) {
  const now = Date.now();
  while (recent.length && recent[0].now <= now - 60000) recent.shift();
  if (
    recent.length >= 60 ||
    recent.filter((x) => x.visitor === visitor).length >= 8
  )
    return false;
  recent.push({ visitor, now });
  return true;
}
async function pseudonym(address, secret) {
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey(
    "raw",
    enc.encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const buf = await crypto.subtle.sign(
    "HMAC",
    key,
    enc.encode(Math.floor(Date.now() / 86400000) + "/" + address),
  );
  return Array.from(new Uint16Array(buf, 0, 8), (n) => n.toString(16)).join(
    ":",
  );
}
export async function onRequest({ request, env }) {
  try {
    const url = new URL(request.url),
      h = request.headers;
    if (
      !env.SITE_ORIGIN ||
      !env.MODAL_KEY ||
      !env.MODAL_SECRET ||
      !/^https:\/\/ysf-05--anisometric-v2-predict\.us-east\.modal\.run$/.test(
        env.MODEL_HOST,
      )
    )
      return fail(503);
    if (
      url.origin !== env.SITE_ORIGIN ||
      h.get("Origin") !== url.origin ||
      url.search ||
      h.has("Authorization") ||
      h.has("Content-Encoding") ||
      !h.get("CF-Connecting-IP")
    )
      return fail(403);
    if (request.method !== "POST" || url.pathname !== "/api/estimate")
      return fail(405);
    if (h.get("Content-Type") !== "application/json") return fail(415);
    const n = Number(h.get("Content-Length"));
    if (!Number.isInteger(n) || n <= 0 || n > 256) return fail(413);
    const text = await request.text();
    if (text.length !== n) return fail(400);
    let input;
    try {
      input = JSON.parse(text);
    } catch {
      return fail(400);
    }
    if (
      !input ||
      Object.keys(input).sort().join(",") !== "formula,property_id" ||
      typeof input.property_id !== "string" ||
      !Object.hasOwn(models, input.property_id) ||
      typeof input.formula !== "string" ||
      input.formula.length > 64 ||
      !/^([A-Z][a-z]?(?:[0-9]{1,3}(?:\.[0-9]{1,6})?)?){1,16}$/.test(
        input.formula,
      )
    )
      return fail(400);
    const visitor = await pseudonym(
      h.get("CF-Connecting-IP"),
      env.MODAL_SECRET,
    );
    if (!admit(visitor)) return fail(429);
    const response = await fetch(env.MODEL_HOST + "/estimate", {
      method: "POST",
      redirect: "manual",
      signal: AbortSignal.timeout(43000),
      headers: {
        "Content-Type": "application/json",
        "Modal-Key": env.MODAL_KEY,
        "Modal-Secret": env.MODAL_SECRET,
        "X-Visitor": visitor,
        Origin: url.origin,
      },
      body: text,
    });
    if (response.status !== 200)
      return fail(
        [400, 422, 429, 504].includes(response.status) ? response.status : 503,
      );
    const data = await response.json(),
      tc = input.property_id === "critical_temperature_K";
    const {
      estimate,
      units,
      model_version,
      nominal_90_interval: bounds,
    } = data;
    if (
      data.property_id !== input.property_id ||
      model_version !== models[input.property_id] ||
      units !== (tc ? "K" : "eV") ||
      data.conditional_on_superconductivity !== tc ||
      !Number.isFinite(estimate) ||
      estimate < 0
    )
      return fail(503);
    if (
      !tc &&
      (!Array.isArray(bounds) ||
        bounds.length !== 2 ||
        !bounds.every(Number.isFinite) ||
        bounds[0] < 0 ||
        bounds[0] > estimate ||
        bounds[1] < estimate)
    )
      return fail(503);
    return Response.json(
      {
        property_id: input.property_id,
        model_version,
        units,
        estimate,
        conditional_on_superconductivity: tc,
        ...(tc ? {} : { nominal_90_interval: bounds }),
      },
      { headers },
    );
  } catch (e) {
    return fail(e?.name === "TimeoutError" ? 504 : 503);
  }
}
