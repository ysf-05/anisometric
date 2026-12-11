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
import { compatibleInterval, isV2 } from "../data/version";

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
          "unavailable: A supported projection capability and registry are required. Retry the local registry connection or submit a supported property.",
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
          "historical_population: These materials were predicted by an earlier model version and no chemical-space view was saved with them. Predict them again with Version 2 to explore; projections from different versions are not comparable.",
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
      <div className="live-explore">
        <Empty title="Nothing to explore yet">
          Investigate a material or predict a list of candidates in Discover,
          then come back here to see how they relate to known chemistry.
        </Empty>
        <Button onClick={onDiscover}>Open Discover</Button>
      </div>
    );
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
        <Button onClick={onUseInDiscover}>
          Screen these materials in Discover
        </Button>
        <Button kind="ghost" onClick={onDiscover}>
          Open Discover (keep its current list)
        </Button>
      </div>
      <p className="micro-copy">
        {source.units === "K" ? "Conditional Tc" : "Band gap"} ·{" "}
        {source.model_version} · {source.summary.input_rows} rows,{" "}
        {source.summary.unique_valid_compositions} unique valid compositions.
        Display filters change only what is shown, never your results or
        rankings.
      </p>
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
          <button key={id} aria-pressed={tab === id} onClick={() => setTab(id)}>
            {label}
          </button>
        ))}
      </div>
      <div className="explore-toolbar">
        <label>
          Chemical-system display filter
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
          Element display filter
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
      {packet?.status === "loading" && (
        <p role="status">
          Loading genuine projection and elemental summary for the complete
          population…
        </p>
      )}
      {packet?.status === "error" && (
        <div role="alert">
          <Notice>
            {packet.error} A busy scientific worker is not forcibly cancelled;
            retry after the earlier request completes.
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
                  Composition analogue networks and analogue correction are
                  unavailable for conditional Tc. This model does not detect
                  superconductivity and has no calibrated Tc intervals.
                </Notice>
              ) : !selected ? (
                <Empty title="No valid query selected">
                  Select a valid candidate before requesting an analogue
                  network.
                </Empty>
              ) : activeNetwork?.status === "loading" ? (
                <p role="status">
                  Loading genuine compositional analogue relationships…
                </p>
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
              <h2>
                <Formula value={selected.original_formula!} />
              </h2>
              <p>
                Input row {selected.row_index} · user {selected.user_id}
              </p>
              <p className="micro-copy">{selected.canonical_id}</p>
              <div className="detail-number">
                {selected.point!.base.toFixed(3)} <small>{source.units}</small>
              </div>
              <p>
                Predicted from composition alone{" "}
                <GenerationTag response={source} />
              </p>
              {isV2(source) ? (
                <>
                  <p>
                    {(() => {
                      const i = compatibleInterval(source, selected);
                      return i
                        ? `Prediction interval ${i.lower.toFixed(2)}–${i.upper.toFixed(2)} ${source.units} (nominal ${Math.round(i.level * 100)}%).`
                        : source.units === "K"
                          ? "Conditional on superconductivity; no calibrated interval."
                          : "No compatible interval returned.";
                    })()}
                  </p>
                  <SupportCaution row={selected} />
                </>
              ) : (
                <p>
                  Model spread (ensemble SD):{" "}
                  {selected.uncertainty?.ensemble_sd?.toFixed(3) ??
                    "Unavailable"}{" "}
                  {source.units} — variability, not a calibrated uncertainty.
                </p>
              )}
              <p>{selected.chemical_system}</p>
              {!visibleIds.has(selected.canonical_id!) && (
                <Notice compact>
                  Selected candidate is hidden by display filters. Its identity
                  and selection are preserved.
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
              <p className="micro-copy">
                Input rows with this same composition:
              </p>
              <ul>
                {rowsById(selected.canonical_id!).map((row) => (
                  <li key={row.row_index}>
                    <button onClick={() => onSelect(row)}>
                      Row {row.row_index} · {row.original_formula} ·{" "}
                      {row.user_id}
                    </button>
                  </li>
                ))}
              </ul>
              {selected.warnings
                .filter(
                  (w) =>
                    !isV2(source) ||
                    !["unseen_elements", "missing_features_imputed"].includes(
                      w.code,
                    ),
                )
                .map((warning, i) => (
                  <Notice
                    compact
                    dataCode={warning.code}
                    key={`${warning.code}:${i}`}
                  >
                    {warning.message}
                  </Notice>
                ))}
            </aside>
          )}
        </div>
      )}
      {!!source.summary.invalid_rows && (
        <details className="technical-details">
          <summary>
            Input validation: {source.summary.invalid_rows} invalid rows
          </summary>
          {source.results
            .filter((row) => row.error)
            .map((row) => (
              <p key={row.row_index}>
                Row {row.row_index} · user {row.user_id} ·{" "}
                {row.original_formula ?? "missing formula"}:{" "}
                {friendlyError(row.error!.code, row.error!.message)} (
                {row.error!.code})
              </p>
            ))}
        </details>
      )}
      <details className="technical-details">
        <summary>Exploration provenance and scientific limits</summary>
        <p>
          Model: {source.model_version}; DOI: {source.provenance.dataset_doi}
        </p>
        <p>
          Serving manifest SHA-256: {source.provenance.serving_manifest_sha256}
        </p>
        <p>
          Training identity SHA-256:{" "}
          {source.provenance.training_identity_sha256}
        </p>
        <p>{source.provenance.licensing}</p>
        <p>
          {isV2(source)
            ? "Version 2 coordinates come from a projection fitted on the Version 2 training compositions; they are not comparable with Version 1 coordinates. "
            : "Version 1 historical coordinates; not comparable with Version 2. "}
          Display-only PCA proximity and elemental frequencies are not
          calibrated confidence, physical coordinates or importance scores.
          Composition-only analogue relationships imply no structure, phase,
          oxidation state or mechanism. No crystal viewer is implemented here.
        </p>
      </details>
    </div>
  );
}
