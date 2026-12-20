/**
 * The prediction laboratory: genuine live inference from the Version 2 serving
 * models, the preserved Version 1 models beside them (research route, when
 * available), and comparison with public examples or supplied measurements. A single
 * prediction has an absolute error; aggregate metrics appear only for a set.
 * Rows in the training data are flagged and excluded from set metrics by
 * default. Frozen held-out evaluation lives in the results explorers, as
 * aggregates; it is never simulated here.
 */
import { useEffect, useRef, useState } from "react";
import { Formula } from "../ui";
import { ApiError, RequestGate, failureText } from "../../data/live";
import type { PredictionRowV1, PredictionRowV2 } from "../../data/adapter";
import { BG, TC, fmt, researchApi } from "../../data/research";
import { cautions } from "../../data/version";
import { Segmented } from "./charts";
import "./lab-sources.css";

import {
  bandGapExamples,
  temperatureExamples,
  parseInputs,
  exampleText,
} from "../../data/labExamples";

type Mode = "versions" | "set";
type Row = ReturnType<typeof parseInputs>[number] & {
  v2: PredictionRowV2 | null;
  v1: PredictionRowV1 | null;
};
const EXAMPLES = { [BG]: bandGapExamples, [TC]: temperatureExamples };

function membership(row: PredictionRowV2 | null, tc: boolean) {
  const s = row?.identity_status;
  if (!s) return null;
  if (s.known_training)
    return { key: "training", text: "In training · in-sample" };
  if (s.previously_evaluated)
    return {
      key: "calibration",
      text: tc
        ? "Serving construction holdout · no independent test"
        : "Calibration cohort",
    };
  return {
    key: "new",
    text: tc
      ? "Outside training and construction holdout"
      : "Outside training and calibration",
  };
}

function metrics(pairs: { pred: number; ref: number }[]) {
  if (!pairs.length) return null;
  const errors = pairs.map((p) => p.pred - p.ref);
  const abs = errors.map(Math.abs).sort((a, b) => a - b);
  const mid = abs.length / 2;
  return {
    n: pairs.length,
    mae: abs.reduce((s, v) => s + v, 0) / abs.length,
    rmse: Math.sqrt(errors.reduce((s, v) => s + v * v, 0) / errors.length),
    bias: errors.reduce((s, v) => s + v, 0) / errors.length,
    median:
      abs.length % 2 ? abs[Math.floor(mid)] : (abs[mid - 1] + abs[mid]) / 2,
  };
}

