/**
 * The prediction laboratory: genuine live inference from the Version 2 serving
 * models, the preserved Version 1 models beside them (research route, when
 * available), and comparison with references the visitor supplies. A single
 * prediction has an absolute error; aggregate metrics appear only for a set.
 * Rows in the training data are flagged and excluded from set metrics by
 * default. Frozen held-out evaluation lives in the results explorers, as
 * aggregates; it is never simulated here.
 */
import { useRef, useState } from "react";
import { Formula } from "../ui";
import { RequestGate, failureText } from "../../data/live";
import type { PredictionRowV1, PredictionRowV2 } from "../../data/adapter";
import { BG, TC, fmt, researchApi } from "../../data/research";
import { cautions } from "../../data/version";
import { Segmented } from "./charts";

type Mode = "versions" | "set";
type Row = {
  formula: string;
  reference: number | null;
  referenceError: string;
  v2: PredictionRowV2 | null;
  v1: PredictionRowV1 | null;
};
const DEFAULTS: Record<string, string> = {
  [BG]: "GaAs\nZnO\nSi\nCdTe\nGaN\nMgO",
  [TC]: "MgB2\nYBa2Cu3O7\nNb3Sn\nNbN\nLa1.85Sr0.15CuO4\nFeSe",
};

function parse(text: string, limit: number) {
  return text
    .split(/\n/)
    .map((line) => line.trim())
    .filter(Boolean)
    .slice(0, limit)
    .map((line) => {
      const [formula, value] = line.split(/[,\t;]/).map((v) => v.trim());
      if (value === undefined || value === "")
        return { formula, reference: null, referenceError: "" };
      const n = Number(value);
      return Number.isFinite(n) && n >= 0
        ? { formula, reference: n, referenceError: "" }
        : {
            formula,
            reference: null,
            referenceError: `“${value}” is not a nonnegative number`,
          };
    });
}

