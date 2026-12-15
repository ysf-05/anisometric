import { useState, useRef, useEffect, lazy, Suspense } from "react";
import type { Theme, Accent } from "../brand";
import { curatedRecords } from "../integration/curatedCatalogue";
import type { RegistryResponse, PredictionResponse } from "../data/live";
import { compatibleInterval } from "../data/version";
import { ExamplePair, useExamplePrediction } from "./Example";
import PredictionInterval from "./PredictionInterval";
import "../viewer/viewer.css";
import "./tour.css";
const Viewer = lazy(() => import("../viewer/CrystalViewer"));
const titles = [
  "What does ZnO tell us?",
  "How wide is the interval?",
  "Does the crystal matter?",
  "Which estimate is higher?",
];

function Ordering({ response }: { response: PredictionResponse }) {
  const [a, b] = response.results;
  const x = compatibleInterval(response, a),
    y = compatibleInterval(response, b);
  const higher = a.point!.base > b.point!.base ? a : b;
  return (
    <>
      <p>Read the dots for GaAs and GaN. Do the bars overlap?</p>
      <ExamplePair response={response} />
      <details className="tour-answer">
        <summary>Check my reading</summary>
        <p className="d-lede">
          {a.point!.base === b.point!.base
            ? "The estimates are equal."
            : higher.original_formula + " has the higher estimate."}{" "}
          {x && y
            ? x.lower <= y.upper && y.lower <= x.upper
              ? "Their intervals overlap."
              : "Their intervals do not overlap."
            : "No compatible interval pair was returned."}{" "}
        </p>
        <ul className="d-list limits">
          <li>
            Each bar covers one material. There’s no calibrated interval for the
            difference.
          </li>
          <li>Overlap alone can’t tell you which measured gap is larger.</li>
        </ul>
      </details>
    </>
  );
}
export default function GuidedInvestigation({
  registry,
  theme,
  accent,
  exit,
}: {
  registry: RegistryResponse;
  theme: Theme;
  accent: Accent;
  exit: (where: "home" | "research") => void;
}) {
  const [step, setStep] = useState(0),
    [level, setLevel] = useState<0.8 | 0.95>(0.8);
  const zinc = useExamplePrediction(registry, "zinc", level);
  const pair = useExamplePrediction(registry, step === 3 ? "pair" : "none");
  const { error, response, retry } = step === 3 ? pair : zinc;
  const heading = useRef<HTMLHeadingElement>(null);
  const firstPoint = useRef<number | null>(null);
  const row = response?.results[0];
  const point = row?.point?.base;
  const interval =
    row && response ? compatibleInterval(response, row) : undefined;
  useEffect(() => {
    if (step < 3 && level === 0.8 && point != null) firstPoint.current = point;
  }, [step, level, point]);
  useEffect(() => {
    heading.current?.focus({ preventScroll: true });
  }, [step]);
  useEffect(() => {
    function escape(e: KeyboardEvent) {
      if (e.key === "Escape" && !e.defaultPrevented) exit("home");
    }
    window.addEventListener("keydown", escape);
    return () => window.removeEventListener("keydown", escape);
  }, [exit]);
  const changed =
    step < 3 &&
    firstPoint.current != null &&
    point != null &&
    point !== firstPoint.current;
  const crystal =
    step === 2 && response && row ? curatedRecords(response, row)[0] : null;
  const advance = () => setStep((i) => i + 1);
  return (
    <article className="guided">
      <nav aria-label="Investigation tour">
        <progress max="4" value={step + 1} aria-label="Tour progress" />
        <span>{step + 1} / 4</span>
        <button disabled={step === 0} onClick={() => setStep((i) => i - 1)}>
          Back
        </button>
        {step < 3 && <button onClick={advance}>Skip</button>}
        <button onClick={() => exit("home")}>Exit</button>
        {step < 3 && (
          <button
            className="button primary"
            disabled={!response || changed || !interval}
            onClick={
              step === 1 && level === 0.8 ? () => setLevel(0.95) : advance
            }
          >
            {
              [
                "Read interval",
                level === 0.8 ? "Try 95%" : "See crystal",
                "Compare",
              ][step]
            }
          </button>
        )}
      </nav>
      <h1 tabIndex={-1} ref={heading}>
        {titles[step]}
      </h1>
      <div role="status">{!response && !error && "Calculating locally…"}</div>
      {error ? (
        <p role="alert">
          {error}{" "}
          <button className="text-link" onClick={retry}>
            Retry
          </button>
        </p>
      ) : changed ? (
        <p role="alert">
          The point changed between requests. We cannot compare these intervals.
        </p>
      ) : (
        response &&
        row &&
        point != null &&
        (step === 3 ? (
          <>
            <div className="tour-finish">
              <button className="button primary" onClick={() => exit("home")}>
                Try my own formula
              </button>
              <button className="text-link" onClick={() => exit("research")}>
                See the evidence
              </button>
            </div>
            <Ordering response={response} />
          </>
        ) : (
          <>
            <div className="tour-point" aria-live="polite">
              ZnO · {point.toFixed(2)} eV <small>Estimated band gap</small>
            </div>
            {!interval && <p role="alert">No compatible interval returned.</p>}
            {step === 0 && (
              <>
                <p>
                  An electronvolt (eV) measures energy. The gap is the energy
                  between the valence and conduction bands. This estimate comes
                  from composition alone.
                </p>
                <div className="tour-atoms">
                  {Object.entries(row.atomic_fractions ?? {}).map(
                    ([symbol, fraction]) => (
                      <span
                        key={symbol}
                        style={{ width: fraction * 100 + "%" }}
                      >
                        {symbol} · {(fraction * 100).toFixed(0)}%
                      </span>
                    ),
                  )}
                </div>
                <p>
                  One zinc atom for every oxygen atom. These fractions describe
                  the formula. They don’t measure each element’s influence on
                  the prediction.
                </p>
              </>
            )}
            {step === 1 && interval && (
              <>
                <PredictionInterval
                  point={point}
                  interval={interval}
                  corrected={null}
                  units="eV"
                  description="ZnO band gap"
                />
                <p aria-live="polite">
                  <b>
                    {interval.level * 100}% · {interval.lower.toFixed(2)}–
                    {interval.upper.toFixed(2)} eV
                  </b>
                </p>
                <p>
                  {level === 0.8
                    ? "Try 95% to see what changes."
                    : "The interval widens around the same estimate."}{" "}
                  Across comparable new compositions, the aim is to cover{" "}
                  {level * 100}% of reported values. This gives no probability
                  for this ZnO sample.
                </p>
                <p>
                  Wide gaps deserve caution. In internal confirmation, nominal
                  90% intervals covered only 75.5% of reported gaps above 3 eV.
                </p>
                {level === 0.95 && (
                  <button className="text-link" onClick={() => setLevel(0.8)}>
                    Return to 80%
                  </button>
                )}
              </>
            )}
            {step === 2 && (
              <>
                <p>
                  Rotate the independent reference or change the unit cells. The
                  number stays fixed because the formula cannot distinguish
                  crystal phases.
                </p>
                {crystal ? (
                  <>
                    <p>
                      ZnO reference · {crystal.phase}, {crystal.crystalSystem},
                      space group {crystal.spaceGroup}.{" "}
                      <a
                        href={crystal.state.source.reference}
                        target="_blank"
                        rel="noreferrer"
                      >
                        {crystal.state.source.title}
                      </a>
                    </p>
                    <Suspense fallback={<p>Loading the optional viewer…</p>}>
                      <Viewer
                        state={crystal.state}
                        theme={theme}
                        accent={accent}
                      />
                    </Suspense>
                  </>
                ) : (
                  <p>
                    No verified reference structure is available. Continue with
                    the formula alone.
                  </p>
                )}
              </>
            )}
          </>
        ))
      )}
    </article>
  );
}
