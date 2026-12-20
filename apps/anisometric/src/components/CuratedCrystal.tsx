import { useEffect, useRef, useState } from "react";
import type { PredictionResponse, PredictionRow } from "../data/live";
import type { Theme } from "../brand";
import { curatedRecords } from "../integration/curatedCatalogue";
import { explorationKey } from "../data/exploration";
import { structural, downloadCif } from "../data/structures";
import type { StructureSelection } from "../data/projects";
import type { RecordPacket } from "../data/structures";
import type { LookupState } from "../data/structureLookup";
import type { AutomaticSelection } from "../data/structureSelection";
import { failureText, RequestGate } from "../data/live";
import CrystalViewer from "../viewer/CrystalViewer";
import type { CrystalRecord } from "../viewer/model";
import DynamicStructures from "./DynamicStructures";
import { Button } from "./ui";
import "../viewer/viewer.css";

function toBase64(bytes: ArrayBuffer) {
  const data = new Uint8Array(bytes);
  let binary = "";
  for (let i = 0; i < data.length; i += 32768)
    binary += String.fromCharCode(...data.subarray(i, i + 32768));
  return btoa(binary);
}

export default function CuratedCrystal({
  response,
  row,
  theme,
  savedSelection,
  onSelection,
  lookup = { status: "idle" },
  offline = false,
  onOffline,
  onLookup,
  historical = false,
}: {
  savedSelection?: StructureSelection;
  onSelection?: (v: StructureSelection) => void;
  response: PredictionResponse;
  row: PredictionRow;
  theme: Theme;
  /** Automatic lookup state for the current submission, if any. */
  lookup?: LookupState;
  offline?: boolean;
  onOffline?: (value: boolean) => void;
  /** Explicitly start (or restart) automatic lookup for this material. */
  onLookup?: () => void;
  /** Saved historical snapshot: never fetch automatically. */
  historical?: boolean;
}) {
  const [selected, setSelected] = useState(""),
    [dynamic, setDynamic] = useState<{
      key: string;
      packet: RecordPacket;
    } | null>(null),
    [selectionEpoch, setSelectionEpoch] = useState(0),
    [changing, setChanging] = useState(false),
    [exportError, setExportError] = useState("");
  const contextKey = `${explorationKey(response)}:${row.row_index}:${row.user_id}:${row.original_formula}`;
  const currentKey = useRef(contextKey),
    currentTicket = useRef(0),
    exportGate = useRef(new RequestGate());
  currentKey.current = contextKey;
  const context = {
    formula: row.original_formula!,
    property_id: response.property_id!,
    canonical_id: row.canonical_id!,
  };
  // Automatic results are used only when their service identity equals the
  // prediction row's canonical identity (stale or mismatched lookups ignored).
  const sameInput =
    lookup.status !== "idle" &&
    lookup.formula === row.original_formula &&
    lookup.property === response.property_id;
  const auto = !sameInput
    ? null
    : "canonical" in lookup && lookup.canonical !== undefined
      ? lookup.canonical === row.canonical_id
        ? lookup
        : null
      : lookup;
  const savedPacket =
    savedSelection?.packet?.canonical_id === row.canonical_id &&
    savedSelection.packet.property_id === response.property_id
      ? savedSelection.packet
      : null;
  const packet =
    savedPacket ?? (dynamic?.key === contextKey ? dynamic.packet : null);
  let variants: CrystalRecord[] = [],
    problem = "";
  try {
    variants = curatedRecords(response, row);
  } catch (error) {
    problem =
      error instanceof Error
        ? error.message
        : "The offline catalogue is unavailable.";
  }
  const record = packet
    ? undefined
    : (variants.find(
        (item) => item.id === (savedSelection?.bundledId ?? selected),
      ) ?? (savedSelection?.bundledId === "" ? undefined : variants[0]));
  const automatic: AutomaticSelection | undefined =
    savedPacket && savedSelection?.selection
      ? savedSelection.selection
      : auto?.status === "selected" &&
          packet?.record_key === auto.packet.record_key
        ? auto.selection
        : undefined;

  function attach(
    value: RecordPacket,
    requestKey: string,
    ticket: number,
    selection?: AutomaticSelection,
  ) {
    if (!onSelection) return;
    onSelection(selection ? { packet: value, selection } : { packet: value });
    void structural
      .export(context, value.record_key, new AbortController().signal)
      .then((bytes) => {
        if (
          requestKey !== currentKey.current ||
          ticket !== currentTicket.current
        )
          return;
        onSelection({
          packet: value,
          ...(selection ? { selection } : {}),
          cifBase64: toBase64(bytes),
        });
      })
      .catch(() => {
        if (
          requestKey === currentKey.current &&
          ticket === currentTicket.current
        )
          onSelection({
            packet: value,
            ...(selection ? { selection } : {}),
            attachmentError:
              "The CIF file could not be attached to this session. Its details are kept; choose the record again while the session cache is available.",
          });
      });
  }

  // Adopt an automatically selected record once, unless the user or a saved
  // investigation already chose something for this material.
  const adopted = useRef("");
  useEffect(() => {
    if (
      auto?.status === "selected" &&
      !savedSelection &&
      !variants.length &&
      !historical &&
      adopted.current !== `${contextKey}:${auto.packet.record_key}`
    ) {
      adopted.current = `${contextKey}:${auto.packet.record_key}`;
      setDynamic({ key: contextKey, packet: auto.packet });
      attach(auto.packet, contextKey, currentTicket.current, auto.selection);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [auto?.status, contextKey]);
  useEffect(() => {
    setChanging(false);
    setExportError("");
    exportGate.current.invalidate();
  }, [contextKey]);

  const useBundle = (id: string) => {
    setSelected(id);
    onSelection?.({ bundledId: id });
    setDynamic(null);
    currentTicket.current += 1;
    setSelectionEpoch(currentTicket.current);
  };
  function exportCif() {
    setExportError("");
    if (packet) {
      if (savedSelection?.cifBase64 && savedPacket) {
        const bytes = Uint8Array.from(atob(savedSelection.cifBase64), (c) =>
          c.charCodeAt(0),
        );
        downloadCif(bytes.buffer, packet.record);
        return;
      }
      void exportGate.current.run(
        (signal) => structural.export(context, packet.record_key, signal),
        (bytes) => downloadCif(bytes, packet.record),
        (reason) => setExportError(failureText(reason)),
      );
    } else if (record) {
      const link = document.createElement("a");
      link.href = `/structures/cod/${record.id}.cif`;
      link.download = `cod-${record.id}.cif`;
      link.click();
    }
  }

  const state = packet?.record.display ?? record?.state ?? null;
  const sourceLink = packet
    ? packet.record.source_url
    : record?.state.source.reference;
  const title = packet
    ? (packet.record.metadata.name ??
      (packet.record.kind === "cod"
        ? `COD ${packet.record.provider_id}`
        : "Imported structure"))
    : (record?.phase ?? "Crystal structure");
  const parameters =
    packet?.record.metadata.cell_parameters ?? record?.cellParameters;
  const spaceGroup = packet?.record.metadata.space_group ?? record?.spaceGroup;
  const origin = packet
    ? packet.record.kind === "user"
      ? "Imported CIF"
      : automatic
        ? "Chosen automatically"
        : "Your selection"
    : record
      ? "Bundled reference"
      : null;

  const progress =
    !state && auto
      ? auto.status === "checking"
        ? "Checking structure references…"
        : auto.status === "searching"
          ? "Searching the Crystallography Open Database…"
          : auto.status === "verifying"
            ? `Checking crystal record ${auto.attempt}…`
            : null
      : null;

  const conditionLabel: Record<string, string> = {
    _diffrn_ambient_temperature: "Measured at",
    _cell_measurement_temperature: "Cell measured at",
    _diffrn_ambient_pressure: "Pressure",
    _cell_measurement_pressure: "Cell pressure",
  };
  const conditions = packet
    ? packet.record.metadata.conditions.length
      ? packet.record.metadata.conditions
          .map((c) =>
            c.tag.includes("pressure")
              ? `${conditionLabel[c.tag] ?? c.tag} ${c.value} kPa (as reported in the CIF)`
              : `${conditionLabel[c.tag] ?? c.tag} ${c.value} ${c.units === "K" ? "K" : `(${c.units})`}`,
          )
          .join(" · ") + "."
      : "No measurement conditions reported in this CIF."
    : record?.qualification;

  const unavailable = !state && !progress;
  const unavailableText = !unavailable
    ? ""
    : historical && !auto
      ? "No crystal structure was saved with this investigation."
      : auto?.status === "failed"
        ? `${auto.message} Your prediction is unaffected.`
        : auto?.status === "none"
          ? auto.reason === "offline_no_cache"
            ? import.meta.env.VITE_HOSTED
              ? "COD search is off and there is no cached structure for this composition."
              : "Offline only is on, and no structure for this composition is cached locally."
            : auto.reason === "no_records"
              ? `The Crystallography Open Database had no record with exactly this composition${auto.search.retrieved_at ? ` (searched ${new Date(auto.search.retrieved_at).toLocaleDateString()})` : ""}.`
              : "None of the COD records checked passed verification. Other records may exist; try choosing one manually or importing a CIF."
          : problem || "No crystal structure has been looked up yet.";

  return (
    <section
      className={`viewer-structure structure-panel ${unavailable ? "is-unavailable" : ""}`}
      aria-label="Crystal structure"
    >
      <header className="structure-head">
        <div>
          <p className="eyebrow">CRYSTAL STRUCTURE</p>
          <h2>{state ? title : "Crystal structure"}</h2>
          {state && (
            <p className="structure-meta">
              {origin && <span>{origin}</span>}
              {sourceLink ? (
                <a
                  className="viewer-source-tag"
                  href={sourceLink}
                  target="_blank"
                  rel="noreferrer"
                >
                  {state.status === "available" ? state.source.title : "Source"}{" "}
                  ↗
                </a>
              ) : (
                <span className="viewer-source-tag">User-supplied CIF</span>
              )}
            </p>
          )}
        </div>
        <div className="structure-head-actions">
          {state && (
            <Button kind="ghost" onClick={exportCif}>
              Export CIF
            </Button>
          )}
          <Button kind="ghost" onClick={() => setChanging(!changing)}>
            {changing ? "Hide structure options" : "Change structure"}
          </Button>
        </div>
      </header>
      {exportError && <p role="alert">{exportError}</p>}
      {variants.length > 1 && (
        <div
          className="viewer-polymorph"
          role="group"
          aria-label="Verified polymorph selection"
        >
          {variants.map((item) => (
            <button
              key={item.id}
              aria-pressed={!packet && record?.id === item.id}
              onClick={() => useBundle(item.id)}
            >
              {item.phase}
              <span>{item.state.source.title}</span>
            </button>
          ))}
        </div>
      )}
      {progress && (
        <div className="structure-progress" role="status">
          <span className="structure-progress-bar" aria-hidden="true" />
          <p>{progress}</p>
          <p className="micro-copy">Your prediction does not wait for this.</p>
        </div>
      )}
      {unavailable && (
        <div className="structure-unavailable" role="status">
          <p>
            <b>
              {auto?.status === "failed"
                ? "Structure lookup unavailable."
                : "No verified structure to display."}
            </b>{" "}
            {unavailableText}
          </p>
          <div className="inline-actions">
            {onLookup && (
              <Button onClick={onLookup}>
                {auto ? "Search again" : "Find a crystal structure"}
              </Button>
            )}
            <Button kind="ghost" onClick={() => setChanging(true)}>
              Import a CIF file
            </Button>
          </div>
        </div>
      )}
      {changing && (
        <div className="structure-options">
          <DynamicStructures
            context={context}
            contextKey={contextKey}
            selectionEpoch={selectionEpoch}
            selected={packet}
            offline={offline}
            initialSearch={
              auto && "search" in auto && auto.search ? auto.search : null
            }
            onRecord={(value, requestKey, ticket) => {
              if (
                requestKey !== currentKey.current ||
                ticket !== currentTicket.current
              )
                return;
              setDynamic({ key: requestKey, packet: value });
              attach(value, requestKey, ticket);
            }}
          />
          {packet && (
            <Button onClick={() => useBundle(variants[0]?.id ?? "")}>
              {variants.length
                ? "Return to verified offline catalogue"
                : "Clear selected structural display"}
            </Button>
          )}
        </div>
      )}
      {packet &&
        !savedSelection?.cifBase64 &&
        !savedSelection?.attachmentError &&
        onSelection && (
          <p role="status" className="micro-copy">
            Attaching the CIF file to this session…
          </p>
        )}
      {packet && savedPacket && savedSelection?.cifBase64 && (
        <p className="saved-cif-status micro-copy" role="status">
          CIF file attached to this session — save the project to keep it.
        </p>
      )}
      {savedSelection?.attachmentError && (
        <p role="alert">{savedSelection.attachmentError}</p>
      )}
      {state && <CrystalViewer state={state} theme={theme} />}
      {state && parameters && (
        <div className="viewer-record-facts">
          <div>
            <span>Space group</span>
            <strong>{spaceGroup}</strong>
          </div>
          <div>
            <span>Unit cell / Å</span>
            <strong>
              {parameters
                .slice(0, 3)
                .map((value) => Number(value.toFixed(5)))
                .join(" · ")}
            </strong>
          </div>
          <div>
            <span>Cell angles / °</span>
            <strong>{parameters.slice(3).join(" · ")}</strong>
          </div>
        </div>
      )}
      {state && (
        <p className="viewer-structure-boundary">
          An independent experimental reference for orientation — not used by
          the model, and not necessarily the phase behind the predicted value.
        </p>
      )}
      {state && conditions && (
        <p className="viewer-record-condition">
          {conditions}
          {packet && " Conditions apply to the reference only."}
        </p>
      )}
      {state && (
        <details className="viewer-source-details structure-why">
          <summary>Why this structure?</summary>
          <div>
            <p className="d-lede">
              {automatic
                ? `Chosen automatically from ${automatic.considered} COD record${automatic.considered === 1 ? "" : "s"} with this exact composition, after verifying ${automatic.attempted}.`
                : packet
                  ? packet.record.kind === "user"
                    ? "You imported this file."
                    : "You chose this record."
                  : "A bundled reference that matches the formula and has a documented source."}
            </p>
            {automatic && automatic.reasons.length > 0 && (
              <ul className="d-list checks">
                {automatic.reasons.map((r) => (
                  <li key={r}>{r}</li>
                ))}
              </ul>
            )}
            <h3 className="d-heading">How records are ranked</h3>
            <ul className="d-list">
              <li>
                <b>Must match.</b> Exact composition, in an ordered, fully
                occupied CIF that passes verification.
              </li>
              <li>
                <b>Order.</b> Bundled references, then COD records measured at
                273–313 K, then records with no reported temperature.
              </li>
              <li>
                <b>Tie-breaks.</b> Named phases and dated references first, then
                the lowest COD ID.
              </li>
              <li>
                <b>Limits.</b> Up to 24 records ranked and 3 new CIFs downloaded
                per lookup.
              </li>
            </ul>
            <p className="d-note">
              Ranking reflects how well a record is documented, not which phase
              is stable.
            </p>
          </div>
        </details>
      )}
      {!packet && record && (
        <details className="viewer-source-details">
          <summary>Structural source &amp; experimental details</summary>
          <div>
            <dl className="d-facts">
              {record.crystalSystem && (
                <div>
                  <dt>Crystal system</dt>
                  <dd>{record.crystalSystem}</dd>
                </div>
              )}
              <div>
                <dt>Occupancy</dt>
                <dd>{record.occupancyNote}</dd>
              </div>
              <div>
                <dt>Reference</dt>
                <dd>{record.reference}</dd>
              </div>
              <div>
                <dt>Licence</dt>
                <dd>{record.state.source.localUsePermission}</dd>
              </div>
              <div>
                <dt>Files</dt>
                <dd className="d-links">
                  <a href={`/structures/cod/${record.id}.cif`} download>
                    Original COD CIF ↓
                  </a>
                  <a
                    href={record.retrievedFrom}
                    target="_blank"
                    rel="noreferrer"
                  >
                    Retrieval mirror ↗
                  </a>
                </dd>
              </div>
              <div>
                <dt>SHA-256</dt>
                <dd>
                  <Hash value={record.sourceSha256} />
                </dd>
              </div>
            </dl>
            <p className="d-note">
              The record shows no phase stability, synthesis feasibility or
              structure-specific property.
            </p>
          </div>
        </details>
      )}
      {packet && (
        <details
          className="viewer-source-details"
          data-testid="dynamic-structure-provenance"
        >
          <summary>Structural source &amp; experimental details</summary>
          <div>
            <dl className="d-facts">
              <div>
                <dt>Source</dt>
                <dd>
                  {packet.record.kind === "cod"
                    ? `Crystallography Open Database · record ${packet.record.provider_id}`
                    : "User-supplied local CIF; it is not an independently documented database assignment."}
                </dd>
              </div>
              {packet.record.filename && (
                <div>
                  <dt>Local filename</dt>
                  <dd>{packet.record.filename}</dd>
                </div>
              )}
              {packet.record.metadata.reference && (
                <div>
                  <dt>Reference</dt>
                  <dd>{packet.record.metadata.reference}</dd>
                </div>
              )}
              {packet.record.metadata.licence && (
                <div>
                  <dt>Licence</dt>
                  <dd>{packet.record.metadata.licence}</dd>
                </div>
              )}
              <div>
                <dt>
                  {packet.record.kind === "cod" ? "Retrieved" : "Imported"}
                </dt>
                <dd>
                  {new Intl.DateTimeFormat(undefined, {
                    dateStyle: "medium",
                  }).format(new Date(packet.record.retrieved_at))}
                </dd>
              </div>
              <div>
                <dt>SHA-256</dt>
                <dd>
                  <Hash value={packet.record.cif_sha256} />
                </dd>
              </div>
            </dl>
            {packet.record.metadata.qualifications.length > 0 && (
              <ul className="d-list limits">
                {packet.record.metadata.qualifications.map((text, index) => (
                  <li key={index}>{text}</li>
                ))}
              </ul>
            )}
          </div>
        </details>
      )}
      <p className="structure-disclosure">
        <span>
          Structure lookups send only the formula to the Crystallography Open
          Database (COD).
        </span>
        <label>
          <input
            type="checkbox"
            checked={offline}
            onChange={(e) => onOffline?.(e.target.checked)}
          />{" "}
          {import.meta.env.VITE_HOSTED
            ? "Skip external COD searches"
            : "Offline only"}
        </label>
      </p>
    </section>
  );
}

/** A digest shortened for reading; the full value stays selectable via title. */
function Hash({ value }: { value: string }) {
  return (
    <code className="d-hash" title={value} translate="no">
      {value.length > 20 ? `${value.slice(0, 12)}…${value.slice(-8)}` : value}
    </code>
  );
}
