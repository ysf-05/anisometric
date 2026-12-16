import Backdrop from "./components/Backdrop";
import { ReviewNotebook } from "./ReviewNotebook";
import data from "./data/reviewed.json";
declare const __REVIEW_DOCUMENTS__: Record<string, string>;
import WindowComparison from "./components/research/WindowComparison";
import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";
import "./components/research/research.css";
import "./preview.css";
import { useSectionRoute, focusSection } from "./components/research/routes";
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
  const [tc, choose] = useState(false);
  const metric = tc ? data.tc : gap;
  const digits = tc ? 2 : 3;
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
  // Firefox can restore focus to the document after fragment navigation on reload.
  // Repair that case once, without moving focus away from a reader's selection.
  useEffect(() => {
    const id = location.hash.slice(1);
    if (!sections.some(([key]) => key === id)) return;
    let timer = 0;
    const restore = () => {
      timer = window.setTimeout(() => {
        if (
          location.hash === "#" + id &&
          document.activeElement === document.body
        )
          focusSection(id, false);
      }, 150);
    };
    if (document.readyState === "complete") restore();
    else window.addEventListener("load", restore, { once: true });
    return () => {
      clearTimeout(timer);
      window.removeEventListener("load", restore);
    };
  }, []);
  const index = Math.max(
    0,
    sections.findIndex(([key]) => key === hash),
  );
  return (
    <main className="rx preview">
      <a className="skip-link" href="#rx-problem">
        Skip to chemical space
      </a>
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
        <Backdrop motion={false} />
        <div className="review-intro">
          <p className="eyebrow">Computational materials research</p>
          <h1>
            Learning beyond
            <br />
            <em>familiar chemistry.</em>
          </h1>
          <p>
            How well can composition predict a property when the combination of
            elements is unfamiliar?
          </p>
          <div
            className="study-toggle"
            role="group"
            aria-label="Choose case study"
          >
            <button aria-pressed={!tc} onClick={() => choose(false)}>
              Band gap
            </button>
            <button aria-pressed={tc} onClick={() => choose(true)}>
              Critical temperature
            </button>
          </div>
          <figure className="opening-chart" aria-live="polite">
            <figcaption>
              Mean absolute error · {metric.n.toLocaleString("en")}{" "}
              {tc ? "known superconducting " : ""}compositions
            </figcaption>
            {[metric.reference, metric.selected].map((v, i) => (
              <div key={i}>
                <span>{i ? "Selected" : "Reference"}</span>
                <i style={{ width: (100 * v) / (tc ? 14 : 0.5) + "%" }} />
                <b>
                  {v.toFixed(digits)} {tc ? "K" : "eV"}
                </b>
              </div>
            ))}
          </figure>
          <p className="rnote">
            Matched internal evaluation across held-out chemical systems. Live
            prediction is unavailable in this edition.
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
              onClick={() => go(tc ? "rx-properties" : "rx-generalisation")}
            >
              Inspect the evidence
            </button>
          </div>
          <div className="review-files">
            {Object.entries(__REVIEW_DOCUMENTS__).map(([label, url]) => (
              <a key={label} href={url} target="_blank" rel="noreferrer">
                {label} ↗
              </a>
            ))}
          </div>
        </div>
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
          same cases, so the errors are directly comparable. These comparisons
          cannot isolate the effect of any one descriptor.
        </p>
        <Evidence kind="gap" />
        <WindowComparison />
        <ResultsExplorer property="bg" />
      </section>
      <section id="rx-properties">
        <h2>Do more descriptors help for superconductors?</h2>
        <p>
          The model estimates median critical temperatures for known
          superconductors. This cannot detect superconductivity or provide a
          calibrated Tc interval.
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
        <ReviewNotebook />
        <a href="#research">Return to overview</a>
      </section>
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<Preview />);
