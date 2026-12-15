/**
 * Chemical analogues and structures. Relationships are the Version 2 service's
 * descriptive strict substitutions (training compositions differing by one
 * same-group element at equal proportions). Each related composition is
 * predicted live; any can be opened with an independently sourced crystal
 * structure. Structures are display references, never model inputs, and a
 * substitution does not imply a shared structure.
 */
import { Component, Suspense, lazy, useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import { Formula } from "../ui";
import { RequestGate, failureText, friendlyError, live } from "../../data/live";
import type { PredictionResponseV2, PredictionRowV2 } from "../../data/adapter";
import { useStructureLookup } from "../../data/structureLookup";
import { BG, procedures, research } from "../../data/research";
import evidence from "../../data/evidence.json" with { type: "json" };
import { useInView } from "./useInView";
import type { Accent, Theme } from "../../brand";

const CuratedCrystal = lazy(() => import("../CuratedCrystal"));
class Boundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? (
      <p className="rnote">
        The structure viewer could not load; predictions are unaffected.
      </p>
    ) : (
      this.props.children
    );
  }
}

type Node = { id: string; formula: string; swap: string; selected: boolean };
const EXAMPLES = ["GaN", "ZnSe", "MgO", "CdTe", "SrTiO3"];

export default function AnalogueLab({
  theme,
  accent,
  offline,
  onOffline,
}: {
  offline: boolean;
  onOffline: (next: boolean) => void;
  theme: Theme;
  accent: Accent;
}) {
  const [formula, setFormula] = useState("GaN");
  const [draft, setDraft] = useState("GaN");
  const [nodes, setNodes] = useState<Node[]>([]);
  const [predictions, setPredictions] = useState<PredictionResponseV2 | null>(
    null,
  );
  const [retry, setRetry] = useState(0);
  const [chosen, setChosen] = useState(0);
  const [status, setStatus] = useState<"loading" | "ready" | "error">(
    "loading",
  );
  const [error, setError] = useState("");
  const gate = useRef(new RequestGate());
  const { start, cancel, state: lookupState } = useStructureLookup();
  const [view, visible] = useInView<HTMLDivElement>();
  function chooseFormula(value: string) {
    setDraft(value);
    setChosen(0);
    if (value === formula && status !== "error") return;
    setNodes([]);
    setPredictions(null);
    setStatus("loading");
    setError("");
    if (value === formula) setRetry((n) => n + 1);
    else setFormula(value);
  }
  useEffect(() => {
    if (!visible) return;
    const active = gate.current;
    void active.run(
      async (signal) => {
        const network = await live.network(
          { property_id: BG, candidates: [{ formula, user_id: "query" }] },
          signal,
        );
        const row = network.results[0];
        if (row.error)
          throw new Error(
            `${friendlyError(row.error.code, row.error.message)} (${row.error.code})`,
          );
        const graph = row.network;
        const related: Node[] = (graph?.edges ?? [])
          .slice(0, 10)
          .map((edge) => ({
            id: edge.target,
            formula:
              graph!.nodes.find((n) => n.id === edge.target)?.formula ??
              edge.target,
            swap: `${edge.replaced_element} → ${edge.replacement_element}`,
            selected: edge.selected,
          }));
        const all = [
          { id: row.canonical_id!, formula, swap: "query", selected: false },
          ...related,
        ];
        const response = (await live.predict(
          {
            property_id: BG,
            candidates: all.map((n, i) => ({
              formula: n.formula,
              user_id: String(i),
            })),
            requested_outputs: ["base", "intervals", "support"],
          },
          signal,
        )) as PredictionResponseV2;
        return { all, response };
      },
      ({ all, response }) => {
        setNodes(all);
        setPredictions(response);
        setChosen(0);
        setStatus("ready");
      },
      (e) => {
        setStatus("error");
        setError(
          e instanceof Error && !("code" in e) ? e.message : failureText(e),
        );
      },
    );
    return () => active.invalidate();
  }, [formula, visible, retry]);
  const selectedRow = predictions?.results[chosen] as
    PredictionRowV2 | undefined;
  useEffect(() => {
    if (selectedRow?.original_formula && !selectedRow.error)
      start(selectedRow.original_formula, BG, offline);
    return cancel;
  }, [selectedRow, offline, start, cancel]);

  const c = evidence.claims as Record<string, { value: number }>;
  const points = research.band_gap_stage_b.points;
  const a1 = points.find(
    (p) => p.candidate === "A1_E1a_mean" && p.population === "strict_available",
  );
  const e1 = points.find(
    (p) => p.candidate === "E1a_mean" && p.population === "strict_available",
  );
  const a1all = points.find(
    (p) => p.candidate === "A1_E1a_mean" && p.population === "all",
  );
  const e1all = points.find(
    (p) => p.candidate === "E1a_mean" && p.population === "all",
  );
  const size = 360,
    centre = size / 2;
  const others = nodes.slice(1);
  return (
    <div className="analogue-lab" ref={view}>
      <form
        className="rinput"
        onSubmit={(e) => {
          e.preventDefault();
          if (draft.trim()) chooseFormula(draft.trim());
        }}
      >
        <label htmlFor="analogue-formula">Composition</label>
        <input
          id="analogue-formula"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          spellCheck={false}
        />
        <button className="button primary" type="submit">
          Find relationships
        </button>
        <span className="rinput-examples">
          {EXAMPLES.map((f) => (
            <button
              key={f}
              type="button"
              aria-pressed={formula === f}
              onClick={() => chooseFormula(f)}
            >
              <Formula value={f} />
            </button>
          ))}
        </span>
      </form>
      {status === "error" && (
        <p className="rerror" role="alert">
          {error}
        </p>
      )}
      <div className="analogue-stage">
        <div className="constellation" aria-busy={status === "loading"}>
          <svg
            viewBox={`0 0 ${size} ${size}`}
            role="group"
            aria-label="Substitution relationships around the chosen composition"
          >
            {others.map((n, i) => {
              const angle =
                (2 * Math.PI * i) / Math.max(others.length, 1) - Math.PI / 2;
              const nx = centre + Math.cos(angle) * 128,
                ny = centre + Math.sin(angle) * 128;
              const row = predictions?.results[i + 1] as
                PredictionRowV2 | undefined;
              return (
                <g
                  key={n.id}
                  className={`cnode ${chosen === i + 1 ? "active" : ""} ${n.selected ? "closest" : ""}`}
                  role="button"
                  tabIndex={0}
                  aria-label={`${n.formula}, ${n.swap}, predicted ${row?.point?.base.toFixed(2) ?? "unavailable"} eV`}
                  onClick={() => setChosen(i + 1)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      setChosen(i + 1);
                    }
                  }}
                >
                  <path d={`M${centre} ${centre}L${nx} ${ny}`} />
                  <text
                    className="cswap"
                    x={(centre + nx) / 2}
                    y={(centre + ny) / 2 - 4}
                    textAnchor="middle"
                  >
                    {n.swap}
                  </text>
                  <circle cx={nx} cy={ny} r={30} />
                  <text
                    x={nx}
                    y={ny - 2}
                    textAnchor="middle"
                    className="cformula"
                  >
                    {n.formula}
                  </text>
                  <text
                    x={nx}
                    y={ny + 13}
                    textAnchor="middle"
                    className="cvalue"
                  >
                    {row?.point ? `${row.point.base.toFixed(2)} eV` : "…"}
                  </text>
                </g>
              );
            })}
            <g
              className={`cnode query ${chosen === 0 ? "active" : ""}`}
              role="button"
              tabIndex={0}
              aria-label={`${formula}, query composition`}
              onClick={() => setChosen(0)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  setChosen(0);
                }
              }}
            >
              <circle cx={centre} cy={centre} r={42} />
              <text
                x={centre}
                y={centre - 2}
                textAnchor="middle"
                className="cformula"
              >
                {formula}
              </text>
              <text
                x={centre}
                y={centre + 15}
                textAnchor="middle"
                className="cvalue"
              >
                {(
                  predictions?.results[0] as PredictionRowV2 | undefined
                )?.point?.base.toFixed(2) ?? "…"}{" "}
                eV
              </text>
            </g>
          </svg>
          <p className="rnote">
            {status === "loading"
              ? "Finding relationships…"
              : status === "error"
                ? "Relationships could not be loaded; see the message above."
                : !others.length
                  ? "No training composition differs from this one by a single same-group swap at the same proportions. That is a property of the data, not an error."
                  : `Showing ${others.length} training analogue${others.length === 1 ? "" : "s"} (up to 10). Their estimates are in-sample. Select a formula to inspect its crystal reference.`}
          </p>
          {others.length > 0 && (
            <div
              className="analogue-choices"
              role="group"
              aria-label="Select a composition to view"
            >
              <h4>Compare predicted gaps</h4>
              {nodes.map((node, index) => {
                const row = predictions?.results[index];
                return (
                  <button
                    key={node.id}
                    type="button"
                    aria-pressed={chosen === index}
                    onClick={() => setChosen(index)}
                  >
                    <Formula value={node.formula} />
                    <span>{index === 0 ? "Query" : node.swap}</span>
                    <span>
                      {row?.point
                        ? `${row.point.base.toFixed(2)} eV`
                        : "Unavailable"}
                    </span>
                  </button>
                );
              })}
            </div>
          )}
        </div>
        <div className="analogue-structure">
          {status === "loading" && (
            <p className="rnote" role="status">
              Finding crystal references for <Formula value={formula} />…
            </p>
          )}
          {predictions && selectedRow && !selectedRow.error && (
            <Boundary key={`${selectedRow.canonical_id}`}>
              <Suspense
                fallback={
                  <p className="rnote">Loading the structure viewer…</p>
                }
              >
                <CuratedCrystal
                  response={predictions}
                  row={selectedRow}
                  theme={theme}
                  accent={accent}
                  lookup={lookupState}
                  offline={offline}
                  onOffline={onOffline}
                  onLookup={() =>
                    start(selectedRow.original_formula!, BG, offline)
                  }
                />
              </Suspense>
            </Boundary>
          )}
        </div>
        <div className="analogue-history">
          <h4>Did analogue corrections help?</h4>
          <div>
            <p className="eyebrow">
              Original study · {c.bg_eligible_n.value} eligible compositions
            </p>
            <p className="analogue-delta">
              {c.bg_eligible_base.value.toFixed(3)} →{" "}
              {c.bg_eligible_corrected.value.toFixed(3)} eV{" "}
              <small>mean absolute error</small>
            </p>
            <p>
              The closest analogue reduced average error, but made{" "}
              {c.bg_harmed_pct.value.toFixed(0)}% of eligible predictions worse.
              Across the full sample, error fell by{" "}
              {c.bg_full_gain.value.toFixed(1)}%.
            </p>
          </div>
          {a1 && e1 && a1all && e1all && (
            <div>
              <p className="eyebrow">
                Internal evaluation · {Math.round(a1.compositions)} eligible
                compositions
              </p>
              <p className="analogue-delta">
                {e1.mae.toFixed(3)} → {a1.mae.toFixed(3)} eV{" "}
                <small>mean absolute error</small>
              </p>
              <p>
                Across all compositions, the{" "}
                {procedures.E1a_mean.name.toLowerCase()} gained{" "}
                {(e1all.mae - a1all.mae).toFixed(3)} eV, below the
                pre-registered 0.010 eV threshold. No interval was confirmed for
                corrected estimates.
              </p>
              <p>
                <strong>
                  The app shows analogues for context and leaves predictions
                  unchanged.
                </strong>
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
