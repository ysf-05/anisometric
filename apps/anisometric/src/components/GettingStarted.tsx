/** First-use guidance built from real, live actions — no separate tutorial. */
import { Formula } from "./ui";
import "./guidance.css";

export default function GettingStarted({
  property,
  onInvestigate,
  onCompare,
  onScreen,
  ready,
}: {
  property: import("../brand").PropertyId;
  onInvestigate: (formula: string) => void;
  onCompare: () => void;
  onScreen: () => void;
  ready: boolean;
}) {
  const tc = property === "critical_temperature_K";
  return (
    <section
      className="getting-started"
      aria-labelledby="getting-started-title"
    >
      <h1 id="getting-started-title">Investigate a material</h1>
      <p className="getting-started-lede">
        {tc
          ? "Estimate the critical temperature of a known superconductor."
          : "Enter a formula to estimate its band gap and explore available crystal structures."}
      </p>
      <div className="getting-started-examples">
        <span>Try</span>
        {(tc
          ? [["MgB2", "known superconductor"]]
          : [
              ["MgO", "an insulator"],
              ["ZnO", "a wide-gap oxide"],
              ["GaAs", "a semiconductor"],
              ["Si", "silicon"],
            ]
        ).map(([f, hint]) => (
          <button
            key={f}
            type="button"
            onClick={() => onInvestigate(f)}
            disabled={!ready}
          >
            <Formula value={f} />
            <small>{hint}</small>
          </button>
        ))}
      </div>
      {!tc && (
        <div className="inline-actions">
          <button
            type="button"
            disabled={!ready}
            className="text-link"
            onClick={onCompare}
          >
            Compare two materials
          </button>
          <button
            type="button"
            disabled={!ready}
            className="text-link"
            onClick={onScreen}
          >
            Screen a candidate list
          </button>
        </div>
      )}
    </section>
  );
}
