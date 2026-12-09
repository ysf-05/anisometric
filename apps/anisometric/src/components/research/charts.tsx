/** Minimal, accessible SVG chart primitives for the Research page (values supplied, never computed). */
import { useState } from "react";
import type { ReactNode } from "react";

export type DotRow = {
  key: string;
  label: string;
  note?: string;
  value: number;
  lo?: number;
  hi?: number;
  emphasis?: "reference" | "current" | "other";
};

export function linear(domain: [number, number], range: [number, number]) {
  const [d0, d1] = domain,
    [r0, r1] = range;
  return (v: number) => r0 + ((v - d0) / (d1 - d0 || 1)) * (r1 - r0);
}

export function ticks([lo, hi]: [number, number], count = 5) {
  const step = (hi - lo) / count;
  const magnitude = 10 ** Math.floor(Math.log10(step));
  const nice =
    [1, 2, 2.5, 5, 10].map((m) => m * magnitude).find((m) => m >= step) ?? step;
  const out: number[] = [];
  for (let v = Math.ceil(lo / nice) * nice; v <= hi + 1e-9; v += nice)
    out.push(Number(v.toFixed(6)));
  return out;
}

/** Horizontal dot-and-range chart with an optional reference value. */
export function DotRangeChart({
  rows,
  domain,
  reference,
  units,
  digits = 3,
  caption,
  rowHeight = 34,
}: {
  rows: DotRow[];
  domain: [number, number];
  reference?: number;
  units: string;
  digits?: number;
  caption: ReactNode;
  rowHeight?: number;
}) {
  const [active, setActive] = useState<string | null>(null);
  const width = 720,
    left = 188,
    right = 96,
    top = 26;
  const height = top + rows.length * rowHeight + 30;
  const x = linear(domain, [left, width - right]);
  return (
    <figure className="rchart">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`${typeof caption === "string" ? caption : "Chart"}: ${rows
          .map((r) => `${r.label} ${r.value.toFixed(digits)} ${units}`)
          .join("; ")}`}
      >
        {ticks(domain).map((t) => (
          <g key={t} className="rchart-grid">
            <path d={`M${x(t)} ${top - 8}V${height - 26}`} />
            <text x={x(t)} y={height - 8} textAnchor="middle">
              {t}
            </text>
          </g>
        ))}
        {reference !== undefined && (
          <path
            className="rchart-reference"
            d={`M${x(reference)} ${top - 12}V${height - 26}`}
          />
        )}
        {rows.map((r, i) => {
          const y = top + i * rowHeight + rowHeight / 2;
          return (
            <g
              key={r.key}
              className={`rchart-row ${r.emphasis ?? "other"} ${active === r.key ? "active" : ""}`}
              onMouseEnter={() => setActive(r.key)}
              onMouseLeave={() => setActive(null)}
            >
              <rect
                x={0}
                y={y - rowHeight / 2}
                width={width}
                height={rowHeight}
                className="rchart-hit"
              />
              <text x={0} y={y - 2} className="rchart-label">
                {r.label}
              </text>
              {r.note && (
                <text x={0} y={y + 11} className="rchart-note">
                  {r.note}
                </text>
              )}
              {r.lo !== undefined && r.hi !== undefined && (
                <path
                  className="rchart-range"
                  d={`M${x(r.lo)} ${y}H${x(r.hi)}`}
                />
              )}
              <circle
                cx={x(r.value)}
                cy={y}
                r={r.emphasis === "current" ? 6.5 : 5}
              />
              <text x={width - right + 14} y={y + 4} className="rchart-value">
                {r.value.toFixed(digits)}
              </text>
            </g>
          );
        })}
      </svg>
      <figcaption>{caption}</figcaption>
    </figure>
  );
}

/** Per-unit paired differences: each dot one fold × repeat unit. */
export function UnitStrip({
  values,
  units,
  label,
}: {
  values: { key: string; value: number }[];
  units: string;
  label: string;
}) {
  const width = 720,
    height = 92;
  const lo = Math.min(0, ...values.map((v) => v.value)) * 1.15,
    hi = Math.max(0, ...values.map((v) => v.value)) * 1.15 || 0.01;
  const x = linear([lo, hi], [24, width - 24]);
  const better = values.filter((v) => v.value < 0).length;
  return (
    <figure className="rchart unit-strip">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`${label}: ${better} of ${values.length} units lower error than the Version 1 method.`}
      >
        <path className="rchart-reference" d={`M${x(0)} 8V${height - 24}`} />
        {ticks([lo, hi], 6).map((t) => (
          <text
            key={t}
            x={x(t)}
            y={height - 6}
            textAnchor="middle"
            className="rchart-tick"
          >
            {t}
          </text>
        ))}
        {values.map((v, i) => (
          <circle
            key={v.key}
            cx={x(v.value)}
            cy={26 + (i % 5) * 9}
            r="5"
            className={v.value < 0 ? "better" : "worse"}
          >
            <title>
              {v.key}: {v.value.toFixed(3)} {units}
            </title>
          </circle>
        ))}
      </svg>
      <figcaption>
        <b>
          {better} of {values.length}
        </b>{" "}
        {label}
      </figcaption>
    </figure>
  );
}

/** Small segmented control. */
export function Segmented<T extends string | number>({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: T;
  options: [T, string][];
  onChange: (value: T) => void;
}) {
  return (
    <div className="rseg" role="group" aria-label={label}>
      {options.map(([v, text]) => (
        <button
          key={String(v)}
          type="button"
          aria-pressed={value === v}
          onClick={() => onChange(v)}
        >
          {text}
        </button>
      ))}
    </div>
  );
}
