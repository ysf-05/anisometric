import { useRef, useState } from "react";
type Range = [number, number];
const number = (value: number) => String(Number(value.toPrecision(12)));

/** A linear energy axis. No measured samples or inferred distribution. */
export default function TargetWindow({
  range,
  update,
}: {
  range: Range;
  update: (range: Range) => void;
}) {
  const [low, high] = range;
  const [dragLimit, holdLimit] = useState<number | null>(null);
  const limit = dragLimit ?? Math.max(4, Math.ceil(high));
  const axis = useRef<HTMLDivElement>(null);
  const drag = useRef<{
    index: 0 | 1;
    left: number;
    width: number;
    limit: number;
    offset: number;
    pointer: number;
  } | null>(null);
  const pos = (x: number) => (x / limit) * 100 + "%";
  const step = limit / 4;
  function change(i: 0 | 1, value: number) {
    const next: Range = [low, high];
    next[i] =
      i === 0
        ? Math.min(high, Math.max(0, value))
        : Math.max(low, Math.min(limit, value));
    if (next[i] !== range[i]) update(next);
  }
  function handle(index: 0 | 1) {
    const lower = index === 0;
    const value = range[index];
    const min = lower ? 0 : low,
      max = lower ? high : limit;
    return (
      <div
        key={index}
        className="energy-handle"
        data-bound={lower ? "lower" : "upper"}
        role="slider"
        tabIndex={0}
        aria-label={lower ? "Lower target energy" : "Upper target energy"}
        aria-valuemin={min}
        aria-valuemax={max}
        aria-valuenow={value}
        aria-valuetext={value + " eV"}
        aria-describedby="energy-help"
        style={{ left: pos(value) }}
        onKeyDown={(e) => {
          const unit = e.shiftKey ? 0.01 : 0.1;
          const key: Record<string, number> = {
            ArrowLeft: -unit,
            ArrowDown: -unit,
            ArrowRight: unit,
            ArrowUp: unit,
            PageDown: -0.5,
            PageUp: 0.5,
          };
          if (e.key === "Home" || e.key === "End")
            change(index, e.key === "Home" ? min : max);
          else if (Object.hasOwn(key, e.key))
            change(index, Number((value + key[e.key]).toFixed(10)));
          else return;
          e.preventDefault();
        }}
        onPointerDown={(e) => {
          if (e.button !== 0 || !e.isPrimary || drag.current) return;
          const { left, width } = axis.current!.getBoundingClientRect();
          e.currentTarget.setPointerCapture(e.pointerId);
          e.currentTarget.focus({ preventScroll: true });
          holdLimit(limit);
          drag.current = {
            index,
            left,
            width,
            limit,
            pointer: e.pointerId,
            offset: e.clientX - left - width * (value / limit),
          };
        }}
        onPointerMove={(e) => {
          const d = drag.current;
          if (!d || d.pointer !== e.pointerId || d.index !== index) return;
          const ratio = Math.min(
            1,
            Math.max(0, (e.clientX - d.left - d.offset) / d.width),
          );
          change(index, Number((ratio * d.limit).toFixed(1)));
        }}
        onLostPointerCapture={() => {
          drag.current = null;
          holdLimit(null);
        }}
      >
        <span aria-hidden="true">
          <svg viewBox="0 0 20 20" width="20" height="20">
            <path
              d="M8 6v8m4-8v8"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
            />
          </svg>
        </span>
      </div>
    );
  }
  return (
    <section
      className="population-plot target-window"
      aria-label="Candidate estimates and target"
    >
      <header>
        <div>
          <span>Target window</span>
          <strong>
            {low} – {high} eV
          </strong>
        </div>
        <span className="window-width">
          Width <b>{number(high - low)} eV</b>
        </span>
      </header>
      <div
        className="energy-scale"
        ref={axis}
        data-tight={(high - low) / limit < 0.16}
      >
        <div className="energy-ticks" aria-hidden="true">
          {Array.from({ length: 41 }, (_, i) => (
            <i
              key={i}
              data-major={
                i % 10 === 0 ? "major" : i % 5 === 0 ? "half" : "minor"
              }
              style={{ left: i * 2.5 + "%" }}
            >
              {i % 5 === 0 && <span>{number((i / 10) * step)}</span>}
            </i>
          ))}
        </div>
        <div
          aria-hidden="true"
          className="energy-window"
          style={{ left: pos(low), width: pos(high - low) }}
        />
        {handle(0)}
        {handle(1)}
      </div>
      <footer>
        <span id="energy-help">
          Drag the handles or use arrow keys to adjust the bounds.
        </span>
        <span>Band gap (eV)</span>
      </footer>
    </section>
  );
}
