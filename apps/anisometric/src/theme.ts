import { useState } from "react";
import type { Theme } from "./brand";
import light from "../icons/mark-light.svg?inline";
import dark from "../icons/mark-dark.svg?inline";

// Both tiny SVGs ship in the bundle. A switch must never wait for HTTP.
const icons = { light, dark };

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
  const icon = document.querySelector<HTMLLinkElement>('link[rel="icon"]');
  if (icon && icon.href !== icons[theme]) icon.href = icons[theme];
  document.documentElement.dataset.theme = theme;
}

// Set before the first paint, including the isolated research edition.
if (typeof document !== "undefined") applyTheme(initialTheme());

export function useTheme() {
  const [theme, setTheme] = useState<Theme>(initialTheme);
  function choose(next: Theme) {
    applyTheme(next);
    setTheme(next);
    try {
      localStorage.setItem("anisometric.theme", next);
    } catch {
      /* Session only. */
    }
  }
  return [theme, choose] as const;
}
