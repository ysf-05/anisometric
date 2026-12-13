import {
  OperationalEvidence,
  IntervalHistoricalContext,
} from "./ReviewEvidence";
import PredictionInterval from "./PredictionInterval";
import InfoTip from "./InfoTip";
import AnalogueCard from "./AnalogueCard";
import {
  HistoricalBanner,
  LevelChoice,
  PredictionEvidence,
  SupportCaution,
  qualification,
} from "./VersionContext";
import {
  cautions,
  compatibleInterval,
  identityText,
  isV2,
} from "../data/version";
import type { RegistryEntry } from "../data/live";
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
import { friendlyError } from "../data/live";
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
  onOpenCompare,
  inComparison = false,
  onInvestigate,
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
  entry,
  onRepredict,
  onIntervalLevel,
}: {
  /** Registry entry of the model that produced this response, if it is live. */
  entry?: RegistryEntry | null;
  /** Explicit new Version 2 prediction of a historical record's formula. */
  onRepredict?: () => void;
  /** Predict again at another nominal interval level (Version 2 band gap). */
  onIntervalLevel?: (level: 0.8 | 0.9 | 0.95) => void;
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
  /** Add to the comparison and open the Compare workspace. */
  onOpenCompare?: () => void;
  inComparison?: boolean;
  /** Start a new live investigation of another formula. */
  onInvestigate?: (formula: string) => void;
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
          ? `${friendlyError(row.error.code, row.error.message)} (${row.error.code})`
          : "No prediction was returned for this input."}
      </Notice>
    );
  const v2 = isV2(response);
  const interval = compatibleInterval(response, row);
  const tc = response.units === "K";
  const weak = v2 && cautions(row).some((c) => c !== "imputed_descriptors");
  // Contextual notes, shown only where they apply (M10B Stage B, procedure-level).
  const wideGap =
    v2 && !tc && (row.point.base >= 3 || (interval?.upper ?? 0) > 3);
  const highTc = v2 && tc && row.point.base >= 40;
  const spec = properties.find((p) => p.id === response.property_id);
  const propertyName = spec?.label ?? response.property_id;
  const name = compoundName(row.original_formula!);
  const chip = v2
    ? identityText(row, response)
    : identityChip(row.identity_status);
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
  // Version 2 shows support cautions and the Tc interval statement above;
  // the same warnings are not repeated below (they stay in the saved packet).
  const notices = v2
    ? row.warnings.filter(
        (w) =>
          !["unseen_elements", "missing_features_imputed"].includes(w.code),
      )
    : row.warnings;
  const unavailable = Object.entries(row.unavailable).filter(
    ([key]) => !(v2 && tc && key === "intervals"),
  );
  const fractions = Object.entries(row.atomic_fractions ?? {});
  const total = fractions.reduce((a, [, f]) => a + f, 0) || 1;
  return (
    <div className="analysis page-enter live-investigation">
      <HistoricalBanner response={response} onRepredict={onRepredict} />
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
      </header>
      {tc && !v2 && (
        <Notice>
          This estimates the critical temperature{" "}
          <b>assuming the material is a known superconductor</b>. It cannot
          determine whether this composition is superconducting. Tc has no
          prediction interval, related-material adjustment or discovery ranking.
        </Notice>
      )}
      {tc && v2 && (
        <Notice>
          This is the critical temperature expected{" "}
          <b>if the material is a known superconductor</b>. It cannot tell
          whether this composition superconducts, and no calibrated interval
          exists for this model.
        </Notice>
      )}
      <div className="investigation-grid">
        <aside
          className={`viewer-prediction prediction-card ${weak ? "weak-support" : ""}`}
          aria-label="Live composition prediction"
        >
          <p className="eyebrow">
            PREDICTED {(spec?.short ?? propertyName).toUpperCase()}
            {weak && <span className="weak-support-tag">Limited support</span>}
          </p>
          <div className="hero-number">
            {point.toFixed(2)}
            <span>{response.units}</span>
          </div>
          <p className="prediction-caption">
            Estimated from the composition alone — crystal structure and phase
            are not model inputs.
            {v2 && (
              <InfoTip label="what is predicted">
                {qualification(entry, "estimand") ?? response.target_estimand}
              </InfoTip>
            )}
          </p>
          {v2 && <SupportCaution row={row} />}
          <PredictionInterval
            point={point}
            corrected={disagrees ? corrected : null}
            interval={interval}
            units={response.units}
            description="Composition-only prediction."
          />
          {v2 ? (
            <dl className="prediction-facts">
              <div className="interval-fact">
                <dt>
                  Prediction interval
                  <InfoTip label="the prediction interval">
                    {tc
                      ? qualification(entry, "no_interval")
                      : qualification(entry, "interval")}
                  </InfoTip>
                </dt>
                <dd>
                  {interval ? (
                    <>
                      {interval.lower.toFixed(2)}–{interval.upper.toFixed(2)}{" "}
                      {response.units}
                      <small>nominal {Math.round(interval.level * 100)}%</small>
                    </>
                  ) : (
                    <small>{tc ? "None for Tc" : "Not available"}</small>
                  )}
                </dd>
                {interval && (
                  <LevelChoice
                    level={interval.level}
                    onLevel={historical ? undefined : onIntervalLevel}
                  />
                )}
              </div>
            </dl>
          ) : (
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
                      {tc
                        ? "No calibrated Tc intervals exist"
                        : "Not available"}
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
          )}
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
          {wideGap && (
            <p className="context-line">
              <b>Wide gaps tend to be underestimated.</b>{" "}
              {qualification(entry, "wide_gap")}
            </p>
          )}
          {highTc && (
            <p className="context-line">
              <b>High Tc tends to be underestimated.</b>{" "}
              {qualification(entry, "high_tc")}
            </p>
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
          {v2 && entry && (
            <details
              className="evidence-details"
              key={`evidence-v2-${detailed}`}
              open={detailed}
            >
              <summary>How reliable is this prediction?</summary>
              <PredictionEvidence entry={entry} />
              <p className="micro-copy">
                {qualification(entry, "chemical_support")}
              </p>
            </details>
          )}
          {!tc && !v2 && (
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
          <div className="material-actions">
            <Button
              kind={added ? "secondary" : "primary"}
              onClick={onShortlist}
            >
              {added ? "In shortlist" : "Add to shortlist"}
            </Button>
            {onCompare &&
              (inComparison && onOpenCompare ? (
                <Button onClick={onOpenCompare}>Open comparison</Button>
              ) : (
                <Button onClick={onCompare}>Add to comparison</Button>
              ))}
            {onSave && (
              <Button kind="ghost" onClick={onSave}>
                Save investigation
              </Button>
            )}
          </div>
        </aside>
        <details
          className="structure-fold"
          key={row.canonical_id}
          open={!window.matchMedia("(max-width: 760px)").matches}
        >
          <summary>Independent crystal structure and source</summary>
          <StructureBoundary
            key={`${response.property_id}:${row.canonical_id}`}
          >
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
        </details>
      </div>
      <details
        className="composition-fold"
        open={!window.matchMedia("(max-width: 760px)").matches}
      >
        <summary>Composition and chemical analogues</summary>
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
          <AnalogueCard
            response={response}
            row={row}
            canonicalFormula={formulaFromCanonical}
            onInvestigate={onInvestigate}
            onExplore={onExplore}
          />
        </div>
      </details>
      {(notices.length > 0 || unavailable.length > 0) && (
        <div className="investigation-notices">
          {notices.map((warning, i) => (
            <Notice key={`${warning.code}:${i}`} compact>
              {warning.message}
            </Notice>
          ))}
          {unavailable.map(([key, reason]) => (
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
                onClick={onOpenCompare ?? onCompare}
                aria-label="Compare materials"
              >
                <b>Compare materials</b>
                <span>
                  Open a side-by-side comparison with this material, then add
                  others.
                </span>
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
        {v2 ? (
          <div className="technical-grid">
            <div>
              <h3>Data and model</h3>
              <p>
                {response.model_version} · schema {response.schema_version}
              </p>
              {entry && "point_estimator" in entry && (
                <p>{entry.point_estimator}</p>
              )}
              <p>Target: {response.target_estimand}</p>
              {interval && "group" in interval && (
                <p>
                  Interval group:{" "}
                  {interval.group === "predicted_below_threshold"
                    ? `predicted below ${interval.group_threshold} eV`
                    : `predicted at or above ${interval.group_threshold} eV`}
                  ; half-width {interval.quantile.toFixed(4)} eV at nominal{" "}
                  {Math.round(interval.level * 100)}%.
                </p>
              )}
              <p>
                Input row {row.row_index} / user ID: {row.user_id}
              </p>
              <p>Source DOI: {response.provenance.dataset_doi}</p>
              <p>{response.provenance.licensing}</p>
            </div>
            <div>
              <h3>Chemical support</h3>
              {row.chemical_support && "cautions" in row.chemical_support ? (
                <>
                  <p>
                    Nearest training composition: fraction L1{" "}
                    {row.chemical_support.fraction_L1.toFixed(3)}; descriptor
                    RMS {row.chemical_support.robust_RMS.toFixed(3)}.
                    Descriptive, not a calibrated confidence.
                  </p>
                  <p>
                    Chemical system {row.chemical_system}:{" "}
                    {row.chemical_support.familiar_system
                      ? "present in training"
                      : "absent from training"}
                    .
                  </p>
                  <p>
                    Unavailable descriptors filled with training medians:{" "}
                    {row.chemical_support.imputed_descriptor_count} of{" "}
                    {row.chemical_support.descriptor_count}
                    {row.chemical_support.imputed_feature_names.length
                      ? ` (${row.chemical_support.imputed_feature_names.slice(0, 8).join(", ")}${row.chemical_support.imputed_feature_names.length > 8 ? ", …" : ""})`
                      : ""}
                    .
                  </p>
                  {row.chemical_support.outside_training_feature_names.length >
                    0 && (
                    <p>
                      Outside the training range:{" "}
                      {row.chemical_support.outside_training_feature_names
                        .slice(0, 6)
                        .join(", ")}
                      {row.chemical_support.outside_training_feature_names
                        .length > 6
                        ? ", …"
                        : ""}
                      .
                    </p>
                  )}
                </>
              ) : (
                <p>Support diagnostics were not returned.</p>
              )}
              <p>Identity: {row.canonical_id}</p>
              <p>
                Reference membership:{" "}
                {row.identity_status?.cohorts.length
                  ? row.identity_status.cohorts
                      .map((c) => (c === "train" ? "training" : c))
                      .join(", ")
                  : "neither training nor calibration"}
              </p>
            </div>
            <div>
              <h3>Provenance</h3>
              <p className="mono">
                Serving manifest: {response.provenance.serving_manifest_sha256}
              </p>
              <p className="mono">
                Construction freeze:{" "}
                {response.provenance.research_freeze_sha256}
              </p>
              {"application_reference_sha256" in response.provenance && (
                <p className="mono">
                  Reference membership:{" "}
                  {response.provenance.application_reference_sha256}
                </p>
              )}
              <p>{response.provenance.canonicalisation}</p>
            </div>
          </div>
        ) : (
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
                Fraction L1:{" "}
                {row.chemical_support?.fraction_L1 ?? "unavailable"}; descriptor
                RMS: {row.chemical_support?.robust_RMS ?? "unavailable"}.
                Descriptive, not a calibrated confidence threshold.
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
        )}
      </details>
    </div>
  );
}
