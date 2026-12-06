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
        ? "Reading locally cached COD records…"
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
    setLoading("Reading verified local structural cache…");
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
    setLoading("Checking your CIF locally — it is not sent to any provider…");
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
          Show verified local cache
        </Button>
      </div>
      <label className="structural-import">
        Import your own CIF (up to 1 MB; checked locally, never uploaded)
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
        <p className="micro-copy">
          The list below is from an earlier search (
          {packet.retrieved_at ?? "time unknown"}), not a fresh one.
        </p>
      )}
      {packet && (
        <details className="structural-matches" open>
          <summary>
            COD records with this composition · {packet.matches.length} shown of{" "}
            {packet.total_matches}
          </summary>
          <p className="micro-copy">
            Ordered by the structure-selection policy (room-temperature,
            documented records first). Labels are provisional until the CIF is
            verified.{" "}
            {packet.retrieved_at
              ? `Searched ${packet.retrieved_at} via ${packet.provider}.`
              : "No COD search cached yet."}
          </p>
          {!packet.matches.length && (
            <p>
              No matching COD metadata records are available in this response.
            </p>
          )}
          <div className="structural-result-list">
            {rankMatches(packet.matches, cache).map(({ match, reasons }) => (
              <div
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
                    COD {match.cod_id} ·{" "}
                    {match.name ?? "Named phase not supplied"}
                  </b>
                  <p>
                    {match.formula} ·{" "}
                    {match.space_group ?? "Space group not supplied"}
                    {match.temperature_K
                      ? ` · ${match.temperature_K} K`
                      : " · Temperature not supplied"}
                  </p>
                  <p>{match.reference}</p>
                  <span>{reasons.join(" · ")} · Provisional metadata</span>
                </div>
                <Button
                  onClick={() => load({ cod_id: match.cod_id })}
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
                  Verify and view COD {match.cod_id}
                </Button>
              </div>
            ))}
          </div>
          {!offline && (
            <Button onClick={() => searchCod(true)} disabled={!!loading}>
              Refresh COD metadata
            </Button>
          )}
        </details>
      )}
      {(cached?.key === contextKey || packet) && (
        <details className="structural-matches" open>
          <summary>Verified local records · {cache.length}</summary>
          {!cache.length && (
            <p>No matching verified records in the local structural cache.</p>
          )}
          <div className="structural-result-list">
            {cache.map((item) => (
              <div key={item.record_key}>
                <div>
                  <b>
                    {item.kind === "cod"
                      ? `COD ${item.provider_id}`
                      : "User-supplied CIF"}{" "}
                    · {item.name ?? "Name not supplied"}
                  </b>
                  <p>Original retrieval/import: {item.retrieved_at}</p>
                </div>
                <Button
                  onClick={() => load({ record_key: item.record_key })}
                  disabled={!!loading}
                >
                  View cached{" "}
                  {item.kind === "cod"
                    ? `COD ${item.provider_id}`
                    : item.record_key.slice(-8)}
                </Button>
              </div>
            ))}
          </div>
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
