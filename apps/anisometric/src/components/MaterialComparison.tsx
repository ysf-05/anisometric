import { useRef, useState } from "react";
import type { PropertyId } from "../brand";
import FormulaSearch from "./FormulaSearch";
import { Button, Formula } from "./ui";
import { compatible } from "../data/projects";
import { materialKey } from "../data/live";
import type {
  PredictionResponse,
  PredictionRow,
  SavedMaterial,
} from "../data/live";
import type { Investigation, StructureSelection } from "../data/projects";
import { curatedRecords } from "../integration/curatedCatalogue";
import "./guidance.css";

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
  onExample,
  onAdd,
  addProperty = "experimental_bandgap_eV",
}: {
  /** Predict a new formula and add it; resolves to an error message or null. */
  onAdd?: (formula: string) => Promise<string | null>;
  /** Property used for suggestions and new predictions. */
  addProperty?: PropertyId;
  /** Guided start: predict two familiar materials and compare them. */
  onExample?: () => void;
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
  const [draft, setDraft] = useState(""),
    [adding, setAdding] = useState(false),
    [addMessage, setAddMessage] = useState<{
      ok: boolean;
      text: string;
    } | null>(null);
  const addTicket = useRef(0);
  function add(formula = draft) {
    if (!onAdd || adding) return;
    const text = formula.trim();
    const ticket = ++addTicket.current;
    setAdding(true);
    setAddMessage(null);
    void onAdd(text).then((problem) => {
      if (ticket !== addTicket.current) return;
      setAdding(false);
      setAddMessage(
        problem
          ? { ok: false, text: problem }
          : { ok: true, text: `${text} added to the comparison.` },
      );
      if (!problem) setDraft("");
    });
  }
  const addForm = onAdd && (
    <form
      className="comparison-add"
      onSubmit={(e) => {
        e.preventDefault();
        add();
      }}
    >
      <label htmlFor="comparison-formula">Add a material</label>
      <div className="comparison-add-row">
        <div className="formula-field">
          <FormulaSearch
            id="comparison-formula"
            value={draft}
            property={addProperty}
            placeholder="Formula, e.g. GaN"
            describedBy="comparison-add-status"
            onChange={(value) => {
              setDraft(value);
              setAddMessage(null);
            }}
            onSelect={(value) => {
              setDraft(value);
              add(value);
            }}
          />
        </div>
        <Button
          kind="primary"
          onClick={() => add()}
          disabled={adding || !draft.trim() || selected.length >= 4}
        >
          {adding ? "Predicting…" : "Predict and add"}
        </Button>
      </div>
      <p
        id="comparison-add-status"
        className={`micro-copy ${addMessage && !addMessage.ok ? "comparison-add-error" : ""}`}
        role={addMessage && !addMessage.ok ? "alert" : "status"}
      >
        {adding
          ? `Predicting ${draft.trim()}…`
          : (addMessage?.text ??
            (selected.length >= 4
              ? "Four materials selected — untick one to add another."
              : "A new live prediction with the same property and model as the materials above."))}
      </p>
    </form>
  );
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
  const interval = (m: SavedMaterial) =>
    m.row.uncertainty?.intervals.find(
      (i) =>
        i.compatible_point === "base" &&
        i.method === "standard_base" &&
        i.model_version === m.response.model_version,
    );
  const rows = (
    entries: [string, (m: SavedMaterial) => string][],
  ): [string, (m: SavedMaterial) => string][] => entries;
  const essential = rows([
    [
      "Predicted value",
      (m) => `${m.row.point!.base.toPrecision(6)} ${m.response.units}`,
    ],
    [
      "Prediction interval",
      (m) => {
        const i = interval(m);
        return i
          ? `${numberText(i.lower)}–${numberText(i.upper)} ${m.response.units}; nominal ${i.level * 100}%; width ${numberText(i.upper - i.lower)}`
          : "Unavailable; no inherited interval";
      },
    ],
    [
      "Model spread (ensemble SD; not calibrated)",
      (m) => numberText(m.row.uncertainty?.ensemble_sd),
    ],
    [
      "Typical error near this value (OOF error scale)",
      (m) => numberText(m.row.uncertainty?.predicted_error_scale),
    ],
    [
      "Related-material adjustment (no interval)",
      (m) =>
        `${numberText(m.row.point?.analogue_corrected)}${m.row.analogue?.selected_anchor ? ` · anchor ${m.row.analogue.selected_anchor.canonical_id}` : ""}`,
    ],
    [
      "Crystal structure reference",
      (m) => {
        const r = structure(m);
        if (!r) return "None selected";
        const cod = /\/cod\/(\d{7})\.html$/.exec(r.source ?? "")?.[1];
        return `${r.name}; ${r.space}; ${cod ? `COD ${cod}` : "user-supplied CIF"}`;
      },
    ],
    [
      "Source",
      (m) =>
        m.origin?.candidate.sources.map((s) => s.kind).join(", ") ??
        "Entered by you",
    ],
  ]);
  const technical = rows([
    [
      "Composition / original identity",
      (m) =>
        `${m.row.canonical_id}; ${m.row.chemical_system}; original row ${m.row.row_index}, user ${m.row.user_id}`,
    ],
    [
      "Atomic fractions",
      (m) =>
        Object.entries(m.row.atomic_fractions ?? {})
          .map(([e, v]) => `${e}: ${numberText(v)}`)
          .join("; "),
    ],
    [
      "Analogue relationship",
      (m) => m.row.analogue?.relationship ?? "Unsupported",
    ],
    [
      "Source qualifications",
      (m) =>
        m.origin?.candidate.sources
          .map((s) => s.kind + "; " + s.qualification)
          .join(" | ") ?? "User composition; no prepared source provenance",
    ],
    [
      "Structural source / reference",
      (m) => {
        const r = structure(m);
        return r
          ? `${r.source}; ${r.reference}`
          : "No independently selected structure";
      },
    ],
    [
      "Structural cell / conditions",
      (m) => {
        const r = structure(m);
        return r
          ? `${r.cell}; ${r.conditions}. Conditions apply to the reference only.`
          : "Unknown";
      },
    ],
    ["Structural checksum", (m) => structure(m)?.hash ?? "Unavailable"],
    [
      "Model / serving artifact",
      (m) =>
        `${m.response.model_version}; ${m.response.provenance.serving_manifest_sha256}`,
    ],
    [
      "Identity / limitations",
      (m) =>
        `${JSON.stringify(m.row.identity_status)}; ${m.row.warnings.map((w) => w.message).join("; ")}`,
    ],
  ]);
  // Shared axis for the side-by-side interval chart (display only).
  const shown = okay && selected.length >= 2 ? selected : [];
  const lows = shown.map(
    (c) => interval(c.material)?.lower ?? c.material.row.point!.base,
  );
  const highs = shown.map(
    (c) => interval(c.material)?.upper ?? c.material.row.point!.base,
  );
  const axisLow = Math.min(0, ...lows),
    axisHigh = Math.max(1, ...highs),
    span = axisHigh - axisLow || 1;
  const pct = (v: number) => `${((v - axisLow) / span) * 100}%`;
  return (
    <div className="material-comparison page-enter">
      <div className="workspace-intro">
        <div>
          <p className="eyebrow">COMPARE</p>
          <h1>Compare materials side by side.</h1>
          <p>
            Choose two to four saved materials. Nothing is recalculated — you
            see exactly what was predicted.
          </p>
        </div>
      </div>
      <fieldset className="comparison-choices">
        <legend>Materials to compare</legend>
        {choices.length ? (
          choices.map((c) => (
            <label key={c.id} title={c.material.response.model_version}>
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
              {c.label} · {c.material.response.units}
            </label>
          ))
        ) : (
          <div className="comparison-empty">
            <p>
              Nothing to compare yet. Add a material below, use{" "}
              <b>Add to comparison</b> on any investigation, or start with an
              example.
            </p>
            {onExample && (
              <Button onClick={onExample}>Compare GaAs and GaN</Button>
            )}
          </div>
        )}
      </fieldset>
      {addForm}
      {selected.length > 0 && !okay && (
        <p role="alert">
          These materials were predicted for different properties or by
          different model versions, so they cannot be compared. Choose a
          compatible group.
        </p>
      )}
      {choices.length > 0 && selected.length < 2 && (
        <p role="status" className="comparison-hint">
          {selected.length === 1
            ? "Add or tick one more material to compare."
            : "Tick at least two compatible materials."}
        </p>
      )}
      {shown.length >= 2 && (
        <>
          <figure
            className="comparison-chart"
            aria-label="Predicted values and prediction intervals on a shared axis"
          >
            {shown.map((c) => {
              const m = c.material,
                i = interval(m);
              return (
                <div key={c.id} className="comparison-chart-row">
                  <span className="comparison-chart-label">
                    <Formula value={m.row.original_formula!} />
                  </span>
                  <span className="comparison-chart-track">
                    {i && (
                      <i
                        className="comparison-chart-interval"
                        style={{
                          left: pct(i.lower),
                          width: `calc(${pct(i.upper)} - ${pct(i.lower)})`,
                        }}
                      />
                    )}
                    <b
                      className="comparison-chart-point"
                      style={{ left: pct(m.row.point!.base) }}
                    />
                  </span>
                  <span className="comparison-chart-value">
                    {m.row.point!.base.toFixed(2)} {m.response.units}
                  </span>
                </div>
              );
            })}
            <figcaption>
              <span>
                {axisLow.toFixed(1)}–{axisHigh.toFixed(1)}{" "}
                {shown[0].material.response.units}
              </span>
              <span>
                ● predicted value · bar: prediction interval (nominal 90%)
              </span>
            </figcaption>
          </figure>
          <p className="micro-copy comparison-note">
            Overlapping intervals mean the model cannot reliably tell these
            materials apart. Crystal structures are independent references and
            may come from different measurement conditions; no stability or
            synthesis comparison follows.
          </p>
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
                {essential.map(([label, render]) => (
                  <tr key={label}>
                    <th>{label}</th>
                    {selected.map((c) => (
                      <td key={c.id}>{render(c.material)}</td>
                    ))}
                  </tr>
                ))}
                <tr>
                  <th>Actions</th>
                  {selected.map((c) => (
                    <td key={c.id}>
                      <div className="comparison-actions">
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
                          kind="ghost"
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
                      </div>
                    </td>
                  ))}
                </tr>
              </tbody>
            </table>
          </div>
          <details className="stage-technical comparison-technical">
            <summary>Technical comparison</summary>
            <p className="micro-copy">
              Values use six significant figures; saved records and exports keep
              full precision.
            </p>
            <div
              className="table-scroll"
              tabIndex={0}
              aria-label="Technical comparison table"
            >
              <table>
                <tbody>
                  {technical.map(([label, render]) => (
                    <tr key={label}>
                      <th>{label}</th>
                      {selected.map((c) => (
                        <td key={c.id}>{render(c.material)}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </>
      )}
    </div>
  );
}
