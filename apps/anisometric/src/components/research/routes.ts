import { useEffect } from "react";
export const ACTS: [string, string][] = [
  ["rx-problem", "Landscape"],
  ["rx-representation", "Representation"],
  ["rx-generalisation", "Generalisation"],
  ["rx-transfer", "Learning from calculations"],
  ["rx-stability", "Stability"],
  ["rx-properties", "Superconductors"],
  ["rx-reliability", "Reliability"],
  ["rx-laboratory", "Laboratory"],
  ["rx-conclusions", "Conclusions"],
];

export function isResearchSection(id: string) {
  return id === "rx-limitations" || ACTS.some(([key]) => key === id);
}
export function focusSection(id: string, motion: boolean) {
  const el = document.getElementById(id);
  if (!el) return;
  const heading = el.querySelector<HTMLElement>("h1,h2,h3,summary") ?? el;
  heading.tabIndex = -1;
  heading.focus({ preventScroll: true });
  el.scrollIntoView({
    behavior:
      motion && !matchMedia("(prefers-reduced-motion: reduce)").matches
        ? "smooth"
        : "instant",
    block: "start",
  });
}
export function useSectionRoute(motion: boolean) {
  useEffect(() => {
    let frame = 0;
    function follow() {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() =>
        focusSection(location.hash.slice(1) || "research", motion),
      );
    }
    let hint: string | null = null;
    try {
      hint = sessionStorage.getItem("anisometric.researchSection");
      sessionStorage.removeItem("anisometric.researchSection");
    } catch {
      /* storage optional */
    }
    if (hint && isResearchSection(hint) && location.hash === "#research")
      history.replaceState(null, "", "#" + hint);
    if (location.hash) follow();
    window.addEventListener("hashchange", follow);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("hashchange", follow);
    };
  }, [motion]);
  return (id: string) => {
    if (location.hash === "#" + id) focusSection(id, motion);
    else location.hash = id;
  };
}
