import type { CSSProperties } from "react";
import type { PeriodicTableResponse } from "../../data/exploration";
import type { PredictionRow } from "../../data/live";
import { Button } from "../ui";

export default function PeriodicView({
  data,
  row,
  selected,
  onElement,
}: {
  data: PeriodicTableResponse;
  row?: PredictionRow;
  selected: string | null;
  onElement: (symbol: string | null) => void;
}) {
  const active = data.elements.find((element) => element.symbol === selected);
  const maxTraining = Math.max(
    1,
    ...data.elements.map((element) => element.training_compositions),
  );
  const group =
    active?.group == null
      ? []
      : data.elements.filter(
          (element) =>
            element.group === active.group && element.symbol !== active.symbol,
        );
  return (
    <section className="live-periodic" aria-label="Live periodic summary">
      <p>
        Highlight: selected composition. Outline: element display filter. Counts
        describe the complete validated population, not the currently visible
        subset.
      </p>
      <div
        className="periodic-scroll"
        tabIndex={0}
        aria-label="Scrollable verified periodic table"
      >
        <div
          className="periodic-grid"
          role="group"
          aria-label="Verified elemental metadata"
        >
          {data.elements.map((element) => {
            const z = element.atomic_number,
              f = (z >= 57 && z <= 71) || (z >= 89 && z <= 103);
            const column = f
              ? (z >= 89 ? z - 89 : z - 57) + 3
              : (element.group ?? 3);
            const period = f ? (z >= 89 ? 10 : 9) : element.period;
            const fraction = row?.atomic_fractions?.[element.symbol];
            const coverage = element.training_available
              ? 8 +
                (Math.log1p(element.training_compositions) /
                  Math.log1p(maxTraining)) *
                  37
              : null;
            return (
              <button
                key={element.symbol}
                className={`element ${fraction ? "in-composition" : ""} ${selected === element.symbol ? "selected" : ""} ${element.training_available ? "training-coverage" : "training-absent"} ${f ? "f-block" : ""}`}
                style={
                  {
                    gridColumn: column,
                    gridRow: period,
                    ...(coverage !== null
                      ? {
                          "--training-intensity": `${coverage}%`,
                          "--training-intensity-dark": `${53 - coverage}%`,
                        }
                      : {}),
                  } as CSSProperties
                }
                aria-label={`${element.name}, ${element.symbol}, atomic number ${z}, candidate compositions ${element.candidate_compositions}, training available ${element.training_available}`}
                aria-pressed={selected === element.symbol}
                onClick={() =>
                  onElement(selected === element.symbol ? null : element.symbol)
                }
              >
                <span>{z}</span>
                <b>{element.symbol}</b>
              </button>
            );
          })}
        </div>
      </div>
      <p className="training-coverage-legend">
        Shading: training compositions containing the element (log scale).
        Dashed: absent from training — formulas with it are outside the model's
        experience.
      </p>
      {active ? (
        <div className="exploration-element-inspector" aria-live="polite">
          <h3>
            {active.name} ({active.symbol})
          </h3>
          <dl className="compact-facts">
            <div>
              <dt>Selected composition atomic fraction</dt>
              <dd>
                {row?.atomic_fractions?.[active.symbol] !== undefined
                  ? `${(row.atomic_fractions[active.symbol] * 100).toFixed(2)}%`
                  : "Not present"}
              </dd>
            </div>
            <div>
              <dt>Candidate compositions</dt>
              <dd>
                {active.candidate_compositions} / {data.candidate_compositions}{" "}
                unique
              </dd>
            </div>
            <div>
              <dt>Candidate frequency</dt>
              <dd>
                {active.candidate_frequency === null
                  ? "Unavailable for empty population"
                  : `${(active.candidate_frequency * 100).toFixed(2)}%`}
              </dd>
            </div>
            <div>
              <dt>Training availability</dt>
              <dd>
                {active.training_available
                  ? "Present in fitting"
                  : "Absent from fitting"}{" "}
                · {active.training_compositions} compositions
              </dd>
            </div>
            <div>
              <dt>Supplied periodic metadata</dt>
              <dd>
                Group {active.group ?? "unavailable"}; period {active.period};{" "}
                {active.block} block
              </dd>
            </div>
          </dl>
          <p>Same-group metadata context — not an eligibility calculation:</p>
          <div className="exploration-candidates">
            {group.map((element) => (
              <Button
                key={element.symbol}
                onClick={() => onElement(element.symbol)}
              >
                {element.symbol}
              </Button>
            ))}
          </div>
          <p className="micro-copy">
            Only the Python analogue response establishes strict eligible
            substitutions. Group membership does not establish a shared
            structure, phase, oxidation state or mechanism.
          </p>
        </div>
      ) : (
        <p>
          Select an element to inspect its atomic fraction, candidate frequency,
          training availability and group context.
        </p>
      )}
      <p className="micro-copy">
        {data.metadata_source}. Candidate frequencies and training availability
        are counts, not property predictions, importance scores or calibrated
        reliability. No elemental importance score is supplied.
      </p>
    </section>
  );
}
