import type { SourceRecipe } from "../data/projects";
import { OperationalEvidence, IdentityDisclosure } from "./ReviewEvidence";
import { reviewed } from "../data/eligibility";
import type { EligibilityReport, RankingMode } from "../data/eligibility";
import { downloadProvenance } from "../data/discovery";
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
  eligibility: EligibilityReport | null;
  rankingMode: RankingMode;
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
  eligibility: null,
  rankingMode: "discovery",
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
  onSaveRun,
  onSnapshotCsv,
  recipe,
  setRecipe,
  session,
  setSession,
  registry,
  shortlist,
  onShortlist,
  onAnalyse,
  onExplore,
}: {
  onSaveRun?: () => void;
  onSnapshotCsv?: (kind: string, selection: string) => void;
  recipe: SourceRecipe;
  setRecipe: Dispatch<SetStateAction<SourceRecipe>>;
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
  const rankGate = useRef(new RequestGate()),
    reviewGate = useRef(new RequestGate());
  const [reviewLoading, setReviewLoading] = useState(false);
  const file = useRef<HTMLInputElement>(null);
  useEffect(
    () => () => {
      rankGate.current.invalidate();
      reviewGate.current.invalidate();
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
    reviewGate.current.invalidate();
    setReviewLoading(false);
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
      eligibility: null,
      candidates: null,
      selected: null,
      selectedRowIndex: null,
      comparison: null,
    }));
  }
  function run() {
    if (!entry) return;
    reviewGate.current.invalidate();
    setReviewLoading(false);
    clearRanking();
    gate.current.invalidate();
    exportGate.current.invalidate();
    setLoading(true);
    setError("");
    setSession((current) => ({
      ...current,
      response: null,
      eligibility: null,
      candidates: null,
      selected: null,
      selectedRowIndex: null,
      comparison: null,
    }));
    const { text, format, property, population, rankingMode } = session;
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
        let eligibility: EligibilityReport | null = null,
          eligibilityFailure = "";
        if (property === "experimental_bandgap_eV") {
          try {
            eligibility = await reviewed.review(
              candidates,
              rankingMode,
              entry.model_version,
              signal,
              response,
            );
          } catch (reason) {
            if (signal.aborted) throw reason;
            eligibilityFailure = failureText(reason);
          }
        }
        return { candidates, response, eligibility, eligibilityFailure };
      },
      ({ candidates, response, eligibility, eligibilityFailure }) => {
        setSession((current) => ({
          ...current,
          candidates,
          response,
          eligibility,
          selected:
            response.results.find((row) => !row.error)?.canonical_id ?? null,
          selectedRowIndex:
            response.results.find((row) => !row.error)?.row_index ?? null,
        }));
        setLoading(false);
        if (eligibilityFailure) setRankError(eligibilityFailure);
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
    if (onSnapshotCsv) {
      onSnapshotCsv("batch", "");
      return;
    }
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
  function changeMode(mode: RankingMode) {
    if (
      mode === session.rankingMode &&
      (reviewLoading || session.eligibility?.mode === mode)
    )
      return;
    clearRanking();
    reviewGate.current.invalidate();
    setReviewLoading(false);
    setSession((current) => ({
      ...current,
      rankingMode: mode,
      eligibility: null,
      comparison: null,
    }));
    if (
      !session.candidates ||
      !session.response ||
      session.property !== "experimental_bandgap_eV" ||
      !entry
    )
      return;
    setReviewLoading(true);
    void reviewGate.current.run(
      (signal) =>
        reviewed.review(
          session.candidates!,
          mode,
          entry.model_version,
          signal,
          session.response!,
        ),
      (eligibility) => {
        setSession((current) => ({ ...current, eligibility }));
        setReviewLoading(false);
      },
      (reason) => {
        setRankError(failureText(reason));
        setReviewLoading(false);
      },
    );
  }
  function compare() {
    if (
      !session.candidates ||
      !session.response ||
      !entry ||
      !strategies.length ||
      !session.eligibility ||
      !session.eligibility.summary.eligible_compositions ||
      session.eligibility.mode !== session.rankingMode
    )
      return;
    clearRanking();
    setRankLoading(true);
    setSession((current) => ({ ...current, comparison: null }));
    void rankGate.current.run(
      (signal) =>
        (session.rankingMode === "research"
          ? live.compare
          : (body: Parameters<typeof live.compare>[0], signal: AbortSignal) =>
              reviewed.compare(body, session.eligibility!, signal))(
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
    if (onSnapshotCsv) {
      onSnapshotCsv("ranking", session.strategy);
      return;
    }
    if (!ranked || !session.candidates || !session.eligibility) return;
    setRankError("");
    void exportGate.current.run(
      (signal) =>
        (session.rankingMode === "research"
          ? live.exportRankings
          : (
              body: Parameters<typeof live.exportRankings>[0],
              signal: AbortSignal,
            ) => reviewed.exportRanking(body, session.eligibility!, signal))(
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
          recipe={recipe}
          setRecipe={setRecipe}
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
          {response && onSaveRun && (
            <Button onClick={onSaveRun}>Save candidate run</Button>
          )}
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
          Local Python processing. Save a project to retain this population and
          configuration. Snapshot exports do not recalculate predictions.
          Maximum 128 input rows per complete HTTP pool; CSV up to 2 MB. CSV
          preserves supplied user IDs and row errors. Canonical equivalents
          share a scientific identity; duplicates remain visible in direct
          manual inference. Prepared populations instead use Python
          deduplication with original source associations.
        </p>
      </section>
      {session.property === "experimental_bandgap_eV" && (
        <>
          <OperationalEvidence />
          <section
            className="eligibility-review"
            aria-label="Discovery identity eligibility"
          >
            <h2>Review the ranking population.</h2>
            <label>
              Ranking population mode{" "}
              <select
                aria-label="Ranking population mode"
                disabled={loading}
                value={session.rankingMode}
                onChange={(e) => changeMode(e.target.value as RankingMode)}
              >
                <option value="discovery">
                  Discovery · exclude known benchmark identities
                </option>
                <option value="research">
                  Unrestricted research comparison · include known compounds
                </option>
              </select>
            </label>
            <p>
              Original predictions/source rows stay visible. Default discovery
              ranking excludes fitting, previously evaluated and other
              benchmark-known compositions; not identified is not scientific
              novelty. Research mode intentionally includes valid known
              compounds.
            </p>
            {session.rankingMode === "research" && (
              <p>
                Unrestricted research comparisons retain all original request
                rows, including explicit invalid-row errors; only valid unique
                compositions receive ranks. Discovery mode sends only the
                explicitly eligible rows.
              </p>
            )}
            {reviewLoading && (
              <p role="status">
                Reviewing identities through the frozen scientific service…
              </p>
            )}
            {session.eligibility ? (
              <>
                <p>
                  <b>
                    {session.eligibility.summary.eligible_compositions} eligible
                    unique compositions
                  </b>{" "}
                  / {session.eligibility.summary.input_valid_compositions}{" "}
                  original valid unique compositions;{" "}
                  {session.eligibility.summary.eligible_rows} eligible original
                  rows / {session.eligibility.summary.input_rows};{" "}
                  {session.eligibility.summary.excluded_rows} excluded rows.
                  Mode: {session.eligibility.mode}.
                </p>
                <p className="micro-copy">
                  Categories below are mutually exclusive (fitting takes
                  priority over evaluated). Frozen flag row counts can overlap:
                  fitting{" "}
                  {session.eligibility.summary.frozen_flag_rows_may_overlap
                    ?.known_training ?? "unavailable"}
                  ; previously evaluated{" "}
                  {session.eligibility.summary.frozen_flag_rows_may_overlap
                    ?.previously_evaluated ?? "unavailable"}
                  .
                </p>
                <ul>
                  {Object.entries(session.eligibility.summary.categories).map(
                    ([kind, count]) => (
                      <li key={kind}>
                        {kind.replaceAll("_", " ")}: {count.rows} rows /{" "}
                        {count.compositions} compositions
                      </li>
                    ),
                  )}
                </ul>
                <details>
                  <summary>Exact reviewed ranking inputs</summary>
                  {session.eligibility.rows.map((row) => (
                    <p key={row.row_index}>
                      {row.row_index} / {row.user_id}: {row.original_formula} ·{" "}
                      {row.category.replaceAll("_", " ")} ·{" "}
                      {row.eligible ? "eligible" : "excluded"}
                    </p>
                  ))}
                </details>
                <p className="micro-copy">
                  Review SHA-256: {session.eligibility.review_sha256}.
                  Comparison/export rechecks this exact acknowledged population.
                </p>
                <Button
                  onClick={() =>
                    downloadProvenance(
                      session.eligibility,
                      "anisometric_ranking_eligibility.json",
                    )
                  }
                >
                  Export ranking eligibility JSON
                </Button>
                {!session.eligibility.summary.eligible_compositions && (
                  <Notice>
                    No eligible compositions remain. Provide other inputs or
                    explicitly select unrestricted research comparison; no
                    replacement population is used.
                  </Notice>
                )}
              </>
            ) : (
              <p>
                Authoritative eligibility has not been reviewed for these
                inputs; ranking is disabled. Successful original predictions
                remain available.
              </p>
            )}
          </section>
        </>
      )}
      {entry?.capabilities.includes("ranking") && (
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
              onChange={(e) =>
                changeRanking({ budget: Number(e.target.value) })
              }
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
              !Number.isFinite(session.range[0]) ||
              !Number.isFinite(session.range[1]) ||
              session.range[0] < 0 ||
              session.range[1] < session.range[0] ||
              !Number.isInteger(session.budget) ||
              session.budget < 1 ||
              session.budget > 128 ||
              !response?.summary.valid_rows ||
              !strategies.length ||
              rankLoading ||
              reviewLoading ||
              !session.eligibility?.summary.eligible_compositions ||
              session.eligibility.mode !== session.rankingMode
            }
          >
            Compare supported strategies
          </Button>
        </section>
      )}
      {entry?.capabilities.includes("ranking") &&
        (!Number.isFinite(session.range[0]) ||
          !Number.isFinite(session.range[1]) ||
          session.range[0] < 0 ||
          session.range[1] < session.range[0] ||
          !Number.isInteger(session.budget) ||
          session.budget < 1 ||
          session.budget > 128) && (
          <p role="alert">
            Use finite nonnegative target bounds in increasing order and an
            integer budget from 1 to 128.
          </p>
        )}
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
                <IdentityDisclosure row={detail} />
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
                All strategies use the same complete validated candidate ranking
                population (
                {session.rankingMode === "research"
                  ? session.candidates?.length
                  : session.eligibility?.summary.eligible_rows}{" "}
                original request rows /{" "}
                {session.eligibility?.summary.eligible_compositions} unique;
                mode {session.rankingMode}). Original predictions and excluded
                rows remain visible. Invalid rows are reported above; canonical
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
              <details className="comparison-pairs">
                <summary>Pairwise strategy overlap details</summary>
                {session.comparison.comparison.comparisons.map((pair) => (
                  <p key={`${pair.first}:${pair.second}`}>
                    {labels[pair.first]} / {labels[pair.second]}:{" "}
                    {pair.intersection} shared of {pair.union}; Jaccard{" "}
                    {pair.jaccard?.toFixed(3) ?? "unavailable"}
                  </p>
                ))}
              </details>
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
