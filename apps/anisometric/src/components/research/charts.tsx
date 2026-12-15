/** Minimal, accessible SVG chart primitives for the Research page (values supplied, never computed). */
import { useState, useRef, useLayoutEffect } from "react";
import type { ReactNode } from "react";

/** Reflow the drawing at its actual width so a narrow column never scales down the type. */
export function usePlotWidth(limit = 760) {
  const plot = useRef<SVGSVGElement>(null);
  const [width, setWidth] = useState(limit);
  useLayoutEffect(() => {
    const el = plot.current;
    if (!el) return;
    const observer = new ResizeObserver(([entry]) => {
      const w = Math.floor(entry.contentRect.width);
      if (w > 0) setWidth(Math.min(limit, w));
    });
    observer.observe(el);
    return () => observer.disconnect();
  }, [limit]);
  return { plot, width };
}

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
  rowHeight = 46,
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
  const { plot, width } = usePlotWidth(1200);
  const stacked = width < 580;
  const left = stacked ? 20 : 230,
    right = stacked ? 20 : 78,
    top = 14;
  if (stacked) rowHeight = 68;
  const height = top + rows.length * rowHeight + 30;
  const x = linear(domain, [left, width - right]);
  return (
    <figure className="rchart">
      <svg
        ref={plot}
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`${typeof caption === "string" ? caption : "Chart"}: ${rows
          .map((r) => `${r.label} ${r.value.toFixed(digits)} ${units}`)
          .join("; ")}`}
      >
        {ticks(domain, stacked ? 4 : 6).map((t) => (
          <g key={t} className="rchart-grid">
            {!stacked && <path d={`M${x(t)} ${top - 8}V${height - 26}`} />}
            <text x={x(t)} y={height - 8} textAnchor="middle">
              {t}
            </text>
          </g>
        ))}
        {!stacked && reference !== undefined && (
          <path
            className="rchart-reference"
            d={`M${x(reference)} ${top - 12}V${height - 26}`}
          />
        )}
        {rows.map((r, i) => {
          const start = top + i * rowHeight;
          const y = start + (stacked ? 50 : rowHeight / 2);
          const labelY = stacked ? start + 15 : y - 2;
          return (
            <g
              key={r.key}
              className={`rchart-row ${r.emphasis ?? "other"} ${active === r.key ? "active" : ""}`}
              onMouseEnter={() => setActive(r.key)}
              onMouseLeave={() => setActive(null)}
            >
              <rect
                x={0}
                y={start}
                width={width}
                height={rowHeight}
                className="rchart-hit"
              />
              <text x={0} y={labelY} className="rchart-label">
                {r.label}
              </text>
              {r.note && (
                <text x={0} y={labelY + 16} className="rchart-note">
                  {r.note}
                </text>
              )}
              {stacked && (
                <>
                  <path
                    className="strip-axis"
                    d={`M${left} ${y}H${width - right}`}
                  />
                  {reference !== undefined && (
                    <path
                      className="rchart-reference"
                      d={`M${x(reference)} ${y - 11}v22`}
                    />
                  )}
                </>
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
              <text
                x={width - 4}
                textAnchor="end"
                y={stacked ? labelY : y + 4}
                className="rchart-value"
              >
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

/** Show each repeat separately. Adjacent folds stack vertically without moving their x values. */
export function UnitStrip({
  values,
  units,
  title,
  subject,
}: {
  values: { repeat: number; fold: number; value: number }[];
  units: string;
  title: string;
  subject: string;
}) {
  const { plot, width } = usePlotWidth(1200);
  const compact = width < 500;
  const repeats = [...new Set(values.map((d) => d.repeat))];
  const low = Math.min(...values.map((d) => d.value)),
    high = Math.max(...values.map((d) => d.value));
  const pad = (high - low) * 0.06 || 0.01;
  const domain: [number, number] = [low - pad, high + pad];
  const left = compact ? 56 : 94,
    right = width - (compact ? 22 : 32),
    top = 12,
    row = 50;
  const bottom = top + repeats.length * row;
  const x = linear(domain, [left, right]);
  const better = values.filter((v) => v.value < 0).length;
  const showZero = domain[0] <= 0 && domain[1] >= 0;
  const marks = ticks(domain, compact ? 4 : 8);
  const dots = repeats.flatMap((repeat, i) => {
    const lanes: number[] = [];
    const group = values
      .filter((v) => v.repeat === repeat)
      .sort((a, b) => a.value - b.value);
    return group.map((v) => {
      const cx = x(v.value);
      let lane = lanes.findIndex((last) => cx - last >= 13);
      if (lane === -1) lane = lanes.length;
      lanes[lane] = cx;
      const offset =
        lane === 0 ? 0 : Math.ceil(lane / 2) * (lane % 2 ? -13 : 13);
      return { ...v, cx, cy: top + row * (i + 0.5) + offset };
    });
  });
  return (
    <figure className="rchart unit-strip">
      <figcaption>
        <span className="rchart-title">{title}</span>
        <span>
          <b>
            {better} of {values.length}
          </b>{" "}
          splits gave {subject} a lower mean absolute error than the original
          model.
        </span>
      </figcaption>
      <svg
        ref={plot}
        viewBox={`0 0 ${width} ${bottom + 40}`}
        role="img"
        aria-label={`${title}. Updated minus original MAE in ${units}. ${dots.map((d) => `Repeat ${d.repeat + 1}, fold ${d.fold + 1}: ${d.value}`).join("; ")}`}
      >
        {marks.map((t) => (
          <g key={t} className="rchart-grid">
            <path d={`M${x(t)} ${top}V${bottom + 5}`} />
            <text x={x(t)} y={bottom + 23} textAnchor="middle">
              {String(t).replace("-", "−")}
            </text>
          </g>
        ))}
        {repeats.map((r, i) => {
          const y = top + row * (i + 0.5);
          return (
            <g key={r}>
              <text className="rchart-label" x={0} y={y + 4}>
                {compact ? "R" : "Repeat "}
                {r + 1}
              </text>
              <path className="strip-axis" d={`M${left} ${y}H${right}`} />
            </g>
          );
        })}
        {showZero && (
          <path className="rchart-reference" d={`M${x(0)} ${top}V${bottom}`} />
        )}
        {dots.map((d) => (
          <circle
            key={d.repeat + ":" + d.fold}
            cx={d.cx}
            cy={d.cy}
            r={5.5}
            className={d.value < 0 ? "better" : "worse"}
          >
            <title>
              Repeat {d.repeat + 1}, fold {d.fold + 1} ·{" "}
              {d.value > 0 ? "+" : ""}
              {d.value} {units}
            </title>
          </circle>
        ))}
      </svg>
      <div className="strip-key">
        <span>Each dot is one fold within a repeat.</span>
        <b>MAE change ({units})</b>
        <span>← Lower error{high > 0 ? " · Higher error →" : ""}</span>
      </div>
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
