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
        {tc ? (
          "Estimate Tc in kelvin for known superconductors only. This cannot detect superconductivity, rank materials or provide a Tc interval."
        ) : (
          <>
            Type a chemical formula above. Anisometric predicts its band gap
            from the composition alone, shows how uncertain that estimate is,
            and finds an experimentally reported crystal structure to look at.
          </>
        )}
      </p>
      <div className="getting-started-examples">
        <span>Try</span>
        {(tc
          ? [["MgB2", "known superconductor"]]
          : [
              ["MgO", "an insulator"],
              ["ZnO", "a wide-gap oxide"],
              ["GaAs", "a semiconductor"],
              ["Si", "the classic"],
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
        <ol className="getting-started-steps">
          <li>
            <b>Read the prediction.</b> The large number is the model’s
            estimate; the bar shows its prediction interval. Select <i>?</i>{" "}
            beside any term for its exact meaning.
          </li>
          <li>
            <b>Explore the crystal.</b> Drag to rotate. The structure is an
            independent experimental reference — the model never sees it.
          </li>
          <li>
            <b>Keep what matters.</b> Add materials to your shortlist or to a
            comparison, then save a project.{" "}
            <button
              type="button"
              disabled={!ready}
              className="text-link"
              onClick={onCompare}
            >
              Compare two now
            </button>{" "}
            or{" "}
            <button
              type="button"
              disabled={!ready}
              className="text-link"
              onClick={onScreen}
            >
              screen a list of candidates
            </button>
            .
          </li>
        </ol>
      )}
    </section>
  );
}
