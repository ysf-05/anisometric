import TargetWindow from "./TargetWindow";
import { DiscoverySteps } from "./DiscoverySteps";
import { transition } from "../studio/transition";
import { candidates as previewCandidates } from "../studio/example";
import { lazy, Suspense } from "react";
import { PopulationPlot } from "./PopulationPlot";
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
import { Button, Formula, Notice, SectionHeading } from "./ui";
import "./guidance.css";
import {
  GenerationTag,
  HistoricalBanner,
  ScreeningEvidence,
  SupportCaution,
} from "./VersionContext";
import { compatibleInterval, isV2 } from "../data/version";
import {
  live,
  outputs,
  RequestGate,
  failureText,
  friendlyError,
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
  strategy: "point",
  comparison: null,
});

const Distribution = lazy(() => import("../studio/Distribution"));
export default function LiveDiscovery({
  sampleRequested,
  consumeSample,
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
  sampleRequested?: boolean;
  consumeSample?: () => void;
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
  // The source disclosure stays open once opened, even while edits discard a
  // prepared population; it opens automatically when one exists.
  const [sourcesOpen, setSourcesOpen] = useState(!!session.population);
  useEffect(() => {
    if (session.population) setSourcesOpen(true);
  }, [session.population]);
  const gate = useRef(new RequestGate()),
    fileGate = useRef(new RequestGate()),
    exportGate = useRef(new RequestGate());
  const rankGate = useRef(new RequestGate()),
    reviewGate = useRef(new RequestGate());
  const [reviewLoading, setReviewLoading] = useState(false);
  const revealScreen = useRef(false);
  const screen = useRef<HTMLElement>(null);
  useEffect(() => {
    if (!session.response || !revealScreen.current) return;
    revealScreen.current = false;
    screen.current?.focus({ preventScroll: true });
    screen.current?.scrollIntoView({ block: "start", behavior: "instant" });
  }, [session.response]);
  const showResults = useRef(false);
  const shortlistPanel = useRef<HTMLElement>(null);
  useEffect(() => {
    if (session.comparison && showResults.current) {
      showResults.current = false;
      shortlistPanel.current?.focus({ preventScroll: true });
      shortlistPanel.current?.scrollIntoView({
        block: "start",
        behavior: "instant",
      });
    }
  }, [session.comparison]);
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
  useEffect(() => {
    if (
      !sampleRequested ||
      !entry ||
      session.response ||
      session.population ||
      session.text !== previewCandidates
    )
      return;
    const timer = window.setTimeout(() => {
      consumeSample?.();
      run();
    }, 0);
    return () => clearTimeout(timer);
  }, [sampleRequested, entry]);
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
        revealScreen.current = true;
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
  const v2Entry = !!entry && "strategies" in entry;
  // A saved Version 1 run is shown as recorded; it is never re-ranked with Version 2.
  const historicalRun = !!session.response && !isV2(session.response);
  const labels: Record<string, string> = {
    point: v2Entry
      ? "Closest to target midpoint"
      : "Conventional midpoint distance",
    ensemble_penalty: "Ensemble dispersion penalty",
    random: v2Entry ? "Seeded random reference" : "Seeded random control",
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
      !entry ||
      session.response.model_version !== entry.model_version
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
      session.eligibility.mode !== session.rankingMode ||
      session.response.model_version !== entry.model_version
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
        showResults.current = true;
        setSession((current) => ({
          ...current,
          comparison,
          strategy: comparison.rankings.some(
            (r) => r.strategy === current.strategy,
          )
            ? current.strategy
            : (comparison.rankings[0]?.strategy ?? current.strategy),
        }));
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
  const rankable = !!entry?.capabilities.includes("ranking");
  const rangeInvalid =
    !Number.isFinite(session.range[0]) ||
    !Number.isFinite(session.range[1]) ||
    session.range[0] < 0 ||
    session.range[1] < session.range[0] ||
    !Number.isInteger(session.budget) ||
    session.budget < 1 ||
    session.budget > 128;
  const stage = (n: number, title: string, hint: string, done = false) => (
    <header className="stage-head">
      <span className={`stage-number ${done ? "done" : ""}`} aria-hidden="true">
        {done ? "✓" : n}
      </span>
      <div>
        <h2>
          <span className="sr-only">Step {n}: </span>
          {title}
        </h2>
        <p>{hint}</p>
      </div>
    </header>
  );
  return (
    <div
      className="discovery page-enter staged-discovery"
      data-scored={!!response}
    >
      <div className="workspace-intro">
        <div>
          <p className="eyebrow">DISCOVER</p>
          <h1>
            {response
              ? "Inspect your candidate pool."
              : "Screen materials against a target."}
          </h1>
          <p>
            {response
              ? "Move along the curve to inspect a candidate."
              : "Set a goal, then predict the starter list or enter your own formulas."}{" "}
            Review eligibility before ranking. A shortlist cannot establish
            stability or device performance.
            {import.meta.env.VITE_HOSTED &&
              !response &&
              " Use public data only. Submissions are processed by Cloudflare and Modal."}
          </p>
          <button
            className="objective-link"
            onClick={() => {
              document
                .querySelector<HTMLElement>("#discover-objective select")
                ?.focus({ preventScroll: true });
              document
                .getElementById("discover-objective")
                ?.scrollIntoView({ block: "start" });
            }}
          >
            Edit objective <span aria-hidden="true">↓</span>
          </button>
        </div>
      </div>
      <small className="art-note">Illustrative mineral artwork</small>
      <DiscoverySteps />

      <section className="discover-stage" id="discover-objective">
        {stage(
          1,
          "Define your objective",
          "Which property, which range, and how many materials could you realistically test?",
        )}
        <div className="stage-body objective-grid">
          <label className="objective-field">
            <span>Property</span>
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
            <small>Estimate for each material.</small>
          </label>
          {rankable && (
            <>
              <fieldset className="objective-field">
                <legend>Target band gap (eV)</legend>
                <div className="range-inputs">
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
                </div>
                <small>Set the gap range you want to test.</small>
              </fieldset>
              <label className="objective-field">
                <span>Experimental budget</span>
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
                <small>How many top-ranked materials to select.</small>
              </label>
            </>
          )}
        </div>
        {rankable && (
          <div className="objective-examples">
            <span>Examples</span>
            {(
              [
                ["Default window", [0.8, 2.5]],
                ["Solar absorber", [1.1, 1.8]],
                ["Visible-light photocatalyst", [1.8, 2.8]],
              ] as const
            ).map(([label, [lo, hi]]) => (
              <button
                key={label}
                type="button"
                aria-pressed={
                  session.range[0] === lo && session.range[1] === hi
                }
                onClick={() => changeRanking({ range: [lo, hi] })}
              >
                {label}{" "}
                <small>
                  {lo}–{hi} eV
                </small>
              </button>
            ))}
          </div>
        )}
        {rankable && rangeInvalid && (
          <p role="alert" className="form-error">
            Use finite nonnegative target bounds in increasing order and an
            integer budget from 1 to 128.
          </p>
        )}
        {rankable && v2Entry && (
          <p className="d-note objective-note">
            Compare distance from the target midpoint with a seeded random
            order. Intervals don’t affect rank.
          </p>
        )}
        {rankable && !v2Entry && !strategies.includes("classifier") && (
          <p className="d-note objective-note">
            Outside the default 0.8–2.5 eV window only exploratory strategies
            are offered (range midpoint, ensemble-spread penalty, random order).
            They have no retrospective validation for this range.
          </p>
        )}
        {entry && !rankable && (
          <Notice>
            Ranking is unavailable for Tc. The model assumes each material
            already superconducts, so you can predict a list of known
            superconductors but not screen for new ones.
          </Notice>
        )}
      </section>

      {!response &&
        rankable &&
        session.range.every(Number.isFinite) &&
        session.range[0] >= 0 &&
        session.range[1] >= session.range[0] && (
          <TargetWindow
            range={session.range}
            update={(range) => changeRanking({ range })}
          />
        )}
      <section className="discover-stage" id="discover-materials">
        {stage(
          2,
          "Choose or generate materials",
          "Type or paste formulas, import a CSV, or find candidates from COD and suggestion tools.",
          !!response,
        )}
        <div className="stage-body">
          <div className="materials-input">
            <div className="materials-input-head">
              <label htmlFor="live-candidate-pool">
                Candidate formulas or CSV
              </label>
              <div className="inline-actions">
                <label className="compact-select">
                  Format{" "}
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
                <Button kind="ghost" onClick={() => file.current?.click()}>
                  Import CSV
                </Button>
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
            </div>
            {session.population && (
              <Notice compact>
                Using exactly {session.population.candidates.length} reviewed
                compositions from a prepared source population. Editing the list
                below discards it.
              </Notice>
            )}
            <textarea
              id="live-candidate-pool"
              name="candidates"
              spellCheck={false}
              autoComplete="off"
              value={session.text}
              rows={6}
              maxLength={2_000_000}
              onChange={(e) => edit({ text: e.target.value })}
            />
            <p className="d-note">
              Up to 128 rows per run (CSV up to 2 MB).{" "}
              {import.meta.env.VITE_HOSTED
                ? "Use public data only. Submitted lists are processed by Cloudflare and Modal."
                : "Your list stays on this computer."}
            </p>
          </div>
          {session.property === "experimental_bandgap_eV" ? (
            <details
              className="source-finder stage-technical"
              open={sourcesOpen}
              onToggle={(e) => setSourcesOpen(e.currentTarget.open)}
            >
              <summary>
                <span className="source-finder-title">
                  Find or generate candidates
                  <small>COD, suggestions or local files</small>
                </span>
              </summary>
              <CandidateSources
                recipe={recipe}
                setRecipe={setRecipe}
                pool={session.population}
                text={session.text}
                format={session.format}
                onInvalidate={() => edit({})}
                onPool={(population) => edit({ population })}
              />
            </details>
          ) : (
            <p className="d-note">
              Candidate sourcing and hypothetical generation are unavailable for
              Tc. Enter Tc candidates above.
            </p>
          )}
          <div className="inline-actions stage-actions">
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
            {loading && (
              <p role="status">Calculating the complete candidate pool…</p>
            )}
          </div>
          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}
          <details className="stage-technical">
            <summary>Processing details</summary>
            <div className="d-cols">
              <div>
                <h3 className="d-heading">Input rows</h3>
                <ul className="d-list checks">
                  <li>Imported rows keep their IDs.</li>
                  <li>Invalid rows stay visible with a reason.</li>
                </ul>
              </div>
              <div>
                <h3 className="d-heading">Prepared list</h3>
                <ul className="d-list checks">
                  <li>
                    Equivalent compositions share an entry and keep each source
                    link.
                  </li>
                  <li>Save a project to keep the list and its settings.</li>
                </ul>
              </div>
            </div>
          </details>
        </div>
      </section>

      <section
        ref={screen}
        tabIndex={-1}
        className="discover-stage"
        id="discover-screen"
      >
        {stage(
          3,
          "Screen and inspect results",
          "Check the predictions, then rank the eligible materials against your objective.",
          !!session.comparison,
        )}
        <div className="stage-body">
          {!response && !loading && (
            <p className="stage-empty">
              Predict your candidate list in step 2 to see results here.
            </p>
          )}
          {response && (
            <>
              <div className="screen-guide">
                <button
                  onClick={() =>
                    document
                      .querySelector<HTMLElement>("#discover-objective select")
                      ?.focus()
                  }
                >
                  {entry?.display_name}{" "}
                  {rankable && <b>{session.range.join(" – ")} eV</b>} · Edit
                  goal
                </button>
                <span>
                  {response.summary.input_rows} input rows ·{" "}
                  {response.summary.unique_valid_compositions} distinct valid
                  compositions
                </span>
                {session.eligibility && (
                  <button
                    onClick={() =>
                      document
                        .querySelector<HTMLElement>(".next-ranking button")
                        ?.focus()
                    }
                  >
                    {session.eligibility.summary.eligible_compositions} eligible
                    · Review ranking ↓
                  </button>
                )}
              </div>
              {response && (
                <Suspense fallback={null}>
                  <Distribution
                    response={response}
                    range={session.range}
                    detail={detail}
                    eligibility={session.eligibility}
                    rankFor={(row) =>
                      ranked?.rankings.find(
                        (item) => item.canonical_id === row.canonical_id,
                      )?.rank
                    }
                    saved={(row) => !!shortlist[materialKey(response, row)]}
                    review={() => {
                      const panel =
                        document.querySelector<HTMLElement>(
                          ".candidate-detail",
                        );
                      panel?.focus({ preventScroll: true });
                      panel?.scrollIntoView({ block: "start" });
                    }}
                    select={(row) =>
                      setSession((current) => ({
                        ...current,
                        selected: row.canonical_id,
                        selectedRowIndex: row.row_index,
                      }))
                    }
                    inspect={(row, pointer) =>
                      transition(pointer, () => onAnalyse(response, row))
                    }
                  />
                </Suspense>
              )}
              <PopulationPlot
                session={session}
                select={(row) => {
                  setSession((current) => ({
                    ...current,
                    selected: row.canonical_id,
                    selectedRowIndex: row.row_index,
                  }));
                  requestAnimationFrame(() =>
                    document
                      .querySelector<HTMLElement>(".candidate-detail")
                      ?.focus(),
                  );
                }}
              />
              <div className="discovery-overview">
                <div>
                  <span className="eyebrow">INPUT ROWS</span>
                  <b>{response.summary.input_rows}</b>
                </div>
                <div>
                  <span className="eyebrow">VALID / INVALID / DUPLICATES</span>
                  <b>
                    {response.summary.valid_rows} /{" "}
                    {response.summary.invalid_rows} /{" "}
                    {response.summary.duplicate_valid_rows}
                  </b>
                </div>
                <p>
                  Estimates from composition alone{" "}
                  <GenerationTag response={response} />
                </p>
              </div>
              {rankable && !historicalRun && session.eligibility && (
                <p className="next-ranking" role="status">
                  Target {session.range.join("–")} eV ·{" "}
                  {session.eligibility.summary.eligible_compositions} eligible ·
                  budget {session.budget}.{" "}
                  <button
                    className="text-link"
                    onClick={() => {
                      const target = document.querySelector<HTMLElement>(
                        session.eligibility?.summary.eligible_compositions
                          ? ".discovery-controls select"
                          : ".eligibility-review select",
                      );
                      target?.focus();
                      target?.scrollIntoView({ block: "center" });
                    }}
                  >
                    {session.eligibility.summary.eligible_compositions
                      ? "Choose a strategy to build the shortlist"
                      : "Review exclusions or edit the list"}
                  </button>
                </p>
              )}
              <HistoricalBanner response={response} />
              {!response.summary.valid_rows && (
                <Notice>
                  No valid candidates were returned. Review the row errors or
                  supply other formulas.
                </Notice>
              )}
              <div className="discovery-grid">
                <section className="candidate-list">
                  <h3>Predicted values</h3>
                  <div
                    className="table-scroll"
                    tabIndex={0}
                    aria-label="Candidate batch results"
                  >
                    <table>
                      <thead>
                        <tr>
                          <th>Formula</th>
                          <th>Predicted ({response.units})</th>
                          <th>Status</th>
                          <th>Shortlist</th>
                        </tr>
                      </thead>
                      <tbody>
                        {response.results.map((row) => (
                          <tr
                            key={row.row_index}
                            className={
                              row.row_index === session.selectedRowIndex
                                ? "active"
                                : ""
                            }
                          >
                            <td data-label="Formula">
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
                              <small className="row-id">
                                Candidate {row.row_index + 1}
                                {session.format === "csv" && row.user_id != null
                                  ? " · " + row.user_id
                                  : ""}
                              </small>
                            </td>
                            <td data-label="Predicted">
                              {row.point
                                ? row.point.base.toFixed(3)
                                : "Unavailable"}
                            </td>
                            <td data-label="Status">
                              {row.error
                                ? `${friendlyError(row.error.code, row.error.message)} (${row.error.code})`
                                : row.identity_status?.known_training
                                  ? "In training data (in-sample)"
                                  : isV2(response) &&
                                      row.identity_status?.previously_evaluated
                                    ? response.units === "K"
                                      ? "Serving construction holdout"
                                      : "In calibration set"
                                    : isV2(response) &&
                                        row.chemical_support &&
                                        "cautions" in row.chemical_support &&
                                        row.chemical_support.cautions.some(
                                          (c) => c !== "imputed_descriptors",
                                        )
                                      ? "Limited support"
                                      : "Predicted"}
                            </td>
                            <td data-label="Shortlist">
                              {row.point && (
                                <Button
                                  onClick={() => onShortlist(response, row)}
                                >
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
                  <aside
                    tabIndex={-1}
                    className="candidate-detail"
                    aria-live="polite"
                  >
                    <p className="eyebrow">SELECTED</p>
                    <h2>
                      <Formula value={detail.original_formula!} />
                    </h2>
                    <div className="detail-number">
                      {detail.point.base.toFixed(3)}{" "}
                      <small>{response.units}</small>
                    </div>
                    {isV2(response) ? (
                      <>
                        <p className="micro-copy">
                          {(() => {
                            const i = compatibleInterval(response, detail);
                            return i
                              ? `Prediction interval ${i.lower.toFixed(2)}–${i.upper.toFixed(2)} ${response.units} (nominal ${Math.round(i.level * 100)}%; not a probability for this material)`
                              : response.units === "K"
                                ? "Conditional on superconductivity; no calibrated interval."
                                : "No compatible interval returned.";
                          })()}
                        </p>
                        <SupportCaution row={detail} />
                      </>
                    ) : (
                      <p className="micro-copy">
                        Predicted value · model spread ±
                        {detail.uncertainty?.ensemble_sd?.toFixed(3) ??
                          " unavailable"}{" "}
                        {response.units} (variability, not a calibrated
                        uncertainty)
                      </p>
                    )}
                    <IdentityDisclosure row={detail} />
                    <CandidateProvenance
                      origin={originForRow(session.population, detail)}
                    />
                    <details className="candidate-identifiers">
                      <summary>
                        Input row {detail.row_index} · user{" "}
                        {detail.user_id ?? "not supplied"}
                      </summary>
                      <dl className="d-facts">
                        <div>
                          <dt>Input row</dt>
                          <dd>{detail.row_index}</dd>
                        </div>
                        <div>
                          <dt>User ID</dt>
                          <dd>{detail.user_id}</dd>
                        </div>
                        <div>
                          <dt>System</dt>
                          <dd>{detail.chemical_system}</dd>
                        </div>
                        <div>
                          <dt>Composition</dt>
                          <dd className="mono">{detail.canonical_id}</dd>
                        </div>
                      </dl>
                    </details>
                    <Button
                      kind="primary"
                      onClick={() => onAnalyse(response, detail)}
                    >
                      Inspect material
                    </Button>
                  </aside>
                )}
              </div>
            </>
          )}
          {session.property === "experimental_bandgap_eV" && response && (
            <section
              className="eligibility-review"
              aria-label="Discovery identity eligibility"
            >
              <h3>Which materials are ranked?</h3>
              <label>
                Ranking population{" "}
                <select
                  aria-label="Ranking population mode"
                  disabled={loading}
                  value={session.rankingMode}
                  onChange={(e) => changeMode(e.target.value as RankingMode)}
                >
                  <option value="discovery">
                    Discovery · exclude known inputs
                  </option>
                  <option value="research">
                    Unrestricted research comparison
                  </option>
                </select>
              </label>
              <p className="d-note">
                {session.rankingMode === "discovery" && v2Entry
                  ? "Skips compositions used for training or calibration. The rest may still be known materials."
                  : session.rankingMode === "discovery"
                    ? "Skips compositions already in the training or benchmark data. Not appearing there does not make a material new."
                    : "Ranks every valid unique composition, including well-known ones. Invalid rows stay listed without a rank."}
              </p>
              {reviewLoading && (
                <p role="status">Checking which materials are eligible…</p>
              )}
              {session.eligibility ? (
                <>
                  <p className="d-lede">
                    <b>
                      {session.eligibility.summary.eligible_compositions}{" "}
                      eligible unique compositions
                    </b>{" "}
                    of {session.eligibility.summary.input_valid_compositions}{" "}
                    valid · Excluded rows:{" "}
                    {session.eligibility.summary.excluded_rows} · Mode:{" "}
                    {session.eligibility.mode}
                  </p>
                  <Button
                    kind="ghost"
                    onClick={() =>
                      downloadProvenance(
                        session.eligibility,
                        "anisometric_ranking_eligibility.json",
                      )
                    }
                  >
                    Export ranking eligibility JSON
                  </Button>
                  <details>
                    <summary>Exclusion details</summary>
                    <div className="d-cols">
                      <div>
                        <h3 className="d-heading">Rows by category</h3>
                        <ul className="d-list">
                          {Object.entries(
                            session.eligibility.summary.categories,
                          ).map(([kind, count]) => (
                            <li key={kind}>
                              <b>{kind.replaceAll("_", " ")}</b> · {count.rows}{" "}
                              {count.rows === 1 ? "row" : "rows"} ·{" "}
                              {count.compositions}{" "}
                              {count.compositions === 1
                                ? "composition"
                                : "compositions"}
                            </li>
                          ))}
                        </ul>
                        <p className="d-note">
                          Each row counts once. Training takes priority over
                          evaluation.
                        </p>
                      </div>
                      <div>
                        <h3 className="d-heading">
                          Reference flags can overlap
                        </h3>
                        <dl className="d-facts">
                          <div>
                            <dt>Used for training</dt>
                            <dd>
                              {session.eligibility.summary
                                .frozen_flag_rows_may_overlap?.known_training ??
                                "unavailable"}
                            </dd>
                          </div>
                          <div>
                            <dt>Previously evaluated</dt>
                            <dd>
                              {session.eligibility.summary
                                .frozen_flag_rows_may_overlap
                                ?.previously_evaluated ?? "unavailable"}
                            </dd>
                          </div>
                        </dl>
                        <p className="d-note">
                          Exports and comparisons use the same{" "}
                          {session.eligibility.summary.eligible_rows} eligible
                          rows out of {session.eligibility.summary.input_rows}{" "}
                          inputs.
                        </p>
                      </div>
                    </div>
                    <details>
                      <summary>Reviewed ranking inputs</summary>
                      <ul className="d-list d-flow">
                        {session.eligibility.rows.map((row) => (
                          <li key={row.row_index}>
                            <b>{row.original_formula}</b> · row {row.row_index}{" "}
                            · ID {row.user_id} ·{" "}
                            {row.category.replaceAll("_", " ")} ·{" "}
                            {row.eligible ? "eligible" : "excluded"}
                          </li>
                        ))}
                      </ul>
                    </details>
                  </details>
                  {!session.eligibility.summary.eligible_compositions && (
                    <Notice>
                      No eligible compositions remain. Add other formulas or
                      switch to the unrestricted research comparison.
                    </Notice>
                  )}
                </>
              ) : (
                !reviewLoading && (
                  <p className="d-note">
                    Eligibility hasn’t been checked for this list yet, so
                    ranking is off. Your predictions are unaffected.
                  </p>
                )
              )}
            </section>
          )}
          {rankable && response && historicalRun && (
            <Notice>
              Historical ranking, shown as saved. Predict the candidate pool
              again in step 2 to create a new ranking.
            </Notice>
          )}
          {rankable && response && !historicalRun && (
            <section
              className="discovery-controls"
              aria-label="Ranking configuration"
            >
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
                kind="primary"
                onClick={compare}
                disabled={
                  rangeInvalid ||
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
              <p className="d-note">
                Ranks the same eligible list with every strategy, so you can see
                how the choice changes the selection.
              </p>
            </section>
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
          {session.property === "experimental_bandgap_eV" && (
            <details className="stage-technical">
              <summary>How reliable is screening?</summary>
              {v2Entry ? (
                <ScreeningEvidence entry={entry} />
              ) : (
                <OperationalEvidence />
              )}
            </details>
          )}
        </div>
      </section>

      <section className="discover-stage" id="discover-shortlist">
        {stage(
          4,
          "Compare and shortlist candidates",
          "Pick the strategy that matches your objective and keep the most promising materials.",
        )}
        <div className="stage-body">
          {!session.comparison && (
            <p className="stage-empty">
              Rank your candidates in step 3 to compare strategies and build a
              shortlist.
            </p>
          )}
          {session.comparison && response && (
            <section
              className="strategy-comparison"
              aria-label="Shortlist results"
              tabIndex={-1}
              ref={shortlistPanel}
            >
              <p className="d-lede">
                Every strategy ranks the same{" "}
                {session.rankingMode === "research"
                  ? session.candidates?.length
                  : session.eligibility?.summary.eligible_rows}{" "}
                rows ({session.comparison.rankings[0]?.candidate_compositions}{" "}
                unique, {session.rankingMode} mode). Results on earlier lists
                don’t predict success here.
              </p>
              <details className="stage-technical">
                <summary>Ranked population fingerprint</summary>
                <code style={{ overflowWrap: "anywhere" }}>
                  {session.comparison.comparison.candidate_pool_sha256}
                </code>
              </details>
              <div className="strategy-rows">
                {session.comparison.rankings.map((result) => (
                  <div key={result.strategy}>
                    <button
                      className={
                        session.strategy === result.strategy ? "active" : ""
                      }
                      aria-pressed={session.strategy === result.strategy}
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
                      {result.selected_diversity.chemical_systems} chemical
                      systems
                    </span>
                    <span>
                      {(
                        {
                          exploratory_range_not_retrospectively_validated:
                            "Exploratory range; no retrospective validation",
                          evaluated_rule_new_pool_without_performance_guarantee:
                            "Evaluated rule; no new-pool performance guarantee",
                          descriptive_point_prioritisation_no_performance_guarantee:
                            "Descriptive prioritisation; no performance guarantee",
                          seeded_random_reference: "Reference order",
                        } as Record<string, string>
                      )[result.scientific_status] ?? result.scientific_status}
                    </span>
                  </div>
                ))}
              </div>
              <details className="comparison-pairs">
                <summary>How much the strategies overlap</summary>
                <p className="d-note">
                  The Jaccard score divides shared selections by all distinct
                  selections across the two lists.
                </p>
                <ul className="d-list d-flow">
                  {session.comparison.comparison.comparisons.map((pair) => (
                    <li key={`${pair.first}:${pair.second}`}>
                      <b>
                        {labels[pair.first]} / {labels[pair.second]}
                      </b>{" "}
                      · {pair.intersection} shared of {pair.union} · Jaccard{" "}
                      {pair.jaccard?.toFixed(3) ?? "unavailable"}
                    </li>
                  ))}
                </ul>
              </details>
              {ranked ? (
                <>
                  <SectionHeading title={labels[ranked.strategy]}>
                    <Button onClick={exportRanking}>Export ranking CSV</Button>
                  </SectionHeading>
                  {ranked.warning && (
                    <p className="d-note">
                      {isV2(ranked)
                        ? "Rankings cannot establish synthesis feasibility, likelihood of success or a superior strategy."
                        : ranked.warning}
                    </p>
                  )}
                  <p className="d-note">
                    <b>
                      Top {ranked.achieved_unique_budget} of{" "}
                      {ranked.requested_budget} selected.
                    </b>{" "}
                    {isV2(ranked)
                      ? "Scores use midpoint distance or seeded order. Intervals don’t affect rank."
                      : "The ranked value follows the strategy; the predicted value is shown separately. Classifier scores are uncalibrated, not probabilities."}{" "}
                    Score units: {ranked.score_units}.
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
                          <th>Formula</th>
                          <th>Predicted / eV</th>
                          <th>
                            {isV2(ranked)
                              ? "Interval / eV"
                              : "Ranked value / eV"}
                          </th>
                          <th>Score / {ranked.score_units}</th>
                          <th>Budget</th>
                          <th>Shortlist</th>
                        </tr>
                      </thead>
                      <tbody>
                        {ranked.rankings.map((row) => (
                          <tr
                            key={row.canonical_id}
                            className={`${row.selected ? "within-budget" : ""} ${
                              row.canonical_id === session.selected
                                ? "active"
                                : ""
                            }`}
                          >
                            <td data-label="Rank">{row.rank}</td>
                            <td data-label="Formula">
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
                              <small className="row-id">{row.user_id}</small>
                            </td>
                            <td data-label="Predicted (eV)">
                              {row.base_prediction.toFixed(3)}
                            </td>
                            <td data-label="Ranked value (eV)">
                              {"interval" in row
                                ? row.interval
                                  ? `${row.interval.lower.toFixed(2)}–${row.interval.upper.toFixed(2)}`
                                  : "—"
                                : row.prediction.toFixed(3)}
                            </td>
                            <td data-label="Score">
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
                            <td data-label="Budget">
                              {row.selected ? "Selected" : "Outside budget"}
                            </td>
                            <td data-label="Shortlist">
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
          {response && (
            <div className="inline-actions stage-actions">
              {onSaveRun && (
                <Button onClick={onSaveRun}>Save candidate run</Button>
              )}
              <Button onClick={exportBatch}>Export batch CSV</Button>
              {onExplore && (
                <Button
                  disabled={!response?.summary.valid_rows}
                  onClick={onExplore}
                >
                  Explore candidate pool
                </Button>
              )}
            </div>
          )}
          {response?.units === "K" && (
            <Notice>
              Tc has no ranking, calibrated interval or superconductivity
              detection. Each estimate assumes the material superconducts.
            </Notice>
          )}
        </div>
      </section>
    </div>
  );
}
