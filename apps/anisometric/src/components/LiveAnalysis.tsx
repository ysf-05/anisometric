import type { Theme, Accent } from "../brand";
import { Component, lazy, Suspense } from "react";
import type { ReactNode } from "react";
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
      <section className="crystal-empty" role="alert">
        <h2>Structural display unavailable.</h2>
        <p>
          The display module could not load. Your scientific prediction and
          evidence remain available. Reload this local page to retry the module.
        </p>
      </section>
    ) : (
      this.props.children
    );
  }
}
import "./investigation.css";
import type { PredictionResponse, PredictionRow } from "../data/live";
import { Button, Formula, Notice, SectionHeading } from "./ui";

export default function LiveAnalysis({
  response,
  row = response.results[0],
  added,
  onShortlist,
  theme,
  accent,
}: {
  response: PredictionResponse;
  row?: PredictionRow;
  added: boolean;
  onShortlist: () => void;
  theme: Theme;
  accent: Accent;
}) {
  if (!row || row.error || !row.point)
    return (
      <Notice>
        {row?.error
          ? `${row.error.code}: ${row.error.message}`
          : "No prediction returned for this input."}
      </Notice>
    );
  const interval = row.uncertainty?.intervals.find(
    (i) =>
      i.method === "standard_base" &&
      i.compatible_point === "base" &&
      i.model_version === response.model_version,
  );
  const tc = response.units === "K";
  const max =
    Math.max(
      1,
      row.point.base,
      row.point.analogue_corrected ?? 0,
      interval?.upper ?? 0,
    ) * 1.15;
  const x = (n: number) => 40 + (n / max) * 580;
  return (
    <div className="analysis page-enter live-investigation">
      <div className="workspace-intro">
        <div>
          <p className="eyebrow">INVESTIGATE / COMPOSITION ANALYSIS</p>
          <h1>
            <Formula value={row.original_formula!} />
          </h1>
          <p>{response.target_estimand} / Composition-only model</p>
        </div>
        <Button kind={added ? "secondary" : "primary"} onClick={onShortlist}>
          {added ? "In shortlist" : "Add to shortlist"}
        </Button>
      </div>
      {tc && (
        <Notice>
          The Tc model estimates median reported temperature within
          known-superconductor sampling. It cannot determine whether this
          composition is superconducting. No calibrated Tc intervals, Tc
          analogue correction or Tc discovery ranking are available.
        </Notice>
      )}
      <div className="viewer-layout analysis-primary">
        <StructureBoundary key={`${response.property_id}:${row.canonical_id}`}>
          <Suspense
            fallback={
              <section className="crystal-empty" role="status">
                Loading independent structure display…
              </section>
            }
          >
            <CuratedCrystal
              response={response}
              row={row}
              theme={theme}
              accent={accent}
            />
          </Suspense>
        </StructureBoundary>
        <aside
          className="viewer-prediction"
          aria-label="Live composition prediction"
        >
          <section className="prediction-summary">
            <p className="eyebrow">CONVENTIONAL POINT · LIVE LOCAL</p>
            <div className="hero-number">
              {row.point.base.toFixed(2)}
              <span>{response.units}</span>
            </div>
            <p>{response.target_estimand}</p>
            <div className="summary-rule" />
            {[
              ["Ensemble sample SD", row.uncertainty?.ensemble_sd],
              [
                "OOF predicted-error scale",
                row.uncertainty?.predicted_error_scale,
              ],
              ["Analogue corrected point", row.point.analogue_corrected],
            ].map(([label, value]) => (
              <div className="secondary-number" key={String(label)}>
                <span>{label}</span>
                <b>
                  {typeof value === "number"
                    ? `${value.toFixed(2)} ${response.units}`
                    : "Unavailable"}
                </b>
              </div>
            ))}
            <p className="micro-copy">
              Ensemble SD describes model variability. It is not calibrated
              uncertainty or an individual success probability.
            </p>
          </section>
          <section className="prediction-profile">
            <SectionHeading
              title="A point, with context"
              eyebrow="PREDICTION PROFILE"
            />
            <div className="prediction-graphic">
              <svg
                viewBox="0 0 660 170"
                role="img"
                aria-label={`Conventional point ${row.point.base} ${response.units}. ${interval ? `Standard nominal ${interval.level * 100}% interval ${interval.lower} to ${interval.upper}; compatible with base only.` : "No calibrated interval available."}`}
              >
                <path className="chart-axis" d="M40 125H620" />
                {[0, 1, 2, 3, 4].map((n) => (
                  <text
                    key={n}
                    className="chart-tick"
                    x={40 + n * 145}
                    y="151"
                    textAnchor="middle"
                  >
                    {((n * max) / 4).toFixed(1)}
                  </text>
                ))}
                {interval && (
                  <>
                    <rect
                      className="interval-fill"
                      x={x(interval.lower)}
                      y="57"
                      width={x(interval.upper) - x(interval.lower)}
                      height="38"
                    />
                    <path
                      className="interval-stroke"
                      d={`M${x(interval.lower)} 76H${x(interval.upper)}`}
                    />
                  </>
                )}
                <path
                  className="point-line"
                  d={`M${x(row.point.base)} 47v59`}
                />
                <circle
                  className="base-point"
                  cx={x(row.point.base)}
                  cy="76"
                  r="6"
                />
                {row.point.analogue_corrected !== null && (
                  <path
                    className="corrected-point"
                    d={`m${x(row.point.analogue_corrected) - 5} 112 5-5 5 5-5 5Z`}
                  />
                )}
              </svg>
              <p className="chart-legend">
                ● Conventional point · ◇ Analogue correction (when available)
              </p>
            </div>
            {interval ? (
              <div className="interval-explanation">
                <div>
                  <b>
                    {interval.lower.toFixed(2)}–{interval.upper.toFixed(2)}{" "}
                    {response.units}
                  </b>
                  <p>Standard nominal {interval.level * 100}% interval</p>
                </div>
                <p>
                  Attached to the conventional base point. The analogue
                  correction does not inherit this interval. Marginal coverage
                  is not guaranteed under chemistry shift.
                </p>
              </div>
            ) : (
              <Notice compact>
                {tc
                  ? "No calibrated Tc intervals exist."
                  : "A compatible calibrated interval is unavailable."}
              </Notice>
            )}
          </section>
        </aside>
      </div>
      <div className="analysis-secondary">
        <section>
          <SectionHeading title="Composition" eyebrow="ELEMENTAL MAKEUP" />
          <div className="composition-bars">
            {Object.entries(row.atomic_fractions ?? {}).map(
              ([symbol, fraction]) => (
                <div className="secondary-number" key={symbol}>
                  <b>{symbol}</b>
                  <span>{(fraction * 100).toFixed(2)}% atomic fraction</span>
                </div>
              ),
            )}
          </div>
          <p className="micro-copy">
            Chemical system: {row.chemical_system}. Composition does not
            establish structure, phase, oxidation state, stability or synthesis
            feasibility.
          </p>
        </section>
        <section>
          <SectionHeading
            title="A chemical relationship"
            eyebrow="STRICT ANALOGUE"
          />
          {row.analogue ? (
            <>
              <p>
                {row.analogue.disabled_for_known_training
                  ? "Known training composition: self correction disabled."
                  : row.analogue.fallback
                    ? "No eligible strict analogue. Conventional point unchanged."
                    : `${row.analogue.eligible_count} eligible training analogues.`}
              </p>
              {row.analogue.selected_anchor && (
                <dl className="compact-facts">
                  <div>
                    <dt>Selected identity</dt>
                    <dd>{row.analogue.selected_anchor.canonical_id}</dd>
                  </div>
                  <div>
                    <dt>Substitution</dt>
                    <dd>
                      {row.analogue.selected_anchor.replaced_element} →{" "}
                      {row.analogue.selected_anchor.replacement_element}
                    </dd>
                  </div>
                  {Object.entries(
                    row.analogue.selected_anchor.preserved_shared_fractions,
                  ).map(([element, fraction]) => (
                    <div key={element}>
                      <dt>Preserved {element}</dt>
                      <dd>{String(fraction)}</dd>
                    </div>
                  ))}
                  <div>
                    <dt>Applied change</dt>
                    <dd>
                      {row.analogue.applied_point_change.toFixed(3)}{" "}
                      {response.units}
                    </dd>
                  </div>
                </dl>
              )}
              <p className="micro-copy">
                {row.analogue.relationship}. Composition-only relationship; no
                shared structure, phase or mechanism follows.
              </p>
            </>
          ) : (
            <Notice compact>
              {tc
                ? "Strict analogue residual correction is unavailable for Tc."
                : "Analogue output unavailable."}
            </Notice>
          )}
        </section>
      </div>
      {row.warnings.map((warning, i) => (
        <Notice key={`${warning.code}:${i}`} compact>
          {warning.code}: {warning.message}
        </Notice>
      ))}
      {Object.entries(row.unavailable).map(([name, reason]) => (
        <Notice key={name} compact>
          {name}: {reason}
        </Notice>
      ))}
      <details className="technical-details">
        <summary>Model, support & scientific boundaries</summary>
        <div className="technical-grid">
          <div>
            <h3>Data and model</h3>
            <p>{response.model_version}</p>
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
            <p>
              Known training: {String(row.identity_status?.known_training)};
              previously evaluated:{" "}
              {String(row.identity_status?.previously_evaluated)}
            </p>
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
