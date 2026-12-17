import { flushSync } from "react-dom";

export const looks = {
  optical: "Optical Depth",
  dawn: "Mineral Dawn",
  crystal: "Crystalline Atmospheres",
};
export type Look = keyof typeof looks;
const params =
  import.meta.env?.DEV && typeof window !== "undefined"
    ? new URLSearchParams(location.search)
    : null;
const variant = params?.get("studio");
export const preview =
  import.meta.env?.DEV && variant && Object.hasOwn(looks, variant)
    ? (variant as Look)
    : null;
if (preview) void import("./studio.css");

export const sample = preview ? params?.get("sample") : null;
export const candidates =
  "ZnO\nGaAs\nTiO2\nSi\nCdTe\nGaN\nAlN\nMgO\nInP\nZnS\nCdS\nGe";

export function transition(pointer: boolean, update: () => void) {
  if (
    !pointer ||
    !document.startViewTransition ||
    document.querySelector('main[data-motion="off"]') ||
    matchMedia("(prefers-reduced-motion: reduce)").matches
  )
    return update();
  document.startViewTransition(() => flushSync(update));
}
