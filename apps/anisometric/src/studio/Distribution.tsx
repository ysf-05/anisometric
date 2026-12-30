import { useMemo, useState, type PointerEvent } from "react";
import type { PredictionResponse, PredictionRow } from "../data/live";
import { compatibleInterval } from "../data/version";
import { Formula } from "../components/ui";

export default function Distribution({
  response,
  range,
  detail,
  eligibility,
  rankFor,
  saved,
  review,
  select,
  inspect,
}: {
  response: PredictionResponse;
  range: [number, number];
  detail?: PredictionRow;
  eligibility: import("../data/eligibility").EligibilityReport | null;
  rankFor: (row: PredictionRow) => number | undefined;
  saved: (row: PredictionRow) => boolean;
  review: () => void;
  select: (row: PredictionRow) => void;
  inspect: (row: PredictionRow, pointer: boolean) => void;
}) {
  const [probe, setProbe] = useState<number | null>(null);
  const rows = useMemo(
    () =>
      response.results
        .filter((r) => !r.error && Number.isFinite(r.point?.base))
        .sort((a, b) => a.point!.base - b.point!.base),
    [response],
  );
  const band = response.property_id === "experimental_bandgap_eV";
  const target =
    band &&
    range.every(Number.isFinite) &&
    range[0] >= 0 &&
    range[1] >= range[0]
      ? range
      : null;
  const upper = target?.[1] ?? 0;
  // Keep the full step function stable while a pointer probes the curve.
  const geometry = useMemo(() => {
    if (!rows.length) return null;
    const min = Math.floor(Math.min(0, rows[0].point!.base));
    const max = Math.ceil(
      Math.max(1, upper, rows[rows.length - 1].point!.base),
    );
    const x = (v: number) => ((v - min) / (max - min)) * 100;
    const y = (n: number) => 100 * (1 - n / rows.length);
    const points = rows.flatMap((r, index) =>
      r.point!.base === rows[index + 1]?.point?.base
        ? []
        : [{ value: r.point!.base, index }],
    );
    const line =
      "M0 100" +
      points.map((p) => "H" + x(p.value) + "V" + y(p.index + 1)).join("") +
      "H100";
    return { min, max, x, y, points, line };
  }, [rows, upper]);
  const inside = useMemo(
    () =>
      target &&
      rows.filter(
        (r) => r.point!.base >= target[0] && r.point!.base <= target[1],
      ).length,
    [rows, target],
  );
  if (!geometry) return null;
  const { min, max, x, y, points, line } = geometry;
  const i = Math.max(
    0,
    rows.findIndex((r) => r.row_index === detail?.row_index),
  );
  const row = rows[i],
    interval = compatibleInterval(response, row);
  const units = response.units;
  const identity = eligibility?.rows.find(
    (x) =>
      x.row_index === row.row_index &&
      x.canonical_id === row.canonical_id &&
      x.user_id === row.user_id,
  );
  const rank = rankFor(row);
  const inRange =
    target && row.point!.base >= target[0] && row.point!.base <= target[1];
  function pick(index: number) {
    setProbe(null);
    select(rows[(index + rows.length) % rows.length]);
  }
  function nearest(field: HTMLElement, clientX: number) {
    const box = field.getBoundingClientRect();
    const v = min + ((clientX - box.left) / box.width) * (max - min);
    let low = 0,
      high = rows.length - 1;
    while (low < high) {
      const mid = (low + high) >> 1;
      if (rows[mid].point!.base < v) low = mid + 1;
      else high = mid;
    }
    return low &&
      Math.abs(rows[low - 1].point!.base - v) <
        Math.abs(rows[low].point!.base - v)
      ? low - 1
      : low;
  }
  function previewEstimate(e: PointerEvent<HTMLDivElement>) {
    if (e.pointerType !== "touch")
      setProbe(nearest(e.currentTarget, e.clientX));
  }
  const hovered = probe === null ? null : rows[probe];
  return (
    <section
      className="distribution"
      aria-label="Cumulative distribution of predictions"
    >
      <div className="distribution-graph">
        <div className="distribution-key">
          <strong>Cumulative count</strong>
          <span>
            {target
              ? inside +
                " of " +
                rows.length +
                " estimates in " +
                target[0] +
                "–" +
                target[1] +
                " " +
                units
              : rows.length + " estimates"}
          </span>
        </div>
        <div
          className="distribution-field"
          onPointerMove={previewEstimate}
          onPointerLeave={() => setProbe(null)}
          onClick={(e) => pick(nearest(e.currentTarget, e.clientX))}
        >
          {hovered && (
            <div
              className="probe"
              aria-hidden="true"
              style={{ left: x(hovered.point!.base) + "%" }}
            >
              <span
                style={{
                  transform:
                    x(hovered.point!.base) > 50
                      ? "translateX(-100%)"
                      : undefined,
                }}
              >
                <Formula value={hovered.original_formula!} /> ·{" "}
                {hovered.point!.base.toFixed(2)} {units}
              </span>
            </div>
          )}
          <svg
            viewBox="0 0 100 100"
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            <defs>
              <linearGradient id="cdf-fill" x2="0" y2="1">
                <stop stopColor="currentColor" stopOpacity=".34" />
                <stop offset="1" stopColor="currentColor" stopOpacity=".015" />
              </linearGradient>
            </defs>
            {target && (
              <rect
                x={x(target[0])}
                width={x(target[1]) - x(target[0])}
                height="100"
                fill="var(--window)"
                opacity=".22"
              />
            )}
            <path d={line + "V100Z"} fill="url(#cdf-fill)" />
            <path
              d={line}
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              vectorEffect="non-scaling-stroke"
            />
            <path
              d={"M" + x(row.point!.base) + " 0V100"}
              stroke="var(--fg)"
              strokeDasharray="3 4"
              vectorEffect="non-scaling-stroke"
            />
          </svg>
          {[...new Set([0, Math.floor(rows.length / 2), rows.length])].map(
            (count) => (
              <span
                key={count}
                className="distribution-y"
                style={{ top: y(count) + "%" }}
              >
                {count}
              </span>
            ),
          )}
          {[0, 1, 2, 3, 4].map((n) => (
            <span
              key={n}
              className="distribution-x"
              style={{ left: n * 25 + "%" }}
            >
              {min + ((max - min) * n) / 4}
            </span>
          ))}
          {points.length <= 128 &&
            points.map((p) => (
              <i
                key={p.index}
                data-current={p.value === row.point!.base}
                style={{ left: x(p.value) + "%", top: y(p.index + 1) + "%" }}
              />
            ))}
          <input
            type="range"
            min={0}
            max={rows.length - 1}
            value={i}
            aria-label="Candidate in ascending prediction order"
            aria-valuetext={
              row.original_formula +
              " " +
              row.point!.base.toFixed(2) +
              " " +
              units
            }
            onChange={(e) => pick(e.currentTarget.valueAsNumber)}
          />
        </div>
        <p>
          Predicted {band ? "band gap" : "critical temperature"} ({units})
        </p>
        {!band && (
          <p>
            Conditional on known superconductivity. This model cannot determine
            whether a material superconducts.
          </p>
        )}
      </div>
      <div className="distribution-readout">
        <div className="distribution-key">
          <span>Candidate {row.row_index + 1}</span>
          <div>
            <button aria-label="Previous estimate" onClick={() => pick(i - 1)}>
              ←
            </button>
            <button aria-label="Next estimate" onClick={() => pick(i + 1)}>
              →
            </button>
          </div>
        </div>
        <div aria-live="polite">
          <strong>
            <Formula value={row.original_formula!} />
          </strong>
          <p>
            {row.point!.base.toFixed(2)} {units}
          </p>
          <small>
            {interval
              ? Math.round(interval.level * 100) +
                "% interval " +
                interval.lower.toFixed(2) +
                "–" +
                interval.upper.toFixed(2) +
                " " +
                units
              : "No compatible interval"}
          </small>
        </div>
        <div className="trace-row">
          <span>
            {target && (inRange ? "In target · " : "Outside target · ")}
            {band
              ? identity
                ? (identity.eligible ? "Eligible" : "Excluded") +
                  " · " +
                  eligibility!.mode
                : "Eligibility unavailable"
              : "Conditional Tc"}
            {rank !== undefined && " · Composition rank " + rank}
            {saved(row) && " · Shortlisted"}
          </span>
          <button onClick={review}>
            Review input row {row.row_index + 1} ↓
          </button>
        </div>
        <button
          className="inspect-estimate"
          onClick={(e) => inspect(row, e.detail > 0)}
        >
          Investigate <span aria-hidden="true">↗</span>
        </button>
      </div>
    </section>
  );
}
