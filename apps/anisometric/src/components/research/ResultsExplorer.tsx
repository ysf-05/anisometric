/**
 * Frozen Stage B evidence, explorable by population, procedure and metric.
 * Every value is a committed aggregate (repeat-averaged; whiskers show the
 * range over three repeats). Internal confirmation on previously examined
 * data, not independent validation, and not the accuracy of the serving bundle.
 */
import { useState } from "react";
import {
  bandGapPopulations,
  procedures,
  research,
  tcPopulations,
} from "../../data/aggregates";
import { DotRangeChart, Segmented, UnitStrip } from "./charts";

type Metric = "mae" | "bias" | "rmse";

export default function ResultsExplorer({
  property,
}: {
  property: "bg" | "tc";
}) {
  const bg = property === "bg";
  const [population, setPopulation] = useState("all");
  const [metric, setMetric] = useState<Metric>("mae");
  const populations = bg ? bandGapPopulations : tcPopulations;
  const units = bg ? "eV" : "K";
  const reference = bg ? "O0" : "O0_Tc";
  const current = bg ? "E1a_mean" : "T_lgbm_D3";
  const order = bg
    ? [
        "O0",
        "E1b_stack",
        "Z1_lgbm_D0",
        "F1_lgbm_D2",
        "F1_lgbm_D3",
        "E1a_mean",
        "A1_E1a_mean",
      ]
    : ["O0_Tc", "FR_Tc", "T_xgb_D2", "T_lgbm_D2", "E1_Tc", "T_lgbm_D3"];
  const source = bg
    ? research.band_gap_stage_b.points
        .filter((r) => r.population === population)
        .map((r) => ({
          key: r.candidate,
          value: metric === "mae" ? r.mae : metric === "bias" ? r.bias : r.rmse,
          lo: metric === "mae" ? r.mae_min : undefined,
          hi: metric === "mae" ? r.mae_max : undefined,
          n: r.compositions,
        }))
    : research.tc.points
        .filter((r) => r.population === population && !r.suppressed)
        .map((r) => ({
          key: r.pipeline,
          value: metric === "bias" ? r.bias : r.mae,
          lo: metric === "mae" ? r.mae_min : undefined,
          hi: metric === "mae" ? r.mae_max : undefined,
          n: r.compositions,
        }));
  const rows = order
    .map((key) => source.find((s) => s.key === key))
    .filter((r): r is NonNullable<typeof r> => !!r && r.value != null)
    .map((r) => ({
      key: r.key,
      label: procedures[r.key]?.name ?? r.key,
      note: procedures[r.key]?.note,
      value: r.value,
      lo: r.lo,
      hi: r.hi,
      emphasis:
        r.key === reference
          ? ("reference" as const)
          : r.key === current
            ? ("current" as const)
            : ("other" as const),
    }));
  const ref = rows.find((r) => r.key === reference),
    cur = rows.find((r) => r.key === current);
  const values = rows.flatMap((r) => [
    r.value,
    r.lo ?? r.value,
    r.hi ?? r.value,
  ]);
  const lo = Math.min(...values),
    hi = Math.max(...values);
  const pad = (hi - lo) * 0.15 || Math.abs(hi) * 0.1 || 0.05;
  const domain: [number, number] =
    metric === "bias"
      ? [Math.min(lo - pad, 0), Math.max(hi + pad, 0)]
      : [Math.max(0, lo - pad), hi + pad];
  const n = source[0]?.n;
  const change =
    ref && cur && metric !== "bias"
      ? (cur.value - ref.value) / ref.value
      : null;
  const units15 = (
    bg ? research.band_gap_stage_b.units : research.tc.units
  ).map((u) => ({
    repeat: u.repeat,
    fold: u.fold,
    value: u.delta[bg ? "E1a_mean" : "T_lgbm_D3"],
  }));
  return (
    <div className="results-explorer">
      <div className="rcontrols">
        <label>
          Evaluation population
          <select
            value={population}
            onChange={(e) => setPopulation(e.target.value)}
            aria-label={`${bg ? "Band-gap" : "Tc"} evaluation population`}
          >
            {populations.map(([key, text]) => (
              <option key={key} value={key}>
                {text}
              </option>
            ))}
          </select>
        </label>
        <div className="metric-field">
          <span>Metric</span>
          <Segmented<Metric>
            label="Metric"
            value={metric}
            options={
              bg
                ? [
                    ["mae", "Mean absolute error"],
                    ["rmse", "RMSE"],
                    ["bias", "Bias"],
                  ]
                : [
                    ["mae", "Mean absolute error"],
                    ["bias", "Bias"],
                  ]
            }
            onChange={setMetric}
          />
        </div>
      </div>
      <div className="results-headline" aria-live="polite">
        {ref && cur && (
          <>
            <span className="results-label">Original model</span>
            <span className="results-label current">Updated model</span>
            <span className="results-from">
              <span className="metric-number">
                {ref.value.toFixed(bg ? 3 : 2)}
              </span>
              <small>{units}</small>
            </span>
            <span className="results-arrow" aria-hidden="true">
              <svg
                width="28"
                height="24"
                viewBox="0 0 28 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.6"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M2 12h23m-8-8 8 8-8 8" />
              </svg>
            </span>
            <span className="results-to">
              <span className="metric-number">
                {cur.value.toFixed(bg ? 3 : 2)}
              </span>
              <small>{units}</small>
            </span>
            {change !== null && (
              <span
                className={`results-change ${change < 0 ? "better" : "worse"}`}
              >
                {change < 0 ? "−" : "+"}
                {Math.abs(change * 100).toFixed(1)}%
              </span>
            )}
            <span className="results-context">
              {metric === "bias"
                ? "Mean signed error"
                : metric === "rmse"
                  ? "Root mean squared error"
                  : "Mean absolute error"}
              {" · "}
              {populations.find((p) => p[0] === population)?.[1]}
              {n
                ? ` · ${Math.round(n).toLocaleString()} compositions per repeat`
                : ""}
            </span>
          </>
        )}
      </div>
      {rows.length ? (
        <DotRangeChart
          rows={rows}
          domain={domain}
          reference={ref?.value}
          units={units}
          digits={bg ? 3 : 2}
          caption={`${bg ? "Band-gap" : "Tc"} results, repeat-averaged ${metric === "bias" ? "bias" : metric.toUpperCase()} (${units}). ${metric === "mae" ? "Whiskers span three repeats. " : ""}The dashed line marks the reference on matching data.`}
        />
      ) : (
        <p className="rnote">This population is suppressed for small size.</p>
      )}
      {population === "all" && metric === "mae" && (
        <UnitStrip
          values={units15}
          units={units}
          title={`${bg ? "Band-gap" : "Critical-temperature"} error, split by split`}
          subject={bg ? "the ensemble" : "the temperature model"}
        />
      )}
    </div>
  );
}
