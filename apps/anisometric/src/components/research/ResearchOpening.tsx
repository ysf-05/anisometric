import { useState, useEffect, useRef } from "react";
import Landscape from "./Landscape";
import { research } from "../../data/aggregates";
import data from "../../data/reviewed.json";
import { gap } from "./Evidence";
import { gapPoint, study } from "../../data/atlasStudy";
import "../../preview.css";

export default function ResearchOpening({
  sections,
  go,
  documents,
  full = false,
  live = false,
}: {
  sections: string[][];
  go: (id: string) => void;
  documents: Record<string, string>;
  full?: boolean;
  live?: boolean;
  motion?: boolean;
}) {
  const [tc, choose] = useState(false);
  const atlas = tc ? research.aggregates.tc : research.aggregates.band_gap;
  const metric = tc ? data.tc : gap;
  const digits = tc ? 2 : 3;
  const latest = gapPoint(study.served_arm).mae;
  const [tour, setTour] = useState(false);
  const restoreFocus = useRef(false);
  const contents = useRef<HTMLSelectElement>(null);
  function endTour() {
    restoreFocus.current = true;
    setTour(false);
  }
  useEffect(() => {
    if (!tour && restoreFocus.current) {
      restoreFocus.current = false;
      contents.current?.focus();
    }
    if (!tour) return;
    function escape(event: KeyboardEvent) {
      if (event.key === "Escape" && !event.defaultPrevented) endTour();
    }
    window.addEventListener("keydown", escape);
    return () => window.removeEventListener("keydown", escape);
  }, [tour]);
  const [hash, setHash] = useState(location.hash.slice(1) || "research");
  useEffect(() => {
    const change = () => {
      const id = location.hash.slice(1) || "research";
      setHash(id);
      setVisible(id);
    };
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  const [visible, setVisible] = useState(hash);
  useEffect(() => {
    if (tour) return;
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries)
          if (entry.isIntersecting) setVisible(entry.target.id || "research");
      },
      { rootMargin: "-35% 0px -60% 0px" },
    );
    document
      .querySelectorAll(".research-opening, .rx > section[id]")
      .forEach((el) => observer.observe(el));
    return () => observer.disconnect();
  }, [tour]);
  const index = Math.max(
    0,
    sections.findIndex(([key]) => key === (tour ? hash : visible)),
  );
  return (
    <>
      <nav className="rx-nav study-nav" aria-label="Research contents">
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
                  ? endTour()
                  : go(sections[index + 1][0])
              }
            >
              {index === sections.length - 1 ? "Finish" : "Next"}
            </button>
            <button onClick={endTour}>Exit tour</button>
          </>
        ) : (
          <>
            <label className="rx-contents">
              Contents{" "}
              <select
                ref={contents}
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
            {live ? (
              <a className="study-lab" href="#rx-laboratory">
                Prediction lab ↗
              </a>
            ) : (
              <span>Precomputed results</span>
            )}
          </>
        )}
      </nav>
      <section
        className="research-opening exhibition"
        id={full ? undefined : "research"}
      >
        <div className="review-intro">
          <p className="eyebrow">25,867 source records · Two case studies</p>
          <h1>
            Learning beyond
            <br />
            <em>familiar chemistry.</em>
          </h1>
          <p>
            Can a formula predict a material’s properties when the model has
            never seen that combination of elements?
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
            {(tc
              ? [
                  ["Reference", metric.reference],
                  ["Selected", metric.selected],
                ]
              : [
                  ["Reference", metric.reference],
                  ["Selected", metric.selected],
                  ["Now", latest],
                ]
            ).map(([label, v]) => (
              <div key={label}>
                <span>{label}</span>
                <i
                  style={{ width: (100 * Number(v)) / (tc ? 14 : 0.5) + "%" }}
                />
                <b>
                  {Number(v).toFixed(digits)} {tc ? "K" : "eV"}
                </b>
              </div>
            ))}
            <small className="opening-finding">
              {tc ? (
                <>
                  Fractions alone · {data.tc.fractions.toFixed(2)} K. No clear
                  advantage from adding descriptors.
                </>
              ) : (
                <>
                  Mean error fell{" "}
                  {((1 - metric.selected / metric.reference) * 100).toFixed(1)}%
                  in the published study, and{" "}
                  {((1 - latest / metric.reference) * 100).toFixed(0)}% now that
                  the model also learns from calculations. Large gaps still tend
                  to be underestimated.
                </>
              )}
            </small>
          </figure>
          <p className="rnote">
            Internal evaluation on held-out chemical systems.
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
            {Object.entries(documents).map(([label, url]) => (
              <a
                key={label}
                aria-label={
                  label === "Manuscript"
                    ? "Manuscript · Read the paper"
                    : undefined
                }
                href={url}
                target="_blank"
                rel="noreferrer"
              >
                {label} ↗
              </a>
            ))}
          </div>
        </div>
        <div className="terrain">
          <div className="terrain-title">
            <span className="eyebrow">Training landscape</span>
            <span>
              {tc ? "Superconductors" : "Band gaps"} ·{" "}
              {atlas.training_compositions.toLocaleString("en")}
            </span>
          </div>
          <Landscape
            key={tc ? "tc" : "bg"}
            data={atlas.landscape}
            mode="density"
            motion={false}
            label={
              tc
                ? "Superconductor training landscape"
                : "Band-gap training landscape"
            }
            units={tc ? "K" : "eV"}
            valueMax={tc ? 90 : 4}
          />
          <p>Peaks show where similar compositions cluster.</p>
        </div>
      </section>
    </>
  );
}
