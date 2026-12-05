import { Button, Formula, Notice } from "./ui";
import { compatible } from "../data/projects";
import { materialKey } from "../data/live";
import type {
  PredictionResponse,
  PredictionRow,
  SavedMaterial,
} from "../data/live";
import type { Investigation, StructureSelection } from "../data/projects";
import { curatedRecords } from "../integration/curatedCatalogue";

// Presentation only; saved packets and exports retain their original values.
const numberText = (value: number | null | undefined) =>
  value == null ? "Unavailable" : value.toPrecision(6);

export default function MaterialComparison({
  investigations,
  shortlist,
  selections,
  onSelections,
  structures,
  onShortlist,
  onInspect,
}: {
  investigations: Investigation[];
  shortlist: Record<string, SavedMaterial>;
  selections: string[];
  onSelections: (s: string[]) => void;
  structures: Record<string, StructureSelection>;
  onShortlist: (
    r: PredictionResponse,
    row: PredictionRow,
    selection?: StructureSelection,
  ) => void;
  onInspect: (
    r: PredictionResponse,
    row: PredictionRow,
    selection?: StructureSelection,
  ) => void;
}) {
  const choices: { id: string; material: SavedMaterial; label: string }[] = [];
  for (const inv of investigations) {
    const row = inv.response.results.find((r) => r.row_index === inv.rowIndex);
    if (row && !row.error)
      choices.push({
        id: inv.id,
        material: {
          response: inv.response,
          row,
          origin: inv.origin,
          structure: inv.structure,
        },
        label: inv.name,
      });
  }
  for (const [id, material] of Object.entries(shortlist))
    choices.push({
      id: "shortlist:" + id,
      material,
      label: material.row.original_formula! + " · shortlist",
    });
  const selected = choices.filter((c) => selections.includes(c.id));
  const okay = compatible(selected.map((c) => c.material));
  function structure(m: SavedMaterial) {
    if (m.response.mode !== "live") return null;
    const s = m.structure ?? structures[materialKey(m.response, m.row)];
    if (s?.packet) {
      const r = s.packet.record;
      return {
        name: r.metadata.name ?? r.provider_id,
        reference: r.metadata.reference,
        cell: r.metadata.cell_parameters.join(" · "),
        space: r.metadata.space_group,
        conditions:
          r.metadata.conditions
            .map((c) => `${c.tag}: ${c.value} ${c.units}`)
            .join("; ") || "Unreported",
        source: r.source_url ?? "User-supplied local CIF",
        hash: r.cif_sha256,
      };
    }
    const variants = curatedRecords(m.response, m.row),
      r = variants.find((v) => v.id === s?.bundledId) ?? variants[0];
    return r
      ? {
          name: r.phase,
          reference: r.reference,
          cell: r.cellParameters.join(" · "),
          space: r.spaceGroup,
          conditions: r.qualification,
          source: r.state.source.reference,
          hash: r.sourceSha256,
        }
      : null;
  }
  return (
    <div className="material-comparison page-enter">
      <div className="workspace-intro">
        <div>
          <p className="eyebrow">COMPARE / EXISTING SCIENTIFIC OUTPUTS</p>
          <h1>Compare with context.</h1>
          <p>
            Select two to four saved investigations or shortlisted candidates.
            No calculation is triggered. Prediction values and fractions use six
            significant figures; saved records and exports retain full values.
          </p>
        </div>
      </div>
      <Notice>
        Compare only the same property, units, model version and serving
        artifact. Structural records can have different measurement conditions;
        their composition predictions are not condition-specific or
        phase-specific measurements. No comparative synthesis or stability claim
        follows.
      </Notice>
      <fieldset className="comparison-choices">
        <legend>Materials to compare</legend>
        {choices.length ? (
          choices.map((c) => (
            <label key={c.id}>
              <input
                type="checkbox"
                checked={selections.includes(c.id)}
                disabled={!selections.includes(c.id) && selected.length >= 4}
                onChange={() =>
                  onSelections(
                    selections.includes(c.id)
                      ? selections.filter((id) => id !== c.id)
                      : [...selections, c.id],
                  )
                }
              />
              {c.label} · {c.material.response.units} ·{" "}
              {c.material.response.model_version}
            </label>
          ))
        ) : (
          <p>Save investigations or add materials to a shortlist first.</p>
        )}
      </fieldset>
      {selected.length > 0 && !okay && (
        <p role="alert">
          Incompatible properties, units, model versions or serving artifacts.
          Choose a compatible group; no mixed comparison is displayed.
        </p>
      )}
      {selected.length < 2 && (
        <p role="status">Choose at least two compatible materials.</p>
      )}
      {okay && selected.length >= 2 && (
        <div
          className="table-scroll"
          tabIndex={0}
          aria-label="Material comparison table"
        >
          <table>
            <thead>
              <tr>
                <th>Evidence</th>
                {selected.map((c) => (
                  <th key={c.id}>
                    <Formula value={c.material.row.original_formula!} />
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {[
                [
                  "Conventional prediction",
                  (m: SavedMaterial) =>
                    `${m.row.point!.base.toPrecision(6)} ${m.response.units}`,
                ],
                [
                  "Compatible conventional interval",
                  (m: SavedMaterial) => {
                    const i = m.row.uncertainty?.intervals.find(
                      (i) =>
                        i.compatible_point === "base" &&
                        i.method === "standard_base" &&
                        i.model_version === m.response.model_version,
                    );
                    return i
                      ? `${numberText(i.lower)}–${numberText(i.upper)} ${m.response.units}; nominal ${i.level * 100}%; width ${numberText(i.upper - i.lower)}`
                      : "Unavailable; no inherited interval";
                  },
                ],
                [
                  "Ensemble sample SD (not calibrated uncertainty)",
                  (m: SavedMaterial) =>
                    numberText(m.row.uncertainty?.ensemble_sd),
                ],
                [
                  "Predicted-error scale",
                  (m: SavedMaterial) =>
                    numberText(m.row.uncertainty?.predicted_error_scale),
                ],
                [
                  "Composition / original identity",
                  (m: SavedMaterial) =>
                    `${m.row.canonical_id}; ${m.row.chemical_system}; original row ${m.row.row_index}, user ${m.row.user_id}`,
                ],
                [
                  "Atomic fractions",
                  (m: SavedMaterial) =>
                    Object.entries(m.row.atomic_fractions ?? {})
                      .map(([e, v]) => `${e}: ${numberText(v)}`)
                      .join("; "),
                ],
                [
                  "Analogue correction (no inherited interval)",
                  (m: SavedMaterial) =>
                    `${numberText(m.row.point?.analogue_corrected)}; selected anchor ${m.row.analogue?.selected_anchor?.canonical_id ?? "none"}; ${m.row.analogue?.relationship ?? "Unsupported"}`,
                ],
                [
                  "Source type",
                  (m: SavedMaterial) =>
                    m.origin?.candidate.sources
                      .map((s) => s.kind + "; " + s.qualification)
                      .join(" | ") ??
                    "User composition; no prepared source provenance",
                ],
                [
                  "Independent structural reference",
                  (m: SavedMaterial) => {
                    const r = structure(m);
                    return r
                      ? `${r.name}; ${r.space}; ${r.source}; ${r.reference}`
                      : "No independently selected structure";
                  },
                ],
                [
                  "Structural cell / conditions",
                  (m: SavedMaterial) => {
                    const r = structure(m);
                    return r
                      ? `${r.cell}; ${r.conditions}. Conditions apply to the reference only.`
                      : "Unknown";
                  },
                ],
                [
                  "Structural checksum",
                  (m: SavedMaterial) => structure(m)?.hash ?? "Unavailable",
                ],
                [
                  "Model / serving artifact",
                  (m: SavedMaterial) =>
                    `${m.response.model_version}; ${m.response.provenance.serving_manifest_sha256}`,
                ],
                [
                  "Identity / limitations",
                  (m: SavedMaterial) =>
                    `${JSON.stringify(m.row.identity_status)}; ${m.row.warnings.map((w) => w.message).join("; ")}`,
                ],
              ].map(([label, render]) => (
                <tr key={label as string}>
                  <th>{label as string}</th>
                  {selected.map((c) => (
                    <td key={c.id}>
                      {(render as (m: SavedMaterial) => string)(c.material)}
                    </td>
                  ))}
                </tr>
              ))}
              <tr>
                <th>Research actions</th>
                {selected.map((c) => (
                  <td key={c.id}>
                    <Button
                      onClick={() =>
                        onInspect(
                          c.material.response,
                          c.material.row,
                          c.material.structure,
                        )
                      }
                    >
                      Inspect {c.material.row.original_formula}
                    </Button>
                    <Button
                      onClick={() =>
                        onShortlist(
                          c.material.response,
                          c.material.row,
                          c.material.structure,
                        )
                      }
                    >
                      {shortlist[
                        materialKey(c.material.response, c.material.row)
                      ]
                        ? "Remove from shortlist"
                        : "Add to shortlist"}
                    </Button>
                  </td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
