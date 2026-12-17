import { flushSync } from "react-dom";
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
