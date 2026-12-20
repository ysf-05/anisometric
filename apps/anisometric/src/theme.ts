import { useLayoutEffect, useState } from "react";
import type { Theme } from "./brand";

export function initialTheme(): Theme {
  try {
    const preference = localStorage.getItem("anisometric.theme");
    if (preference === "light" || preference === "dark") return preference;
  } catch {
    /* Private browsing can deny storage. */
  }
  return "light";
}

function applyTheme(theme: Theme) {
  document.documentElement.dataset.theme = theme;
  // Resolve beside the current icon so nested Research builds stay portable.
  const icon = document.querySelector<HTMLLinkElement>('link[rel="icon"]');
  if (icon) {
    const href = new URL(`mark-${theme}.svg`, icon.href).href;
    if (icon.href !== href) icon.href = href;
  }
}

// Set before the first paint, including the isolated research edition.
if (typeof document !== "undefined") applyTheme(initialTheme());

export function useTheme() {
  const [theme, setTheme] = useState<Theme>(initialTheme);
  useLayoutEffect(() => applyTheme(theme), [theme]);
  function choose(next: Theme) {
    setTheme(next);
    try {
      localStorage.setItem("anisometric.theme", next);
    } catch {
      /* Session only. */
    }
  }
  return [theme, choose] as const;
}
