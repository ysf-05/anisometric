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
      <h3 className="d-heading">Original study</h3>
      <dl className="d-facts">
        <div>
          <dt>Full test set</dt>
          <dd>
            <b>MAE {full.mae_eV.toFixed(4)} eV</b> · {full.compositions}{" "}
            held-out compositions / {full.systems} systems
          </dd>
        </div>
        <div>
          <dt>Predicted 0.8–2.5 eV</dt>
          <dd>
            <b>
              MAE {op.mae_eV.toFixed(4)} eV, R² {op.r2.toFixed(4)}
            </b>{" "}
            · {op.compositions} compositions / {op.systems} systems
          </dd>
        </div>
        <div>
          <dt>Fractions baseline, same set</dt>
          <dd>MAE {fractions.mae_eV.toFixed(4)} eV</dd>
        </div>
        <div>
          <dt>90% intervals, overall</dt>
          <dd>
            {(overall.composition_coverage * 100).toFixed(2)}% / n=
            {overall.compositions} · mean width{" "}
            {overall.mean_width_eV.toFixed(4)} eV
          </dd>
        </div>
        <div>
          <dt>90% intervals, 0.8–2.5 eV</dt>
          <dd>
            {(interval.composition_coverage * 100).toFixed(2)}% / n=
            {interval.compositions} · mean width{" "}
            {interval.mean_width_eV.toFixed(4)} eV
          </dd>
        </div>
      </dl>
      <ul className="d-list limits">
        <li>Chemical systems were held out together.</li>
        <li>
          The 0.8–2.5 eV subgroup is retrospective. It shows no subgroup
          superiority and is not an individual success probability.
        </li>
        <li>A shift in chemistry can invalidate coverage.</li>
      </ul>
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
      <dl className="d-facts">
        <div>
          <dt>This 90% interval</dt>
          <dd>{(interval.upper - interval.lower).toFixed(4)} eV wide</dd>
        </div>
        <div>
          <dt>
            Predicted {bin.lower}–{bin.upper ?? "∞"} eV, historically
          </dt>
          <dd>
            {(bin.values.composition_coverage * 100).toFixed(2)}% coverage / n=
            {bin.values.compositions} · mean width{" "}
            {bin.values.mean_width_eV.toFixed(4)} eV
          </dd>
        </div>
        {operational && (
          <div>
            <dt>Predicted 0.8–2.5 eV, historically</dt>
            <dd>
              {(operational.values.composition_coverage * 100).toFixed(2)}% / n=
              {operational.values.compositions} · mean width{" "}
              {operational.values.mean_width_eV.toFixed(4)} eV
            </dd>
          </div>
        )}
      </dl>
      <p className="d-note">
        Historical strata only. Not a guarantee for this material, for analogue
        corrections or for shifted chemistry.
      </p>
    </div>
  );
}
export function IdentityDisclosure({ row }: { row: PredictionRow }) {
  const status = row.identity_status;
  if (
    !status ||
    (status.new_to_dataset &&
      !status.known_training &&
      !status.previously_evaluated &&
      !status.cohorts.length)
  )
    return null;
  return <p className="review-identity">{identityLabel(status)}</p>;
}
