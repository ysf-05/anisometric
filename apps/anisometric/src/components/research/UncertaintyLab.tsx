/**
 * Uncertainty laboratory. Geometry uses the actual Version 2 U4 quantiles
 * (M10C.1 build receipt); live intervals come from the service; the
 * coverage/width map uses frozen Stage B aggregates. Coverage is marginal
 * over many compositions, never a probability for one material.
 */
import { useRef, useState } from "react";
import { RequestGate, failureText, friendlyError } from "../../data/live";
import type { PredictionRowV2 } from "../../data/adapter";
import { BG, fmt, pct, research, researchApi } from "../../data/research";
import { Segmented, linear, ticks } from "./charts";

type Level = "0.8" | "0.9" | "0.95";
const METHODS: { key: string; base: string; method: string; label: string }[] =
  [
    {
      key: "v1",
      base: "O0",
      method: "U0_constant",
      label: "Version 1: constant width",
    },
    {
      key: "u0",
      base: "E1a_mean",
      method: "U0_constant",
      label: "E1a: constant width",
    },
    {
      key: "u2",
      base: "E1a_mean",
      method: "U2_learned_scale",
      label: "E1a: learned scale",
    },
    {
      key: "u4",
      base: "E1a_mean",
      method: "U4_mondrian_zero",
      label: "E1a-U4: two groups (Version 2)",
    },
  ];
const POPULATIONS: [string, string][] = [
  ["all", "All"],
  ["reported_positive", "Nonzero gaps"],
  ["reported_zero", "Reported zero"],
  ["O0_predicted_window_fixed", "0.8–2.5 eV window"],
  ["reported_gt3", "Above 3 eV"],
  ["farthest_distance_tertile", "Farthest-distance third"],
];

function Geometry({
  point,
  level,
  live,
}: {
  point: number;
  level: Level;
  live: { lower: number; upper: number; point: number; label: string } | null;
}) {
  const q = research.u4.levels[level];
  const below = point < research.u4.threshold_eV;
  const half = below ? q.predicted_zero : q.predicted_positive;
  const lo = Math.max(0, point - half),
    hi = point + half;
  const width = 760,
    x = linear([0, 8.5], [40, width - 30]);
  return (
    <svg
      className="ugeometry"
      viewBox={`0 0 ${width} 170`}
      role="img"
      aria-label={`Predicted ${point.toFixed(2)} eV falls in the ${below ? "below 0.1 eV" : "at or above 0.1 eV"} group; nominal ${Number(level) * 100}% interval ${lo.toFixed(2)} to ${hi.toFixed(2)} eV.`}
    >
      <rect
        className="ugroup-zero"
        x={x(0)}
        y={18}
        width={x(research.u4.threshold_eV) - x(0)}
        height={86}
      />
      <text className="ugroup-label" x={x(0) + 4} y={14}>
        &lt; 0.1 eV group
      </text>
      <path className="uaxis" d={`M${x(0)} 104H${x(8.5)}`} />
      {ticks([0, 8], 8).map((t) => (
        <g key={t}>
          <path className="uaxis" d={`M${x(t)} 104v5`} />
          <text className="utick" x={x(t)} y={124} textAnchor="middle">
            {t}
          </text>
        </g>
      ))}
      <text className="utick" x={x(8.5)} y={142} textAnchor="end">
        band gap / eV
      </text>
      <rect
        className="uinterval"
        x={x(lo)}
        y={44}
        width={Math.max(2, x(hi) - x(lo))}
        height={22}
      />
      <path className="ubound" d={`M${x(lo)} 40v30M${x(hi)} 40v30`} />
      <circle className="upoint" cx={x(point)} cy={55} r={6} />
      <text className="ulabel" x={x(hi) + 8} y={60}>
        ±{half.toFixed(2)} eV
      </text>
      {live && (
        <g className="ulive">
          <path d={`M${x(live.lower)} 88H${x(live.upper)}`} />
          <path d={`M${x(live.lower)} 82v12M${x(live.upper)} 82v12`} />
          <circle cx={x(live.point)} cy={88} r={4.5} />
          <text x={x(live.upper) + 8} y={92}>
            {live.label} (live)
          </text>
        </g>
      )}
    </svg>
  );
}