export default function PredictionLab() {
  const [property, setProperty] = useState<typeof BG | typeof TC>(BG);
  const [mode, setMode] = useState<Mode>("set");
  const [drafts, setDrafts] = useState(() => ({
    [BG]: exampleText(EXAMPLES[BG]),
    [TC]: exampleText(EXAMPLES[TC]),
  }));
  const text = drafts[property];
  const [rows, setRows] = useState<Row[]>([]);
  const [v1Status, setV1Status] = useState<"available" | "unavailable" | null>(
    null,
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [includeTraining, setIncludeTraining] = useState(false);
  const gate = useRef(new RequestGate());
  const units = property === BG ? "eV" : "K";
  const limit = mode === "versions" ? 8 : 64;
  const inputs = parseInputs(text, EXAMPLES[property]);
  const tooMany = inputs.length > limit;
  const hasReference = rows.some(
    (r) => r.reference !== null || r.referenceError,
  );
  const showBaseline = mode === "versions" && v1Status === "available";
  function resetResults() {
    gate.current.invalidate();
    setBusy(false);
    setError("");
    setRows([]);
    setV1Status(null);
    setIncludeTraining(false);
  }
  function updateText(next: string) {
    resetResults();
    setDrafts((old) => ({ ...old, [property]: next }));
  }
  useEffect(() => {
    const active = gate.current;
    return () => active.invalidate();
  }, []);
  function run() {
    const parsed = inputs;
    if (!parsed.length || tooMany) return;
    resetResults();
    setBusy(true);
    void gate.current.run(
      async (signal) => {
        const formulas = parsed.map((p) => p.formula);
        function check(packet: {
          property_id: string;
          results: (PredictionRowV1 | PredictionRowV2)[];
        }) {
          if (
            packet.property_id !== property ||
            packet.results.length !== formulas.length ||
            packet.results.some(
              (r, i) =>
                r.row_index !== i ||
                r.user_id !== String(i) ||
                r.original_formula !== formulas[i],
            )
          )
            throw new ApiError(
              "unmatched_rows",
              "Results do not match the requested formulas.",
            );
        }
        if (mode === "versions") {
          const value = await researchApi.compareVersions(
            property,
            formulas,
            signal,
          );
          if (
            value.property_id !== property ||
            (value.version1_status === "available") !== !!value.version1
          )
            throw new ApiError(
              "unmatched_rows",
              "Inconsistent model response.",
            );
          check(value.version2);
          if (value.version1) check(value.version1);
          return {
            parsed,
            v2: value.version2.results as PredictionRowV2[],
            v1: (value.version1?.results ?? null) as PredictionRowV1[] | null,
            status: value.version1_status,
          };
        }
        const value = await researchApi.predict(
          property,
          formulas,
          ["base", "intervals", "support"],
          signal,
        );
        check(value);
        return {
          parsed,
          v2: value.results as PredictionRowV2[],
          v1: null,
          status: null,
        };
      },
      ({ parsed, v2, v1, status }) => {
        setRows(
          parsed.map((p, i) => ({
            ...p,
            v2: v2[i] ?? null,
            v1: v1?.[i] ?? null,
          })),
        );
        setV1Status(status as typeof v1Status);
        setBusy(false);
      },
      (e) => {
        setError(failureText(e));
        setBusy(false);
      },
    );
  }
  const digits = property === BG ? 2 : 1;
  const scored = rows.filter(
    (r) =>
      r.reference !== null &&
      !r.v2?.error &&
      Number.isFinite(r.v2?.point?.base),
  );
  const eligible = scored.filter(
    (r) =>
      (!showBaseline || (!r.v1?.error && Number.isFinite(r.v1?.point?.base))) &&
      (includeTraining ||
        (r.v2?.identity_status?.known_training === false &&
          (!showBaseline || r.v1?.identity_status?.known_training === false))),
  );
  const setMetrics = metrics(
    eligible.map((r) => ({ pred: r.v2!.point!.base, ref: r.reference! })),
  );
  const setMetricsV1 = showBaseline
    ? metrics(
        eligible.map((r) => ({ pred: r.v1!.point!.base, ref: r.reference! })),
      )
    : null;
  return (
    <div className="prediction-lab">
      <div className="lab-console">
        <div className="lab-controls">
          <Segmented
            label="Property"
            value={property}
            options={[
              [BG, "Band gap"],
              [TC, "Critical temperature"],
            ]}
            onChange={(value) => {
              if (value === property) return;
              resetResults();
              setProperty(value);
            }}
          />
          {import.meta.env.VITE_HOSTED ? (
            <p className="rnote">
              Version 2 · Up to 64 formulas. The original baseline is available
              in the published study.
            </p>
          ) : (
            <Segmented<Mode>
              label="Mode"
              value={mode}
              options={[
                ["versions", "Compare with baseline (≤ 8)"],
                ["set", "Evaluate a set (≤ 64)"],
              ]}
              onChange={(value) => {
                if (value === mode) return;
                setMode(value);
                resetResults();
              }}
            />
          )}
        </div>
        <div className="lab-entry">
          <div className="lab-editor">
            <label htmlFor="lab-input" className="lab-input-label">
              Formula, optional reference ({units})
            </label>
            <textarea
              id="lab-input"
              rows={6}
              value={text}
              onChange={(e) => updateText(e.target.value)}
              spellCheck={false}
              aria-describedby="lab-help"
              placeholder={property === BG ? "GaAs, 1.424" : "MgB2, 39"}
            />
            <small className="rnote" role="status">
              {inputs.length} / {limit} rows ·{" "}
              {inputs.filter((r) => r.reference !== null).length} with a
              reference
            </small>
          </div>
          <aside id="lab-help">
            <h4>Compare with a reference</h4>
            <p className="d-lede">
              Enter one formula per line. Examples use published values unless
              you add a comma and a measured value in {units}.
            </p>
            <p className="d-note">
              {import.meta.env.VITE_HOSTED
                ? "Only submit public formulas. Cloudflare and Modal process them."
                : "Only formulas reach the local model."}{" "}
              References stay in your browser. Phase, pressure and measurement
              criteria may differ between sources.
            </p>
            <details className="lab-sources">
              <summary>Published values ({units})</summary>
              <ul>
                {EXAMPLES[property].map(({ formula, value, source, url }) => (
                  <li key={formula}>
                    <a href={url} target="_blank" rel="noreferrer">
                      <Formula value={formula} />
                      <span>
                        {value} {units}
                      </span>
                      <small>{source} ↗</small>
                    </a>
                  </li>
                ))}
              </ul>
            </details>
            <button
              type="button"
              className="text-link"
              onClick={() => updateText(exampleText(EXAMPLES[property]))}
            >
              Restore examples
            </button>
          </aside>
        </div>
        {tooMany && (
          <p role="alert" className="rerror">
            Enter up to {limit} formulas in this mode.
          </p>
        )}
        <div className="lab-actions">
          <button
            className="button primary"
            type="button"
            onClick={run}
            disabled={busy || !inputs.length || tooMany}
          >
            {busy ? "Predicting…" : "Run live prediction"}
          </button>
          {property === TC && (
            <span className="rnote">
              Tc is predicted as if the material is a known superconductor; it
              cannot detect superconductivity.
            </span>
          )}
        </div>
        {error && (
          <p className="rerror" role="alert">
            {error}
          </p>
        )}
      </div>
      {rows.length > 0 && (
        <div className="lab-results">
          {mode === "versions" && v1Status === "unavailable" && (
            <p className="rnote">
              The comparison baseline is unavailable on this computer. Your
              estimates are shown below.
            </p>
          )}
          <p className="rnote" role="status">
            {hasReference
              ? "Absolute error is the distance from the reference, calculated before rounding. Phase and measurement conditions can affect this comparison."
              : "Estimates only. Add a measured value after the formula to calculate absolute error."}
          </p>
          <div
            className="table-scroll"
            tabIndex={0}
            aria-label="Live prediction results"
          >
            <table className="lab-table">
              <thead>
                <tr>
                  <th>Composition</th>
                  <th>Estimate</th>
                  {showBaseline && <th>Baseline</th>}
                  {hasReference && (
                    <>
                      <th>Reference</th>
                      <th>Absolute error</th>
                      {showBaseline && <th>Baseline error</th>}
                    </>
                  )}
                </tr>
              </thead>
              <tbody>
                {rows.map((r, i) => {
                  const m = membership(r.v2, property === TC);
                  const interval = r.v2?.uncertainty?.intervals[0];
                  const weak = r.v2
                    ? cautions(r.v2).some((c) => c !== "imputed_descriptors")
                    : false;
                  return (
                    <tr
                      key={i}
                      className={
                        m?.key === "training" ||
                        r.v1?.identity_status?.known_training
                          ? "in-training"
                          : ""
                      }
                    >
                      <td>
                        <Formula value={r.formula} />
                        {m && (
                          <span className={`chip ${m.key}`}>
                            {showBaseline ? "Current · " : ""}
                            {m.text}
                          </span>
                        )}
                        {showBaseline && (
                          <span
                            className={
                              r.v1?.identity_status?.known_training
                                ? "chip training"
                                : "chip"
                            }
                          >
                            Baseline ·{" "}
                            {r.v1?.identity_status?.known_training === true
                              ? "in training"
                              : r.v1?.identity_status?.known_training === false
                                ? "outside training"
                                : "membership unknown"}
                          </span>
                        )}
                        {weak && (
                          <span className="chip caution">Limited support</span>
                        )}
                      </td>
                      <td data-label="Estimate">
                        {r.v2?.error || !r.v2?.point ? (
                          <span className="rerror">
                            {r.v2?.error?.code ?? "No estimate"}
                          </span>
                        ) : (
                          <>
                            <b className="lab-value">
                              {fmt(r.v2?.point?.base, digits)} {units}
                            </b>
                            {interval && (
                              <small>
                                {Math.round(interval.level * 100)}% interval ·{" "}
                                {fmt(interval.lower, digits)}–
                                {fmt(interval.upper, digits)} {units}
                              </small>
                            )}
                          </>
                        )}
                      </td>
                      {showBaseline && (
                        <td data-label="Baseline" className="historical">
                          {r.v1?.error
                            ? r.v1.error.code
                            : r.v1?.point
                              ? `${fmt(r.v1.point.base, digits)} ${units}`
                              : "—"}
                        </td>
                      )}
                      {hasReference && (
                        <>
                          <td data-label="Reference">
                            {r.reference !== null ? (
                              <>
                                {r.reference} {units}
                                <small>
                                  {r.citation ? (
                                    <a
                                      href={r.citation.url}
                                      target="_blank"
                                      rel="noreferrer"
                                    >
                                      {r.citation.source} ↗
                                    </a>
                                  ) : (
                                    "Your measurement"
                                  )}
                                </small>
                              </>
                            ) : r.referenceError ? (
                              <small className="rerror">
                                {r.referenceError}
                              </small>
                            ) : (
                              <small>No reference supplied</small>
                            )}
                          </td>
                          <td data-label="Absolute error">
                            {r.reference !== null && r.v2?.point ? (
                              `${fmt(Math.abs(r.v2.point.base - r.reference), digits)} ${units}`
                            ) : (
                              <small>
                                {r.reference === null
                                  ? "Needs reference"
                                  : "No estimate"}
                              </small>
                            )}
                          </td>
                          {showBaseline && (
                            <td
                              data-label="Baseline error"
                              className="historical"
                            >
                              {r.reference !== null && r.v1?.point ? (
                                `${fmt(Math.abs(r.v1.point.base - r.reference), digits)} ${units}`
                              ) : (
                                <small>
                                  {r.reference === null
                                    ? "Needs reference"
                                    : "No estimate"}
                                </small>
                              )}
                            </td>
                          )}
                        </>
                      )}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {scored.length > 0 && (
            <div className="lab-metrics">
              <label className="detail-toggle">
                <input
                  type="checkbox"
                  checked={includeTraining}
                  onChange={(e) => setIncludeTraining(e.target.checked)}
                />{" "}
                Include compositions seen in training
              </label>
              {setMetrics && setMetrics.n >= 2 ? (
                <dl>
                  <div>
                    <dt>Rows scored</dt>
                    <dd>{setMetrics.n}</dd>
                  </div>
                  <div>
                    <dt>MAE</dt>
                    <dd>
                      {fmt(setMetrics.mae, digits)} {units}
                    </dd>
                  </div>
                  {setMetricsV1 && (
                    <div className="historical">
                      <dt>MAE · baseline</dt>
                      <dd>
                        {fmt(setMetricsV1.mae, digits)} {units}
                      </dd>
                    </div>
                  )}
                  <div>
                    <dt>RMSE</dt>
                    <dd>
                      {fmt(setMetrics.rmse, digits)} {units}
                    </dd>
                  </div>
                  <div>
                    <dt>Bias</dt>
                    <dd>
                      {setMetrics.bias >= 0 ? "+" : "−"}
                      {fmt(Math.abs(setMetrics.bias), digits)} {units}
                    </dd>
                  </div>
                  <div>
                    <dt>Median |error|</dt>
                    <dd>
                      {fmt(setMetrics.median, digits)} {units}
                    </dd>
                  </div>
                </dl>
              ) : (
                <p className="rnote">
                  {setMetrics?.n === 1
                    ? "Add a second eligible reference to see average errors."
                    : showBaseline
                      ? "Averages require references and estimates from both models. Training rows are excluded by default."
                      : "No eligible rows. Training rows are excluded by default."}
                </p>
              )}
              <p className="rnote">
                These examples illustrate individual comparisons. They cannot
                establish accuracy on new materials.
                {showBaseline &&
                  " Both averages use the same rows. By default, neither model may have trained on them. Training status is shown separately for each model."}
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
