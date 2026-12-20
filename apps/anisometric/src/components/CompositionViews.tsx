import { ElementFocus } from "./Specimen";
import { useContext, useState } from "react";
import type { PredictionRow, SavedMaterial } from "../data/live";
import { Formula } from "./ui";
import { periodicCells } from "./research/periodic";
import "./instruments.css";

function elements(rows: PredictionRow[]) {
  return Array.from(
    new Set(rows.flatMap((r) => Object.keys(r.atomic_fractions ?? {}))),
  ).sort();
}
const pct = (n: number) => (100 * n).toFixed(1) + "%";
export function CompositionDial({ row }: { row: PredictionRow }) {
  const entries = Object.entries(row.atomic_fractions ?? {});
  const { symbol: focus, choose } = useContext(ElementFocus);
  if (!entries.length) return null;
  const [symbol, fraction] = entries.find(([s]) => s === focus) ?? entries[0];
  const cell = periodicCells.find((c) => c.symbol === symbol);
  let offset = 0;
  return (
    <section className="dial" aria-label="Atomic fraction inspector">
      <svg viewBox="-56 -56 112 112" aria-hidden="true">
        {entries.map(([s, f]) => {
          const start = offset;
          offset += 100 * f;
          return (
            <circle
              key={s}
              r="44"
              fill="none"
              pathLength="100"
              strokeDasharray={100 * f + " 100"}
              strokeDashoffset={-start}
              transform="rotate(-90)"
              stroke={s === symbol ? "var(--accent)" : "var(--line-strong)"}
              strokeWidth={s === symbol ? 11 : 5}
            />
          );
        })}
        {Array.from({ length: 60 }, (_, i) => (
          <path
            key={i}
            d={i % 5 ? "M0 -52v1" : "M0 -54v3"}
            transform={"rotate(" + 6 * i + ")"}
            stroke="var(--muted)"
            strokeWidth=".6"
          />
        ))}
        <text y="0" textAnchor="middle" fill="currentColor" fontSize="25">
          {symbol}
        </text>
        <text y="17" textAnchor="middle" fill="currentColor" fontSize="12">
          {pct(fraction)}
        </text>
      </svg>
      <div>
        <div className="eyebrow">Atomic fractions</div>
        <div className="dial-controls">
          {entries.map(([s, f]) => (
            <button
              key={s}
              type="button"
              aria-pressed={focus === s}
              title={
                focus === s
                  ? "Clear site highlight"
                  : "Highlight " + s + " in the reference structure"
              }
              onClick={() => choose(focus === s ? null : s)}
            >
              {s} <small>{pct(f)}</small>
            </button>
          ))}
        </div>
        <small aria-live="polite">
          {symbol}
          {cell &&
            cell.row < 7 &&
            " · Period " + (cell.row + 1) + " · Group " + (cell.col + 1)}{" "}
          · {pct(fraction)} of atoms
        </small>
      </div>
    </section>
  );
}

export function ElementAtlas({
  rows,
  element,
  onChange,
  focus,
}: {
  rows: PredictionRow[];
  element: string | null;
  onChange: (s: string | null) => void;
  focus?: PredictionRow;
}) {
  const counts = elements(rows)
    .map((symbol) => ({
      symbol,
      n: rows.filter((r) => r.atomic_fractions?.[symbol]).length,
    }))
    .sort((a, b) => b.n - a.n);
  if (!counts.length) return null;
  return (
    <div className="element-strip">
      <div className="instrument-cap">
        <span>Element frequency · {rows.length} valid rows</span>
        <span>Dot marks focus composition</span>
      </div>
      <div className="element-scroll">
        {counts.map(({ symbol, n }) => (
          <button
            key={symbol}
            aria-pressed={symbol === element}
            onClick={() => onChange(element === symbol ? null : symbol)}
            title={symbol + " in " + n + " of " + rows.length + " valid rows"}
            aria-label={"Filter by " + symbol + ", " + n + " rows"}
          >
            <b>
              {symbol}
              {!!focus?.atomic_fractions?.[symbol] && <sup>●</sup>}
            </b>
            <span className="frequency-track" aria-hidden="true">
              <i style={{ height: (100 * n) / counts[0].n + "%" }} />
            </span>
            <span>{n}</span>
          </button>
        ))}
      </div>
    </div>
  );
}

export function ChemicalDifference({
  materials,
  highlight,
}: {
  highlight?: number;
  materials: SavedMaterial[];
}) {
  const [index, choose] = useState(0);
  const reference = materials[index] ?? materials[0];
  const symbols = elements(materials.map((m) => m.row));
  if (!symbols.length) return null;
  return (
    <section className="differences">
      <div className="instrument-cap">
        <span>Composition change</span>
        <label>
          Relative to{" "}
          <select
            value={materials.indexOf(reference)}
            onChange={(e) => choose(Number(e.target.value))}
          >
            {materials.map(({ row }, i) => (
              <option key={i} value={i}>
                {row.original_formula}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div className="delta-grid">
        {materials.map(({ row, response }, i) => {
          const diff = row.point!.base - reference.row.point!.base;
          return (
            <div key={i} data-highlight={highlight === i}>
              <strong>
                <Formula value={row.original_formula!} />
              </strong>{" "}
              <small>
                {materials[i] === reference
                  ? "Reference"
                  : (diff > 0 ? "+" : "") +
                    diff.toFixed(3) +
                    " " +
                    response.units}
              </small>
              {symbols.map((s) => {
                const f = row.atomic_fractions?.[s] ?? 0;
                const d = f - (reference.row.atomic_fractions?.[s] ?? 0);
                return (
                  <div className="fraction-row" key={s}>
                    <span>{s}</span>
                    <i>
                      <i style={{ width: 100 * f + "%" }} />
                    </i>
                    <span>{pct(f)}</span>
                    <span>
                      {d === 0
                        ? "—"
                        : (d > 0 ? "+" : "") + (100 * d).toFixed(1)}
                    </span>
                  </div>
                );
              })}
            </div>
          );
        })}
      </div>
      <p className="d-note">
        Bars show atomic fractions. Changes are in percentage points. Estimate
        differences do not establish an effect of substitution.
      </p>
    </section>
  );
}
