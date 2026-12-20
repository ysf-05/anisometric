import { useEffect, useRef, useState } from "react";
import { RequestGate, failureText } from "../data/live";
import { structural } from "../data/structures";
import { rankMatches } from "../data/structureSelection";
import type {
  StructureContext,
  RecordPacket,
  SearchPacket,
  CachedStructure,
} from "../data/structures";
import { Button } from "./ui";
import "./structures.css";

const stamp = new Intl.DateTimeFormat(undefined, {
  dateStyle: "medium",
  timeStyle: "short",
});
function when(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : stamp.format(date);
}
/** COD pads Hill formulas with dashes ("- As Ga -"); show the formula alone. */
function tidyFormula(value: string) {
  return value.replace(/^[\s-]+|[\s-]+$/g, "").replace(/\s+/g, " ") || value;
}

export default function DynamicStructures({
  context,
  contextKey,
  selectionEpoch,
  selected,
  offline = false,
  initialSearch = null,
  onRecord,
}: {
  context: StructureContext;
  contextKey: string;
  selectionEpoch: number;
  selected: RecordPacket | null;
  /** Application-wide offline preference; no provider request when true. */
  offline?: boolean;
  /** Results already obtained by automatic lookup for this material. */
  initialSearch?: SearchPacket | null;
  onRecord: (packet: RecordPacket, requestKey: string, ticket: number) => void;
}) {
  const [search, setSearch] = useState<{
      key: string;
      value: SearchPacket;
    } | null>(null),
    [cached, setCached] = useState<{
      key: string;
      value: CachedStructure[];
    } | null>(null),
    [loading, setLoading] = useState(""),
    [error, setError] = useState("");
  const searchGate = useRef(new RequestGate()),
    recordGate = useRef(new RequestGate());
  const packet =
      search?.key === contextKey
        ? search.value
        : initialSearch?.canonical_id === context.canonical_id &&
            initialSearch.property_id === context.property_id
          ? initialSearch
          : null,
    cache =
      cached?.key === contextKey
        ? cached.value
        : (packet?.cached_records ?? []);
  useEffect(() => {
    searchGate.current.invalidate();
    recordGate.current.invalidate();
    setLoading("");
    setError("");
    return () => {
      searchGate.current.invalidate();
      recordGate.current.invalidate();
    };
  }, [contextKey]);
  useEffect(() => {
    searchGate.current.invalidate();
    recordGate.current.invalidate();
    setLoading("");
  }, [offline]);
  useEffect(() => {
    recordGate.current.invalidate();
    setLoading("");
  }, [selectionEpoch, selected?.record_key]);
  function searchCod(refresh = false) {
    setLoading(
      offline
        ? "Reading cached COD records…"
        : "Searching COD; requests are spaced about 10 seconds apart…",
    );
    setError("");
    void searchGate.current.run(
      (signal) => structural.search(context, offline, refresh, signal),
      (value) => {
        setSearch({ key: contextKey, value });
        setCached(null);
        setLoading("");
      },
      (reason) => {
        setError(failureText(reason));
        setLoading("");
      },
    );
  }
  function localCache() {
    setLoading("Reading verified structural cache…");
    setError("");
    void searchGate.current.run(
      (signal) => structural.cache(context, signal),
      (value) => {
        setCached({ key: contextKey, value: value.records });
        setLoading("");
      },
      (reason) => {
        setError(failureText(reason));
        setLoading("");
      },
    );
  }
  function load(selection: {
    cod_id?: string;
    record_key?: string;
    refresh?: boolean;
  }) {
    setLoading(
      selection.record_key
        ? "Opening the verified cached CIF…"
        : "Downloading and verifying the CIF; this can take about 10 seconds…",
    );
    setError("");
    void recordGate.current.run(
      (signal) => structural.record(context, selection, offline, signal),
      (value) => {
        onRecord(value, contextKey, selectionEpoch);
        setLoading("");
      },
      (reason) => {
        setError(failureText(reason));
        setLoading("");
      },
    );
  }
  function importFile(file: File) {
    setLoading("Checking your CIF for composition and geometry…");
    setError("");
    void recordGate.current.run(
      (signal) => structural.import(context, file, signal),
      (value) => {
        onRecord(value, contextKey, selectionEpoch);
        setLoading("");
      },
      (reason) => {
        setError(failureText(reason));
        setLoading("");
      },
    );
  }
  return (
    <div
      className="structural-tools"
      aria-label="Independent structure search and local CIF import"
    >
      <div className="structural-actions">
        <Button onClick={() => searchCod()} disabled={!!loading}>
          {offline ? "Show cached COD records" : "Search COD"}
        </Button>
        <Button onClick={localCache} disabled={!!loading}>
          {import.meta.env.VITE_HOSTED
            ? "Show verified session cache"
            : "Show verified local cache"}
        </Button>
      </div>
      <label className="structural-import">
        <span>
          Import your own CIF{" "}
          <small>
            {import.meta.env.VITE_HOSTED
              ? "Public CIFs only, up to 1 MB. Cloudflare and Modal process the file in a temporary session."
              : "Up to 1 MB. Checked locally, never uploaded."}
          </small>
        </span>
        <input
          type="file"
          accept=".cif,chemical/x-cif,text/plain"
          aria-label="Import local CIF"
          disabled={!!loading}
          onChange={(event) => {
            const file = event.currentTarget.files?.[0];
            event.currentTarget.value = "";
            if (file) importFile(file);
          }}
        />
      </label>
      {loading && <p role="status">{loading}</p>}
      {error && (
        <p role="alert" className="structure-service-error">
          {error}
        </p>
      )}
      {error && packet && (
        <p className="d-note">
          The list below is from an earlier search (
          {packet.retrieved_at ? when(packet.retrieved_at) : "time unknown"}),
          not a fresh one.
        </p>
      )}
      {packet && (
        <details className="structural-matches" open>
          <summary>
            COD records with this composition · {packet.matches.length} shown of{" "}
            {packet.total_matches}
          </summary>
          <div className="structural-intro">
            <p className="d-note">
              Best-documented, room-temperature records first. Details are
              provisional until a CIF is verified.{" "}
              {packet.retrieved_at
                ? `Searched ${when(packet.retrieved_at)}.`
                : "No COD search cached yet."}
            </p>
            {!offline && (
              <Button
                kind="ghost"
                onClick={() => searchCod(true)}
                disabled={!!loading}
              >
                Refresh COD metadata
              </Button>
            )}
          </div>
          {!packet.matches.length && (
            <p className="d-note">No matching COD records in this search.</p>
          )}
          <ul className="structural-result-list">
            {rankMatches(packet.matches, cache).map(({ match, reasons }) => (
              <li
                key={match.cod_id}
                className={
                  selected?.record.kind === "cod" &&
                  selected.record.provider_id === match.cod_id
                    ? "is-selected"
                    : ""
                }
              >
                <div>
                  <b>
                    COD {match.cod_id}
                    <span>{match.name ?? "Unnamed phase"}</span>
                  </b>
                  <dl className="structural-meta">
                    <div>
                      <dt>Formula</dt>
                      <dd translate="no">{tidyFormula(match.formula)}</dd>
                    </div>
                    <div>
                      <dt>Space group</dt>
                      <dd translate="no">{match.space_group ?? "—"}</dd>
                    </div>
                    <div>
                      <dt>Temperature</dt>
                      <dd>
                        {match.temperature_K
                          ? `${match.temperature_K} K`
                          : "Not reported"}
                      </dd>
                    </div>
                  </dl>
                  {match.reference && (
                    <p className="structural-citation">{match.reference}</p>
                  )}
                  {reasons.length > 0 && (
                    <ul className="structural-tags" aria-label="Ranking notes">
                      {reasons.map((reason) => (
                        <li key={reason}>{reason}</li>
                      ))}
                    </ul>
                  )}
                </div>
                <Button
                  onClick={() => load({ cod_id: match.cod_id })}
                  label={`Verify and view COD ${match.cod_id}`}
                  disabled={
                    !!loading ||
                    (offline &&
                      !cache.some(
                        (item) =>
                          item.kind === "cod" &&
                          item.provider_id === match.cod_id,
                      ))
                  }
                >
                  Verify and view
                </Button>
              </li>
            ))}
          </ul>
        </details>
      )}
      {(cached?.key === contextKey || packet) && (
        <details className="structural-matches" open>
          <summary>Verified session records · {cache.length}</summary>
          {!cache.length && (
            <p className="d-note">
              No verified records for this composition in the session cache.
            </p>
          )}
          <ul className="structural-result-list">
            {cache.map((item) => (
              <li key={item.record_key}>
                <div>
                  <b>
                    {item.kind === "cod"
                      ? `COD ${item.provider_id}`
                      : "User-supplied CIF"}
                    <span>{item.name ?? "Unnamed"}</span>
                  </b>
                  <p className="structural-citation">
                    {item.kind === "cod" ? "Retrieved" : "Imported"}{" "}
                    {when(item.retrieved_at)}
                  </p>
                </div>
                <Button
                  onClick={() => load({ record_key: item.record_key })}
                  label={`View cached ${
                    item.kind === "cod"
                      ? `COD ${item.provider_id}`
                      : item.record_key.slice(-8)
                  }`}
                  disabled={!!loading}
                >
                  View cached
                </Button>
              </li>
            ))}
          </ul>
        </details>
      )}
      {selected && (
        <div className="structural-selected">
          <p>
            <b>
              {selected.record.kind === "cod"
                ? `Independently sourced COD ${selected.record.provider_id}`
                : "User-supplied structural file"}
            </b>{" "}
            · {selected.status}.
          </p>
          {selected.record.kind === "cod" && !offline && (
            <Button
              onClick={() =>
                load({ cod_id: selected.record.provider_id, refresh: true })
              }
              disabled={!!loading}
            >
              Refresh selected COD CIF
            </Button>
          )}
        </div>
      )}
    </div>
  );
}
