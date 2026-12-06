/** Precise technical definitions, disclosed on demand next to plain labels. */
import { useId, useState } from "react";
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
      <span id={id} className="info-tip-text" role="note" hidden={!open}>
        {children}
      </span>
    </span>
  );
}
