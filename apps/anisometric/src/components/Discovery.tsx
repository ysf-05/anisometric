import { useRef, useState } from "react";
import type { Dispatch, SetStateAction } from "react";
import type { DiscoverySession } from "../session";
import type { PredictionRow } from "../data/adapter";
import {
  fixtures,
  parseCandidateInput,
  samplePool,
  savedRanking,
} from "../data/adapter";
import { Button, Formula, Icon, Notice, SectionHeading } from "./ui";
import { ChemicalSpace } from "./Visuals";

export default function Discovery({
  selected,
  onSelect,
  shortlist,
  onShortlist,
  onAnalyse,
  session,
  setSession,
}: {
  session: DiscoverySession;
  setSession: Dispatch<SetStateAction<DiscoverySession>>;
  selected: string;
  onSelect: (id: string) => void;
  shortlist: string[];
  onShortlist: (id: string) => void;
  onAnalyse: (formula: string) => void;
}) {
  const { text, pool, range, budget, strategy } = session;
  const setText = (text: string) =>
    setSession((current) => ({ ...current, text }));
  const setPool = (pool: string[]) =>
    setSession((current) => ({ ...current, pool }));
  const setRange = (range: [number, number]) =>
    setSession((current) => ({ ...current, range }));
  const setBudget = (budget: number) =>
    setSession((current) => ({ ...current, budget }));
  const setStrategy = (strategy: string) =>
    setSession((current) => ({ ...current, strategy }));
  const [message, setMessage] = useState(""),
    [editor, setEditor] = useState(false),
    [sort, setSort] = useState("rank"),
    [element, setElement] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const ranking = savedRanking(strategy, budget, pool, range);
  const rows = pool
    .map((f) => fixtures.predictions[f]?.results[0])
    .filter(Boolean) as PredictionRow[];
  const detail = rows.find((r) => r.canonical_id === selected) ?? rows[0];
  const validRows =
    ranking?.rankings.filter(
      (row) => !element || row.atomic_fractions[element],
    ) ?? [];
  const tableRows = [...validRows].sort((a, b) =>
    sort === "prediction"
      ? a.prediction - b.prediction
      : sort === "formula"
        ? a.formula.localeCompare(b.formula)
        : a.rank - b.rank,
  );
  function applyPool() {
    const parsed = parseCandidateInput(text);
    if (parsed.errors.length) {
      setMessage(parsed.errors.join(" "));
      return;
    }
    const unique = [
      ...new Set(parsed.formulas.map((f) => (f === "Zn2O2" ? "ZnO" : f))),
    ];
    if (!savedRanking(strategy, budget, unique, range)) {
      setPool(unique);
      setMessage(
        "No scientific ranking has been calculated for this input. This design preview supports the fixed eight-composition example at 0.8–2.5 eV only. Your input is preserved; restore the example or wait for live inference in M8B.",
      );
      return;
    }
    setPool(unique);
    setEditor(false);
    setMessage(
      `${unique.length} unique preview compositions loaded. ${parsed.formulas.length - unique.length} equivalent or duplicate rows mapped to existing identities.`,
    );
  }
  async function upload(file?: File) {
    if (!file) return;
    if (file.size > 2_000_000) {
      setMessage("CSV exceeds the 2 MB local input limit.");
      return;
    }
    setText(await file.text());
    setEditor(true);
    setMessage(
      "CSV loaded into the editor. Review and apply; nothing was uploaded or persisted.",
    );
  }
  const labels: Record<string, string> = {
    ensemble_penalty: "Ensemble penalty",
    point: "Midpoint distance",
    classifier: "Direct classification",
  };
  return (
    <div className="discovery page-enter">
      <div className="workspace-intro">
        <div>
          <p className="eyebrow">DISCOVER / EXPERIMENTAL PRIORITISATION</p>
          <h1>
            A better question.
            <br />
            <span className="subtle">A considered shortlist.</span>
          </h1>
          <p>
            Explore how a target, a budget and a selection rule shape an
            experimental plan.
          </p>
        </div>
        <div className="inline-actions">
          <Button onClick={() => setEditor(!editor)}>
            <Icon name="list" size={16} />
            Edit candidate pool
          </Button>
          <Button onClick={() => input.current?.click()}>
            <Icon name="upload" size={16} />
            Import CSV
          </Button>
          <input
            ref={input}
            type="file"
            accept=".csv,text/csv"
            className="sr-only"
            aria-label="Import candidate CSV"
            onChange={(e) => {
              void upload(e.target.files?.[0]);
              e.currentTarget.value = "";
            }}
          />
        </div>
      </div>
      {editor && (
        <section className="pool-editor">
          <label htmlFor="candidate-pool">
            Candidate formulas or simple CSV
          </label>
          <textarea
            id="candidate-pool"
            maxLength={12000}
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={6}
          />
          <div className="inline-actions">
            <Button kind="primary" onClick={applyPool}>
              Apply saved fixture pool
            </Button>
            <Button
              onClick={() => {
                setText(samplePool.join("\n"));
                setPool([...samplePool]);
                setRange([0.8, 2.5]);
                setMessage("Restored the authored fixture scenario.");
              }}
            >
              Restore example
            </Button>
          </div>
          <p className="micro-copy">
            Local memory only. Formula lookup only; user_id columns are accepted
            but are not retained in this design preview. Full row-identifier
            handling remains in the Python service. Eight supported examples; no
            external search or generated candidates.
          </p>
        </section>
      )}
      {message && (
        <div role="status">
          <Notice compact>{message}</Notice>
        </div>
      )}
      <div className="discovery-controls">
        <div>
          <span className="control-label">PROPERTY</span>
          <strong>
            Electronic band gap <small>eV</small>
          </strong>
        </div>
        <fieldset>
          <legend>Target range / eV</legend>
          <input
            type="number"
            aria-label="Target lower bound in eV"
            min="0"
            step=".1"
            value={range[0]}
            onChange={(e) => setRange([Number(e.target.value), range[1]])}
          />
          <span>to</span>
          <input
            type="number"
            aria-label="Target upper bound in eV"
            min="0"
            step=".1"
            value={range[1]}
            onChange={(e) => setRange([range[0], Number(e.target.value)])}
          />
        </fieldset>
        <label>
          <span className="control-label">EXPERIMENTAL BUDGET</span>
          <select
            aria-label="EXPERIMENTAL BUDGET"
            value={budget}
            onChange={(e) => setBudget(Number(e.target.value))}
          >
            <option value={1}>1 composition</option>
            <option value={3}>3 compositions</option>
            <option value={5}>5 compositions</option>
          </select>
        </label>
        <label>
          <span className="control-label">SAVED RANKING STRATEGY</span>
          <select
            aria-label="SAVED RANKING STRATEGY"
            value={strategy}
            onChange={(e) => setStrategy(e.target.value)}
          >
            {Object.entries(labels).map(([key, label]) => (
              <option key={key} value={key}>
                {label}
              </option>
            ))}
          </select>
        </label>
      </div>
      {!ranking ? (
        <div className="unsupported-screen" role="status">
          <Icon name="info" />
          <div>
            <h3>This configuration has no saved preview.</h3>
            <p>
              Changing the controls does not run a scientific screen. No ranking
              is shown for unsupported inputs.
            </p>
            <Button
              onClick={() => {
                setRange([0.8, 2.5]);
                setPool([...samplePool]);
                setText(samplePool.join("\n"));
                setMessage("");
              }}
            >
              Restore example pool & range
            </Button>
          </div>
        </div>
      ) : (
        <>
          <div className="discovery-overview">
            <div>
              <span className="eyebrow">THE CANDIDATE POOL</span>
              <b>
                {ranking.candidate_compositions}
                <small> unique compositions</small>
              </b>
            </div>
            <div>
              <span className="eyebrow">FIXED SCENARIO</span>
              <b>
                {budget}
                <small>
                  {" "}
                  budget-selected ·{" "}
                  {ranking.selected_diversity.chemical_systems} systems
                </small>
              </b>
            </div>
            <p>
              Authored synthetic rankings, not live calculations.
              <br />
              Budget switches between saved scenarios.
            </p>
          </div>
          <div className="discovery-grid">
            <section className="candidate-list">
              <SectionHeading title="Candidate priorities">
                <label className="filter-label">
                  Element filter
                  <select
                    aria-label="Element filter"
                    value={element}
                    onChange={(e) => {
                      const symbol = e.target.value;
                      setElement(symbol);
                      const shown = rows.filter(
                        (row) => !symbol || row.atomic_fractions?.[symbol],
                      );
                      if (
                        !shown.some((row) => row.canonical_id === selected) &&
                        shown[0]
                      )
                        onSelect(shown[0].canonical_id!);
                    }}
                  >
                    <option value="">All elements</option>
                    {ranking.pool_diversity.elements.map((symbol) => (
                      <option key={symbol}>{symbol}</option>
                    ))}
                  </select>
                </label>
              </SectionHeading>
              <div
                className="table-scroll"
                role="region"
                tabIndex={0}
                aria-label="Candidate priorities table; scroll horizontally on smaller screens"
              >
                <table>
                  <thead>
                    <tr>
                      <th scope="col">
                        <button onClick={() => setSort("rank")}>
                          Rank {sort === "rank" ? "↓" : ""}
                        </button>
                      </th>
                      <th scope="col">
                        <button onClick={() => setSort("formula")}>
                          Composition {sort === "formula" ? "↓" : ""}
                        </button>
                      </th>
                      <th scope="col">
                        <button onClick={() => setSort("prediction")}>
                          Base / eV {sort === "prediction" ? "↓" : ""}
                        </button>
                      </th>
                      <th scope="col">SD / eV</th>
                      <th scope="col">Budget</th>
                      <th scope="col">
                        <span className="sr-only">Shortlist</span>
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {tableRows.map((row) => (
                      <tr
                        key={row.canonical_id}
                        className={`${detail?.canonical_id === row.canonical_id ? "active" : ""} ${row.selected ? "budget-selected" : ""}`}
                      >
                        <td className="mono">
                          {String(row.rank).padStart(2, "0")}
                        </td>
                        <th scope="row">
                          <button
                            className="formula-button"
                            onClick={() => onSelect(row.canonical_id)}
                            aria-label={`Inspect candidate ${row.formula}`}
                          >
                            <Formula value={row.formula} />
                          </button>
                        </th>
                        <td className="mono">
                          {row.base_prediction.toFixed(2)}
                        </td>
                        <td className="mono">{row.ensemble_sd.toFixed(2)}</td>
                        <td>
                          <span
                            className={
                              row.selected ? "selection-text" : "subtle"
                            }
                          >
                            {row.selected ? "Selected" : "Outside"}
                          </span>
                        </td>
                        <td>
                          <button
                            className="icon-button"
                            aria-label={`${shortlist.includes(row.canonical_id) ? "Remove" : "Add"} ${row.formula} ${shortlist.includes(row.canonical_id) ? "from" : "to"} shortlist`}
                            aria-pressed={shortlist.includes(row.canonical_id)}
                            onClick={() => onShortlist(row.canonical_id)}
                          >
                            <Icon
                              name={
                                shortlist.includes(row.canonical_id)
                                  ? "check"
                                  : "plus"
                              }
                              size={16}
                            />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="micro-copy mobile-table-hint">
                Scroll the table horizontally for budget and shortlist controls.
              </p>
              <p className="micro-copy">
                Click a composition or projected point to coordinate the detail
                panel. Sorting and element filtering are presentation
                operations, not a new ranking.
              </p>
            </section>
            {detail && (
              <aside className="candidate-detail" aria-live="polite">
                <p className="eyebrow">SELECTED CANDIDATE</p>
                <h2>
                  <Formula value={detail.original_formula!} />
                </h2>
                <p className="subtle">{detail.chemical_system}</p>
                <div className="detail-number">
                  {detail.point!.base.toFixed(2)} <small>eV</small>
                </div>
                <p>Illustrative conventional point</p>
                <dl className="compact-facts">
                  <div>
                    <dt>Ensemble SD</dt>
                    <dd>{detail.uncertainty!.ensemble_sd?.toFixed(2)} eV</dd>
                  </div>
                  <div>
                    <dt>Strict analogue</dt>
                    <dd>
                      {detail.analogue?.eligible_count
                        ? "Available in fixture"
                        : "No anchor in fixture"}
                    </dd>
                  </div>
                </dl>
                <Button
                  kind="primary"
                  onClick={() => onAnalyse(detail.original_formula!)}
                >
                  Inspect material
                </Button>
                <p className="micro-copy">
                  No measured values, synthesis assessment or experimental
                  success probability.
                </p>
              </aside>
            )}
          </div>
          <section className="space-section">
            <SectionHeading
              title="The same candidates. Another perspective."
              eyebrow="CHEMICAL SPACE"
            />
            <ChemicalSpace
              rows={rows}
              selected={detail?.canonical_id ?? selected}
              onSelect={onSelect}
              shortlist={shortlist}
              filter={element || null}
            />
          </section>
          <section className="strategy-comparison">
            <SectionHeading
              title="Selection is a choice of objective"
              eyebrow="COMPARE SAVED STRATEGIES"
            />
            <div className="strategy-rows">
              {Object.entries(labels).map(([key, label]) => {
                const list = savedRanking(
                  key,
                  budget,
                  pool,
                  range,
                )!.rankings.filter((r) => r.selected);
                return (
                  <div key={key}>
                    <button
                      className={strategy === key ? "active" : ""}
                      onClick={() => setStrategy(key)}
                    >
                      {label}
                    </button>
                    <div>
                      {list.map((r) => (
                        <button
                          key={r.canonical_id}
                          onClick={() => onSelect(r.canonical_id)}
                        >
                          <Formula value={r.formula} />
                        </button>
                      ))}
                    </div>
                    <span className="mono">
                      {
                        list.filter((r) =>
                          ranking.rankings.some(
                            (x) =>
                              x.selected && x.canonical_id === r.canonical_id,
                          ),
                        ).length
                      }
                      /{budget} shared
                    </span>
                  </div>
                );
              })}
            </div>
            <p className="micro-copy">
              Overlap with the active saved list; invented candidate orders. The
              validated ensemble penalty is |base − midpoint| + 2 × SD, but it
              is not calculated here. Classifier scores are not calibrated
              success probabilities.
            </p>
          </section>
        </>
      )}
    </div>
  );
}
