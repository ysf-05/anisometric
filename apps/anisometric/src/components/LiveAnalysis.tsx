import {
  OperationalEvidence,
  IntervalHistoricalContext,
} from "./ReviewEvidence";
import PredictionInterval from "./PredictionInterval";
import InfoTip from "./InfoTip";
import type { Theme, Accent } from "../brand";
import { properties } from "../brand";
import { Component, lazy, Suspense } from "react";
import type { ReactNode } from "react";
import { reviewEvidence, identityLabel } from "../data/reviewEvidence";
import { compoundName } from "../data/formulaCatalogue";
import type { LookupState } from "../data/structureLookup";
const CuratedCrystal = lazy(() => import("./CuratedCrystal"));
class StructureBoundary extends Component<
  { children: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? (
      <section className="crystal-empty structure-unavailable" role="alert">
        <h2>Structural display unavailable.</h2>
        <p>
          The structure viewer could not load. Your prediction is unaffected.
          Reload the page to try again.
        </p>
      </section>
    ) : (
      this.props.children
    );
  }
}
import "./investigation.css";
import type { PredictionResponse, PredictionRow } from "../data/live";
import type { StructureSelection } from "../data/projects";
import { Button, Formula, Notice } from "./ui";

const ANION_LIKE = new Set([
  "N",
  "P",
  "As",
  "Sb",
  "Bi",
  "O",
  "S",
  "Se",
  "Te",
  "F",
  "Cl",
  "Br",
  "I",
  "H",
  "C",
  "B",
  "Si",
]);

/** Readable integer formula from a canonical identity such as "O:1/2|Zn:1/2". */
export function formulaFromCanonical(canonical: string) {
  const parts = canonical.split("|").map((piece) => {
    const [element, fraction = ""] = piece.split(":");
    const [n, d] = fraction.split("/").map(Number);
    return { element, n, d: d || 1 };
  });
  if (
    parts.some(
      (p) =>
        !p.element ||
        !Number.isInteger(p.n) ||
        !Number.isInteger(p.d) ||
        p.n <= 0,
    )
  )
    return canonical;
  const gcd = (a: number, b: number): number => (b ? gcd(b, a % b) : a);
  const lcm = parts.reduce((m, p) => (m * p.d) / gcd(m, p.d), 1);
  const counts = parts.map((p) => (p.n * lcm) / p.d);
  const common = counts.reduce((g, c) => gcd(g, c));
  return parts
    .map((p, i) => ({ ...p, count: counts[i] / common }))
    .sort(
      (a, b) =>
        Number(ANION_LIKE.has(a.element)) - Number(ANION_LIKE.has(b.element)) ||
        a.element.localeCompare(b.element),
    )
    .map((p) => p.element + (p.count === 1 ? "" : p.count))
    .join("");
}

function identityChip(status: PredictionRow["identity_status"] | undefined) {
  if (!status) return null;
  if (status.known_training)
    return {
      text: "In the training data",
      detail:
        "The model was fitted on this composition, so this prediction is in-sample and likely to look more accurate than it would for a new material.",
    };
  if (status.previously_evaluated)
    return {
      text: "In the evaluation benchmark",
      detail: "This composition was used to evaluate the model historically.",
    };
  if (status.cohorts.length || !status.new_to_dataset)
    return {
      text: "In a benchmark reference set",
      detail: "This composition appears in an available benchmark reference.",
    };
  return {
    text: "Not in the benchmark references",
    detail:
      "Not found in the available frozen reference sets. This is not a novelty claim — the material may be well known elsewhere.",
  };
}

const palette = [
  "var(--accent)",
  "color-mix(in srgb, var(--accent) 50%, var(--bg))",
  "color-mix(in srgb, var(--fg) 60%, var(--bg))",
  "color-mix(in srgb, var(--accent) 25%, var(--bg))",
  "color-mix(in srgb, var(--fg) 30%, var(--bg))",
  "color-mix(in srgb, var(--warning) 60%, var(--bg))",
];