function CoverageMap({ population }: { population: string }) {
  const rows = research.band_gap_stage_b.intervals.filter(
    (r) => r.population === population,
  );
  const width = 760,
    height = 360,
    left = 56,
    bottom = 46;
  const widths = rows.map((r) => r.mean_width);
  const x = linear([0, Math.max(...widths) * 1.1], [left, width - 24]);
  const y = linear([0.6, 1], [height - bottom, 16]);
  const [focus, setFocus] = useState<string | null>(null);
  return (
    <figure className="rchart coverage-map">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`Coverage against mean interval width for ${population}: ${METHODS.map(
          (m) => {
            const r = rows.filter(
              (v) => v.base === m.base && v.method === m.method,
            );
            return `${m.label} ${r.map((v) => `${v.level * 100}% covers ${pct(v.coverage, 1)} at ${v.mean_width.toFixed(2)} eV`).join(", ")}`;
          },
        ).join("; ")}`}
      >
        {[0.8, 0.9, 0.95].map((l) => (
          <g key={l} className="nominal">
            <path d={`M${left} ${y(l)}H${width - 24}`} />
            <text x={left + 6} y={y(l) - 5}>
              nominal {l * 100}%
            </text>
          </g>
        ))}
        {ticks([0.6, 1], 4).map((t) => (
          <text
            key={t}
            className="rchart-tick"
            x={left - 8}
            y={y(t) + 4}
            textAnchor="end"
          >
            {(t * 100).toFixed(0)}%
          </text>
        ))}
        {ticks([0, Math.max(...widths) * 1.1], 6).map((t) => (
          <text
            key={t}
            className="rchart-tick"
            x={x(t)}
            y={height - bottom + 18}
            textAnchor="middle"
          >
            {t}
          </text>
        ))}
        <text
          className="rchart-tick"
          x={width - 24}
          y={height - 8}
          textAnchor="end"
        >
          mean interval width / eV
        </text>
        <text className="rchart-tick" x={left} y={12}>
          observed coverage
        </text>
        {METHODS.map((m) => {
          const pts = rows
            .filter((r) => r.base === m.base && r.method === m.method)
            .sort((a, b) => a.level - b.level);
          if (!pts.length) return null;
          return (
            <g
              key={m.key}
              className={`cmethod ${m.key} ${focus && focus !== m.key ? "dim" : ""}`}
              onMouseEnter={() => setFocus(m.key)}
              onMouseLeave={() => setFocus(null)}
            >
              <path
                d={pts
                  .map(
                    (p, i) =>
                      `${i ? "L" : "M"}${x(p.mean_width)} ${y(p.coverage)}`,
                  )
                  .join("")}
              />
              {pts.map((p) => (
                <circle
                  key={p.level}
                  cx={x(p.mean_width)}
                  cy={y(p.coverage)}
                  r={m.key === "u4" ? 6 : 4.5}
                >
                  <title>
                    {m.label}, nominal {p.level * 100}%: coverage{" "}
                    {pct(p.coverage, 1)}, mean width {p.mean_width.toFixed(3)}{" "}
                    eV
                  </title>
                </circle>
              ))}
            </g>
          );
        })}
      </svg>
      <ul className="cmap-legend">
        {METHODS.map((m) => (
          <li
            key={m.key}
            className={`cmethod-key ${m.key}`}
            onMouseEnter={() => setFocus(m.key)}
            onMouseLeave={() => setFocus(null)}
          >
            <i aria-hidden="true" />
            {m.label}
          </li>
        ))}
      </ul>
      <figcaption>
        Stage B confirmation, three nominal levels per procedure (left to right:
        80, 90, 95%). Up is better coverage, left is narrower. Coverage is the
        share of compositions whose reported gap fell inside; it is not a
        probability for one material.
      </figcaption>
    </figure>
  );
}

