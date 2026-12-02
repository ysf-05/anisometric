import { useState } from "react";
import type { PredictionResponse, PredictionRow } from "../data/live";
import type { Theme, Accent } from "../brand";
import { curatedRecords } from "../integration/curatedCatalogue";
import CrystalViewer from "../viewer/CrystalViewer";
import type { CrystalRecord } from "../viewer/model";
import "../viewer/viewer.css";

export default function CuratedCrystal({
  response,
  row,
  theme,
  accent,
}: {
  response: PredictionResponse;
  row: PredictionRow;
  theme: Theme;
  accent: Accent;
}) {
  const [selected, setSelected] = useState("");
  let variants: CrystalRecord[] = [],
    problem = "";
  try {
    variants = curatedRecords(response, row);
  } catch (error) {
    problem =
      error instanceof Error
        ? error.message
        : "The display catalogue is unavailable.";
  }
  const record = variants.find((item) => item.id === selected) ?? variants[0];
  return (
    <section
      className="viewer-structure"
      aria-label="Independent verified crystallography"
    >
      <div className="viewer-section-top">
        <div>
          <p className="eyebrow">INDEPENDENT CRYSTALLOGRAPHY</p>
          <h2>{record?.phase ?? "Structure reference"}</h2>
        </div>
        {record && (
          <a
            className="viewer-source-tag"
            href={record.state.source.reference}
            target="_blank"
            rel="noreferrer"
          >
            {record.state.source.title} ↗
          </a>
        )}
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
              aria-pressed={record.id === item.id}
              onClick={() => setSelected(item.id)}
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
      <CrystalViewer
        state={
          record?.state ?? {
            status: "unavailable",
            reason:
              problem ||
              "No independently verified structure is currently available for this composition in the small bundled catalogue. This does not mean that no structure exists elsewhere.",
          }
        }
        theme={theme}
        accent={accent}
      />
      {record && (
        <>
          <div className="viewer-record-facts">
            <div>
              <span>Space group</span>
              <strong>{record.spaceGroup}</strong>
            </div>
            <div>
              <span>Unit cell / Å</span>
              <strong>
                {record.cellParameters
                  .slice(0, 3)
                  .map((value) => Number(value.toFixed(5)))
                  .join(" · ")}
              </strong>
            </div>
            <div>
              <span>Cell angles / °</span>
              <strong>{record.cellParameters.slice(3).join(" · ")}</strong>
            </div>
          </div>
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
    </section>
  );
}
