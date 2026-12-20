import { useLayoutEffect, useState } from "react";
import type { Theme } from "./brand";

export function initialTheme(): Theme {
  try {
    const preference = localStorage.getItem("anisometric.theme");
    if (preference === "light" || preference === "dark") return preference;
  } catch {
    /* Private browsing can deny storage. */
  }
  return typeof window !== "undefined" &&
    window.matchMedia?.("(prefers-color-scheme: dark)").matches
    ? "dark"
    : "light";
}

// Set before the first paint, including the isolated research edition.
if (typeof document !== "undefined" && typeof matchMedia !== "undefined")
  document.documentElement.dataset.theme = initialTheme();
export function useTheme() {
  const [theme, setTheme] = useState<Theme>(initialTheme);
  useLayoutEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);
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
