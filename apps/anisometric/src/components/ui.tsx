import type { CSSProperties, ReactNode } from "react";
export function Icon({ name, size = 20 }: { name: string; size?: number }) {
  const paths: Record<string, ReactNode> = {
    accuracy: (
      <>
        <circle cx="12" cy="12" r="9" />
        <circle cx="12" cy="12" r="5" />
        <circle cx="12" cy="12" r="1" fill="currentColor" />
      </>
    ),
    pause: <path d="M8.5 5v14M15.5 5v14" strokeWidth="2.5" />,
    play: <path d="M7 4.5v15L19 12Z" />,
    projects: <path d="M3 5h7l2 2h9v12H3z M3 10h18" />,
    compare: (
      <>
        <rect x="3" y="5" width="7" height="14" rx="1.5" />
        <rect x="14" y="5" width="7" height="14" rx="1.5" />
      </>
    ),
    search: (
      <>
        <circle cx="10.5" cy="10.5" r="6.5" />
        <path d="m16 16 5 5" />
      </>
    ),
    sun: (
      <>
        <circle cx="12" cy="12" r="4" />
        <path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5" />
      </>
    ),
    moon: <path d="M20 15.5A8.5 8.5 0 0 1 8.5 4 8.5 8.5 0 1 0 20 15.5Z" />,
    grid: (
      <>
        <rect x="3" y="3" width="7" height="7" />
        <rect x="14" y="3" width="7" height="7" />
        <rect x="3" y="14" width="7" height="7" />
        <rect x="14" y="14" width="7" height="7" />
      </>
    ),
    space: (
      <>
        <circle cx="5" cy="17" r="2" />
        <circle cx="12" cy="6" r="2" />
        <circle cx="20" cy="14" r="2" />
        <path d="m6 15 5-7m3 0 5 4m-2 3L7 17" />
      </>
    ),
    list: (
      <>
        <path d="M8 6h13M8 12h13M8 18h13M3 6h.1M3 12h.1M3 18h.1" />
      </>
    ),
    book: (
      <>
        <path d="M12 5C8 2 4 3 2 4v15c4-2 7-1 10 1 3-2 6-3 10-1V4c-3-1-7-2-10 1Zm0 0v15" />
      </>
    ),
    tune: (
      <>
        <path d="M3 7h7m4 0h7M3 17h11m4 0h3" />
        <circle cx="12" cy="7" r="2" />
        <circle cx="16" cy="17" r="2" />
      </>
    ),
    plus: <path d="M12 5v14M5 12h14" />,
    close: <path d="m6 6 12 12M6 18 18 6" />,
    check: <path d="m5 12 4 4L19 6" />,
    download: (
      <>
        <path d="M12 3v12m-5-5 5 5 5-5M4 17v4h16v-4" />
      </>
    ),
    upload: (
      <>
        <path d="M12 16V4m-5 5 5-5 5 5M4 17v4h16v-4" />
      </>
    ),
    info: (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="M12 11v6m0-10h.01" />
      </>
    ),
    chevron: <path d="m8 10 4 4 4-4" />,
    diamond: <path d="m12 2 10 10-10 10L2 12 10 2Z" />,
  };
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {paths[name] ?? paths.grid}
    </svg>
  );
}
export function Mark({ large = false }: { large?: boolean }) {
  return (
    <svg
      className={large ? "brand-mark large" : "brand-mark"}
      viewBox="0 0 36 36"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M4 30 13 4 32 28 4 30 16 20 13 4m3 16 16 8"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinejoin="round"
      />
      <circle cx="16" cy="20" r="1.8" fill="currentColor" />
    </svg>
  );
}
export function Formula({
  value,
  className = "",
}: {
  value: string;
  className?: string;
}) {
  return (
    <span className={`formula ${className}`} aria-label={value}>
      {value
        .split(/(\d+(?:\.\d+)?)/)
        .map((piece, i) =>
          /^\d/.test(piece) ? <sub key={i}>{piece}</sub> : piece,
        )}
    </span>
  );
}
export const shortlistHint = (
  formula: string | null | undefined,
  on: boolean,
) => (on ? `Remove ${formula} from shortlist` : `Add ${formula} to shortlist`);
export function Button({
  children,
  onClick,
  kind = "secondary",
  disabled = false,
  label,
  hint,
  pressed,
  className = "",
}: {
  children: ReactNode;
  onClick?: () => void;
  kind?: "primary" | "secondary" | "ghost";
  disabled?: boolean;
  label?: string;
  /** Tooltip and accessible description; tells repeated buttons apart. */
  hint?: string;
  /** Marks a toggle and its state. */
  pressed?: boolean;
  className?: string;
}) {
  return (
    <button
      type="button"
      aria-label={label}
      title={hint}
      aria-pressed={pressed}
      className={`button ${kind} ${className}`}
      onClick={onClick}
      disabled={disabled}
    >
      {children}
    </button>
  );
}
export function SectionHeading({
  eyebrow,
  title,
  children,
}: {
  eyebrow?: string;
  title: string;
  children?: ReactNode;
}) {
  return (
    <div className="section-heading">
      <div>
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h2>{title}</h2>
      </div>
      {children}
    </div>
  );
}
export function Notice({
  children,
  compact = false,
  dataCode,
}: {
  children: ReactNode;
  compact?: boolean;
  dataCode?: string;
}) {
  return (
    <div className={`notice ${compact ? "compact" : ""}`} data-code={dataCode}>
      <Icon name="info" size={17} />
      <div>{children}</div>
    </div>
  );
}
export function Empty({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <div className="empty-state">
      <Icon name="space" size={30} />
      <h2>{title}</h2>
      <p>{children}</p>
    </div>
  );
}
export type Vars = CSSProperties & Record<`--${string}`, string | number>;
