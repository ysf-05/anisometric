import { ElementAtlas } from "./CompositionViews";
import { useEffect, useRef, useState } from "react";
import type {
  RegistryResponse,
  PredictionResponse,
  PredictionRow,
  SavedMaterial,
} from "../data/live";
import {
  live,
  RequestGate,
  failureText,
  friendlyError,
  materialKey,
} from "../data/live";
import {
  sourceCandidates,
  explorationKey,
  checkProjection,
  checkPeriodic,
  checkNetwork,
  scheduleRequest,
} from "../data/exploration";
import type {
  ProjectionResponse,
  PeriodicTableResponse,
} from "../data/exploration";
import type { PropertyId } from "../brand";
import { research } from "../data/research";
import { Button, Empty, Formula, Notice } from "./ui";
import ProjectionView from "./exploration/ProjectionView";
import PeriodicView from "./exploration/PeriodicView";
import NetworkView from "./exploration/NetworkView";
import "./exploration/exploration.css";

import type { Dispatch, SetStateAction } from "react";
import type { ExplorationMemory } from "../data/projects";
import "./guidance.css";
import { GenerationTag, SupportCaution } from "./VersionContext";
import { compatibleInterval, isV2, identityText } from "../data/version";

type Load<T> = {
  key: string;
  status: "loading" | "ready" | "error";
  data?: T;
  error?: string;
};
type Packet = {
  projection: ProjectionResponse;
  periodic: PeriodicTableResponse;
};
export default function LiveExplore({
  memory,
  setMemory,
  source,
  selectedIndex,
  registry,
  shortlist,
  onSelect,
  onInspect,
  onShortlist,
  onDiscover,
  onInvestigate,
  onUseInDiscover,
}: {
  memory: ExplorationMemory;
  setMemory: Dispatch<SetStateAction<ExplorationMemory>>;
  source: PredictionResponse | null;
  selectedIndex: number;
  registry: RegistryResponse | null;
  shortlist: Record<string, SavedMaterial>;
  onSelect: (row: PredictionRow) => void;
  onInspect: (row: PredictionRow) => void;
  onShortlist: (response: PredictionResponse, row: PredictionRow) => void;
  onDiscover: () => void;
  onInvestigate: () => void;
  onUseInDiscover: () => void;
}) {
  const { tab, element, system } = memory;
  const setTab = (v: string) => setMemory((c) => ({ ...c, tab: v })),
    setElement = (v: string | null) => setMemory((c) => ({ ...c, element: v })),
    setSystem = (v: string) => setMemory((c) => ({ ...c, system: v }));
  const [pool, setPool] = useState<Load<Packet> | null>(null),
    [network, setNetwork] = useState<Load<PredictionRow> | null>(null),
    [retry, setRetry] = useState(0),
    [networkRetry, setNetworkRetry] = useState(0);
  const poolGate = useRef(new RequestGate()),
    networkGate = useRef(new RequestGate());
  const key = source ? explorationKey(source) : "";
  const valid =
    source?.results.filter(
      (row) => !row.error && row.point && row.canonical_id,
    ) ?? [];
  const selected =
    valid.find((row) => row.row_index === selectedIndex) ?? valid[0];
  const landscape =
    source && isV2(source)
      ? source.property_id === "experimental_bandgap_eV"
        ? research.aggregates.band_gap.landscape
        : source.property_id === "critical_temperature_K"
          ? research.aggregates.tc.landscape
          : undefined
      : undefined;
  const entry = registry?.properties.find(
    (entry) => entry.property_id === source?.property_id,
  );
  const capabilityKey = entry
    ? JSON.stringify([
        entry.property_id,
        entry.model_version,
        entry.capabilities,
      ])
    : "";
  const packet = pool?.key === key ? pool : null;
  const networkKey = selected
    ? `${key}:${selected.row_index}:${selected.canonical_id}`
    : "";
  const activeNetwork = network?.key === networkKey ? network : null;

  useEffect(() => {
    if (key && memory.key !== key)
      setMemory((c) => ({
        ...c,
        key,
        element: null,
        system: "",
        camera: { x: 0, y: 0, zoom: 1 },
      }));
  }, [key]);
  useEffect(() => {
    poolGate.current.invalidate();
    networkGate.current.invalidate();
    setNetwork(null);
    if (!source) {
      setPool(null);
      return;
    }
    if (!entry?.capabilities.includes("projection")) {
      setPool({
        key,
        status: "error",
        error:
          "unavailable: Reconnect to the service or choose a property with a chemical map.",
      });
      return;
    }
    const saved = memory.cached?.[key];
    if (saved) {
      try {
        checkProjection(saved.projection, source);
        checkPeriodic(saved.periodic, source);
        setPool({ key, status: "ready", data: saved });
        return;
      } catch {
        /* Incompatible snapshot is not displayed. */
      }
    }
    if (source.model_version !== entry.model_version) {
      // Historical populations are never re-projected with another model.
      setPool({
        key,
        status: "error",
        error:
          "historical_population: This saved set has no chemical map. Predict the materials again to explore them.",
      });
      return;
    }
    setPool({ key, status: "loading" });
    return scheduleRequest(
      poolGate.current,
      async (signal) => {
        const body = {
          property_id: source.property_id as PropertyId,
          model_version: source.model_version,
          candidates: sourceCandidates(source),
        };
        // One scientific POST worker: never race independent inference requests.
        const projection = checkProjection(
          await live.project(body, signal),
          source,
        );
        const periodic = checkPeriodic(
          await live.periodic(body, signal),
          source,
        );
        return { projection, periodic };
      },
      (data) => {
        setPool({ key, status: "ready", data });
        setMemory((c) => ({
          ...c,
          cached: Object.fromEntries(
            [
              ...Object.entries(c.cached ?? {}).filter(([k]) => k !== key),
              [key, data],
            ].slice(-8),
          ),
        }));
      },
      (error) => setPool({ key, status: "error", error: failureText(error) }),
    );
  }, [key, capabilityKey, retry]);
  useEffect(() => {
    networkGate.current.invalidate();
    if (
      !source ||
      !selected ||
      tab !== "analogue" ||
      packet?.status !== "ready" ||
      !entry?.capabilities.includes("network")
    ) {
      setNetwork(null);
      return;
    }
    const saved = memory.networks?.[networkKey];
    if (
      saved &&
      saved.canonical_id === selected.canonical_id &&
      saved.user_id === selected.user_id
    ) {
      setNetwork({ key: networkKey, status: "ready", data: saved });
      return;
    }
    setNetwork({ key: networkKey, status: "loading" });
    return scheduleRequest(
      networkGate.current,
      async (signal) => {
        const response = await live.network(
          {
            property_id: source.property_id as PropertyId,
            model_version: source.model_version,
            candidates: [
              {
                formula: selected.original_formula!,
                user_id: selected.user_id,
              },
            ],
          },
          signal,
        );
        return checkNetwork(response, source, selected);
      },
      (data) => {
        setNetwork({ key: networkKey, status: "ready", data });
        setMemory((c) => ({
          ...c,
          networks: Object.fromEntries(
            [
              ...Object.entries(c.networks ?? {}).filter(
                ([k]) => k !== networkKey,
              ),
              [networkKey, data],
            ].slice(-24),
          ),
        }));
      },
      (error) =>
        setNetwork({
          key: networkKey,
          status: "error",
          error: failureText(error),
        }),
    );
  }, [networkKey, tab, packet?.status, capabilityKey, networkRetry]);
  useEffect(
    () => () => {
      poolGate.current.invalidate();
      networkGate.current.invalidate();
    },
    [],
  );
  if (!source)
    return (
      <div className="live-explore atlas-start">
        <Empty title="Nothing to explore yet">
          Screen a list in Discover to map candidates together, or investigate
          one formula to trace its chemical neighbours.
        </Empty>
        <div className="inline-actions">
          <Button kind="primary" onClick={onDiscover}>
            Open Discover
          </Button>
          <Button onClick={onInvestigate}>Investigate a material</Button>
        </div>
      </div>
    );
  function follow(tab: string) {
    setTab(tab);
    requestAnimationFrame(() =>
      document
        .querySelector<HTMLButtonElement>(
          ".live-explore .view-tabs [aria-pressed=true]",
        )
        ?.focus(),
    );
  }
  const rowsById = (id: string) =>
    valid.filter((row) => row.canonical_id === id);
  const rowFor = (point: ProjectionResponse["points"][number]) =>
    valid.find(
      (row) =>
        row.canonical_id === point.canonical_id &&
        row.user_id === point.user_id,
    ) ?? rowsById(point.canonical_id)[0];
  const visible = valid.filter(
    (row) =>
      (!system || row.chemical_system === system) &&
      (!element || row.atomic_fractions?.[element]),
  );
  const visibleIds = new Set(visible.map((row) => row.canonical_id!));
  const shortlistIds = new Set(
    valid
      .filter((row) => shortlist[materialKey(source, row)])
      .map((row) => row.canonical_id!),
  );
  const systems = [...new Set(valid.map((row) => row.chemical_system!))].sort();
  return (
    <div className="live-explore page-enter">
      <div className="atlas-head">
        {" "}
        <div
          className="view-tabs"
          role="group"
          aria-label="Live exploration view"
        >
          {[
            ["space", "Chemical space"],
            ["elements", "Periodic table"],
            ["analogue", "Analogue network"],
          ].map(([id, label]) => (
            <button
              key={id}
              aria-pressed={tab === id}
              onClick={() => setTab(id)}
            >
              {label}
            </button>
          ))}
        </div>
        <p className="d-note explore-summary">
          <b>{source.units === "K" ? "Conditional Tc" : "Band gap"}</b> ·{" "}
          {source.summary.input_rows}{" "}
          {source.summary.input_rows === 1 ? "row" : "rows"} ·{" "}
          {source.summary.unique_valid_compositions} unique{" "}
          {source.summary.unique_valid_compositions === 1
            ? "composition"
            : "compositions"}
          . Filters change the view only.
        </p>
      </div>
      <div className="atlas-tools">
        {" "}
        <div className="explore-toolbar">
          <label>
            Focus material
            <select
              aria-label="Explore selected input row"
              value={selected?.row_index ?? ""}
              onChange={(event) => {
                const row = valid.find(
                  (row) => row.row_index === Number(event.target.value),
                );
                if (row) onSelect(row);
              }}
            >
              <option value="" disabled>
                No valid composition selected
              </option>
              {valid.map((row) => (
                <option key={row.row_index} value={row.row_index}>
                  Row {row.row_index} · {row.original_formula} · {row.user_id}
                </option>
              ))}
            </select>
          </label>
        </div>{" "}
        <div className="explore-toolbar">
          <label>
            Chemical system
            <select
              aria-label="Chemical-system display filter"
              value={system}
              onChange={(event) => setSystem(event.target.value)}
            >
              <option value="">All chemical systems</option>
              {systems.map((system) => (
                <option key={system}>{system}</option>
              ))}
            </select>
          </label>
          <label>
            Element
            <select
              aria-label="Element display filter"
              value={element ?? ""}
              onChange={(event) => setElement(event.target.value || null)}
            >
              <option value="">All elements</option>
              {packet?.data?.periodic.elements.map((element) => (
                <option key={element.symbol} value={element.symbol}>
                  {element.symbol} · {element.name}
                </option>
              ))}
            </select>
          </label>
          <Button
            onClick={() => {
              setElement(null);
              setSystem("");
            }}
          >
            Clear display filters
          </Button>
        </div>
      </div>
      {packet?.status === "loading" && (
        <p role="status">Loading the map and element summary…</p>
      )}
      {packet?.status === "error" && (
        <div role="alert">
          <Notice>
            {packet.error} If an earlier request is still running, retry once it
            finishes.
          </Notice>
          <Button onClick={() => setRetry((value) => value + 1)}>
            Retry exploration data
          </Button>
        </div>
      )}
      {packet?.status === "ready" && packet.data && (
        <div className="exploration-layout">
          <section className="exploration-main">
            {tab === "space" && (
              <ProjectionView
                memory={memory}
                setMemory={setMemory}
                projection={packet.data.projection}
                landscape={landscape}
                visibleIds={visibleIds}
                selected={selected?.canonical_id ?? null}
                shortlisted={shortlistIds}
                label={(point) =>
                  rowFor(point)?.original_formula ?? point.canonical_id
                }
                onSelect={(point) => {
                  const row = rowFor(point);
                  if (row) onSelect(row);
                }}
              />
            )}
            {tab === "elements" && (
              <PeriodicView
                data={packet.data.periodic}
                row={selected}
                selected={element}
                onElement={setElement}
              />
            )}
            {tab === "analogue" &&
              (!entry?.capabilities.includes("network") ? (
                <Notice>
                  Analogue networks are unavailable for Tc. The Tc model assumes
                  superconductivity and has no calibrated interval.
                </Notice>
              ) : !selected ? (
                <Empty title="No valid query selected">
                  Select a valid candidate before requesting an analogue
                  network.
                </Empty>
              ) : activeNetwork?.status === "loading" ? (
                <p role="status">Loading related compositions…</p>
              ) : activeNetwork?.status === "error" ? (
                <div role="alert">
                  <Notice>{activeNetwork.error}</Notice>
                  <Button onClick={() => setNetworkRetry((value) => value + 1)}>
                    Retry analogue network
                  </Button>
                </div>
              ) : activeNetwork?.data ? (
                <NetworkView
                  key={networkKey}
                  row={activeNetwork.data}
                  units={source.units}
                />
              ) : (
                <p role="status">
                  Waiting for the selected query's scientific response.
                </p>
              ))}
          </section>
          {selected && (
            <aside className="exploration-detail" aria-live="polite">
              <p className="eyebrow">Selected material</p>
              {!visibleIds.has(selected.canonical_id!) && (
                <p role="status">Outside the display filters</p>
              )}
              <h2>
                <Formula value={selected.original_formula!} />
              </h2>
              <div className="detail-number">
                {selected.point!.base.toFixed(3)} <small>{source.units}</small>
              </div>
              <p className="d-note">
                Predicted from composition alone{" "}
                <GenerationTag response={source} />
              </p>
              {selected.atomic_fractions && (
                <div
                  className="atlas-fractions"
                  aria-label="Filter by element in this composition"
                >
                  {Object.entries(selected.atomic_fractions).map(
                    ([symbol, fraction]) => (
                      <button
                        key={symbol}
                        aria-pressed={element === symbol}
                        title={"Filter by " + symbol}
                        onClick={() =>
                          setElement(element === symbol ? null : symbol)
                        }
                      >
                        {symbol} <span>{(100 * fraction).toFixed(1)}%</span>
                      </button>
                    ),
                  )}
                </div>
              )}
              <div className="atlas-links">
                {tab !== "space" && (
                  <button onClick={() => follow("space")}>Locate on map</button>
                )}
                {tab !== "elements" && (
                  <button onClick={() => follow("elements")}>
                    Inspect elements
                  </button>
                )}
                {entry?.capabilities.includes("network") &&
                  tab !== "analogue" && (
                    <button onClick={() => follow("analogue")}>
                      Trace analogues
                    </button>
                  )}
              </div>
              <dl className="d-facts">
                <div>
                  <dt>Interval</dt>
                  <dd>
                    {isV2(source)
                      ? (() => {
                          const i = compatibleInterval(source, selected);
                          return i
                            ? `${i.lower.toFixed(2)}–${i.upper.toFixed(2)} ${source.units} (nominal ${Math.round(i.level * 100)}%)`
                            : source.units === "K"
                              ? "None; conditional on superconductivity"
                              : "None returned";
                        })()
                      : `Model spread ${selected.uncertainty?.ensemble_sd?.toFixed(3) ?? "unavailable"} ${source.units}, not a calibrated uncertainty`}
                  </dd>
                </div>
                <div>
                  <dt>System</dt>
                  <dd>{selected.chemical_system}</dd>
                </div>
                <div>
                  <dt>Input</dt>
                  <dd>
                    Input row {selected.row_index} · user {selected.user_id}
                  </dd>
                </div>
                <div>
                  <dt>Composition</dt>
                  <dd className="mono">{selected.canonical_id}</dd>
                </div>
              </dl>
              {isV2(source) && <SupportCaution row={selected} />}
              {!visibleIds.has(selected.canonical_id!) && (
                <Notice compact>
                  This material is hidden by display filters. It stays selected.
                </Notice>
              )}
              <div className="exploration-candidates">
                <Button kind="primary" onClick={() => onInspect(selected)}>
                  Inspect selected material
                </Button>
                <Button onClick={() => onShortlist(source, selected)}>
                  {shortlist[materialKey(source, selected)]
                    ? "In shortlist"
                    : "Add selected to shortlist"}
                </Button>
              </div>
              {rowsById(selected.canonical_id!).length > 1 && (
                <>
                  <h3 className="d-heading">Rows with this composition</h3>
                  <ul className="exploration-rows">
                    {rowsById(selected.canonical_id!).map((row) => (
                      <li key={row.row_index}>
                        <button onClick={() => onSelect(row)}>
                          Row {row.row_index} · {row.original_formula} ·{" "}
                          {row.user_id}
                        </button>
                      </li>
                    ))}
                  </ul>
                </>
              )}
              {(() => {
                const cautions = selected.warnings.filter(
                  (w) =>
                    !isV2(source) ||
                    !["unseen_elements", "missing_features_imputed"].includes(
                      w.code,
                    ),
                );
                return cautions.length ? (
                  <>
                    <h3 className="d-heading">Keep in mind</h3>
                    <ul className="d-list limits">
                      {cautions.map((warning, i) => (
                        <li
                          data-code={warning.code}
                          key={`${warning.code}:${i}`}
                        >
                          {["known_training", "calibration_cohort"].includes(
                            warning.code,
                          )
                            ? (identityText(selected, source)?.detail ??
                              warning.message)
                            : warning.code === "property_scope" &&
                                source.units === "eV"
                              ? "The formula alone can’t establish phase, structure or conductivity. A near-zero estimate reflects reported zeros and cannot confirm a metal."
                              : warning.message}
                        </li>
                      ))}
                    </ul>
                  </>
                ) : null;
              })()}
            </aside>
          )}
        </div>
      )}
      {!!source.summary.invalid_rows && (
        <details className="technical-details">
          <summary>
            Input validation: {source.summary.invalid_rows} invalid rows
          </summary>
          <ul className="d-list limits d-flow">
            {source.results
              .filter((row) => row.error)
              .map((row) => (
                <li key={row.row_index}>
                  Row {row.row_index} · user {row.user_id} ·{" "}
                  {row.original_formula ?? "missing formula"}:{" "}
                  {friendlyError(row.error!.code, row.error!.message)} (
                  {row.error!.code})
                </li>
              ))}
          </ul>
        </details>
      )}
      <ElementAtlas
        rows={valid}
        element={element}
        onChange={setElement}
        focus={selected}
      />
      <div className="inline-actions atlas-exit">
        {" "}
        <Button onClick={onUseInDiscover}>
          Screen these materials in Discover
        </Button>
        <Button kind="ghost" onClick={onDiscover}>
          Open Discover
        </Button>
      </div>
      <details className="technical-details">
        <summary>Sources and limits</summary>
        <div className="d-cols">
          <dl className="d-facts">
            <div>
              <dt>Data source</dt>
              <dd>
                <a
                  href={`https://doi.org/${source.provenance.dataset_doi}`}
                  target="_blank"
                  rel="noreferrer"
                >
                  doi:{source.provenance.dataset_doi}
                </a>
              </dd>
            </div>
            <div>
              <dt>Use</dt>
              <dd>
                Research use only. Data and models have their own licences.
              </dd>
            </div>
            <div>
              <dt>Map frame</dt>
              <dd>
                {isV2(source)
                  ? "Training compositions"
                  : "Historical map; positions cannot be compared across maps"}
              </dd>
            </div>
          </dl>
          <ul className="d-list limits">
            <li>
              Map distance is a display aid, not confidence or a physical
              coordinate.
            </li>
            <li>Element counts show frequency, not importance.</li>
            <li>
              Analogues share a composition pattern only. No structure, phase,
              oxidation state or mechanism follows.
            </li>
          </ul>
        </div>
      </details>
    </div>
  );
}
