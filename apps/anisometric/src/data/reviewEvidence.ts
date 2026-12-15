/** Presentation lookup of published historical strata; no calibration or chemistry. */
import evidence from "./heldoutEvidence.json" with { type: "json" };
import type { PredictionResponse, PredictionRow } from "./live.ts";
export { evidence as reviewEvidence };
export function historicalIntervalContext(
  response: PredictionResponse,
  row: PredictionRow,
) {
  const interval = row.uncertainty?.intervals.find(
    (i) =>
      i.method === "standard_base" &&
      i.compatible_point === "base" &&
      i.level === 0.9 &&
      i.model_version === response.model_version,
  );
  const point = row.point?.base;
  if (
    response.mode !== "live" ||
    response.property_id !== evidence.property_id ||
    response.model_version !== evidence.model_version ||
    response.provenance.serving_manifest_sha256 !==
      evidence.serving_manifest_sha256 ||
    !interval ||
    typeof point !== "number" ||
    !Number.isFinite(point) ||
    point < 0
  )
    return null;
  const bin = evidence.bins.find(
    (b) => point >= b.lower && (b.upper === null || point < b.upper),
  );
  if (!bin) return null;
  return {
    bin,
    operational:
      point >= 0.8 && point <= 2.5 ? evidence.operational_interval : null,
    interval,
  };
}
export function identityLabel(
  status: PredictionRow["identity_status"] | undefined,
) {
  if (!status) return "Identity status unavailable";
  if (status.known_training) return "Known fitting composition · in-sample";
  if (status.previously_evaluated)
    return "Previously evaluated benchmark composition";
  if (status.cohorts.length || !status.new_to_dataset)
    return "Other known benchmark reference";
  return "Not identified in available benchmark references · not a novelty claim";
}
