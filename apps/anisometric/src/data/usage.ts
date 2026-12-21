export type Workspace =
  | "home"
  | "analysis"
  | "discover"
  | "compare"
  | "explore"
  | "research"
  | "planner"
  | "projects"
  | "tour"
  | "example-solar"
  | "example-compare";

// Send only a fixed label, without a route, identifier or submitted data.
export function countUsage(action: Workspace | "comparison") {
  if (
    !import.meta.env?.VITE_HOSTED ||
    location.origin !== "https://anisometric.pages.dev" ||
    navigator.doNotTrack === "1" ||
    ("globalPrivacyControl" in navigator &&
      navigator.globalPrivacyControl === true)
  )
    return;
  void fetch("/api/usage", {
    method: "POST",
    headers: { "Content-Type": "text/plain" },
    body: action === "analysis" ? "investigate" : action,
    credentials: "omit",
    referrerPolicy: "no-referrer",
    mode: "same-origin",
    cache: "no-store",
    keepalive: true,
  }).catch(() => {});
}
