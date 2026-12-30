import { recordPrediction, uiUsage } from "../../hosted/usage.js";
import { pseudonym } from "../../hosted/visitor.js";
const science = new Set(
  [
    "predictions",
    "rankings",
    "comparisons",
    "projections",
    "analogue-networks",
    "periodic-summary",
    "candidates",
    "exports/predictions",
    "exports/rankings",
    "discovery/eligibility",
    "discovery/comparisons",
    "discovery/exports/rankings",
    "research/representation",
    "research/version-comparison",
    "atlas/profile",
    "atlas/map",
  ].map((op) => "/v1/" + op),
);
const specimens = new Set([
  ...["search", "records", "import", "cache", "export"].map(
    (op) => "/structures/v1/" + op,
  ),
  ...["manual", "generate", "documented", "cached", "review", "export"].map(
    (op) => "/discovery/v1/" + op,
  ),
]);
const headers = {
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
  "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
};
const reject = (
  status,
  code = "service_unavailable",
  message = "The service is unavailable. Please retry.",
) => Response.json({ error: { code, message } }, { status, headers });
const recent = [];
export async function onRequest(context) {
  const { request, env } = context;
  try {
    const url = new URL(request.url),
      h = request.headers,
      path = url.pathname.slice(4);
    if (path === "/usage") return await uiUsage(context);
    if (
      !env.MODAL_KEY ||
      !env.MODAL_SECRET ||
      env.MODEL_HOST !==
        "https://ysf-05--anisometric-v2-predict.us-east.modal.run"
    )
      return reject(503);
    const structure = specimens.has(path);
    if (!structure && !science.has(path)) return reject(404, "not_found");
    if (request.method !== "POST") return reject(405, "method");
    if (
      url.origin !== env.SITE_ORIGIN ||
      h.get("Origin") !== url.origin ||
      url.search ||
      !h.get("CF-Connecting-IP") ||
      h.has("Authorization") ||
      h.has("Content-Encoding")
    )
      return reject(403, "origin_rejected");
    const session = h.get("X-Session") || "";
    if (structure && !/^[0-9a-f]{64}$/.test(session))
      return reject(403, "session");
    if (h.get("Content-Type") !== "application/json")
      return reject(415, "content_type");
    const n = Number(h.get("Content-Length"));
    if (!Number.isInteger(n) || n < 2 || n > 2100000)
      return reject(413, "body_limit", "Use a smaller file or candidate pool.");
    const visitor = await pseudonym(
      h.get("CF-Connecting-IP"),
      env.MODAL_SECRET,
    );
    const now = Date.now();
    while (recent.length && recent[0].time <= now - 60000) recent.shift();
    if (
      recent.length >= 180 ||
      recent.filter((x) => x.visitor === visitor).length >= 60
    )
      return reject(429, "rate_limit", "Please wait a minute and retry.");
    recent.push({ time: now, visitor });
    const body = await request.arrayBuffer();
    if (body.byteLength !== n) return reject(400, "invalid_json");
    const host = structure
      ? "https://ysf-05--anisometric-v2-specimens.us-east.modal.run"
      : env.MODEL_HOST;
    const res = await fetch(host + path, {
      method: "POST",
      redirect: "manual",
      body,
      signal: AbortSignal.timeout(structure ? 78000 : 55000),
      headers: {
        "Content-Type": "application/json",
        "Modal-Key": env.MODAL_KEY,
        "Modal-Secret": env.MODAL_SECRET,
        "X-Visitor": visitor,
        Origin: url.origin,
        ...(structure ? { "X-Session": session } : {}),
      },
    });
    const type = res.headers.get("Content-Type")?.split(";")[0];
    if (res.status !== 200) {
      const failure =
        type === "application/json" ? await res.json().catch(() => null) : null;
      if (
        ![400, 404, 408, 413, 415, 422, 429, 503, 504].includes(res.status) ||
        !/^[a-z_]+$/.test(failure?.error?.code ?? "") ||
        typeof failure?.error?.message !== "string"
      )
        return reject(503);
      return reject(
        res.status,
        failure.error.code,
        failure.error.message.slice(0, 500),
      );
    }
    const expected =
      path === "/structures/v1/export"
        ? "chemical/x-cif"
        : path.includes("/exports/")
          ? "text/csv"
          : "application/json";
    if (type !== expected) return reject(503);
    if (path === "/v1/predictions") recordPrediction(context, res);
    return new Response(res.body, {
      headers: { ...headers, "Content-Type": type },
    });
  } catch (e) {
    return reject(e?.name === "TimeoutError" ? 504 : 503);
  }
}
