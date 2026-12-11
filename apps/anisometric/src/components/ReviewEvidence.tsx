import {
  reviewEvidence as e,
  historicalIntervalContext,
  identityLabel,
} from "../data/reviewEvidence";
import type { PredictionResponse, PredictionRow } from "../data/live";
import "./review-evidence.css";
export function OperationalEvidence() {
  const full = e.primary.values,
    op = e.operational.values,
    fractions = e.operational_fractions_same_mask.values,
    overall = e.overall_interval.values,
    interval = e.operational_interval.values;
  return (
    <section
      className="review-evidence"
      aria-label="Historical operational band-gap performance"
    >
      <p className="eyebrow">HISTORICAL EVIDENCE / CONTEXT MATTERS</p>
      <p>
        <b>Original primary full-population MAE {full.mae_eV.toFixed(4)} eV</b>{" "}
        · {full.compositions} protected compositions / {full.systems} systems.
      </p>
      <p>
        <b>
          Operational predicted 0.8–2.5 eV: MAE {op.mae_eV.toFixed(4)} eV, R²{" "}
          {op.r2.toFixed(4)}
        </b>{" "}
        · {op.compositions} compositions / {op.systems} systems.
        Fractions-baseline MAE {fractions.mae_eV.toFixed(4)} eV on the same
        compositions, selected by the Magpie base prediction. Secondary
        descriptive subgroup; no demonstrated subgroup superiority or new-pool
        accuracy guarantee.
      </p>
      <p>
        Standard nominal 90% intervals: overall observed{" "}
        {(overall.composition_coverage * 100).toFixed(2)}% / n=
        {overall.compositions}, mean displayed width{" "}
        {overall.mean_width_eV.toFixed(4)} eV; operational observed{" "}
        {(interval.composition_coverage * 100).toFixed(2)}% / n=
        {interval.compositions}, mean width {interval.mean_width_eV.toFixed(4)}{" "}
        eV.
      </p>
      <p className="micro-copy">
        Original committed M5 metrics.csv and conformal.csv, chemical-system
        workflow. Subgroup evidence is retrospective and secondary, not
        conditional conformal calibration or an individual success probability.
        Chemistry/distribution shift can invalidate coverage. No new outcomes or
        quantiles.
      </p>
    </section>
  );
}
export function IntervalHistoricalContext({
  response,
  row,
}: {
  response: PredictionResponse;
  row: PredictionRow;
}) {
  const context = historicalIntervalContext(response, row);
  if (!context) return null;
  const { bin, operational, interval } = context;
  return (
    <div
      className="review-evidence interval-history"
      aria-label="Historical interval coverage context"
    >
      <p>
        Supplied nominal 90% conventional interval width:{" "}
        {(interval.upper - interval.lower).toFixed(4)} eV.
      </p>
      <p>
        Historical predicted-gap regime {bin.lower}–{bin.upper ?? "∞"} eV (
        {bin.upper === null
          ? "lower-inclusive"
          : "lower-inclusive, upper-exclusive"}
        ): observed {(bin.values.composition_coverage * 100).toFixed(2)}%
        coverage / n={bin.values.compositions}; historical mean displayed width{" "}
        {bin.values.mean_width_eV.toFixed(4)} eV.
      </p>
      {operational && (
        <p>
          Inclusive predicted 0.8–2.5 eV operational population: observed{" "}
          {(operational.values.composition_coverage * 100).toFixed(2)}% / n=
          {operational.values.compositions}, mean width{" "}
          {operational.values.mean_width_eV.toFixed(4)} eV.
        </p>
      )}
      <p>
        Historical empirical strata only; not conditional or individual coverage
        guarantees. No transfer to analogue corrections or shifted chemistry.
      </p>
    </div>
  );
}
export function IdentityDisclosure({ row }: { row: PredictionRow }) {
  return (
    <p className="review-identity">
      <b>{identityLabel(row.identity_status)}</b>. Flags concern available
      frozen references, not scientific novelty, source independence or chemical
      validity.
    </p>
  );
}
