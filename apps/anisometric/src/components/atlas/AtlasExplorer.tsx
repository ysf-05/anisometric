/** Search 56,750 calculated compounds by the properties you need, then open or screen the matches. */
import { useDeferredValue, useEffect, useMemo, useRef, useState } from "react";
import {
  activeRanges,
  atlasCsv,
  axes,
  axis,
  loadAtlas,
  recipes,
  search,
  sortRows,
} from "../../data/atlas";
import { defaultAtlas } from "../../data/atlasMemory";
import type { AtlasMemory } from "../../data/atlasMemory";
import type { Atlas, AxisId, Query, Range } from "../../data/atlas";
import { downloadCsv, failureText } from "../../data/live";
import { periodicRows } from "../research/periodic";
import InfoTip from "../InfoTip";
import { Button, Formula, Icon } from "../ui";
import type { Theme } from "../../brand";
import PropertyMap from "./PropertyMap";
import "./atlas.css";

const PAGE = 25;

function RangeField({
  id,
  value,
  onChange,
}: {
  id: AxisId;
  value: Range | undefined;
  onChange: (r: Range) => void;
}) {
  const spec = axis(id);
  const field = (side: "min" | "max") => (
    <input
      type="number"
      step="any"
      inputMode="decimal"
      aria-label={`${side === "min" ? "Lowest" : "Highest"} ${spec.label} in ${spec.units}`}
      placeholder={side === "min" ? "from" : "to"}
      value={value?.[side] ?? ""}
      onChange={(e) => {
        const n = e.target.value === "" ? undefined : Number(e.target.value);
        onChange({
          ...value,
          [side]: n !== undefined && Number.isFinite(n) ? n : undefined,
        });
      }}
    />
  );
  return (
    <div className="range-field">
      <span>
        {spec.short}
        <InfoTip label={spec.label}>
          {spec.label}. {spec.meaning}
        </InfoTip>
      </span>
      <div>
        {field("min")}
        {field("max")}
        <small>{spec.units}</small>
      </div>
    </div>
  );
}

function ElementPicker({
  query,
  change,
}: {
  query: Query;
  change: (q: Query) => void;
}) {
  const state = (s: string) =>
    query.include.includes(s)
      ? "include"
      : query.exclude.includes(s)
        ? "exclude"
        : "any";
  const cycle = (s: string) => {
    const now = state(s);
    change({
      ...query,
      include:
        now === "any"
          ? [...query.include, s]
          : query.include.filter((e) => e !== s),
      exclude:
        now === "include"
          ? [...query.exclude, s]
          : query.exclude.filter((e) => e !== s),
    });
  };
  return (
    <div className="element-picker">
      <p>
        Select once to <b>require</b> an element, again to <b>exclude</b> it.
      </p>
      <div
        className="element-grid"
        role="group"
        aria-label="Elements to require or exclude"
      >
        {periodicRows.flatMap((row, r) =>
          row.map((s, c) =>
            s ? (
              <button
                key={s}
                type="button"
                className={state(s)}
                style={{ gridColumn: c + 1, gridRow: r + 1 }}
                aria-label={`${s}: ${state(s) === "any" ? "no preference" : state(s) === "include" ? "required" : "excluded"}`}
                onClick={() => cycle(s)}
              >
                {s}
              </button>
            ) : null,
          ),
        )}
      </div>
    </div>
  );
}

const show = (data: Atlas, id: AxisId, row: number) => {
  const v = data.values[id][row];
  return Number.isNaN(v) ? "–" : v.toFixed(axis(id).digits).replace("-", "−");
};