function membership(row: PredictionRowV2 | null) {
  const s = row?.identity_status;
  if (!s) return null;
  if (s.known_training)
    return { key: "training", text: "In training · in-sample" };
  if (s.previously_evaluated)
    return { key: "calibration", text: "Calibration cohort" };
  return { key: "new", text: "Not in reference data" };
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
  const [mode, setMode] = useState<Mode>("versions");
  const [text, setText] = useState(DEFAULTS[BG]);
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
  function run() {
    const parsed = parse(text, limit);
    if (!parsed.length) return;
    setBusy(true);
    setError("");
    void gate.current.run(
      async (signal) => {
        const formulas = parsed.map((p) => p.formula);
        if (mode === "versions") {
          const value = await researchApi.compareVersions(
            property,
            formulas,
            signal,
          );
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
  const scored = rows.filter((r) => r.reference !== null && r.v2?.point);
  const eligible = scored.filter(
    (r) => includeTraining || !r.v2?.identity_status?.known_training,
  );
  const setMetrics = metrics(
    eligible.map((r) => ({ pred: r.v2!.point!.base, ref: r.reference! })),
  );
  const setMetricsV1 =
    mode === "versions" && v1Status === "available"
      ? metrics(
          eligible
            .filter((r) => r.v1?.point)
            .map((r) => ({ pred: r.v1!.point!.base, ref: r.reference! })),
        )
      : null;
  return (
    <div className="prediction-lab">
      <div className="lab-kinds" aria-label="Kinds of evidence on this page">
        <span className="kind live">
          <b>Live inference</b> Version 2 serving models, computed now
        </span>
        <span className="kind frozen">
          <b>Frozen evaluation</b> held-out results, shown as aggregates in Acts
          II–IV
        </span>
        <span className="kind user">
          <b>Your reference</b> values you enter; unverified
        </span>
        <span className="kind training">
          <b>Seen in training</b> in-sample, not a validation
        </span>
      </div>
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
              setProperty(value);
              setText(DEFAULTS[value]);
              setRows([]);
            }}
          />
          <Segmented<Mode>
            label="Mode"
            value={mode}
            options={[
              ["versions", "Version 1 vs 2 (≤ 8)"],
              ["set", "Evaluate a set (≤ 64)"],
            ]}
            onChange={(value) => {
              setMode(value);
              setRows([]);
            }}
          />
        </div>
        <label htmlFor="lab-input" className="lab-input-label">
          One composition per line. Optionally add your own measured value after
          a comma, e.g. <code>GaAs, 1.42</code>
        </label>
        <textarea
          id="lab-input"
          rows={6}
          value={text}
          onChange={(e) => setText(e.target.value)}
          spellCheck={false}
        />
        <div className="lab-actions">
          <button
            className="button primary"
            type="button"
            onClick={run}
            disabled={busy}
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
              The preserved Version 1 bundle is not loaded on this computer, so
              only Version 2 predictions are shown.
            </p>
          )}
          <div
            className="table-scroll"
            tabIndex={0}
            aria-label="Live prediction results"
          >
            <table className="lab-table">
              <thead>
                <tr>
                  <th>Composition</th>
                  <th>Version 2 · live</th>
                  {mode === "versions" && <th>Version 1 · preserved</th>}
                  <th>Your reference</th>
                  <th>|Error| V2</th>
                  {mode === "versions" && <th>|Error| V1</th>}
                </tr>
              </thead>
              <tbody>
                {rows.map((r, i) => {
                  const m = membership(r.v2);
                  const interval = r.v2?.uncertainty?.intervals[0];
                  const weak = r.v2
                    ? cautions(r.v2).some((c) => c !== "imputed_descriptors")
                    : false;
                  return (
                    <tr
                      key={i}
                      className={m?.key === "training" ? "in-training" : ""}
                    >
                      <td>
                        <Formula value={r.formula} />
                        {m && <span className={`chip ${m.key}`}>{m.text}</span>}
                        {weak && (
                          <span className="chip caution">Limited support</span>
                        )}
                      </td>
                      <td>
                        {r.v2?.error ? (
                          <span className="rerror">{r.v2.error.code}</span>
                        ) : (
                          <>
                            <b className="lab-value">
                              {fmt(r.v2?.point?.base, digits)} {units}
                            </b>
                            {interval && (
                              <small>
                                90% {fmt(interval.lower)}–{fmt(interval.upper)}
                              </small>
                            )}
                          </>
                        )}
                      </td>
                      {mode === "versions" && (
                        <td className="historical">
                          {r.v1?.error
                            ? r.v1.error.code
                            : r.v1?.point
                              ? `${fmt(r.v1.point.base, digits)} ${units}`
                              : "—"}
                        </td>
                      )}
                      <td>
                        {r.reference !== null ? (
                          <>
                            {fmt(r.reference, digits)} {units}
                            <small>user-supplied · unverified</small>
                          </>
                        ) : r.referenceError ? (
                          <small className="rerror">{r.referenceError}</small>
                        ) : (
                          <small>none</small>
                        )}
                      </td>
                      <td>
                        {r.reference !== null && r.v2?.point
                          ? fmt(
                              Math.abs(r.v2.point.base - r.reference),
                              digits + 1,
                            )
                          : "—"}
                      </td>
                      {mode === "versions" && (
                        <td className="historical">
                          {r.reference !== null && r.v1?.point
                            ? fmt(
                                Math.abs(r.v1.point.base - r.reference),
                                digits + 1,
                              )
                            : "—"}
                        </td>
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
                    <dt>MAE · V2</dt>
                    <dd>
                      {fmt(setMetrics.mae, digits + 1)} {units}
                    </dd>
                  </div>
                  {setMetricsV1 && (
                    <div className="historical">
                      <dt>MAE · V1</dt>
                      <dd>
                        {fmt(setMetricsV1.mae, digits + 1)} {units}
                      </dd>
                    </div>
                  )}
                  <div>
                    <dt>RMSE · V2</dt>
                    <dd>
                      {fmt(setMetrics.rmse, digits + 1)} {units}
                    </dd>
                  </div>
                  <div>
                    <dt>Bias · V2</dt>
                    <dd>
                      {setMetrics.bias >= 0 ? "+" : "−"}
                      {fmt(Math.abs(setMetrics.bias), digits + 1)} {units}
                    </dd>
                  </div>
                  <div>
                    <dt>Median |error| · V2</dt>
                    <dd>
                      {fmt(setMetrics.median, digits + 1)} {units}
                    </dd>
                  </div>
                </dl>
              ) : (
                <p className="rnote">
                  {setMetrics?.n === 1
                    ? "One scored row has an absolute error, not an MAE. Add references for two or more compositions to see set metrics."
                    : "No eligible rows with references. Rows seen in training are excluded unless included above."}
                </p>
              )}
              <p className="rnote">
                Metrics over your references describe your set only. They are
                not a validation of the models: the references are unverified,
                the set is small and self-selected, and Version 1 and Version 2
                were trained on different populations. Membership chips refer to
                the Version 2 training and calibration populations.
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
