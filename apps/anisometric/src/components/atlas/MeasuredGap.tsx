/** A published band-gap measurement for this exact formula, shown ahead of the model's own estimate. */
import { useEffect, useState } from "react";
import { loadProfile } from "../../data/atlas";
import type { MeasuredForm, MeasuredGap as Record_ } from "../../data/atlas";

export function sourceLink({ doi }: MeasuredForm) {
  return `https://doi.org/${doi}`;
}
export default function MeasuredGap({
  formula,
  estimate,
}: {
  formula: string;
  estimate?: number | null;
}) {
  const [found, setFound] = useState<{ formula: string; record: Record_ }>();
  useEffect(() => {
    let live = true;
    // The profile below makes the same request, so this one is shared, not repeated.
    loadProfile(formula).then(
      (p) => {
        if (live && p.measured_gap)
          setFound({ formula, record: p.measured_gap });
      },
      () => {},
    );
    return () => {
      live = false;
    };
  }, [formula]);
  if (found?.formula !== formula) return null;
  const { record } = found;
  const gap = estimate == null ? null : Math.abs(estimate - record.value);
  return (
    <div className="measured-gap" role="status">
      <p className="eyebrow">
        {record.typical ? "MEASURED BAND GAP" : "MEASURED FOR ONE FORM"}
      </p>
      <p className="measured-value">
        <strong>{record.value.toFixed(2)}</strong> eV{" "}
        <a href={sourceLink(record)} target="_blank" rel="noreferrer">
          Source ↗
        </a>
      </p>
      <p>
        {record.typical
          ? "From an experiment, so prefer it to the estimate. Values measured near absolute zero run slightly higher than at room temperature."
          : "This was measured on a less stable crystal form. The formula alone cannot say which form you have."}
        {record.typical && gap !== null && (
          <> The model’s own estimate, below, is {gap.toFixed(2)} eV away.</>
        )}
      </p>
      {record.forms.length > 1 && (
        <p>
          Other crystal forms:{" "}
          {record.forms.slice(1).map((form, i) => (
            <span key={form.mpid}>
              {i > 0 && ", "}
              <a href={sourceLink(form)} target="_blank" rel="noreferrer">
                {form.value.toFixed(2)} eV
              </a>
            </span>
          ))}
          .
        </p>
      )}
    </div>
  );
}
