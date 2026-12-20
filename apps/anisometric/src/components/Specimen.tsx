import { useContext } from "react";
import { periodicCells } from "./research/periodic";

import { createContext } from "react";
import type { PredictionRow } from "../data/live";

// A transient viewing aid. The composition, provenance and saved selection are immutable.
export const ElementFocus = createContext<{
  symbol: string | null;
  choose: (s: string | null) => void;
}>({ symbol: null, choose: () => {} });

export function DescriptorReadout({
  row,
  expanded = false,
}: {
  row: PredictionRow;
  expanded?: boolean;
}) {
  const s = row.chemical_support;
  if (!s || !("cautions" in s)) return null;
  return (
    <details className="descriptor-readout" open={expanded}>
      <summary>
        <span>Chemical support</span>
        <span className="support-system">
          {s.familiar_system ? "Familiar system" : "Unseen system"}
        </span>
      </summary>
      <p>
        Nearest training composition in each representation. Smaller distances
        mean greater similarity. The scales differ and may identify different
        neighbours.
      </p>
      <dl>
        <div>
          <dt>Atomic fractions · L1</dt>
          <dd>{s.fraction_L1.toFixed(3)}</dd>
        </div>
        <div>
          <dt>Descriptors · RMS</dt>
          <dd>{s.robust_RMS.toFixed(3)}</dd>
        </div>
        <div>
          <dt>Median fills</dt>
          <dd>
            {s.imputed_descriptor_count} / {s.descriptor_count}
          </dd>
        </div>
      </dl>
      {s.descriptor_count > 0 && (
        <meter
          aria-label="Descriptors filled with medians"
          value={s.imputed_descriptor_count}
          min={0}
          max={s.descriptor_count}
        />
      )}
      <p>
        Similarity does not explain the cause of a prediction or measure its
        accuracy.
      </p>
    </details>
  );
}

export function FractionPlate({
  row,
  showStructure,
}: {
  row: PredictionRow;
  showStructure: () => void;
}) {
  const { symbol, choose } = useContext(ElementFocus);
  const entries = Object.entries(row.atomic_fractions ?? {}).sort(
    ([, a], [, b]) => b - a,
  );
  const [key, share] = entries.find(([name]) => name === symbol) ?? entries[0];
  const cell = periodicCells.find((c) => c.symbol === key);
  return (
    <section className="fraction-plate">
      <div className="plate-dial">
        <svg viewBox="-120 -120 240 240" aria-hidden="true">
          {Array.from({ length: 100 }, (_, i) => (
            <path
              key={i}
              transform={`rotate(${i * 3.6})`}
              d={i % 10 === 0 ? "M0 -116v12" : "M0 -113v5"}
              stroke="currentColor"
              opacity={i % 10 === 0 ? 1 : 0.4}
            />
          ))}
          <circle
            r="95"
            fill="none"
            stroke="var(--line-strong)"
            strokeWidth="1"
          />
          <circle
            r="95"
            fill="none"
            stroke="var(--accent)"
            strokeWidth="9"
            transform="rotate(-90)"
            pathLength="100"
            strokeDasharray={100 * share + " 100"}
          />
        </svg>
        <div>
          <strong>{key}</strong>
          {(100 * share).toFixed(2)}%
          <small>
            {cell && cell.row < 7
              ? `Period ${cell.row + 1} · Group ${cell.col + 1}`
              : row.chemical_system}
          </small>
        </div>
      </div>
      <div className="plate-elements">
        <h2>Atomic fractions</h2>
        <p>Share of atoms in the submitted formula</p>
        {entries.map(([el, f]) => (
          <button key={el} aria-pressed={el === key} onClick={() => choose(el)}>
            <b>{el}</b>
            <span>
              <i style={{ width: 100 * f + "%" }} />
            </span>
            {(100 * f).toFixed(2)}%
          </button>
        ))}
        <button
          className="plate-reveal"
          onClick={() => {
            choose(key);
            showStructure();
          }}
        >
          Inspect {key} in structure →
        </button>
        <p>
          Displayed site counts depend on the independent structure and its
          occupancies.
        </p>
      </div>
    </section>
  );
}
