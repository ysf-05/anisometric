import WindowComparison from "./components/research/WindowComparison";
import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";
import "./components/research/research.css";
import "./preview.css";
import { useSectionRoute } from "./components/research/routes";
import Explorer from "./components/research/Explorer";
import UncertaintyLab from "./components/research/UncertaintyLab";
import ResultsExplorer from "./components/research/ResultsExplorer";
import {
  gap,
  Evidence,
  TcFinding,
  CoverageFinding,
} from "./components/research/Evidence";

const sections = [
  ["research", "Overview"],
  ["rx-problem", "Landscape"],
  ["rx-generalisation", "Evidence"],
  ["rx-properties", "Superconductors"],
  ["rx-reliability", "Intervals"],
  ["rx-limitations", "Limits"],
];
function Preview() {
  const [dark, setDark] = useState(
    () => matchMedia("(prefers-color-scheme: dark)").matches,
  );
  const [tour, setTour] = useState(false);
  const [hash, setHash] = useState(location.hash.slice(1) || "research");
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
  }, [dark]);
  useEffect(() => {
    const change = () => setHash(location.hash.slice(1) || "research");
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  const go = useSectionRoute(false);
  const index = Math.max(
    0,
    sections.findIndex(([key]) => key === hash),
  );
  return (
    <main className="rx preview">
      <header>
        <a href="#research">anisometric.</a>
        <button className="text-link" onClick={() => setDark(!dark)}>
          {dark ? "Light" : "Dark"} mode
        </button>
      </header>
      <nav className="rx-nav" aria-label="Research contents">
        {tour ? (
          <>
            <span>
              {index + 1} / {sections.length}
            </span>
            <button
              disabled={!index}
              onClick={() => go(sections[index - 1][0])}
            >
              Back
            </button>
            <button
              onClick={() =>
                index === sections.length - 1
                  ? setTour(false)
                  : go(sections[index + 1][0])
              }
            >
              {index === sections.length - 1 ? "Finish" : "Next"}
            </button>
            <button onClick={() => setTour(false)}>Exit tour</button>
          </>
        ) : (
          <>
            <label>
              Contents{" "}
              <select
                value={sections[index][0]}
                onChange={(e) => go(e.target.value)}
              >
                {sections.map(([key, label]) => (
                  <option key={key} value={key}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
            <span>Precomputed results</span>
          </>
        )}
      </nav>
      <section id="research">
        <p className="eyebrow">Experimental band gaps</p>
        <h1>
          Can a formula predict a material’s <em>band gap?</em>
        </h1>
        <p>
          How far off were the estimates when we held out whole chemical
          systems? The average miss fell by{" "}
          {Math.round(100 * (1 - gap.selected / gap.reference))}% overall. It
          fell in all 15 fold and repeat comparisons, by different amounts.
        </p>
        <figure className="opening-chart">
          <figcaption>Mean absolute error · smaller is better</figcaption>
          {[gap.reference, gap.selected].map((v, i) => (
            <div key={i}>
              <span>{i ? "Ensemble" : "Reference"}</span>
              <i style={{ width: v * 200 + "%" }} />
              <b>{v.toFixed(3)} eV</b>
            </div>
          ))}
        </figure>
        <p className="rnote">
          Internal confirmation on previously examined data. All results here
          were computed in advance.
        </p>
        <div className="rx-docs">
          <button
            className="button primary"
            onClick={() => {
              setTour(true);
              go("rx-problem");
            }}
          >
            Take a tour
          </button>
          <button
            className="button secondary"
            onClick={() => go("rx-generalisation")}
          >
            Inspect the evidence
          </button>
        </div>
        <Evidence kind="gap" />
      </section>
      <section id="rx-problem">
        <h2>Which chemistry did the models see?</h2>
        <p>
          Switch datasets to see where training examples cluster. Nearby cells
          have similar composition descriptors. The projection cannot tell us
          whether a prediction is reliable.
        </p>
        <Explorer motion={false} />
      </section>
      <section id="rx-generalisation">
        <h2>Testing unfamiliar chemical systems</h2>
        <p>
          Each test held out entire chemical systems. Both methods faced the
          same cases, so we could compare their errors directly. These
          comparisons cannot isolate the effect of any one descriptor.
        </p>
        <Evidence kind="gap" />
        <WindowComparison />
        <ResultsExplorer property="bg" />
      </section>
      <section id="rx-properties">
        <h2>Do more descriptors help for superconductors?</h2>
        <p>
          We estimated median critical temperatures for known superconductors.
          This cannot detect superconductivity or provide a calibrated Tc
          interval.
        </p>
        <TcFinding />
        <ResultsExplorer property="tc" />
      </section>
      <section id="rx-reliability">
        <h2>When do intervals miss?</h2>
        <CoverageFinding />
        <p>
          Illustrative geometry using precomputed calibration widths. Move the
          slider to explore a hypothetical point.
        </p>
        <UncertaintyLab />
      </section>
      <section id="rx-limitations">
        <h2>What remains unknown?</h2>
        <p>
          Composition alone cannot distinguish phases, pressure or processing. A
          reported zero does not prove metallicity. Independent tests on new
          materials are still needed to establish predictive accuracy and
          discovery potential.
        </p>
        <p className="rnote">
          Sources include Matbench experimental band gaps (Zhuo, Mansouri
          Tehrani and Brgoch) and UCI Superconductivity (Hamidieh). This
          independent study has not been peer reviewed.
        </p>
        <a href="#research">Return to overview</a>
      </section>
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<Preview />);
