// An opaque, per-tab identifier scopes temporary structure and candidate caches.
// It grants no project access and is never included in a saved document or URL.
let session = "";
export function specimenHeaders(): Record<string, string> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (import.meta.env?.VITE_HOSTED) {
    session ||= Array.from(crypto.getRandomValues(new Uint8Array(32)), (b) =>
      b.toString(16).padStart(2, "0"),
    ).join("");
    headers["X-Session"] = session;
  }
  return headers;
}
