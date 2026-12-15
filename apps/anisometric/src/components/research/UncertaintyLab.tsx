/**
 * Uncertainty laboratory. Geometry uses the actual Version 2 U4 quantiles
 * (serving build receipt); live intervals come from the service; the
 * coverage/width map uses frozen Stage B aggregates. Coverage is marginal
 * over many compositions, never a probability for one material.
 */
import { useState, type ComponentType } from "react";
import { fmt, pct, research } from "../../data/aggregates";
import { Segmented, linear, ticks, usePlotWidth } from "./charts";

type Level = "0.8" | "0.9" | "0.95";
const METHODS: { key: string; base: string; method: string; label: string }[] =
  [
    {
      key: "v1",
      base: "O0",
      method: "U0_constant",
      label: "Reference · constant width",
    },
    {
      key: "u0",
      base: "E1a_mean",
      method: "U0_constant",
      label: "Ensemble · constant width",
    },
    {
      key: "u2",
      base: "E1a_mean",
      method: "U2_learned_scale",
      label: "Ensemble · learned scale",
    },
    {
      key: "u4",
      base: "E1a_mean",
      method: "U4_mondrian_zero",
      label: "Ensemble · two groups",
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
  const { plot, width } = usePlotWidth(920);
  const end = Math.ceil(Math.max(hi, live?.upper ?? 0, 1) * 1.1);
  const x = linear([0, end], [16, width - 18]);
  return (
    <>
      <svg
        ref={plot}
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
        <path className="uaxis" d={`M${x(0)} 104H${x(end)}`} />
        {ticks([0, end], width < 480 ? 5 : 8).map((t) => (
          <g key={t}>
            <path className="uaxis" d={`M${x(t)} 104v5`} />
            <text className="utick" x={x(t)} y={124} textAnchor="middle">
              {t}
            </text>
          </g>
        ))}
        <text className="utick" x={x(end)} y={142} textAnchor="end">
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
        <text className="ulabel" x={width - 8} textAnchor="end" y={14}>
          ±{half.toFixed(2)} eV
        </text>
        {live && (
          <g className="ulive">
            <path d={`M${x(live.lower)} 88H${x(live.upper)}`} />
            <path d={`M${x(live.lower)} 82v12M${x(live.upper)} 82v12`} />
            <circle cx={x(live.point)} cy={88} r={4.5} />
            <title>{live.label} (live)</title>
          </g>
        )}
      </svg>
      {live && (
        <p className="d-note live-bounds" role="status">
          <b>{live.label} (live)</b> · {live.point.toFixed(2)} eV ·{" "}
          {Number(level) * 100}% interval {live.lower.toFixed(2)}–
          {live.upper.toFixed(2)} eV
        </p>
      )}
    </>
  );
}

function CoverageMap({ population }: { population: string }) {
  const rows = research.band_gap_stage_b.intervals.filter(
    (r) => r.population === population,
  );
  const { plot, width } = usePlotWidth(860);
  const compact = width < 500;
  const height = compact ? 300 : 330,
    left = compact ? 42 : 56,
    right = compact ? 44 : 88,
    top = 34,
    bottom = 58;
  // Fit both axes to the selected population. The nominal levels always stay
  // in view so a shortfall reads against its target.
  const nominal = [0.8, 0.9, 0.95];
  const coverages = rows.map((r) => r.coverage);
  const snap = (v: number, step: number, up: boolean) =>
    Number(
      ((up ? Math.ceil(v / step) : Math.floor(v / step)) * step).toFixed(4),
    );
  const yDomain: [number, number] = [
    snap(Math.min(...coverages, nominal[0]) - 0.012, 0.025, false),
    Math.min(1, snap(Math.max(...coverages, nominal[2]) + 0.008, 0.025, true)),
  ];
  const widths = rows.map((r) => r.mean_width);
  const spread = Math.max(...widths) - Math.min(...widths) || 1;
  const xStep = spread > 1.2 ? 0.5 : 0.25;
  const xDomain: [number, number] = [
    Math.max(0, snap(Math.min(...widths) - spread * 0.06, xStep, false)),
    snap(Math.max(...widths) + spread * 0.04, xStep, true),
  ];
  const x = linear(xDomain, [left, width - right]);
  const y = linear(yDomain, [height - bottom, top]);
  const yTicks = ticks(yDomain, yDomain[1] - yDomain[0] > 0.3 ? 4 : 5);
  const [focus, setFocus] = useState<string | null>(null);
  return (
    <figure className="rchart coverage-map">
      <p className="rchart-title">
        Coverage against interval width,{" "}
        {POPULATIONS.find(([k]) => k === population)?.[1].toLowerCase()}
      </p>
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
      <svg
        ref={plot}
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
        <text className="caxis-title" x={0} y={14}>
          Observed coverage
        </text>
        {yTicks.map((t) => (
          <g key={t} className="cgrid">
            <path d={`M${left} ${y(t)}H${width - right}`} />
            <text
              className="rchart-tick"
              x={left - 8}
              y={y(t) + 4}
              textAnchor="end"
            >
              {(t * 100).toFixed(0)}%
            </text>
          </g>
        ))}
        {nominal.map((l) => (
          <g key={l} className="nominal">
            <path d={`M${left} ${y(l)}H${width - right}`} />
            <text x={width - right + 8} y={y(l) + 4}>
              {compact ? "" : "target "}
              {l * 100}%
            </text>
          </g>
        ))}
        <path
          className="caxis"
          d={`M${left} ${height - bottom}H${width - right}`}
        />
        {ticks(xDomain, compact ? 4 : 6).map((t) => (
          <g key={t}>
            <path className="caxis" d={`M${x(t)} ${height - bottom}v5`} />
            <text
              className="rchart-tick"
              x={x(t)}
              y={height - bottom + 20}
              textAnchor="middle"
            >
              {t}
            </text>
          </g>
        ))}
        <text
          className="caxis-title"
          x={(left + width - right) / 2}
          y={height - 10}
          textAnchor="middle"
        >
          Mean interval width (eV)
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
      <figcaption>
        Dashed lines mark target coverage (right). Each curve joins one method’s
        80%, 90% and 95% intervals. Moving left means narrower intervals. Axes
        fit the selected population. Coverage describes the group, never an
        individual probability.
      </figcaption>
    </figure>
  );
}

type LiveValue = {
  lower: number;
  upper: number;
  point: number;
  label: string;
} | null;
export type QueryProps = {
  level: Level;
  setPoint: (n: number) => void;
  live: LiveValue;
  setLive: (v: LiveValue) => void;
};
export default function UncertaintyLab({
  query: Query,
}: {
  query?: ComponentType<QueryProps>;
}) {
  const [point, setPoint] = useState(1.4);
  const [level, setLevel] = useState<Level>("0.9");
  const [population, setPopulation] = useState("all");
  const [live, setLive] = useState<LiveValue>(null);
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
          }}
        />
        {Query && (
          <Query
            level={level}
            live={live}
            setLive={setLive}
            setPoint={setPoint}
          />
        )}
      </div>
      <Geometry point={point} level={level} live={Query ? live : null} />
      <div className="ugroups">
        <dl className="ugroup-values">
          <div>
            <dt>Predicted below 0.1 eV</dt>
            <dd>±{fmt(q.predicted_zero, 3)} eV</dd>
            <dd className="ugroup-n">
              {groups.predicted_zero.unique_compositions} calibration
              compositions
            </dd>
          </div>
          <div>
            <dt>Predicted 0.1 eV or more</dt>
            <dd>±{fmt(q.predicted_positive, 3)} eV</dd>
            <dd className="ugroup-n">
              {groups.predicted_positive.unique_compositions} calibration
              compositions
            </dd>
          </div>
        </dl>
        <div className="ugroup-why">
          <p className="d-lede">
            Two groups are calibrated separately, each from its held-out
            compositions’ largest errors.
          </p>
          <ul className="d-list">
            <li>
              <b>Near zero:</b> mostly reported zeros with small errors, so the
              interval is tight.
            </li>
            <li>
              <b>Everything else:</b> one shared, wider half-width.
            </li>
          </ul>
          <p className="d-note">
            Applies to the band-gap ensemble only. Tc has no calibrated
            interval.
          </p>
        </div>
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
          two-group intervals contained {pct(wide.coverage, 1)} of compositions.
          Wide gaps are systematically underpredicted, and no procedure
          evaluated here restores nominal coverage for them.
        </p>
      )}
    </div>
  );
}
