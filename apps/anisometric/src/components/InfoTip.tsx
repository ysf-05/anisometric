/** Precise technical definitions, disclosed on demand next to plain labels. */
import { useId, useLayoutEffect, useRef, useState } from "react";
import type { ReactNode } from "react";

export default function InfoTip({
  label,
  children,
}: {
  /** What the definition explains, for assistive technology. */
  label: string;
  children: ReactNode;
}) {
  const [open, setOpen] = useState(false);
  const id = useId();
  const note = useRef<HTMLSpanElement>(null);
  useLayoutEffect(() => {
    const element = note.current;
    if (!open || !element) return;
    function align() {
      if (!element) return;
      element.style.removeProperty("translate");
      const box = element.getBoundingClientRect();
      const shift = Math.max(
        12 - box.left,
        Math.min(0, document.documentElement.clientWidth - 12 - box.right),
      );
      element.style.translate = shift + "px";
    }
    function outside(event: PointerEvent) {
      if (
        event.target instanceof Node &&
        !element?.parentElement?.contains(event.target)
      )
        setOpen(false);
    }
    align();
    window.addEventListener("resize", align);
    document.addEventListener("pointerdown", outside);
    return () => {
      window.removeEventListener("resize", align);
      document.removeEventListener("pointerdown", outside);
    };
  }, [open]);
  return (
    <span className="info-tip">
      <button
        type="button"
        className="info-tip-button"
        aria-expanded={open}
        aria-controls={id}
        aria-label={`About ${label}`}
        onClick={() => setOpen(!open)}
        onKeyDown={(e) => {
          if (e.key === "Escape") setOpen(false);
        }}
      >
        ?
      </button>
      <span
        ref={note}
        id={id}
        className="info-tip-text"
        role="note"
        hidden={!open}
      >
        {children}
      </span>
    </span>
  );
}
