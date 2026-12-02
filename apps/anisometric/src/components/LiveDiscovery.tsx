import { useEffect, useRef, useState } from "react";
import type { Dispatch, SetStateAction } from "react";
import type { PropertyId } from "../brand";
import { Button, Empty, Formula, Notice, SectionHeading } from "./ui";
import {
  live,
  outputs,
  RequestGate,
  failureText,
  materialKey,
  downloadCsv,
} from "../data/live";
import type {
  Candidate,
  PredictionResponse,
  PredictionRow,
  RegistryResponse,
  SavedMaterial,
} from "../data/live";

export type LiveSession = {
  text: string;
  format: "formulas" | "csv";
  property: PropertyId;
  candidates: Candidate[] | null;
  response: PredictionResponse | null;
  selected: string | null;
};
export const createLiveSession = (): LiveSession => ({
  text: "ZnO\nGaAs\nTiO2",
  format: "formulas",
  property: "experimental_bandgap_eV",
  candidates: null,
  response: null,
  selected: null,
});

export default function LiveDiscovery({
  session,
  setSession,
  registry,
  shortlist,
  onShortlist,
  onAnalyse,
}: {
  session: LiveSession;
  setSession: Dispatch<SetStateAction<LiveSession>>;
  registry: RegistryResponse | null;
  shortlist: Record<string, SavedMaterial>;
  onShortlist: (response: PredictionResponse, row: PredictionRow) => void;
  onAnalyse: (formula: string, property: PropertyId) => void;
}) {
  const [loading, setLoading] = useState(false),
    [error, setError] = useState("");
  const gate = useRef(new RequestGate()),
    fileGate = useRef(new RequestGate()),
    exportGate = useRef(new RequestGate());
  const file = useRef<HTMLInputElement>(null);
  useEffect(
    () => () => {
      gate.current.invalidate();
      fileGate.current.invalidate();
      exportGate.current.invalidate();
    },
    [],
  );
  const entry = registry?.properties.find(
    (entry) => entry.property_id === session.property,
  );
  function edit(update: Partial<LiveSession>) {
    gate.current.invalidate();
    fileGate.current.invalidate();
    exportGate.current.invalidate();
    setLoading(false);
    setError("");
    setSession((current) => ({
      ...current,
      ...update,
      response: null,
      candidates: null,
      selected: null,
    }));
  }
  function run() {
    if (!entry) return;
    gate.current.invalidate();
    exportGate.current.invalidate();
    setLoading(true);
    setError("");
    setSession((current) => ({
      ...current,
      response: null,
      candidates: null,
      selected: null,
    }));
    const { text, format, property } = session;
    void gate.current.run(
      async (signal) => {
        const candidates =
          format === "csv"
            ? await live.parseCsv(text, signal)
            : text
                .split(/\r?\n/)
                .filter((line) => line.trim())
                .map((formula, index) => ({ formula, user_id: String(index) }));
        const response = await live.predict(
          {
            property_id: property,
            model_version: entry.model_version,
            candidates,
            requested_outputs: outputs(entry),
          },
          signal,
        );
        return { candidates, response };
      },
      ({ candidates, response }) => {
        setSession((current) => ({
          ...current,
          candidates,
          response,
          selected:
            response.results.find((row) => !row.error)?.canonical_id ?? null,
        }));
        setLoading(false);
      },
      (error) => {
        setError(failureText(error));
        setLoading(false);
      },
    );
  }
  function upload(value?: File) {
    if (!value) return;
    if (value.size > 2_000_000) {
      edit({});
      setError("csv_size_limit: CSV exceeds 2 MB.");
      return;
    }
    edit({});
    void fileGate.current.run(
      () => value.text(),
      (text) => edit({ text, format: "csv" }),
      (error) => setError(failureText(error)),
    );
  }
  function exportBatch() {
    if (!session.candidates || !session.response) return;
    setError("");
    void exportGate.current.run(
      (signal) =>
        live.exportPredictions(
          {
            property_id: session.property,
            model_version: session.response!.model_version,
            candidates: session.candidates!,
            requested_outputs: entry ? outputs(entry) : undefined,
          },
          signal,
        ),
      (csv) => downloadCsv(csv, "anisometric_local_batch.csv"),
      (error) => setError(failureText(error)),
    );
  }
  const response = session.response;
  const detail = response?.results.find(
    (row) => !row.error && row.canonical_id === session.selected,
  );
  return (
    <div className="discovery page-enter">
      <div className="workspace-intro">
        <div>
          <p className="eyebrow">DISCOVER / LOCAL CANDIDATE PREDICTIONS</p>
          <h1>
            A better question.
            <br />
            <span className="subtle">A considered shortlist.</span>
          </h1>
          <p>Submit a complete candidate pool to the frozen Python service.</p>
        </div>
        <Button onClick={() => file.current?.click()}>Import CSV</Button>
        <input
          type="file"
          ref={file}
          accept=".csv,text/csv"
          className="sr-only"
          aria-label="Import candidate CSV"
          onChange={(event) => {
            upload(event.target.files?.[0]);
            event.currentTarget.value = "";
          }}
        />
      </div>
      <section className="pool-editor">
        <div className="inline-actions">
          <label>
            Material property{" "}
            <select
              aria-label="Batch material property"
              value={session.property}
              onChange={(e) => edit({ property: e.target.value as PropertyId })}
            >
              {registry?.properties.map((p) => (
                <option key={p.property_id} value={p.property_id}>
                  {p.display_name} ({p.units})
                </option>
              ))}
            </select>
          </label>
          <label>
            Input format{" "}
            <select
              aria-label="Candidate input format"
              value={session.format}
              onChange={(e) =>
                edit({ format: e.target.value as LiveSession["format"] })
              }
            >
              <option value="formulas">One formula per line</option>
              <option value="csv">CSV: formula, optional user_id</option>
            </select>
          </label>
        </div>
        <label htmlFor="live-candidate-pool">Candidate formulas or CSV</label>
        <textarea
          id="live-candidate-pool"
          value={session.text}
          rows={6}
          maxLength={2_000_000}
          onChange={(e) => edit({ text: e.target.value })}
        />
        <div className="inline-actions">
          <Button kind="primary" onClick={run} disabled={loading || !entry}>
            Predict candidate pool
          </Button>
          {response && <Button onClick={exportBatch}>Export batch CSV</Button>}
        </div>
        <p className="micro-copy">
          Local Python processing, transient memory only. Maximum 128 input rows
          per complete HTTP pool; CSV up to 2 MB. CSV preserves supplied user
          IDs and row errors. Canonical equivalents share a scientific identity;
          duplicates remain visible here. No external search or generated
          candidates.
        </p>
      </section>
      {loading && <p role="status">Calculating the complete candidate pool…</p>}
      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
      {!response && !loading && !error && (
        <Empty title="No live batch results">
          Review the input and submit it to the local scientific service.
        </Empty>
      )}
      {response && (
        <>
          <div className="discovery-overview">
            <div>
              <span className="eyebrow">INPUT ROWS</span>
              <b>{response.summary.input_rows}</b>
            </div>
            <div>
              <span className="eyebrow">
                VALID / INVALID / CANONICAL DUPLICATES
              </span>
              <b>
                {response.summary.valid_rows} / {response.summary.invalid_rows}{" "}
                / {response.summary.duplicate_valid_rows}
              </b>
            </div>
            <p>
              Live local outputs · {response.model_version}. Model estimates are
              not experimental validation.
            </p>
          </div>
          <div className="discovery-grid">
            <section className="candidate-list">
              <SectionHeading title="Candidate predictions" />
              <div
                className="table-scroll"
                tabIndex={0}
                aria-label="Candidate batch results"
              >
                <table>
                  <thead>
                    <tr>
                      <th>Row / user ID</th>
                      <th>Formula</th>
                      <th>Canonical identity</th>
                      <th>Conventional point</th>
                      <th>State / error</th>
                      <th>Shortlist</th>
                    </tr>
                  </thead>
                  <tbody>
                    {response.results.map((row) => (
                      <tr
                        key={row.row_index}
                        className={
                          row.canonical_id === session.selected ? "active" : ""
                        }
                      >
                        <td>
                          {row.row_index} / {row.user_id}
                        </td>
                        <td>
                          {row.error ? (
                            row.original_formula
                          ) : (
                            <button
                              aria-label={`Inspect candidate row ${row.row_index}`}
                              onClick={() =>
                                setSession((current) => ({
                                  ...current,
                                  selected: row.canonical_id,
                                }))
                              }
                            >
                              <Formula value={row.original_formula!} />
                            </button>
                          )}
                        </td>
                        <td>{row.canonical_id ?? "Unavailable"}</td>
                        <td>
                          {row.point
                            ? `${row.point.base.toFixed(3)} ${response.units}`
                            : "Unavailable"}
                        </td>
                        <td>
                          {row.error
                            ? `${row.error.code}: ${row.error.message}`
                            : row.identity_status?.known_training
                              ? "Known training; in-sample"
                              : "Model prediction"}
                        </td>
                        <td>
                          {row.point && (
                            <Button onClick={() => onShortlist(response, row)}>
                              {shortlist[materialKey(response, row)]
                                ? "In shortlist"
                                : "Add to shortlist"}
                            </Button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
            {detail?.point && (
              <aside className="candidate-detail" aria-live="polite">
                <p className="eyebrow">SELECTED CANDIDATE</p>
                <h2>
                  <Formula value={detail.original_formula!} />
                </h2>
                <p>{detail.chemical_system}</p>
                <div className="detail-number">
                  {detail.point.base.toFixed(3)} <small>{response.units}</small>
                </div>
                <p>Conventional point · live local</p>
                <p className="micro-copy">{detail.canonical_id}</p>
                <p>
                  Ensemble SD:{" "}
                  {detail.uncertainty?.ensemble_sd?.toFixed(3) ?? "Unavailable"}{" "}
                  {response.units}. Model variability only.
                </p>
                <Button
                  kind="primary"
                  onClick={() =>
                    onAnalyse(detail.original_formula!, session.property)
                  }
                >
                  Inspect material
                </Button>
              </aside>
            )}
          </div>
          {response.units === "K" && (
            <Notice>
              No Tc discovery ranking, calibrated Tc intervals or
              superconductivity detection are available. Tc predictions are
              conditional on known-superconductor sampling.
            </Notice>
          )}
        </>
      )}
    </div>
  );
}
