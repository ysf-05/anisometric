import { ChemicalDifference } from "./CompositionViews";
import { countUsage } from "../data/usage";
import { useEffect, useRef, useState } from "react";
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
import { niceScale, scaleTickDecimals } from "./chartScale";
import type { Investigation, StructureSelection } from "../data/projects";
import { curatedRecords } from "../integration/curatedCatalogue";
import "./guidance.css";
import { GenerationTag } from "./VersionContext";
import {
  compatibleInterval,
  generationLabel,
  isV2,
  identityText,
} from "../data/version";

// Presentation only; saved packets and exports retain their original values.
const propertyLabel = (response: PredictionResponse) =>
  response.units === "K" ? "Tc, K" : `band gap, ${response.units}`;
const numberText = (value: number | null | undefined) =>
  value == null ? "Unavailable" : value.toFixed(3);

export default function MaterialComparison({
  example = false,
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
  example?: boolean;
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
  // One choice per material: a saved investigation and a shortlist entry for
  // the same property, model and composition are the same thing to compare.
  type Choice = {
    id: string;
    ids: string[];
    material: SavedMaterial;
    label: string;
    listed: boolean;
  };
  const byMaterial = new Map<string, Choice>();
  const offer = (
    id: string,
    material: SavedMaterial,
    label: string,
    listed: boolean,
  ) => {
    const key = materialKey(material.response, material.row);
    const known = byMaterial.get(key);
    if (!known)
      return void byMaterial.set(key, {
        id,
        ids: [id],
        material,
        label,
        listed,
      });
    known.ids.push(id);
    known.listed ||= listed;
    // Keep the entry the saved selection already refers to.
    if (!selections.includes(known.id) && selections.includes(id)) {
      known.id = id;
      known.material = material;
    }
  };
  for (const inv of investigations) {
    const row = inv.response.results.find((r) => r.row_index === inv.rowIndex);
    if (row && !row.error)
      offer(
        inv.id,
        {
          response: inv.response,
          row,
          origin: inv.origin,
          structure: inv.structure,
        },
        inv.name,
        false,
      );
  }
  for (const [id, material] of Object.entries(shortlist))
    offer("shortlist:" + id, material, material.row.original_formula!, true);
  const choices = [...byMaterial.values()];
  const chosen = (c: Choice) => c.ids.some((id) => selections.includes(id));
  const [highlight, setHighlight] = useState<string | null>(null);
  const selected = choices.filter(chosen);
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
              ? "Deselect a material to add another."
              : ""))}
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
    let variants: ReturnType<typeof curatedRecords> = [];
    try {
      variants = curatedRecords(m.response, m.row);
    } catch {
      // No validated display association for this record: show none, never guess.
      variants = [];
    }
    const r = variants.find((v) => v.id === s?.bundledId) ?? variants[0];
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
  const interval = (m: SavedMaterial) => compatibleInterval(m.response, m.row);
  // Version 2 removed ensemble spread, error scale and analogue correction;
  // their rows appear only when every compared material is a Version 1 record.
  const version1Only =
    selected.length > 0 && selected.every((c) => !isV2(c.material.response));
  const rows = (
    entries: [string, (m: SavedMaterial) => string][],
  ): [string, (m: SavedMaterial) => string][] => entries;
  const essential = rows([
    [
      "Predicted value",
      (m) => `${numberText(m.row.point!.base)} ${m.response.units}`,
    ],
    [
      "Prediction interval",
      (m) => {
        const i = interval(m);
        return i
          ? `${numberText(i.lower)}–${numberText(i.upper)} ${m.response.units}; nominal ${Math.round(i.level * 100)}%; width ${numberText(i.upper - i.lower)}`
          : m.response.units === "K"
            ? "None (no calibrated Tc interval)"
            : "Unavailable; no inherited interval";
      },
    ],
    ...(version1Only
      ? rows([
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
        ])
      : rows([
          [
            "Chemical support",
            (m) => {
              const s = m.row.chemical_support;
              if (!s || !("cautions" in s)) return "Unavailable";
              const notes = [
                s.unseen_elements.length
                  ? `unseen: ${s.unseen_elements.join(", ")}`
                  : "",
                s.imputed_descriptor_count
                  ? `${s.imputed_descriptor_count}/${s.descriptor_count} descriptors filled in`
                  : "",
                s.familiar_system ? "" : "unfamiliar chemical system",
              ].filter(Boolean);
              return notes.length ? notes.join("; ") : "No caution";
            },
          ],
        ])),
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
        `${m.row.canonical_id}; ${m.row.chemical_system}; original row ${m.row.row_index + 1}, user ${m.row.user_id}`,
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
    ["Dataset DOI", (m) => m.response.provenance.dataset_doi],
    [
      "Data and limitations",
      (m) =>
        [
          identityText(m.row, m.response)?.detail,
          ...m.row.warnings
            .filter(
              (w) =>
                !isV2(m.response) ||
                !["known_training", "calibration_cohort"].includes(w.code),
            )
            .map((w) => w.message),
        ]
          .filter(Boolean)
          .join(" ") || "No additional warnings.",
    ],
  ]);
  // Shared axis for the side-by-side interval chart (display only).
  const shown = okay && selected.length >= 2 ? selected : [];
  // Count a displayed material set once. Selection IDs stay in this component.
  const comparisonKey =
    !example && shown.length
      ? JSON.stringify(shown.map((c) => c.id).sort())
      : "";
  const lastComparison = useRef("");
  useEffect(() => {
    if (comparisonKey && comparisonKey !== lastComparison.current)
      countUsage("comparison");
    lastComparison.current = comparisonKey;
  }, [comparisonKey]);
  const lows = shown.map(
    (c) => interval(c.material)?.lower ?? c.material.row.point!.base,
  );
  const highs = shown.map(
    (c) => interval(c.material)?.upper ?? c.material.row.point!.base,
  );
  const axisLow = Math.min(0, ...lows);
  const axisHigh = Math.max(1, ...highs);
  const values = shown.map((c) => c.material.row.point!.base);
  const separation = Math.max(...values) - Math.min(...values);
  const scale = niceScale(axisLow, axisHigh);
  const pct = (v: number) =>
    `${((v - scale.min) / (scale.max - scale.min)) * 100}%`;
  const tickDecimals = scaleTickDecimals(scale.ticks);
  const tickText = (tick: number) => tick.toFixed(tickDecimals);
  const domainText = (value: number) =>
    value.toFixed(Math.max(1, tickDecimals));
  return (
    <div className="material-comparison page-enter">
      {!example && (
        <>
          <div className="workspace-intro">
            <div>
              <p className="eyebrow">COMPARE</p>
              <h1>
                {shown.length > 1
                  ? "Compare predictions."
                  : "Compare materials side by side."}
              </h1>
              {shown.length > 1 && (
                <div className="estimate-spread">
                  <strong>
                    {separation.toFixed(3)}{" "}
                    <small>{shown[0].material.response.units}</small>
                  </strong>
                  <span>
                    Difference between{" "}
                    {shown.length === 2 ? "the two" : "highest and lowest"}{" "}
                    estimates
                  </span>
                </div>
              )}
              {shown.length < 2 && <p>Choose two to four materials.</p>}
            </div>
          </div>
          <fieldset className="comparison-choices">
            <legend>Materials to compare</legend>
            {choices.length ? (
              choices.map((c) => (
                <label key={c.id}>
                  <input
                    type="checkbox"
                    checked={chosen(c)}
                    disabled={!chosen(c) && selected.length >= 4}
                    onChange={() =>
                      onSelections(
                        chosen(c)
                          ? selections.filter((id) => !c.ids.includes(id))
                          : [...selections, c.id],
                      )
                    }
                  />
                  <span>
                    {c.label} · {propertyLabel(c.material.response)}
                    {c.listed ? " · shortlisted" : ""}
                  </span>{" "}
                  <GenerationTag response={c.material.response} />
                </label>
              ))
            ) : (
              <div className="comparison-empty">
                <p>
                  {onAdd || onExample ? (
                    <>
                      Nothing to compare yet. Add a material below, use{" "}
                      <b>Add to comparison</b> on any investigation, or start
                      with an example.
                    </>
                  ) : (
                    "No saved investigations or shortlisted materials to compare."
                  )}
                </p>
                {onExample && (
                  <Button onClick={onExample}>Compare GaAs and GaN</Button>
                )}
              </div>
            )}
          </fieldset>
        </>
      )}
      {addForm}
      {selected.length > 0 && !okay && (
        <p role="alert">
          {new Set(selected.map((c) => c.material.response.schema_version))
            .size > 1
            ? "Historical results can only be compared with each other. Predict those formulas again to compare them with new estimates."
            : "These estimates cannot be compared. Choose the same property and model for all materials."}
        </p>
      )}
      {choices.length > 0 && selected.length < 2 && (
        <p role="status" className="comparison-hint">
          {selected.length === 1
            ? onAdd
              ? "Add or tick one more material to compare."
              : "Tick one more saved material to compare."
            : "Tick at least two compatible materials."}
        </p>
      )}
      {shown.length >= 2 && (
        <>
          {shown.every((c) => c.material.response.mode === "live") && (
            <>
              <button
                className="text-link print-action"
                onClick={() => window.print()}
              >
                Print comparison
              </button>
              <section className="comparison-print">
                <h1>Anisometric · material comparison</h1>
                <p>
                  Composition estimates. Structures, phases and processing
                  conditions are outside the model. These values cannot
                  establish experimental performance or synthesis feasibility.
                </p>
                {shown.map(({ id, material: m }) => {
                  const band = interval(m);
                  return (
                    <div key={id}>
                      <h2>
                        {m.row.original_formula} ·{" "}
                        {numberText(m.row.point?.base)} {m.response.units}
                      </h2>
                      <p>
                        {band
                          ? `Nominal ${Math.round(100 * band.level)}% prediction interval ${numberText(band.lower)}–${numberText(band.upper)} ${m.response.units}`
                          : m.response.units === "K"
                            ? "Conditional on known superconductivity. No calibrated interval."
                            : "No compatible interval."}
                      </p>
                      <p>
                        {generationLabel(m.response)} · Dataset DOI{" "}
                        {m.response.provenance.dataset_doi}
                        {m.response.provenance.serving_manifest_sha256}
                      </p>
                    </div>
                  );
                })}
                <p>
                  Nominal coverage describes repeated use under exchangeability.
                  It gives no probability for a single material and may fail
                  under chemistry shift. Overlap alone cannot settle the
                  ordering. Historical snapshots retain their original values
                  and have not been reverified.
                </p>
              </section>
            </>
          )}
          <figure
            className="comparison-chart"
            aria-label="Predicted values and prediction intervals on a shared axis"
          >
            <div className="instrument-cap">
              <span>Predicted values</span>
              <span>{shown[0].material.response.units}</span>
            </div>
            {shown.map((c) => {
              const m = c.material,
                i = interval(m);
              return (
                <button
                  type="button"
                  key={c.id}
                  className="comparison-chart-row"
                  aria-label={"Highlight " + c.label + " in comparison tables"}
                  aria-pressed={highlight === c.id}
                  onClick={() => setHighlight(highlight === c.id ? null : c.id)}
                >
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
                </button>
              );
            })}
            <div
              className="comparison-chart-axis"
              role="group"
              aria-label={`Axis ticks in ${shown[0].material.response.units}`}
            >
              <span aria-hidden="true" />
              <div className="comparison-chart-axis-track">
                {scale.ticks.map((tick, index) => (
                  <span
                    key={tick}
                    className={`comparison-chart-axis-tick${index === 0 ? " comparison-chart-axis-tick-start" : index === scale.ticks.length - 1 ? " comparison-chart-axis-tick-end" : ""}`}
                    style={{ left: pct(tick) }}
                  >
                    <i aria-hidden="true" />
                    <span>{tickText(tick)}</span>
                  </span>
                ))}
              </div>
              <span aria-hidden="true" />
            </div>
            <figcaption>
              <span>Select a row to highlight its table column.</span>
              <span>
                {domainText(scale.min)}–{domainText(scale.max)}{" "}
                {shown[0].material.response.units}
              </span>
              <span>
                ● predicted value · bar: prediction interval
                {(() => {
                  const levels = new Set(
                    shown
                      .map((c) => interval(c.material)?.level)
                      .filter((v) => v !== undefined),
                  );
                  return levels.size === 1
                    ? ` (nominal ${Math.round([...levels][0]! * 100)}%)`
                    : levels.size > 1
                      ? " (levels differ; see table)"
                      : "";
                })()}
              </span>
            </figcaption>
          </figure>
          <ChemicalDifference
            materials={shown.map((c) => c.material)}
            highlight={shown.findIndex((c) => c.id === highlight)}
          />{" "}
          <div
            className="table-scroll"
            tabIndex={0}
            role="region"
            aria-label="Material comparison table"
          >
            <table>
              <thead>
                <tr>
                  <th scope="col">Evidence</th>
                  {selected.map((c) => (
                    <th
                      scope="col"
                      data-highlight={highlight === c.id}
                      key={c.id}
                    >
                      <Formula value={c.material.row.original_formula!} />
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {essential.map(([label, render]) => (
                  <tr key={label}>
                    <th scope="row">{label}</th>
                    {selected.map((c) => (
                      <td key={c.id} data-highlight={highlight === c.id}>
                        {render(c.material)}
                      </td>
                    ))}
                  </tr>
                ))}
                {!example && (
                  <tr>
                    <th scope="row">Actions</th>
                    {selected.map((c) => (
                      <td key={c.id} data-highlight={highlight === c.id}>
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
                )}
              </tbody>
            </table>
          </div>
          <details className="stage-technical comparison-technical">
            <summary>Technical comparison</summary>
            <p className="d-lede">
              Values use six significant figures. Saved records and exports keep
              full precision.
            </p>
            <div
              className="table-scroll"
              tabIndex={0}
              role="region"
              aria-label="Technical comparison table"
            >
              <table>
                <thead>
                  <tr>
                    <th scope="col">Evidence</th>
                    {selected.map((c) => (
                      <th
                        data-highlight={highlight === c.id}
                        key={c.id}
                        scope="col"
                      >
                        <Formula value={c.material.row.original_formula!} />
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {technical.map(([label, render]) => (
                    <tr key={label}>
                      <th scope="row">{label}</th>
                      {selected.map((c) => (
                        <td key={c.id} data-highlight={highlight === c.id}>
                          {render(c.material)}
                        </td>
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
