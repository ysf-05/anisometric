import { useEffect, useRef, useState } from "react";
import { RequestGate, failureText } from "../data/live";
import { structural, downloadCif } from "../data/structures";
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
  savedCifBase64,
  onRecord,
}: {
  context: StructureContext;
  contextKey: string;
  selectionEpoch: number;
  selected: RecordPacket | null;
  savedCifBase64?: string;
  onRecord: (packet: RecordPacket, requestKey: string, ticket: number) => void;
}) {
  const [offline, setOffline] = useState(false),
    [search, setSearch] = useState<{ key: string; value: SearchPacket } | null>(
      null,
    ),
    [cached, setCached] = useState<{
      key: string;
      value: CachedStructure[];
    } | null>(null),
    [loading, setLoading] = useState(""),
    [error, setError] = useState(""),
    [exportError, setExportError] = useState("");
  const searchGate = useRef(new RequestGate()),
    recordGate = useRef(new RequestGate()),
    exportGate = useRef(new RequestGate());
  const packet = search?.key === contextKey ? search.value : null,
    cache =
      cached?.key === contextKey
        ? cached.value
        : (packet?.cached_records ?? []);
  useEffect(() => {
    searchGate.current.invalidate();
    recordGate.current.invalidate();
    exportGate.current.invalidate();
    setLoading("");
    setError("");
    setExportError("");
    return () => {
      searchGate.current.invalidate();
      recordGate.current.invalidate();
      exportGate.current.invalidate();
    };
  }, [contextKey]);
  useEffect(() => {
    recordGate.current.invalidate();
    exportGate.current.invalidate();
    setLoading("");
    setExportError("");
  }, [selectionEpoch, selected?.record_key]);
  function searchCod(refresh = false) {
    setLoading(
      offline
        ? "Reading local COD metadata…"
        : "Searching COD metadata; conservative provider pacing may take several seconds…",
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
        ? "Checking verified cached CIF…"
        : "Retrieving and validating the selected CIF; provider pacing may take several seconds…",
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
    setLoading("Validating local CIF without sending it to a provider…");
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
  function exportFile() {
    if (!selected) return;
    if (savedCifBase64) {
      const bytes = Uint8Array.from(atob(savedCifBase64), (c) =>
        c.charCodeAt(0),
      );
      downloadCif(bytes.buffer, selected.record);
      return;
    }
    setExportError("");
    void exportGate.current.run(
      (signal) => structural.export(context, selected.record_key, signal),
      (bytes) => downloadCif(bytes, selected.record),
      (reason) => setExportError(failureText(reason)),
    );
  }
  return (
    <div
      className="structural-tools"
      aria-label="Independent structure search and local CIF import"
    >
      <p>
        Search sends only this composition to COD. Imported files go only to
        this computer’s loopback parser and bounded local cache, never to a
        provider.
      </p>
      <div className="structural-actions">
        <Button onClick={() => searchCod()} disabled={!!loading}>
          Search COD
        </Button>
        <Button onClick={localCache} disabled={!!loading}>
          Show verified local cache
        </Button>
        <label>
          <input
            type="checkbox"
            checked={offline}
            onChange={(event) => {
              searchGate.current.invalidate();
              recordGate.current.invalidate();
              setLoading("");
              setOffline(event.target.checked);
              setError("");
            }}
          />{" "}
          Offline only
        </label>
      </div>
      <label className="structural-import">
        Import a local CIF (maximum 1 MB)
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
        <p>
          Previous metadata is retained below with its original retrieval time;
          it is not a successful fresh search.
        </p>
      )}
      {packet && (
        <details className="structural-matches" open>
          <summary>
            COD metadata: {packet.matches.length} shown / {packet.total_matches}{" "}
            matches · {packet.status}
          </summary>
          <p>{packet.qualification}</p>
          <p>
            {packet.retrieved_at
              ? `Metadata retrieved ${packet.retrieved_at}. `
              : "No cached metadata search. "}
            Provider destination: {packet.provider}.
          </p>
          {!packet.matches.length && (
            <p>
              No matching COD metadata records are available in this response.
            </p>
          )}
          <div className="structural-result-list">
            {packet.matches.map((match) => (
              <div key={match.cod_id}>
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
                  <span>
                    Provisional metadata; actual CIF validation pending.
                  </span>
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
            · {selected.status}. This record is independent of the composition
            prediction.
          </p>
          <Button onClick={exportFile}>Export selected original CIF</Button>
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
          {exportError && <p role="alert">{exportError}</p>}
        </div>
      )}
    </div>
  );
}
