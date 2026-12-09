/** Identity/transport checks and display input formatting only; no chemistry. */
import type {
  Candidate,
  PeriodicTableResponse,
  ProjectionResponse,
  PredictionResponse,
  PredictionRow,
} from "./live.ts";
import { ApiError } from "./live.ts";
import type { RequestGate } from "./live.ts";
export type { PeriodicTableResponse, ProjectionResponse };

export function sourceCandidates(source: PredictionResponse): Candidate[] {
  if (source.mode !== "live")
    throw new ApiError(
      "incompatible_response",
      "Explore requires a genuine live population.",
    );
  return source.results.map((row) => {
    if (row.original_formula === null)
      throw new ApiError(
        "incompatible_population",
        "Original candidate input is unavailable; submit a valid pool again.",
      );
    return { formula: row.original_formula, user_id: row.user_id };
  });
}
export function explorationKey(source: PredictionResponse) {
  return JSON.stringify([
    source.property_id,
    source.model_version,
    source.provenance.serving_manifest_sha256,
    source.results.map((row) => [
      row.row_index,
      row.user_id,
      row.original_formula,
      row.canonical_id,
      row.error?.code,
    ]),
  ]);
}
function sameModel(
  value: {
    schema_version: string;
    mode: string;
    property_id: string | null;
    model_version: string | null;
  },
  source: PredictionResponse,
) {
  // Version 1 and Version 2 coordinates and context are never paired.
  if (
    source.mode !== "live" ||
    value.mode !== "live" ||
    value.schema_version !== source.schema_version ||
    value.property_id !== source.property_id ||
    value.model_version !== source.model_version
  )
    throw new ApiError(
      "incompatible_response",
      "Exploration property/model does not match the validated source population.",
    );
}
export function checkProjection(
  projection: ProjectionResponse,
  source: PredictionResponse,
) {
  sameModel(projection, source);
  const rows = source.results.filter((row) => !row.error && row.canonical_id);
  const ids = new Set(rows.map((row) => row.canonical_id));
  const projected = new Set(
    projection.points.map((point) => point.canonical_id),
  );
  if (
    !projection.display_only ||
    projection.provenance.serving_manifest_sha256 !==
      source.provenance.serving_manifest_sha256 ||
    ids.size !== projected.size ||
    projection.points.length !== projected.size ||
    [...ids].some((id) => !projected.has(id!)) ||
    projection.points.some(
      (point) =>
        !rows.some(
          (row) =>
            row.canonical_id === point.canonical_id &&
            row.user_id === point.user_id,
        ) ||
        point.coordinates.length !== 2 ||
        !point.coordinates.every(Number.isFinite),
    )
  )
    throw new ApiError(
      "incompatible_population",
      "Projection must describe the same complete validated population and provenance.",
    );
  return projection;
}
export function checkPeriodic(
  periodic: PeriodicTableResponse,
  source: PredictionResponse,
) {
  sameModel(periodic, source);
  const ids = new Set(
    source.results.filter((row) => !row.error).map((row) => row.canonical_id),
  );
  if (
    periodic.elements.length !== 118 ||
    periodic.importance_scores !== null ||
    periodic.candidate_compositions !== ids.size ||
    periodic.training_identity_sha256 !==
      source.provenance.training_identity_sha256 ||
    periodic.elements.some((element) =>
      element.memberships.some((member) => !ids.has(member.canonical_id)),
    )
  )
    throw new ApiError(
      "incompatible_population",
      "Periodic summary must use the same validated population and training reference.",
    );
  return periodic;
}
export function checkNetwork(
  response: PredictionResponse,
  source: PredictionResponse,
  row: PredictionRow,
) {
  sameModel(response, source);
  const result = response.results[0];
  if (
    response.results.length !== 1 ||
    response.provenance.serving_manifest_sha256 !==
      source.provenance.serving_manifest_sha256 ||
    result.user_id !== row.user_id ||
    (!result.error && result.canonical_id !== row.canonical_id)
  )
    throw new ApiError(
      "incompatible_population",
      "Analogue response does not match the selected candidate identity and provenance.",
    );
  return result;
}
/** CSV input editor serialisation, not numerical export. Python parses it. */
export function candidateInputCsv(source: PredictionResponse) {
  const quote = (value: string) => `"${value.replaceAll('"', '""')}"`;
  return [
    "formula,user_id",
    ...sourceCandidates(source).map((row) =>
      [row.formula, row.user_id!].map(quote).join(","),
    ),
  ].join("\n");
}

/** Cancel a development mount probe before it starts model work. Once a real
 * request starts, its normal generation/abort guard still applies. */
export function scheduleRequest<T>(
  gate: RequestGate,
  task: (signal: AbortSignal) => Promise<T>,
  commit: (value: T) => void,
  fail: (error: unknown) => void,
) {
  let cancelled = false;
  queueMicrotask(() => {
    if (!cancelled) void gate.run(task, commit, fail);
  });
  return () => {
    cancelled = true;
    gate.invalidate();
  };
}