export default function AtlasExplorer({
  memory,
  setMemory,
  theme,
  onInvestigate,
  onScreen,
}: {
  memory: AtlasMemory;
  setMemory: (update: (m: AtlasMemory) => AtlasMemory) => void;
  theme: Theme;
  onInvestigate: (formula: string) => void;
  onScreen: (formulas: string[]) => void;
}) {
  const [data, setData] = useState<Atlas | null>(null),
    [error, setError] = useState(""),
    [attempt, setAttempt] = useState(0),
    [page, setPage] = useState(0),
    [lookup, setLookup] = useState("");
  const tableTop = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let live = true;
    setError("");
    loadAtlas().then(
      (value) => live && setData(value),
      (reason) => live && setError(failureText(reason)),
    );
    return () => {
      live = false;
    };
  }, [attempt]);
  const { query, x, y, sort, descending } = memory;
  const settled = useDeferredValue(query);
  const matches = useMemo(
    () => (data ? search(data, settled) : new Uint32Array()),
    [data, settled],
  );
  const ordered = useMemo(
    () => (data ? sortRows(data, matches, sort, descending) : matches),
    [data, matches, sort, descending],
  );
  useEffect(() => setPage(0), [settled, sort, descending]);
  const selected = useMemo(() => {
    if (!data || !memory.selected) return null;
    const i = data.formula.indexOf(memory.selected);
    return i < 0 ? null : i;
  }, [data, memory.selected]);
  const change = (q: Query) =>
    setMemory((m) => ({ ...m, query: q, recipe: null }));
  const setRange = (id: AxisId, r: Range) =>
    change({ ...query, ranges: { ...query.ranges, [id]: r } });
  const ranges = activeRanges(query);
  const conditions =
    ranges.length +
    query.include.length +
    query.exclude.length +
    (query.maxElements < 8 ? 1 : 0);
  const visible = ordered.slice(page * PAGE, (page + 1) * PAGE);
  const recipe = recipes.find((r) => r.id === memory.recipe);
  const pages = Math.max(1, Math.ceil(ordered.length / PAGE));
  const columns: AxisId[] = [
    ...new Set<AxisId>([x, y, "gap", "stability", "hardness"]),
  ];
  function find(event: React.FormEvent) {
    event.preventDefault();
    const text = lookup.trim();
    if (text) onInvestigate(text);
  }
  if (error)
    return (
      <div className="atlas-status" role="alert">
        <p>{error}</p>
        <Button onClick={() => setAttempt((n) => n + 1)}>Try again</Button>
      </div>
    );
  return (
    <div className="atlas-explorer">
      <div className="recipes" role="group" aria-label="Example searches">
        {recipes.map((r) => (
          <button
            key={r.id}
            type="button"
            aria-pressed={memory.recipe === r.id}
            onClick={() =>
              setMemory((m) => ({
                ...m,
                recipe: r.id,
                query: structuredClone(r.query),
                x: r.x,
                y: r.y,
                sort: r.sort,
                descending: r.descending,
                selected: null,
              }))
            }
          >
            <b>{r.title}</b>
          </button>
        ))}
        {conditions > 0 && (
          <button
            type="button"
            className="clear"
            onClick={() => setMemory(() => defaultAtlas())}
          >
            Clear all
          </button>
        )}
      </div>
      {recipe && <p className="recipe-why">{recipe.why}</p>}
      <div className="atlas-layout">
        <aside className="atlas-filters" aria-label="Search conditions">
          <h2>What do you need?</h2>
          {(
            ["gap", "stability", "hardness", "bulk", "enthalpy"] as AxisId[]
          ).map((id) => (
            <RangeField
              key={id}
              id={id}
              value={query.ranges[id]}
              onChange={(r) => setRange(id, r)}
            />
          ))}
          <details>
            <summary>More properties</summary>
            {(
              [
                "youngs",
                "shear",
                "formation",
                "pbe_gap",
                "magnetisation",
              ] as AxisId[]
            ).map((id) => (
              <RangeField
                key={id}
                id={id}
                value={query.ranges[id]}
                onChange={(r) => setRange(id, r)}
              />
            ))}
          </details>
          <label className="range-field">
            <span>Most elements allowed</span>
            <select
              value={query.maxElements}
              onChange={(e) =>
                change({ ...query, maxElements: Number(e.target.value) })
              }
            >
              {[2, 3, 4, 5, 8].map((n) => (
                <option key={n} value={n}>
                  {n === 8 ? "Any number" : n}
                </option>
              ))}
            </select>
          </label>
          <details className="element-fold">
            <summary>
              Elements
              {query.include.length + query.exclude.length > 0 && (
                <small>
                  {query.include.length > 0 &&
                    ` with ${query.include.slice(0, 3).join(", ")}${query.include.length > 3 ? "…" : ""}`}
                  {query.exclude.length > 0 &&
                    ` without ${query.exclude.slice(0, 3).join(", ")}${query.exclude.length > 3 ? ` +${query.exclude.length - 3}` : ""}`}
                </small>
              )}
            </summary>
            <ElementPicker query={query} change={change} />
          </details>
        </aside>
        <div className="atlas-stage">
          <div className="axis-choice">
            <p aria-live="polite">
              {data ? (
                <>
                  <b>{matches.length.toLocaleString("en")}</b>{" "}
                  {matches.length === 1 ? "compound" : "compounds"}
                  {conditions > 0 ? " match" : ""}
                </>
              ) : (
                "Loading 56,750 compounds…"
              )}
            </p>
            <label>
              Across
              <select
                value={x}
                onChange={(e) =>
                  setMemory((m) => ({ ...m, x: e.target.value as AxisId }))
                }
              >
                {axes.map((a) => (
                  <option key={a.id} value={a.id} disabled={a.id === y}>
                    {a.label}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Up
              <select
                value={y}
                onChange={(e) =>
                  setMemory((m) => ({ ...m, y: e.target.value as AxisId }))
                }
              >
                {axes.map((a) => (
                  <option key={a.id} value={a.id} disabled={a.id === x}>
                    {a.label}
                  </option>
                ))}
              </select>
            </label>
          </div>
          {data ? (
            <PropertyMap
              data={data}
              matches={matches}
              x={x}
              y={y}
              theme={theme}
              selected={selected}
              band={{ x: query.ranges[x], y: query.ranges[y] }}
              onSelect={(row) =>
                setMemory((m) => ({ ...m, selected: data.formula[row] }))
              }
            />
          ) : (
            <div
              className="map-loading"
              role="status"
              aria-label="Loading the property map"
            />
          )}
          {data && selected !== null && (
            <div className="selected-strip">
              <b>
                <Formula value={data.formula[selected]} />
              </b>
              <dl>
                {(
                  [
                    "gap",
                    "stability",
                    "bulk",
                    "hardness",
                    "enthalpy",
                  ] as AxisId[]
                ).map((id) => (
                  <div key={id}>
                    <dt>{axis(id).short}</dt>
                    <dd>
                      {show(data, id, selected)} <small>{axis(id).units}</small>
                    </dd>
                  </div>
                ))}
              </dl>
              <Button
                kind="primary"
                onClick={() => onInvestigate(data.formula[selected])}
              >
                Investigate
              </Button>
              <button
                type="button"
                className="icon-button"
                aria-label="Close"
                onClick={() => setMemory((m) => ({ ...m, selected: null }))}
              >
                <Icon name="close" size={16} />
              </button>
            </div>
          )}
        </div>
      </div>
      {data && (
        <section className="atlas-results" aria-label="Matching compounds">
          <div className="results-head" ref={tableTop}>
            <h2>{conditions ? "Matches" : "All compounds"}</h2>
            <form onSubmit={find}>
              <input
                value={lookup}
                onChange={(e) => setLookup(e.target.value)}
                aria-label="Open any formula"
                placeholder="Open any formula"
                autoCapitalize="off"
                spellCheck={false}
              />
              <Button
                onClick={() => lookup.trim() && onInvestigate(lookup.trim())}
              >
                Open
              </Button>
            </form>
            <Button
              disabled={!matches.length}
              onClick={() =>
                downloadCsv(atlasCsv(data, ordered), "anisometric_atlas.csv")
              }
            >
              <Icon name="download" size={16} /> Download
              {matches.length > 2000 ? " first 2,000" : ""}
            </Button>
            <Button
              disabled={!matches.length}
              onClick={() =>
                onScreen(
                  Array.from(ordered.slice(0, 40), (i) => data.formula[i]),
                )
              }
            >
              Screen top {Math.min(40, matches.length) || ""} in Discover
            </Button>
          </div>
          {matches.length === 0 ? (
            <div className="no-matches">
              <p>
                Nothing on record meets every condition. Widen the range on{" "}
                {ranges.length
                  ? axis(ranges[0][0]).label.toLowerCase()
                  : "one property"}
                , or allow more elements.
              </p>
              <Button onClick={() => setMemory(() => defaultAtlas())}>
                Clear all
              </Button>
            </div>
          ) : (
            <>
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th scope="col">Compound</th>
                      {columns.map((id) => (
                        <th
                          key={id}
                          scope="col"
                          aria-sort={
                            sort === id
                              ? descending
                                ? "descending"
                                : "ascending"
                              : "none"
                          }
                        >
                          <button
                            type="button"
                            onClick={() =>
                              setMemory((m) => ({
                                ...m,
                                sort: id,
                                descending:
                                  m.sort === id
                                    ? !m.descending
                                    : id !== "stability" && id !== "enthalpy",
                              }))
                            }
                          >
                            {axis(id).short}
                            <small>
                              {axis(id).units}
                              {sort === id ? (descending ? " ↓" : " ↑") : ""}
                            </small>
                          </button>
                        </th>
                      ))}
                      <th
                        scope="col"
                        aria-sort={
                          sort === "studied"
                            ? descending
                              ? "descending"
                              : "ascending"
                            : "none"
                        }
                      >
                        <button
                          type="button"
                          onClick={() =>
                            setMemory((m) => ({
                              ...m,
                              sort: "studied",
                              descending:
                                m.sort === "studied" ? !m.descending : true,
                            }))
                          }
                        >
                          Structures
                          <small>
                            on record
                            {sort === "studied"
                              ? descending
                                ? " ↓"
                                : " ↑"
                              : ""}
                          </small>
                        </button>
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {Array.from(visible, (row) => (
                      <tr key={row} aria-selected={selected === row}>
                        <th scope="row">
                          <button
                            type="button"
                            onClick={() => onInvestigate(data.formula[row])}
                          >
                            <Formula value={data.formula[row]} />
                          </button>
                        </th>
                        {columns.map((id) => (
                          <td key={id}>
                            {show(data, id, row)}
                            {id === "gap" && data.measuredGap[row] === 1 && (
                              <small className="measured-mark">measured</small>
                            )}
                          </td>
                        ))}
                        <td>{data.studied[row] ?? "–"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="pager">
                <Button
                  disabled={page === 0}
                  onClick={() => setPage((p) => p - 1)}
                >
                  Previous
                </Button>
                <span>
                  Page {(page + 1).toLocaleString("en")} of{" "}
                  {pages.toLocaleString("en")}
                </span>
                <Button
                  disabled={page + 1 >= pages}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                </Button>
              </div>
            </>
          )}
          <p className="profile-source">
            Band gaps marked “measured” come from experiments. Other band gaps
            and all formation enthalpies are model estimates on the measured
            scale. Energy above hull, magnetic moment and the PBE gap are
            calculated. Stiffness is calculated where a calculation exists and
            estimated elsewhere. Calculated values:{" "}
            {data.provenance.attribution}.
          </p>
        </section>
      )}
    </div>
  );
}
