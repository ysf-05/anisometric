import ResearchOpening from "./components/research/ResearchOpening";
import { ReviewNotebook } from "./ReviewNotebook";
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
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
  }, [dark]);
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
      <ResearchOpening
        sections={sections}
        go={go}
        documents={__REVIEW_DOCUMENTS__}
      />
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
