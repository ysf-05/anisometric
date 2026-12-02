import CandidateSources, { CandidateProvenance } from "./CandidateSources";
import { checkPopulationPrediction, originForRow } from "../data/discovery";
import type { Population } from "../data/discovery";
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
  supportedStrategies,
} from "../data/live";
import type {
  ComparisonResponse,
  Candidate,
  PredictionResponse,
  PredictionRow,
  RegistryResponse,
  SavedMaterial,
} from "../data/live";

export type LiveSession = {
  population: Population | null;
  text: string;
  format: "formulas" | "csv";
  property: PropertyId;
  candidates: Candidate[] | null;
  response: PredictionResponse | null;
  selected: string | null;
  selectedRowIndex: number | null;
  range: [number, number];
  budget: number;
  strategy: string;
  comparison: ComparisonResponse | null;
};
export const createLiveSession = (): LiveSession => ({
  population: null,
  text: "ZnO\nGaAs\nTiO2",
  format: "formulas",
  property: "experimental_bandgap_eV",
  candidates: null,
  response: null,
  selected: null,
  selectedRowIndex: null,
  range: [0.8, 2.5],
  budget: 3,
  strategy: "ensemble_penalty",
  comparison: null,
});

export default function LiveDiscovery({
  session,
  setSession,
  registry,
  shortlist,
  onShortlist,
  onAnalyse,
  onExplore,
}: {
  session: LiveSession;
  setSession: Dispatch<SetStateAction<LiveSession>>;
  registry: RegistryResponse | null;
  shortlist: Record<string, SavedMaterial>;
  onShortlist: (response: PredictionResponse, row: PredictionRow) => void;
  onAnalyse: (response: PredictionResponse, row: PredictionRow) => void;
  onExplore?: () => void;
}) {
  const [loading, setLoading] = useState(false),
    [error, setError] = useState(""),
    [rankLoading, setRankLoading] = useState(false),
    [rankError, setRankError] = useState("");
  const gate = useRef(new RequestGate()),
    fileGate = useRef(new RequestGate()),
    exportGate = useRef(new RequestGate());
  const rankGate = useRef(new RequestGate());
  const file = useRef<HTMLInputElement>(null);
  useEffect(
    () => () => {
      rankGate.current.invalidate();
      gate.current.invalidate();
      fileGate.current.invalidate();
      exportGate.current.invalidate();
    },
    [],
  );
  const entry = registry?.properties.find(
    (entry) => entry.property_id === session.property,
  );
  function clearRanking() {
    rankGate.current.invalidate();
    exportGate.current.invalidate();
    setRankLoading(false);
    setRankError("");
  }
  function edit(update: Partial<LiveSession>) {
    clearRanking();
    gate.current.invalidate();
    fileGate.current.invalidate();
    exportGate.current.invalidate();
    setLoading(false);
    setError("");
    setSession((current) => ({
      ...current,
      population: null,
      ...update,
      response: null,
      candidates: null,
      selected: null,
      selectedRowIndex: null,
      comparison: null,
    }));
  }
  function run() {
    if (!entry) return;
    clearRanking();
    gate.current.invalidate();
    exportGate.current.invalidate();
    setLoading(true);
    setError("");
    setSession((current) => ({
      ...current,
      response: null,
      candidates: null,
      selected: null,
      selectedRowIndex: null,
      comparison: null,
    }));
    const { text, format, property, population } = session;
    void gate.current.run(
      async (signal) => {
        const candidates = population
          ? population.candidates.map(({ formula, user_id }) => ({
              formula,
              user_id,
            }))
          : format === "csv"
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
        if (population) checkPopulationPrediction(response, population);
        return { candidates, response };
      },
      ({ candidates, response }) => {
        setSession((current) => ({
          ...current,
          candidates,
          response,
          selected:
            response.results.find((row) => !row.error)?.canonical_id ?? null,
          selectedRowIndex:
            response.results.find((row) => !row.error)?.row_index ?? null,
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
  const strategies = entry ? supportedStrategies(entry, session.range) : [];
  const labels: Record<string, string> = {
    point: "Conventional midpoint distance",
    ensemble_penalty: "Ensemble dispersion penalty",
    random: "Seeded random control",
    strict_corrected: "Analogue corrected point",
    pure_strict: "Pure strict composition analogue",
    classifier: "Direct window classifier",
  };
  function changeRanking(update: Partial<LiveSession>) {
    clearRanking();
    setSession((current) => ({ ...current, ...update, comparison: null }));
  }
  function compare() {
    if (
      !session.candidates ||
      !session.response ||
      !entry ||
      !strategies.length
    )
      return;
    clearRanking();
    setRankLoading(true);
    setSession((current) => ({ ...current, comparison: null }));
    void rankGate.current.run(
      (signal) =>
        live.compare(
          {
            property_id: "experimental_bandgap_eV",
            model_version: entry.model_version,
            candidates: session.candidates!,
            target_range: session.range,
            budget: session.budget,
            strategies,
          },
          signal,
        ),
      (comparison) => {
        setSession((current) => ({ ...current, comparison }));
        setRankLoading(false);
      },
      (error) => {
        setRankError(failureText(error));
        setRankLoading(false);
      },
    );
  }
  const ranked = session.comparison?.rankings.find(
    (rank) => rank.strategy === session.strategy,
  );
  function exportRanking() {
    if (!ranked || !session.candidates) return;
    setRankError("");
    void exportGate.current.run(
      (signal) =>
        live.exportRankings(
          {
            property_id: "experimental_bandgap_eV",
            model_version: ranked.model_version,
            candidates: session.candidates!,
            target_range: ranked.target_range,
            budget: ranked.requested_budget,
            strategy: ranked.strategy as "point",
          },
          signal,
        ),
      (csv) => downloadCsv(csv, "anisometric_local_ranking.csv"),
      (error) => setRankError(failureText(error)),
    );
  }
  const response = session.response;
  const detail =
    response?.results.find(
      (row) =>
        !row.error &&
        row.canonical_id === session.selected &&
        row.row_index === session.selectedRowIndex,
    ) ??
    response?.results.find(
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
      {session.property === "experimental_bandgap_eV" ? (
        <CandidateSources
          pool={session.population}
          text={session.text}
          format={session.format}
          onInvalidate={() => edit({})}
          onPool={(population) => edit({ population })}
        />
      ) : (
        <Notice>
          Candidate sourcing and hypothetical generation are unavailable for Tc.
          Manual conditional predictions remain available.
        </Notice>
      )}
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
        {session.population && (
          <Notice>
            Inference will use exactly {session.population.candidates.length}{" "}
            reviewed compositions from {session.population.population_id}.
            Editing manual input clears that source population; source controls
            do not send the text below externally.
          </Notice>
        )}
        <label htmlFor="live-candidate-pool">Candidate formulas or CSV</label>
        <textarea
          id="live-candidate-pool"
          value={session.text}
          rows={6}
          maxLength={2_000_000}
          onChange={(e) => edit({ text: e.target.value })}
        />
        <div className="inline-actions">
          <Button
            kind="primary"
            onClick={run}
            disabled={
              loading ||
              !entry ||
              (!!session.population && !session.population.candidates.length)
            }
          >
            Predict candidate pool
          </Button>
          {response && <Button onClick={exportBatch}>Export batch CSV</Button>}
          {onExplore && (
            <Button
              disabled={!response?.summary.valid_rows}
              onClick={onExplore}
            >
              Explore candidate pool
            </Button>
          )}
        </div>
        <p className="micro-copy">
          Local Python processing, transient memory only. Maximum 128 input rows
          per complete HTTP pool; CSV up to 2 MB. CSV preserves supplied user
          IDs and row errors. Canonical equivalents share a scientific identity;
          duplicates remain visible in direct manual inference. Prepared
          populations instead use Python deduplication with original source
          associations.
        </p>
      </section>
      <section
        className="discovery-controls"
        aria-label="Ranking configuration"
      >
        <fieldset>
          <legend>Target range / eV</legend>
          <input
            type="number"
            min="0"
            step=".1"
            aria-label="Target lower bound in eV"
            value={session.range[0]}
            onChange={(e) =>
              changeRanking({
                range: [Number(e.target.value), session.range[1]],
              })
            }
          />
          <span>to</span>
          <input
            type="number"
            min="0"
            step=".1"
            aria-label="Target upper bound in eV"
            value={session.range[1]}
            onChange={(e) =>
              changeRanking({
                range: [session.range[0], Number(e.target.value)],
              })
            }
          />
        </fieldset>
        <label>
          Experimental budget
          <input
            type="number"
            min="1"
            max="128"
            step="1"
            aria-label="Experimental budget"
            value={session.budget}
            onChange={(e) => changeRanking({ budget: Number(e.target.value) })}
          />
        </label>
        <label>
          Ranking strategy
          <select
            aria-label="Ranking strategy"
            value={
              strategies.includes(
                session.strategy as (typeof strategies)[number],
              )
                ? session.strategy
                : ""
            }
            onChange={(e) =>
              setSession((current) => ({
                ...current,
                strategy: e.target.value,
              }))
            }
          >
            <option value="" disabled>
              Choose a supported strategy
            </option>
            {strategies.map((strategy) => (
              <option key={strategy} value={strategy}>
                {labels[strategy]}
              </option>
            ))}
          </select>
        </label>
        <Button
          onClick={compare}
          disabled={
            !response?.summary.valid_rows || !strategies.length || rankLoading
          }
        >
          Compare supported strategies
        </Button>
      </section>
      {entry && !entry.capabilities.includes("ranking") && (
        <Notice>
          Tc discovery ranking is unavailable. This model cannot detect
          superconductivity or establish high-Tc discovery.
        </Notice>
      )}
      {entry?.capabilities.includes("ranking") &&
        !strategies.includes("classifier") && (
          <Notice>
            Classifier, strict-corrected and pure-strict ranking are unavailable
            for this target window. Arbitrary ranges support exploratory
            midpoint, dispersion and random comparisons only.
          </Notice>
        )}
      {rankLoading && (
        <p role="status">
          Comparing strategies on the same complete validated population…
        </p>
      )}
      {rankError && (
        <p role="alert" className="form-error">
          {rankError}
        </p>
      )}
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
          {!response.summary.valid_rows && (
            <Notice>
              No valid candidates were returned. Review row errors or supply
              formulas before ranking.
            </Notice>
          )}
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
                                  selectedRowIndex: row.row_index,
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
                <p>
                  Input row {detail.row_index} · user {detail.user_id}
                </p>
                <div className="detail-number">
                  {detail.point.base.toFixed(3)} <small>{response.units}</small>
                </div>
                <p>Conventional point · live local</p>
                <CandidateProvenance
                  origin={originForRow(session.population, detail)}
                />
                <p className="micro-copy">{detail.canonical_id}</p>
                <p>
                  Ensemble SD:{" "}
                  {detail.uncertainty?.ensemble_sd?.toFixed(3) ?? "Unavailable"}{" "}
                  {response.units}. Model variability only.
                </p>
                <Button
                  kind="primary"
                  onClick={() => onAnalyse(response, detail)}
                >
                  Inspect material
                </Button>
              </aside>
            )}
          </div>
          {session.comparison && (
            <section className="strategy-comparison">
              <SectionHeading
                title="Selection is a choice of objective"
                eyebrow="LIVE STRATEGY COMPARISON"
              />
              <p>
                All strategies use the same complete validated candidate
                population. Invalid rows are reported above; canonical
                duplicates count once. Rankings do not inherit retrospective
                precision for this pool.
              </p>
              <p className="micro-copy">
                Population SHA-256:{" "}
                {session.comparison.comparison.candidate_pool_sha256}
              </p>
              <div className="strategy-rows">
                {session.comparison.rankings.map((result) => (
                  <div key={result.strategy}>
                    <button
                      className={
                        session.strategy === result.strategy ? "active" : ""
                      }
                      onClick={() =>
                        setSession((current) => ({
                          ...current,
                          strategy: result.strategy,
                        }))
                      }
                    >
                      {labels[result.strategy]}
                    </button>
                    <span>
                      {result.achieved_unique_budget} selected /{" "}
                      {result.candidate_compositions} unique
                    </span>
                    <span>
                      {result.selected_diversity.chemical_systems} systems
                    </span>
                    <span>
                      {result.scientific_status ===
                      "exploratory_range_not_retrospectively_validated"
                        ? "Exploratory range; no retrospective validation"
                        : result.scientific_status ===
                            "evaluated_rule_new_pool_without_performance_guarantee"
                          ? "Evaluated rule; no new-pool performance guarantee"
                          : result.scientific_status}
                    </span>
                  </div>
                ))}
              </div>
              <div className="comparison-pairs">
                {session.comparison.comparison.comparisons.map((pair) => (
                  <p key={`${pair.first}:${pair.second}`}>
                    {labels[pair.first]} / {labels[pair.second]}:{" "}
                    {pair.intersection} shared of {pair.union}; Jaccard{" "}
                    {pair.jaccard?.toFixed(3) ?? "unavailable"}
                  </p>
                ))}
              </div>
              {ranked ? (
                <>
                  <SectionHeading title={labels[ranked.strategy]}>
                    <Button onClick={exportRanking}>Export ranking CSV</Button>
                  </SectionHeading>
                  <p>{ranked.warning}</p>
                  <p className="micro-copy">
                    Ranked point follows the selected strategy; the conventional
                    base remains separate. Classifier scores are uncalibrated
                    and are not membership probabilities. Score units:{" "}
                    {ranked.score_units}. Budget selected:{" "}
                    {ranked.achieved_unique_budget} of requested{" "}
                    {ranked.requested_budget}.
                  </p>
                  <div
                    className="table-scroll"
                    tabIndex={0}
                    aria-label="Live candidate ranking"
                  >
                    <table>
                      <thead>
                        <tr>
                          <th>Rank</th>
                          <th>Formula / user ID</th>
                          <th>Conventional base / eV</th>
                          <th>Ranked point / eV</th>
                          <th>Score / {ranked.score_units}</th>
                          <th>Budget state</th>
                          <th>Shortlist</th>
                        </tr>
                      </thead>
                      <tbody>
                        {ranked.rankings.map((row) => (
                          <tr
                            key={row.canonical_id}
                            className={
                              row.canonical_id === session.selected
                                ? "active"
                                : ""
                            }
                          >
                            <td>{row.rank}</td>
                            <td>
                              <button
                                onClick={() =>
                                  setSession((current) => ({
                                    ...current,
                                    selected: row.canonical_id,
                                    selectedRowIndex:
                                      response.results.find(
                                        (item) =>
                                          !item.error &&
                                          item.canonical_id ===
                                            row.canonical_id &&
                                          item.user_id === row.user_id,
                                      )?.row_index ?? null,
                                  }))
                                }
                              >
                                <Formula value={row.formula} />
                              </button>
                              <p>{row.user_id}</p>
                            </td>
                            <td>{row.base_prediction.toFixed(3)}</td>
                            <td>{row.prediction.toFixed(3)}</td>
                            <td>
                              {row.score.toFixed(4)}
                              <p className="micro-copy">
                                {Object.entries(row.score_components)
                                  .filter(([, value]) => value !== null)
                                  .map(
                                    ([name, value]) =>
                                      `${({ midpoint_distance: "Midpoint distance", dispersion_penalty: "Dispersion penalty", classifier_score: "Classifier score", random_order: "Seeded order" } as Record<string, string>)[name] ?? name}: ${value?.toFixed(4)}`,
                                  )
                                  .join("; ")}
                              </p>
                            </td>
                            <td>
                              {row.selected ? "Selected" : "Outside budget"}
                            </td>
                            <td>
                              <Button
                                onClick={() => {
                                  const material = response.results.find(
                                    (item) =>
                                      !item.error &&
                                      item.canonical_id === row.canonical_id,
                                  );
                                  if (material) onShortlist(response, material);
                                }}
                              >
                                {shortlist[
                                  `${response.property_id}:${response.model_version}:${row.canonical_id}`
                                ]
                                  ? "In shortlist"
                                  : "Add to shortlist"}
                              </Button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              ) : (
                <Notice>
                  Choose a supported strategy to inspect its complete order.
                </Notice>
              )}
            </section>
          )}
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
