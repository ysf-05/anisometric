import { useEffect, useRef, useState } from "react";
import { Icon } from "./ui";

const defaults = {
  art: "Full" as "Full" | "Soft" | "Plain",
  frame: "Lens" as "Lens" | "Wide",
  axes: true,
  motion: true,
  details: false,
};
type Settings = typeof defaults;
const key = "anisometric.display.v1";
function read(): Settings {
  try {
    const prefs = JSON.parse(localStorage.getItem(key) ?? "{}");
    return {
      art: ["Full", "Soft", "Plain"].includes(prefs.art)
        ? prefs.art
        : defaults.art,
      frame: prefs.frame === "Wide" ? "Wide" : "Lens",
      axes: prefs.axes !== false,
      motion: prefs.motion !== false,
      details: localStorage.getItem("anisometric.technicalDetail") === "1",
    };
  } catch {
    return defaults;
  }
}
export function useDisplay() {
  const [display, setDisplay] = useState(read);
  function change(patch: Partial<Settings>) {
    const next = { ...display, ...patch };
    setDisplay(next);
    try {
      localStorage.setItem(key, JSON.stringify(next));
      localStorage.setItem(
        "anisometric.technicalDetail",
        next.details ? "1" : "0",
      );
    } catch {
      /* Keep session settings when storage is blocked. */
    }
  }
  return { display, change };
}

const glyphs = {
  Lens: (
    <>
      <circle cx="12" cy="12" r="8" />
      <path d="M12 2v4m0 12v4M2 12h4m12 0h4" />
    </>
  ),
  Wide: (
    <>
      <rect x="2" y="5" width="20" height="14" rx="3" />
      <path d="M6 12h12m-2-2 2 2-2 2m-8-4-2 2 2 2" />
    </>
  ),
  axes: (
    <>
      <path d="M12 3v11l8 5m-8-5-8 5M10 5l2-2 2 2M4 16v3h3m10 0h3v-3" />
    </>
  ),
  motion: (
    <>
      <ellipse cx="12" cy="12" rx="10.5" ry="5" transform="rotate(-35 12 12)" />
      <circle cx="12" cy="12" r="2" />
      <path d="M6 5c3-1 11 7 12 13" />
    </>
  ),
  details: (
    <>
      <path d="M4 5h16M4 11h9M4 17h7M15 16l3 3 3-3M18 11v8" />
    </>
  ),
};
function Glyph({ name }: { name: keyof typeof glyphs }) {
  return (
    <svg
      width="21"
      height="21"
      viewBox="0 0 24 24"
      aria-hidden="true"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.55"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {glyphs[name]}
    </svg>
  );
}

export default function Personalise({
  display,
  change,
  close,
}: {
  display: Settings;
  change: (patch: Partial<Settings>) => void;
  close: () => void;
}) {
  const panel = useRef<HTMLElement>(null);
  useEffect(() => {
    const el = panel.current!;
    const trigger = document.querySelector<HTMLButtonElement>(
      '[aria-controls="personalise-panel"]',
    )!;
    el.focus({ preventScroll: true });
    function outside(e: Event) {
      if (
        e.target instanceof Node &&
        !el.contains(e.target) &&
        !trigger.contains(e.target)
      )
        close();
    }
    function escape(e: KeyboardEvent) {
      if (e.key === "Escape") {
        e.preventDefault();
        close();
        trigger.focus({ preventScroll: true });
      }
    }
    document.addEventListener("pointerdown", outside);
    document.addEventListener("focusin", outside);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("focusin", outside);
      document.removeEventListener("keydown", escape);
    };
  }, [close]);
  return (
    <aside
      ref={panel}
      className="display-panel"
      id="personalise-panel"
      tabIndex={-1}
      aria-labelledby="personalise-title"
    >
      <header>
        <h2 id="personalise-title">Personalise</h2>
        <button
          className="icon-button"
          aria-label="Close personalisation"
          onClick={() => {
            close();
            document
              .querySelector<HTMLButtonElement>(
                '[aria-controls="personalise-panel"]',
              )
              ?.focus({ preventScroll: true });
          }}
        >
          <Icon name="close" size={17} />
        </button>
      </header>
      <fieldset>
        <legend>Background</legend>
        <div className="art-choices">
          {(["Full", "Soft", "Plain"] as const).map((art) => (
            <button
              key={art}
              aria-pressed={display.art === art}
              onClick={() => change({ art })}
            >
              <i data-sample={art} aria-hidden="true" />
              {art}
            </button>
          ))}
        </div>
      </fieldset>
      <fieldset>
        <legend>Crystal viewer</legend>
        <div className="frame-choices">
          {(["Lens", "Wide"] as const).map((frame) => (
            <button
              key={frame}
              aria-pressed={display.frame === frame}
              onClick={() => change({ frame })}
            >
              <Glyph name={frame} />
              {frame}
            </button>
          ))}
        </div>
      </fieldset>
      {(
        [
          ["axes", "Crystal axes"],
          ["motion", "Wireframe motion"],
          ["details", "Expand technical details by default"],
        ] as const
      ).map(([id, label]) => (
        <label key={id} className="display-switch">
          <Glyph name={id} />
          <span>{label}</span>
          <input
            type="checkbox"
            role="switch"
            checked={display[id]}
            onChange={(e) => change({ [id]: e.target.checked })}
          />
        </label>
      ))}
      <button className="reset-display" onClick={() => change(defaults)}>
        Reset display settings
      </button>
    </aside>
  );
}