export default function UncertaintyLab({ ready = true }: { ready?: boolean }) {
  const [point, setPoint] = useState(1.4);
  const [level, setLevel] = useState<Level>("0.9");
  const [population, setPopulation] = useState("all");
  const [formula, setFormula] = useState("");
  const [live, setLive] = useState<{
    lower: number;
    upper: number;
    point: number;
    label: string;
  } | null>(null);
  const [error, setError] = useState("");
  const gate = useRef(new RequestGate());
  function run(next = formula, nextLevel = level) {
    if (!next.trim()) return;
    setError("");
    void gate.current.run(
      (signal) =>
        researchApi.predict(
          BG,
          [next.trim()],
          ["base", "intervals"],
          signal,
          Number(nextLevel) as 0.8 | 0.9 | 0.95,
        ),
      (response) => {
        const row = response.results[0] as PredictionRowV2;
        const interval = row?.uncertainty?.intervals[0];
        if (row?.error || !row?.point || !interval) {
          setLive(null);
          setError(
            row?.error
              ? `${friendlyError(row.error.code, row.error.message)} (${row.error.code})`
              : "No compatible interval returned.",
          );
          return;
        }
        setLive({
          lower: interval.lower,
          upper: interval.upper,
          point: row.point.base,
          label: next.trim(),
        });
        setPoint(Math.min(8, row.point.base));
      },
      (e) => setError(failureText(e)),
    );
  }
  const q = research.u4.levels[level];
  const groups = research.u4.groups;
  const wide = research.band_gap_stage_b.intervals.find(
    (r) =>
      r.base === "E1a_mean" &&
      r.method === "U4_mondrian_zero" &&
      r.level === 0.9 &&
      r.population === "reported_gt3",
  );
  return (
    <div className="uncertainty-lab">
      <div className="ulab-controls">
        <label className="uslider">
          Predicted band gap <b>{point.toFixed(2)} eV</b>
          <input
            type="range"
            min={0}
            max={8}
            step={0.01}
            value={point}
            onChange={(e) => {
              setPoint(Number(e.target.value));
              setLive(null);
            }}
          />
        </label>
        <Segmented<Level>
          label="Nominal level"
          value={level}
          options={[
            ["0.8", "80%"],
            ["0.9", "90%"],
            ["0.95", "95%"],
          ]}
          onChange={(value) => {
            setLevel(value);
            if (live) run(live.label, value);
          }}
        />
        {ready && (
          <form
            className="ulive-form"
            onSubmit={(e) => {
              e.preventDefault();
              run();
            }}
          >
            <input
              aria-label="Composition for a live interval"
              placeholder="Live interval, e.g. CdSe"
              value={formula}
              onChange={(e) => setFormula(e.target.value)}
            />
            <button className="button secondary" type="submit">
              Predict
            </button>
          </form>
        )}
      </div>
      {error && (
        <p className="rerror" role="alert">
          {error}
        </p>
      )}
      <Geometry point={point} level={level} live={live} />
      <div className="ugroups">
        <div>
          <span>Predicted below 0.1 eV</span>
          <b>±{fmt(q.predicted_zero, 3)} eV</b>
          <small>
            {groups.predicted_zero.unique_compositions} calibration compositions
          </small>
        </div>
        <div>
          <span>Predicted 0.1 eV or more</span>
          <b>±{fmt(q.predicted_positive, 3)} eV</b>
          <small>
            {groups.predicted_positive.unique_compositions} calibration
            compositions
          </small>
        </div>
        <p>
          Version 2 calibrates two groups separately, using each held-out
          composition&apos;s largest error. Compositions predicted near zero are
          mostly reported zeros, whose errors are small, so they receive tight
          intervals; every other prediction shares one wider half-width. The
          interval belongs to the E1a point only. Tc has no calibrated interval.
        </p>
      </div>
      <div className="rcontrols">
        <label>
          Evaluation population
          <select
            value={population}
            onChange={(e) => setPopulation(e.target.value)}
            aria-label="Interval evaluation population"
          >
            {POPULATIONS.map(([k, t]) => (
              <option key={k} value={k}>
                {t}
              </option>
            ))}
          </select>
        </label>
      </div>
      <CoverageMap population={population} />
      {wide && (
        <p className="rnote">
          Where intervals still fail: for reported gaps above 3 eV, nominal 90%
          Version 2 intervals contained {pct(wide.coverage, 0)} of compositions.
          Wide gaps are systematically underpredicted, and no procedure
          evaluated here restores nominal coverage for them.
        </p>
      )}
    </div>
  );
}