export default function LiveAnalysis({
  response,
  row = response.results[0],
  added,
  onShortlist,
  onSave,
  onCompare,
  onExplore,
  onDiscover,
  theme,
  accent,
  structuralSelection,
  onStructureSelection,
  lookup,
  offline,
  onOffline,
  onLookup,
  historical = false,
  detailed = false,
}: {
  structuralSelection?: StructureSelection;
  onStructureSelection?: (v: StructureSelection) => void;
  response: PredictionResponse;
  row?: PredictionRow;
  added: boolean;
  onShortlist: () => void;
  onSave?: () => void;
  onCompare?: () => void;
  onExplore?: () => void;
  onDiscover?: () => void;
  theme: Theme;
  accent: Accent;
  lookup?: LookupState;
  offline?: boolean;
  onOffline?: (value: boolean) => void;
  onLookup?: () => void;
  historical?: boolean;
  detailed?: boolean;
}) {
  if (!row || row.error || !row.point)
    return (
      <Notice>
        {row?.error
          ? `${row.error.code}: ${row.error.message}`
          : "No prediction was returned for this input."}
      </Notice>
    );
  const interval = row.uncertainty?.intervals.find(
    (i) =>
      i.method === "standard_base" &&
      i.compatible_point === "base" &&
      i.model_version === response.model_version,
  );
  const tc = response.units === "K";
  const spec = properties.find((p) => p.id === response.property_id);
  const propertyName = spec?.label ?? response.property_id;
  const name = compoundName(row.original_formula!);
  const chip = identityChip(row.identity_status);
  const point = row.point.base;
  const corrected = row.point.analogue_corrected;
  const difference = typeof corrected === "number" ? corrected - point : null;
  // A material disagreement is shown prominently; smaller differences stay in
  // the analogue card and technical details.
  const disagrees = !tc && difference !== null && Math.abs(difference) >= 0.1;
  const ev = reviewEvidence;
  const bandGapEvidence =
    !tc &&
    response.property_id === ev.property_id &&
    response.model_version === ev.model_version;
  const operational = bandGapEvidence && point >= 0.8 && point <= 2.5;
  const fmt = (v: number) => `${v.toFixed(2)} ${response.units}`;
  const fractions = Object.entries(row.atomic_fractions ?? {});
  const total = fractions.reduce((a, [, f]) => a + f, 0) || 1;
  return (
    <div className="analysis page-enter live-investigation">
      <header className="material-head">
        <div>
          <p className="eyebrow">{propertyName.toUpperCase()}</p>
          <h1>
            <Formula value={row.original_formula!} />
          </h1>
          <p className="material-subtitle">
            {name && <span className="material-name">{name}</span>}
            {chip && (
              <span className="identity-chip">
                {chip.text}
                <InfoTip label="benchmark status">{chip.detail}</InfoTip>
              </span>
            )}
          </p>
        </div>
        <div className="material-actions">
          <Button kind={added ? "secondary" : "primary"} onClick={onShortlist}>
            {added ? "In shortlist" : "Add to shortlist"}
          </Button>
          {onCompare && <Button onClick={onCompare}>Add to comparison</Button>}
          {onSave && (
            <Button kind="ghost" onClick={onSave}>
              Save investigation
            </Button>
          )}
        </div>
      </header>
      {tc && (
        <Notice>
          This estimates the critical temperature{" "}
          <b>assuming the material is a known superconductor</b>. It cannot
          determine whether this composition is superconducting. Tc has no
          prediction interval, related-material adjustment or discovery ranking.
        </Notice>
      )}
      <div className="investigation-grid">
        <aside
          className="viewer-prediction prediction-card"
          aria-label="Live composition prediction"
        >
          <p className="eyebrow">
            PREDICTED {(spec?.short ?? propertyName).toUpperCase()}
          </p>
          <div className="hero-number">
            {point.toFixed(2)}
            <span>{response.units}</span>
          </div>
          <p className="prediction-caption">
            Estimated from the composition alone — crystal structure and phase
            are not model inputs.
          </p>
          <PredictionInterval
            point={point}
            corrected={disagrees ? corrected : null}
            interval={interval}
            units={response.units}
            description="Composition-only prediction."
          />
          <dl className="prediction-facts">
            <div>
              <dt>
                Prediction interval
                <InfoTip label="the prediction interval">
                  A standard nominal {interval ? interval.level * 100 : 90}%
                  conformal interval around the predicted value. Historically
                  such intervals contained the reported value for{" "}
                  {(
                    ev.overall_interval.values.composition_coverage * 100
                  ).toFixed(0)}
                  % of held-out compositions overall but{" "}
                  {(
                    ev.operational_interval.values.composition_coverage * 100
                  ).toFixed(0)}
                  % of predictions between 0.8 and 2.5 eV. It is not a
                  probability for this material, and coverage can fail for
                  unfamiliar chemistry.
                </InfoTip>
              </dt>
              <dd>
                {interval ? (
                  <>
                    {interval.lower.toFixed(2)}–{interval.upper.toFixed(2)}{" "}
                    {response.units}
                    <small>nominal {interval.level * 100}%</small>
                  </>
                ) : (
                  <small>
                    {tc ? "No calibrated Tc intervals exist" : "Not available"}
                  </small>
                )}
              </dd>
            </div>
            <div>
              <dt>
                Model spread
                <InfoTip label="model spread">
                  Ensemble sample standard deviation: how much the individual
                  models of the ensemble disagree. It describes model
                  variability — not a calibrated uncertainty or a probability.
                </InfoTip>
              </dt>
              <dd>
                {typeof row.uncertainty?.ensemble_sd === "number"
                  ? fmt(row.uncertainty.ensemble_sd)
                  : "Unavailable"}
              </dd>
            </div>
            <div>
              <dt>
                Typical error near this value
                <InfoTip label="typical error">
                  Out-of-fold (OOF) predicted-error scale: the median absolute
                  error of frozen training predictions in the same
                  predicted-value range. A model estimate — not a calibrated
                  interval or probability.
                </InfoTip>
              </dt>
              <dd>
                {typeof row.uncertainty?.predicted_error_scale === "number"
                  ? fmt(row.uncertainty.predicted_error_scale)
                  : "Unavailable"}
              </dd>
            </div>
          </dl>
          {disagrees && (
            <div className="disagreement" role="note">
              <b>
                A related-material adjustment gives {fmt(corrected!)} (
                {difference! > 0 ? "+" : "−"}
                {fmt(Math.abs(difference!))}).
              </b>{" "}
              It is a separate method, not necessarily more accurate, and the
              interval above does not apply to it.
            </div>
          )}
          {bandGapEvidence && (
            <p className="reliability-line">
              {operational ? (
                <>
                  <b>Less reliable range.</b> Past predictions between 0.8 and
                  2.5 eV had a mean absolute error of{" "}
                  {ev.operational.values.mae_eV.toFixed(2)} eV (vs{" "}
                  {ev.primary.values.mae_eV.toFixed(2)} eV overall), and their
                  90% intervals held the reported value{" "}
                  {(
                    ev.operational_interval.values.composition_coverage * 100
                  ).toFixed(0)}
                  % of the time.
                </>
              ) : (
                <>
                  Past mean absolute error:{" "}
                  {ev.primary.values.mae_eV.toFixed(2)} eV across{" "}
                  {ev.primary.values.compositions} held-out compositions.
                  Unfamiliar chemistry can be less accurate.
                </>
              )}
            </p>
          )}
          {!tc && (
            <details
              className="evidence-details"
              key={`evidence-${detailed}`}
              open={detailed}
            >
              <summary>How reliable is this prediction?</summary>
              <OperationalEvidence />
              {interval && (
                <IntervalHistoricalContext response={response} row={row} />
              )}
              <p className="micro-copy">
                The interval belongs to the predicted value only; the
                related-material adjustment does not inherit it. No independent
                external validation has been performed.
              </p>
            </details>
          )}
        </aside>
        <StructureBoundary key={`${response.property_id}:${row.canonical_id}`}>
          <Suspense
            fallback={
              <section className="structure-progress" role="status">
                <p>Loading the structure viewer…</p>
              </section>
            }
          >
            <CuratedCrystal
              savedSelection={structuralSelection}
              onSelection={onStructureSelection}
              response={response}
              row={row}
              theme={theme}
              accent={accent}
              lookup={lookup}
              offline={offline}
              onOffline={onOffline}
              onLookup={onLookup}
              historical={historical}
            />
          </Suspense>
        </StructureBoundary>
      </div>
      <div className="analysis-secondary">
        <section className="composition-card">
          <h2>Composition</h2>
          <div
            className="composition-stack"
            role="img"
            aria-label={
              "Atomic fractions: " +
              fractions
                .map(([s, f]) => `${s} ${(f * 100).toFixed(1)}%`)
                .join(", ")
            }
          >
            {fractions.map(([s, f], i) => (
              <span
                key={s}
                style={{
                  width: `${(f / total) * 100}%`,
                  background: palette[i % palette.length],
                }}
              />
            ))}
          </div>
          <ul className="composition-legend">
            {fractions.map(([s, f], i) => (
              <li key={s}>
                <i style={{ background: palette[i % palette.length] }} />
                <b>{s}</b>
                <span>{(f * 100).toFixed(1)}% of atoms</span>
              </li>
            ))}
          </ul>
          <p className="micro-copy">
            Chemical system {row.chemical_system}. Composition alone does not
            determine structure, oxidation state or stability.
          </p>
        </section>
        <section className="analogue-card">
          <h2>Chemical analogues</h2>
          {!row.analogue ? (
            <p>
              {tc
                ? "Related-material adjustment is not available for Tc."
                : "Analogue information is unavailable."}
            </p>
          ) : row.analogue.disabled_for_known_training ? (
            <p>
              This composition is in the training data, so no related-material
              adjustment is applied.
            </p>
          ) : row.analogue.fallback || !row.analogue.selected_anchor ? (
            <p>
              No closely related training material qualifies, so the prediction
              is not adjusted.
            </p>
          ) : (
            <>
              <p className="analogue-pair">
                <Formula
                  value={formulaFromCanonical(
                    row.analogue.selected_anchor.canonical_id,
                  )}
                />
                <span aria-hidden="true">→</span>
                <Formula value={row.original_formula!} />
              </p>
              <p>
                The closest related training material differs by swapping{" "}
                <b>{row.analogue.selected_anchor.replaced_element}</b> for{" "}
                <b>{row.analogue.selected_anchor.replacement_element}</b> at the
                same proportions ({row.analogue.eligible_count} eligible). Its
                adjustment: {row.analogue.applied_point_change >= 0 ? "+" : "−"}
                {Math.abs(row.analogue.applied_point_change).toFixed(2)}{" "}
                {response.units}.
              </p>
            </>
          )}
          <p className="micro-copy">
            A composition relationship only — not a shared structure, phase or
            mechanism.
          </p>
        </section>
      </div>
      {(row.warnings.length > 0 || Object.keys(row.unavailable).length > 0) && (
        <div className="investigation-notices">
          {row.warnings.map((warning, i) => (
            <Notice key={`${warning.code}:${i}`} compact>
              {warning.message}
            </Notice>
          ))}
          {Object.entries(row.unavailable).map(([key, reason]) => (
            <Notice key={key} compact>
              {reason}
            </Notice>
          ))}
        </div>
      )}
      {(onCompare || onExplore || onDiscover) && (
        <nav className="next-steps" aria-label="Next steps">
          <p className="eyebrow">WHAT NEXT?</p>
          <div>
            {onCompare && (
              <button
                type="button"
                onClick={onCompare}
                aria-label="Compare materials"
              >
                <b>Compare materials</b>
                <span>Line this up against other materials, side by side.</span>
              </button>
            )}
            {onExplore && (
              <button
                type="button"
                onClick={onExplore}
                aria-label="Explore related materials"
              >
                <b>Explore related materials</b>
                <span>See it in chemical space and on the periodic table.</span>
              </button>
            )}
            {onDiscover && (
              <button
                type="button"
                onClick={onDiscover}
                aria-label="Screen candidates"
              >
                <b>Screen candidates</b>
                <span>Rank a list of materials against a target range.</span>
              </button>
            )}
          </div>
        </nav>
      )}
      <details
        className="technical-details"
        key={`technical-${detailed}`}
        open={detailed}
      >
        <summary>Model, support & scientific boundaries</summary>
        <div className="technical-grid">
          <div>
            <h3>Data and model</h3>
            <p>{response.model_version}</p>
            <p>Target: {response.target_estimand}</p>
            <p>
              Input row {row.row_index} / user ID: {row.user_id}
            </p>
            <p>Source DOI: {response.provenance.dataset_doi}</p>
            <p>Scientific status: {response.provenance.scientific_status}</p>
            <p>{response.provenance.licensing}</p>
          </div>
          <div>
            <h3>Support diagnostics</h3>
            <p>
              Fraction L1: {row.chemical_support?.fraction_L1 ?? "unavailable"};
              descriptor RMS:{" "}
              {row.chemical_support?.robust_RMS ?? "unavailable"}. Descriptive,
              not a calibrated confidence threshold.
            </p>
            <p>Identity: {row.canonical_id}</p>
            <p>Benchmark status: {identityLabel(row.identity_status)}</p>
            <p>
              Known training: {String(row.identity_status?.known_training)};
              previously evaluated:{" "}
              {String(row.identity_status?.previously_evaluated)}
            </p>
            {row.analogue && (
              <p>
                Strict analogue: {row.analogue.relationship}
                {row.analogue.selected_anchor
                  ? `; anchor ${row.analogue.selected_anchor.canonical_id}; preserved fractions ${JSON.stringify(row.analogue.selected_anchor.preserved_shared_fractions)}`
                  : ""}
                ; analogue-corrected point{" "}
                {typeof corrected === "number" ? corrected : "unavailable"}.
              </p>
            )}
            {row.warnings.map((w, i) => (
              <p key={i}>Warning code: {w.code}</p>
            ))}
          </div>
          <div>
            <h3>Provenance</h3>
            <p className="mono">
              Serving SHA-256: {response.provenance.serving_manifest_sha256}
            </p>
            <p className="mono">
              Research freeze: {response.provenance.research_freeze_sha256}
            </p>
            <p>{response.provenance.canonicalisation}</p>
          </div>
        </div>
      </details>
    </div>
  );
}
