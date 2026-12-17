import { createContext } from "react";
import type { PredictionRow } from "../data/live";

// A transient viewing aid. The composition, provenance and saved selection are immutable.
export const ElementFocus = createContext<{
  symbol: string | null;
  choose: (s: string | null) => void;
}>({ symbol: null, choose: () => {} });

export function DescriptorReadout({ row }: { row: PredictionRow }) {
  const s = row.chemical_support;
  if (!s || !("cautions" in s)) return null;
  return (
    <details className="descriptor-readout">
      <summary>
        Chemical support{" "}
        <span>{s.familiar_system ? "Familiar system" : "Unseen system"}</span>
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
