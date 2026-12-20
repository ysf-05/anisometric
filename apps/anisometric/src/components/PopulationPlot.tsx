import type { LiveSession } from "./LiveDiscovery";
import type { PredictionRow } from "../data/live";
import { compatibleInterval } from "../data/version";
import { Formula } from "./ui";
import "./instruments.css";

export function PopulationPlot({
  session,
  select,
}: {
  session: LiveSession;
  select: (row: PredictionRow) => void;
}) {
  const { response, comparison, range, population } = session;
  const band = session.property === "experimental_bandgap_eV";
  const target =
    band &&
    range.every(Number.isFinite) &&
    range[0] >= 0 &&
    range[1] >= range[0]
      ? range
      : null;
  const rows = (response?.results ?? []).filter((r) => !r.error && r.point);
  const ranking = comparison?.rankings.find(
    (r) => r.strategy === session.strategy,
  );
  if (!target && !rows.length) return null;
  const points = rows.map((row) => ({
    row,
    value: row.point!.base,
    interval: compatibleInterval(response!, row),
    rank: ranking?.rankings.find((x) => x.canonical_id === row.canonical_id)
      ?.rank,
  }));
  const min = Math.floor(
    Math.min(0, ...points.map((p) => p.interval?.lower ?? p.value)),
  );
  const max = Math.ceil(
    Math.max(
      band ? 4 : 1,
      target?.[1] ?? 0,
      ...points.flatMap((p) => [p.interval?.upper ?? p.value, p.value]),
    ),
  );
  const pos = (n: number) => ((n - min) / (max - min)) * 100 + "%";
  const windowMark = target && (
    <i
      className="window-mark"
      style={{
        left: pos(target[0]),
        right: ((max - target[1]) / (max - min)) * 100 + "%",
      }}
    />
  );
  const inside =
    target &&
    points.filter((p) => p.value >= target[0] && p.value <= target[1]).length;
  return (
    <section
      className="population-plot"
      aria-label="Candidate estimates and target"
    >
      <div className="instrument-cap">
        <span>
          {points.length ? points.length + " scored rows" : "Target window"}
        </span>
        {target && (
          <strong>
            {target.join(" – ")} eV
            {inside !== null && points.length > 0
              ? " · " + inside + " inside"
              : ""}
          </strong>
        )}
      </div>
      <div className="pool-axis">
        <span>{min}</span>
        <div>
          {windowMark}
          {[0.25, 0.5, 0.75].map((fraction) => (
            <span
              key={fraction}
              className="pool-division"
              style={{ left: fraction * 100 + "%" }}
            >
              {min + fraction * (max - min)}
            </span>
          ))}
        </div>
        <span>
          {max} {band ? "eV" : "K"}
        </span>
      </div>
      {!!points.length && (
        <>
          <div className="pool-scroll">
            {points.map(({ row, value, interval, rank }) => {
              const kinds =
                population?.candidates
                  .find((c) => c.canonical_id === row.canonical_id)
                  ?.sources.map((s) => s.kind) ?? [];
              const source = [
                kinds.some((k) => k.startsWith("cod_")) && "COD",
                kinds.includes("hypothetical_suggestion") && "Suggested",
                (!kinds.length || kinds.some((k) => k.startsWith("user_"))) &&
                  "Input",
              ]
                .filter(Boolean)
                .join(" + ");
              return (
                <button
                  key={row.row_index}
                  aria-pressed={session.selectedRowIndex === row.row_index}
                  onClick={() => select(row)}
                >
                  <span>
                    {rank ? "#" + rank + " " : ""}
                    <Formula value={row.original_formula!} />
                    <small>{source}</small>
                  </span>
                  <span className="pool-track">
                    {windowMark}
                    {interval && (
                      <i
                        className="pool-range"
                        style={{
                          left: pos(interval.lower),
                          right:
                            (100 * (max - interval.upper)) / (max - min) + "%",
                        }}
                      />
                    )}
                    <i className="pool-point" style={{ left: pos(value) }} />
                  </span>
                  <span>
                    {value.toFixed(2)}
                    {interval && (
                      <small>
                        {interval.lower.toFixed(2)}–{interval.upper.toFixed(2)}
                      </small>
                    )}
                  </span>
                </button>
              );
            })}
          </div>
          <p className="d-note">
            Select a row for details below. Diamonds show estimates
            {points.some((p) => p.interval) &&
              ", lines show prediction intervals"}
            .{" "}
            {target &&
              "The shaded target counts estimates before eligibility review. Only ranked compositions have a rank."}
          </p>
        </>
      )}
    </section>
  );
}
