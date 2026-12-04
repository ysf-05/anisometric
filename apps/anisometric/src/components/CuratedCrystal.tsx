import { useRef, useState } from "react";
import type { PredictionResponse, PredictionRow } from "../data/live";
import type { Theme, Accent } from "../brand";
import { curatedRecords } from "../integration/curatedCatalogue";
import { explorationKey } from "../data/exploration";
import { structural } from "../data/structures";
import type { StructureSelection } from "../data/projects";
import type { RecordPacket } from "../data/structures";
import CrystalViewer from "../viewer/CrystalViewer";
import type { CrystalRecord } from "../viewer/model";
import DynamicStructures from "./DynamicStructures";
import { Button } from "./ui";
import "../viewer/viewer.css";

export default function CuratedCrystal({
  response,
  row,
  theme,
  accent,
  savedSelection,
  onSelection,
}: {
  savedSelection?: StructureSelection;
  onSelection?: (v: StructureSelection) => void;
  response: PredictionResponse;
  row: PredictionRow;
  theme: Theme;
  accent: Accent;
}) {
  const [selected, setSelected] = useState(""),
    [dynamic, setDynamic] = useState<{
      key: string;
      packet: RecordPacket;
    } | null>(null),
    [selectionEpoch, setSelectionEpoch] = useState(0);
  const contextKey = `${explorationKey(response)}:${row.row_index}:${row.user_id}:${row.original_formula}`;
  const currentKey = useRef(contextKey),
    currentTicket = useRef(0);
  currentKey.current = contextKey;
  const packet =
    savedSelection?.packet?.canonical_id === row.canonical_id &&
    savedSelection.packet.property_id === response.property_id
      ? savedSelection.packet
      : dynamic?.key === contextKey
        ? dynamic.packet
        : null;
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
  const record =
    variants.find(
      (item) => item.id === (savedSelection?.bundledId ?? selected),
    ) ?? variants[0];
  const state = packet?.record.display ??
    record?.state ?? {
      status: "unavailable" as const,
      reason:
        problem ||
        "No independently verified structure is currently available for this composition in the small bundled catalogue. This does not mean that no structure exists elsewhere. Search COD or import a suitable local CIF independently.",
    };
  const sourceLink = packet
    ? packet.record.source_url
    : record?.state.source.reference;
  const title = packet
    ? (packet.record.metadata.name ??
      (packet.record.kind === "cod"
        ? `COD ${packet.record.provider_id}`
        : "User-supplied CIF"))
    : (record?.phase ?? "Structure reference");
  const parameters =
    packet?.record.metadata.cell_parameters ?? record?.cellParameters;
  const useBundle = (id: string) => {
    setSelected(id);
    onSelection?.({ bundledId: id });
    setDynamic(null);
    currentTicket.current += 1;
    setSelectionEpoch(currentTicket.current);
  };
  return (
    <section
      className="viewer-structure"
      aria-label="Independent verified crystallography"
    >
      <div className="viewer-section-top">
        <div>
          <p className="eyebrow">INDEPENDENT CRYSTALLOGRAPHY</p>
          <h2>{title}</h2>
        </div>
        {state.status === "available" &&
          (sourceLink ? (
            <a
              className="viewer-source-tag"
              href={sourceLink}
              target="_blank"
              rel="noreferrer"
            >
              {state.source.title} ↗
            </a>
          ) : (
            <span className="viewer-source-tag">User-supplied CIF</span>
          ))}
      </div>
      {variants.length > 1 && (
        <div
          className="viewer-polymorph"
          role="group"
          aria-label="Verified polymorph selection"
        >
          {variants.map((item) => (
            <button
              key={item.id}
              aria-pressed={!packet && record.id === item.id}
              onClick={() => useBundle(item.id)}
            >
              {item.phase}
              <span>{item.state.source.title}</span>
            </button>
          ))}
        </div>
      )}
      <p className="viewer-structure-boundary">
        Independent display reference, not predicted by the model or used as a
        model input. Changing the record does not change the composition
        prediction.
      </p>
      <DynamicStructures
        context={{
          formula: row.original_formula!,
          property_id: response.property_id!,
          canonical_id: row.canonical_id!,
        }}
        contextKey={contextKey}
        selectionEpoch={selectionEpoch}
        selected={packet}
        savedCifBase64={savedSelection?.cifBase64}
        onRecord={(value, requestKey, ticket) => {
          if (
            requestKey !== currentKey.current ||
            ticket !== currentTicket.current
          )
            return;
          setDynamic({ key: requestKey, packet: value });
          onSelection?.({ packet: value });
          if (onSelection) {
            const context = {
              formula: row.original_formula!,
              property_id: response.property_id!,
              canonical_id: row.canonical_id!,
            };
            void structural
              .export(context, value.record_key, new AbortController().signal)
              .then((bytes) => {
                if (
                  requestKey !== currentKey.current ||
                  ticket !== currentTicket.current
                )
                  return;
                const data = new Uint8Array(bytes);
                let binary = "";
                for (let i = 0; i < data.length; i += 32768)
                  binary += String.fromCharCode(...data.subarray(i, i + 32768));
                onSelection({ packet: value, cifBase64: btoa(binary) });
              })
              .catch(() => {
                if (
                  requestKey === currentKey.current &&
                  ticket === currentTicket.current
                )
                  onSelection({
                    packet: value,
                    attachmentError:
                      "CIF bytes could not be attached. Metadata is retained; retry record selection while its cache is available.",
                  });
              });
          }
        }}
      />
      {packet &&
        !savedSelection?.cifBase64 &&
        !savedSelection?.attachmentError &&
        onSelection && (
          <p role="status">
            Structural metadata selected; CIF bytes are not yet attached to the
            project. Save after attachment finishes for cache-independent
            export.
          </p>
        )}
      {packet && savedSelection?.cifBase64 && (
        <p className="saved-cif-status" role="status">
          Original CIF bytes attached to this research session; save the project
          to retain them.
        </p>
      )}
      {savedSelection?.attachmentError && (
        <p role="alert">{savedSelection.attachmentError}</p>
      )}
      {packet && (
        <Button onClick={() => useBundle(record?.id ?? "")}>
          {record
            ? "Return to verified offline catalogue"
            : "Clear selected structural display"}
        </Button>
      )}
      <CrystalViewer state={state} theme={theme} accent={accent} />
      {parameters && (
        <div className="viewer-record-facts">
          <div>
            <span>Space group</span>
            <strong>
              {packet?.record.metadata.space_group ?? record?.spaceGroup}
            </strong>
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
      {!packet && record && (
        <>
          <p className="viewer-record-condition">{record.qualification}</p>
          <details className="viewer-source-details">
            <summary>
              Structural source &amp; experimental details <span>↗</span>
            </summary>
            <div>
              {record.crystalSystem && (
                <p>Crystal system: {record.crystalSystem}.</p>
              )}
              <p>{record.occupancyNote}</p>
              <p>{record.reference}</p>
              <p>{record.state.source.localUsePermission}</p>
              <p>
                <a href={`/structures/cod/${record.id}.cif`} download>
                  Original COD CIF ↓
                </a>
                <span className="viewer-divider">/</span>
                <a href={record.retrievedFrom} target="_blank" rel="noreferrer">
                  Retrieval mirror ↗
                </a>
              </p>
              <p>
                Source SHA-256: <code>{record.sourceSha256}</code>
              </p>
              <p>
                The displayed record is not necessarily associated with the
                original training measurement. It establishes no phase
                stability, synthesis feasibility or structure-specific property.
              </p>
            </div>
          </details>
        </>
      )}
      {packet && (
        <>
          <p className="viewer-record-condition">
            {packet.record.metadata.conditions.length
              ? packet.record.metadata.conditions
                  .map(
                    (condition) =>
                      `${condition.tag}: ${condition.value} ${condition.units}`,
                  )
                  .join(" · ")
              : "No measurement conditions supplied in this CIF."}{" "}
            Source conditions do not describe the composition prediction.
          </p>
          <details
            className="viewer-source-details"
            data-testid="dynamic-structure-provenance"
          >
            <summary>
              Structural source &amp; experimental details <span>↗</span>
            </summary>
            <div>
              <p>
                {packet.record.kind === "cod"
                  ? `COD record ${packet.record.provider_id}; destination ${packet.record.provider_destination}.`
                  : "User-supplied local CIF; it is not an independently documented database assignment."}
              </p>
              {packet.record.filename && (
                <p>Local filename: {packet.record.filename}</p>
              )}
              <p>{packet.record.metadata.reference}</p>
              <p>{packet.record.metadata.licence}</p>
              <p>
                Retrieved/imported: {packet.record.retrieved_at}. Access status:{" "}
                {packet.status}.
              </p>
              <p>Conversion: {packet.record.conversion_version}.</p>
              <p>
                Original CIF SHA-256: <code>{packet.record.cif_sha256}</code>
              </p>
              <ul>
                {packet.record.metadata.qualifications.map((text, index) => (
                  <li key={index}>{text}</li>
                ))}
              </ul>
            </div>
          </details>
        </>
      )}
    </section>
  );
}
