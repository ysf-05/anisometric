import { useEffect, useRef, useState } from "react";
import type { Dispatch, SetStateAction } from "react";
import type { SourceRecipe } from "../data/projects";
import { Button, Notice } from "./ui";
import { RequestGate, failureText, live } from "../data/live";
import { discovery, downloadProvenance } from "../data/discovery";
import type {
  Population,
  Constraints,
  CandidateOrigin,
} from "../data/discovery";
import "./candidate-sources.css";

export function CandidateProvenance({ origin }: { origin?: CandidateOrigin }) {
  if (!origin) return null;
  return (
    <details className="candidate-provenance">
      <summary>
        Candidate origin · {origin.candidate.sources.length} source associations
      </summary>
      <dl className="d-facts">
        <div>
          <dt>Population</dt>
          <dd className="mono">{origin.population_id}</dd>
        </div>
        <div>
          <dt>Composition</dt>
          <dd className="mono">{origin.candidate.canonical_id}</dd>
        </div>
      </dl>
      {origin.candidate.sources.map((source, i) => (
        <div key={source.source_id + ":" + i}>
          <h4 className="d-heading">
            {source.kind.replaceAll("_", " ")}
            {source.provider_id ? ` · ${source.provider_id}` : ""}
          </h4>
          <dl className="d-facts">
            <div>
              <dt>Original formula</dt>
              <dd>{source.original_formula}</dd>
            </div>
            {source.original_user_id != null && (
              <div>
                <dt>User ID</dt>
                <dd>{source.original_user_id}</dd>
              </div>
            )}
            {source.seed_formula && (
              <div>
                <dt>Seed</dt>
                <dd>
                  {source.seed_formula} · {source.replace_element} →{" "}
                  {source.replacement}
                </dd>
              </div>
            )}
            {source.verification && (
              <div>
                <dt>Verification</dt>
                <dd>{source.verification.replaceAll("_", " ")}</dd>
              </div>
            )}
            {source.cif_sha256 && (
              <div>
                <dt>CIF SHA-256</dt>
                <dd className="mono">{source.cif_sha256}</dd>
              </div>
            )}
            {source.reference && (
              <div>
                <dt>Reference</dt>
                <dd>{source.reference}</dd>
              </div>
            )}
            {source.retrieved_at && (
              <div>
                <dt>Retrieved</dt>
                <dd>{source.retrieved_at}</dd>
              </div>
            )}
            {source.licence && (
              <div>
                <dt>Licence</dt>
                <dd>{source.licence}</dd>
              </div>
            )}
          </dl>
          {source.compatibility && (
            <ul className="d-list limits">
              <li>
                Shared tabulated states:{" "}
                {source.compatibility.tabulated_common_state_overlap?.join(
                  ", ",
                ) || "none"}
                . No oxidation states assigned.
              </li>
              <li>
                Charge balance and stability remain unverified.{" "}
                {source.compatibility.qualification}
              </li>
            </ul>
          )}
          {source.source_url && (
            <a href={source.source_url} target="_blank" rel="noreferrer">
              Original provider record ↗
            </a>
          )}
          <p className="d-note">{source.qualification}</p>
        </div>
      ))}
    </details>
  );
}
export default function CandidateSources({
  recipe,
  setRecipe,
  pool,
  text,
  format,
  onPool,
  onInvalidate,
}: {
  recipe: SourceRecipe;
  setRecipe: Dispatch<SetStateAction<SourceRecipe>>;
  pool: Population | null;
  text: string;
  format: "csv" | "formulas";
  onPool: (value: Population) => void;
  onInvalidate: () => void;
}) {
  const {
    source,
    include,
    exclude,
    system,
    minimum,
    maximum,
    limit,
    seed,
    replace,
    targets,
    offline,
  } = recipe;
  const setField = <K extends keyof SourceRecipe>(
    key: K,
    value: SourceRecipe[K],
  ) => setRecipe((current) => ({ ...current, [key]: value }));
  const setSource = (v: string) => setField("source", v),
    setInclude = (v: string) => setField("include", v),
    setExclude = (v: string) => setField("exclude", v),
    setSystem = (v: string) => setField("system", v),
    setMinimum = (v: number) => setField("minimum", v),
    setMaximum = (v: number) => setField("maximum", v),
    setLimit = (v: number) => setField("limit", v),
    setSeed = (v: string) => setField("seed", v),
    setReplace = (v: string) => setField("replace", v),
    setTargets = (v: string) => setField("targets", v),
    setOffline = (v: boolean) => setField("offline", v);
  const [loading, setLoading] = useState(""),
    [error, setError] = useState("");
  const gate = useRef(new RequestGate()),
    exports = useRef(new RequestGate());
  useEffect(
    () => () => {
      gate.current.invalidate();
      exports.current.invalidate();
    },
    [],
  );
  // Parent textarea/property changes cannot leave an obsolete in-flight population.
  useEffect(() => {
    gate.current.invalidate();
    exports.current.invalidate();
    setLoading("");
    setError("");
  }, [text, format]);
  const symbols = (value: string) => value.split(/[\s,]+/).filter(Boolean);
  function change(action: () => void) {
    gate.current.invalidate();
    exports.current.invalidate();
    setLoading("");
    setError("");
    onInvalidate();
    action();
  }
  function prepare(refresh = false) {
    const query: Constraints = {
      include: symbols(include),
      exclude: symbols(exclude),
      exact_system: symbols(system),
      min_elements: minimum,
      max_elements: maximum,
    };
    setLoading(
      source === "cod"
        ? "Counting and retrieving bounded COD metadata; conservative pacing can take several seconds…"
        : "Preparing and validating the complete candidate population in Python…",
    );
    setError("");
    onInvalidate();
    void gate.current.run(
      async (signal) => {
        if (source === "generate")
          return discovery.generate(
            seed,
            replace,
            symbols(targets),
            query,
            limit,
            signal,
          );
        if (source === "cod")
          return discovery.documented(query, limit, offline, refresh, signal);
        if (source === "cache") return discovery.cached(query, limit, signal);
        const candidates =
          format === "csv"
            ? await live.parseCsv(text, signal)
            : text
                .split(/\r?\n/)
                .filter((line) => line.trim())
                .map((formula, i) => ({ formula, user_id: String(i) }));
        return discovery.manual(candidates, query, limit, signal);
      },
      (value) => {
        setLoading("");
        onPool(value);
      },
      (reason) => {
        setError(failureText(reason));
        setLoading("");
      },
    );
  }
  function remove(id: string) {
    if (!pool) return;
    const keep = pool.candidates
      .filter((row) => row.user_id !== id)
      .map((row) => row.user_id!);
    setLoading("Validating the revised complete population…");
    setError("");
    onInvalidate();
    void gate.current.run(
      (signal) => discovery.review(pool, keep, signal),
      (value) => {
        setLoading("");
        onPool(value);
      },
      (reason) => {
        setLoading("");
        setError(failureText(reason));
      },
    );
  }
  function exportPool() {
    if (!pool) return;
    setError("");
    void exports.current.run(
      (signal) => discovery.export(pool.population_id, signal),
      (value) => downloadProvenance(value),
      (reason) => setError(failureText(reason)),
    );
  }
  return (
    <section
      className="candidate-sources"
      spellCheck={false}
      aria-label="Candidate preparation and source review"
    >
      <div className="d-cols candidate-sources-intro">
        <div>
          <label className="candidate-source-select">
            Candidate source
            <select
              aria-label="Candidate source"
              value={source}
              onChange={(e) => change(() => setSource(e.target.value))}
            >
              <option value="manual">My formulas / CSV</option>
              <option value="cod">Documented COD compositions</option>
              <option value="generate">
                Hypothetical same-group suggestions
              </option>
              <option value="cache">Verified CIF compositions</option>
            </select>
          </label>
        </div>
        <div>
          <p className="d-lede">Filter by element, then prepare the list.</p>
          <p className="d-note">
            COD lists documented compositions. Suggestions are hypothetical.
            Missing records alone cannot establish novelty or stability.
          </p>
        </div>
      </div>
      <div className="candidate-parameters">
        <label>
          Include elements
          <input
            aria-label="Include candidate elements"
            value={include}
            placeholder="e.g. O…"
            onChange={(e) => change(() => setInclude(e.target.value))}
          />
        </label>
        <label>
          Exclude elements
          <input
            aria-label="Exclude candidate elements"
            value={exclude}
            placeholder="e.g. Pb, Cd…"
            onChange={(e) => change(() => setExclude(e.target.value))}
          />
        </label>
        <label>
          Exact chemical system
          <input
            aria-label="Exact candidate chemical system"
            value={system}
            placeholder="Optional, e.g. O, Zn…"
            onChange={(e) => change(() => setSystem(e.target.value))}
          />
        </label>
        <label>
          Minimum elements
          <input
            type="number"
            min="1"
            max="6"
            aria-label="Minimum candidate elements"
            value={minimum}
            onChange={(e) => change(() => setMinimum(Number(e.target.value)))}
          />
        </label>
        <label>
          Maximum elements
          <input
            type="number"
            min="1"
            max="6"
            aria-label="Maximum candidate elements"
            value={maximum}
            onChange={(e) => change(() => setMaximum(Number(e.target.value)))}
          />
        </label>
        <label>
          Maximum compositions
          <input
            type="number"
            min="1"
            max="128"
            aria-label="Unique candidate limit"
            value={limit}
            onChange={(e) => change(() => setLimit(Number(e.target.value)))}
          />
        </label>
      </div>
      {source === "generate" && (
        <>
          <div className="candidate-parameters">
            <label>
              Seed formula
              <input
                aria-label="Suggestion seed formula"
                value={seed}
                onChange={(e) => change(() => setSeed(e.target.value))}
              />
            </label>
            <label>
              Element to replace
              <input
                aria-label="Replace seed element"
                value={replace}
                onChange={(e) => change(() => setReplace(e.target.value))}
              />
            </label>
            <label>
              Replacement elements
              <input
                aria-label="Suggestion replacement elements"
                value={targets}
                onChange={(e) => change(() => setTargets(e.target.value))}
              />
            </label>
          </div>
          <ul className="d-list limits d-flow">
            <li>
              One whole-element swap at fixed stoichiometry, within main groups
              1, 2 and 13–17.
            </li>
            <li>
              Common-state and electronegativity checks are exploratory, not
              proof of charge balance, stability or structure.
            </li>
            <li>Suggestions inherit no accuracy or novelty claim.</li>
          </ul>
        </>
      )}
      {source === "cod" && (
        <>
          <ul className="d-list limits d-flow">
            <li>
              Only your element filters go to COD. No targets, predictions or
              files are sent.
            </li>
            <li>Metadata alone doesn’t verify a material or its CIF.</li>
          </ul>
          <label className="candidate-offline">
            <input
              type="checkbox"
              aria-label={
                import.meta.env.VITE_HOSTED
                  ? "Use cached COD metadata only"
                  : "Offline candidate sourcing"
              }
              checked={offline}
              onChange={(e) => change(() => setOffline(e.target.checked))}
            />{" "}
            {import.meta.env.VITE_HOSTED
              ? "Use cached COD metadata only"
              : "Offline metadata only"}
          </label>
        </>
      )}
      <div className="inline-actions">
        <Button onClick={() => prepare()} disabled={!!loading}>
          Prepare candidate population
        </Button>
        {source === "cod" && !offline && (
          <Button onClick={() => prepare(true)} disabled={!!loading}>
            Refresh candidate metadata
          </Button>
        )}
        {pool && (
          <Button kind="ghost" onClick={exportPool}>
            Export population provenance JSON
          </Button>
        )}
      </div>
      {loading && <p role="status">{loading}</p>}
      {error && <p role="alert">{error}</p>}
      {pool && (
        <div className="prepared-population">
          <p className="d-lede">
            <b>{pool.summary.population_size} reviewed unique compositions</b>{" "}
            of {pool.summary.unique_before_limit} before the limit.
          </p>
          <dl className="d-facts">
            <div>
              <dt>Source records</dt>
              <dd>
                {pool.summary.input_records} usable ·{" "}
                {pool.summary.merged_equivalent_records} merged ·{" "}
                {pool.summary.invalid_records} invalid ·{" "}
                {pool.summary.filtered_records} excluded ·{" "}
                {pool.summary.truncated_compositions} truncated
              </dd>
            </div>
            <div>
              <dt>Method</dt>
              <dd>
                {String(pool.context.method)}
                {pool.context.metadata_rows_received != null
                  ? ` · ${pool.context.metadata_rows_received} metadata records received, ${(pool.context.rejected_metadata as unknown[])?.length ?? 0} rejected`
                  : ""}
                {pool.context.access ? ` · ${pool.context.access}` : ""}
              </dd>
            </div>
            {!!pool.context.retrieved_at && (
              <div>
                <dt>Retrieved</dt>
                <dd>{String(pool.context.retrieved_at)}</dd>
              </div>
            )}
            <div>
              <dt>List ID</dt>
              <dd className="mono">{pool.population_id}</dd>
            </div>
          </dl>
          <p className="d-note">
            A truncated list is the subset you selected, never the whole
            database. Save a project to keep its provenance.
          </p>
          {Array.isArray(pool.context.rejected_suggestions) &&
            pool.context.rejected_suggestions.length > 0 && (
              <details open>
                <summary>
                  Rejected suggestion targets ·{" "}
                  {pool.context.rejected_suggestions.length}
                </summary>
                <ul className="d-list limits">
                  {(
                    pool.context.rejected_suggestions as {
                      replacement: string;
                      code: string;
                      qualification: string;
                    }[]
                  ).map((item) => (
                    <li key={item.replacement}>
                      <b>{item.replacement}</b> · {item.code}.{" "}
                      {item.qualification}
                    </li>
                  ))}
                </ul>
              </details>
            )}
          {pool.issues.length > 0 && (
            <details>
              <summary>Invalid source rows · {pool.issues.length}</summary>
              <ul className="d-list limits">
                {pool.issues.map((item) => (
                  <li key={item.source_index}>
                    <b>Row {item.source_index}</b> · {item.formula} ·{" "}
                    {item.code}
                  </li>
                ))}
              </ul>
            </details>
          )}
          {pool.candidates.length === 0 && (
            <Notice>
              No candidates remain. Loosen the filters, change the source or
              enter formulas yourself.
            </Notice>
          )}
          <div className="table-scroll">
            <table aria-label="Reviewed candidate population">
              <thead>
                <tr>
                  <th>Input ID / formula</th>
                  <th>Identity / provenance</th>
                  <th>Review</th>
                </tr>
              </thead>
              <tbody>
                {pool.candidates.map((candidate) => (
                  <tr key={candidate.user_id!}>
                    <td>
                      {candidate.user_id}
                      <p>{candidate.formula}</p>
                    </td>
                    <td>
                      {candidate.canonical_id}
                      <CandidateProvenance
                        origin={{
                          population_id: pool.population_id,
                          candidate,
                        }}
                      />
                    </td>
                    <td>
                      <Button
                        disabled={!!loading}
                        onClick={() => remove(candidate.user_id!)}
                      >
                        Remove {candidate.formula}
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}
