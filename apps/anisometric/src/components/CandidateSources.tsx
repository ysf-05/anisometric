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
      <p className="micro-copy">
        Prepared population {origin.population_id}. Canonical identity{" "}
        {origin.candidate.canonical_id}.
      </p>
      {origin.candidate.sources.map((source, i) => (
        <div key={source.source_id + ":" + i}>
          <b>
            {source.kind.replaceAll("_", " ")}
            {source.provider_id ? ` · ${source.provider_id}` : ""}
          </b>
          <p>
            Original formula: {source.original_formula}.{" "}
            {source.original_user_id != null
              ? `Original user ID: ${source.original_user_id}. `
              : ""}
            {source.seed_formula
              ? `Seed: ${source.seed_formula}; ${source.replace_element} → ${source.replacement}. `
              : ""}
          </p>
          {source.verification && (
            <p>
              {source.verification.replaceAll("_", " ")}
              {source.cif_sha256 ? ` · CIF SHA-256 ${source.cif_sha256}` : ""}
            </p>
          )}
          {source.compatibility && (
            <p>
              Passed tabulated heuristics only. Common signed state overlap:{" "}
              {source.compatibility.tabulated_common_state_overlap?.join(", ")};
              no actual oxidation states assigned or charge balance/stability
              verified. {source.compatibility.qualification}
            </p>
          )}
          {source.reference && <p>{source.reference}</p>}
          {source.retrieved_at && (
            <p>Original retrieval: {source.retrieved_at}</p>
          )}
          {source.source_url && (
            <a href={source.source_url} target="_blank" rel="noreferrer">
              Original provider record ↗
            </a>
          )}
          {source.licence && <p>{source.licence}</p>}
          <p>{source.qualification}</p>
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
      aria-label="Candidate preparation and source review"
    >
      <h2>Prepare a considered population.</h2>
      <p>
        Review sources and exclusions before inference. Database records and
        unique compositions are different counts; suggestions are hypothetical.
        Predictions remain composition-only.
      </p>
      <p>
        No matching record does not establish novelty. Stability metadata is not
        supplied here: stability remains unknown, not disproven. Computational
        evidence, if added separately, must not be labelled experimental.
      </p>
      <label>
        Candidate source
        <select
          aria-label="Candidate source"
          value={source}
          onChange={(e) => change(() => setSource(e.target.value))}
        >
          <option value="manual">My formulas / CSV</option>
          <option value="cod">Documented COD composition metadata</option>
          <option value="generate">Hypothetical same-group suggestions</option>
          <option value="cache">Verified local CIF compositions</option>
        </select>
      </label>
      <div className="candidate-parameters">
        <label>
          Include elements
          <input
            aria-label="Include candidate elements"
            value={include}
            placeholder="e.g. O"
            onChange={(e) => change(() => setInclude(e.target.value))}
          />
        </label>
        <label>
          Exclude elements
          <input
            aria-label="Exclude candidate elements"
            value={exclude}
            placeholder="e.g. Pb,Cd"
            onChange={(e) => change(() => setExclude(e.target.value))}
          />
        </label>
        <label>
          Exact chemical system
          <input
            aria-label="Exact candidate chemical system"
            value={system}
            placeholder="e.g. O,Zn; optional"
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
          Unique population limit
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
              Replace element species
              <input
                aria-label="Replace seed element"
                value={replace}
                onChange={(e) => change(() => setReplace(e.target.value))}
              />
            </label>
            <label>
              Explicit replacement elements
              <input
                aria-label="Suggestion replacement elements"
                value={targets}
                onChange={(e) => change(() => setTargets(e.target.value))}
              />
            </label>
          </div>
          <Notice>
            One whole-species substitution at fixed stoichiometry, supported
            main groups 1,2,13–17 only. Signed common-state overlap and
            tabulated electronegativity order are exploratory checks, not
            oxidation-state, charge-balance, stability or structure
            verification. No inherited accuracy/hit-rate or novelty claim.
          </Notice>
        </>
      )}
      {source === "cod" && (
        <>
          <Notice>
            Only composition constraints go to COD. No targets, predictions,
            training records or files are transmitted. Metadata alone does not
            verify an experimental material or CIF.
          </Notice>
          <label>
            <input
              type="checkbox"
              aria-label="Offline candidate sourcing"
              checked={offline}
              onChange={(e) => change(() => setOffline(e.target.checked))}
            />{" "}
            Offline metadata only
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
          <Button onClick={exportPool}>
            Export population provenance JSON
          </Button>
        )}
      </div>
      {loading && <p role="status">{loading}</p>}
      {error && <p role="alert">{error}</p>}
      {pool && (
        <div className="prepared-population">
          <p>
            <b>{pool.summary.population_size} reviewed unique compositions</b> /{" "}
            {pool.summary.unique_before_limit} before limit;{" "}
            {pool.summary.input_records} usable source records;{" "}
            {pool.summary.merged_equivalent_records} equivalent records merged;{" "}
            {pool.summary.invalid_records} invalid;{" "}
            {pool.summary.filtered_records} excluded;{" "}
            {pool.summary.truncated_compositions} truncated.
          </p>
          <p>
            Source method: {String(pool.context.method)}.{" "}
            {pool.context.metadata_rows_received != null
              ? `${pool.context.metadata_rows_received} metadata records received; ${(pool.context.rejected_metadata as unknown[])?.length ?? 0} metadata records rejected. `
              : ""}
            {pool.context.access ? `Access: ${pool.context.access}. ` : ""}
            {pool.context.retrieved_at
              ? `Original metadata retrieval: ${pool.context.retrieved_at}.`
              : ""}
          </p>
          <p className="micro-copy">
            Complete prepared population: {pool.population_id}. The standard
            launcher retains server-issued source populations across restart
            (bounded to 256); standalone/test services may expire them. Saved
            project exports retain their own provenance snapshot. Pair with
            Python prediction/ranking CSV by input user ID and canonical
            identity. A truncated population is the explicitly selected subset,
            never the whole database.
          </p>
          {Array.isArray(pool.context.rejected_suggestions) &&
            pool.context.rejected_suggestions.length > 0 && (
              <details open>
                <summary>
                  Rejected suggestion targets ·{" "}
                  {pool.context.rejected_suggestions.length}
                </summary>
                {(
                  pool.context.rejected_suggestions as {
                    replacement: string;
                    code: string;
                    qualification: string;
                  }[]
                ).map((item) => (
                  <p key={item.replacement}>
                    {item.replacement}: {item.code}. {item.qualification}
                  </p>
                ))}
              </details>
            )}
          {pool.issues.length > 0 && (
            <details>
              <summary>Invalid source rows · {pool.issues.length}</summary>
              {pool.issues.map((item) => (
                <p key={item.source_index}>
                  {item.source_index}: {item.formula} · {item.code}
                </p>
              ))}
            </details>
          )}
          {pool.candidates.length === 0 && (
            <Notice>
              No candidates remain. Adjust constraints/source or use manual
              input; no substitute population was generated.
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
