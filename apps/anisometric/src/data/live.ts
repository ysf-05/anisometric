import type * as V1 from "../../../../inference/schemas/v1.0.0";
import type * as V2 from "../../../../inference/schemas/v2.0.0";
import type { PredictionResponse, PredictionRow } from "./adapter.ts";
import { predictionProblem } from "./predictionGuard.ts";
/** Contract versions: 1.0.0 = Version 1 historical records; 2.0.0 = current Version 2 service. */
export type Candidate = V1.Candidate;
export type RegistryEntry = V1.RegistryEntry | V2.RegistryEntry;
export type RegistryResponse = V1.RegistryResponse | V2.RegistryResponse;
export type ComparisonResponse = V1.ComparisonResponse | V2.ComparisonResponse;
export type ProjectionResponse = V1.ProjectionResponse | V2.ProjectionResponse;
export type PeriodicTableResponse =
  V1.PeriodicTableResponse | V2.PeriodicTableResponse;
export type PredictionRequest = {
  property_id: V1.PredictionRequest["property_id"];
  candidates: Candidate[];
  model_version?: string;
  requested_outputs?: string[];
  interval_level?: 0.8 | 0.9 | 0.95;
};
export type ComparisonRequest = {
  property_id: "experimental_bandgap_eV";
  candidates: Candidate[];
  target_range: number[];
  budget: number;
  model_version?: string;
  strategies?: string[];
};
export type RankingRequest = Omit<ComparisonRequest, "strategies"> & {
  strategy?: string;
};
export type { PredictionResponse, PredictionRow };
export const SCHEMA_VERSIONS = ["1.0.0", "2.0.0"] as const;

export class ApiError extends Error {
  code: string;
  status: number;
  constructor(code: string, message: string, status = 0) {
    super(message);
    this.code = code;
    this.status = status;
  }
}
/** Operator-selected port only: host/protocol cannot be redirected by input. */
export function operatorEndpoint(
  value = import.meta.env?.VITE_SCIENTIFIC_API_PORT ?? "8765",
) {
  if (import.meta.env?.VITE_HOSTED) return "/api";
  if (!/^\d{1,5}$/.test(value) || Number(value) < 1 || Number(value) > 65535)
    throw new ApiError(
      "operator_configuration",
      "Scientific API port must be an integer from 1 to 65535 on loopback.",
    );
  return `http://127.0.0.1:${Number(value)}`;
}
async function transport<T>(
  path: string,
  body?: unknown,
  signal?: AbortSignal,
  csv = false,
  screening = false,
): Promise<T> {
  const endpoint = operatorEndpoint();
  let response: Response;
  try {
    response = await fetch(endpoint + path, {
      method: body === undefined ? "GET" : "POST",
      headers:
        body === undefined
          ? {}
          : {
              "Content-Type": "application/json",
              ...(screening && import.meta.env?.VITE_HOSTED
                ? { "X-Workspace": "discover" }
                : {}),
            },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal:
        body === undefined
          ? AbortSignal.any([
              ...(signal ? [signal] : []),
              AbortSignal.timeout(12000),
            ])
          : AbortSignal.timeout(60000),
      cache: "no-store",
      credentials: "omit",
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ApiError(
      "transport_unavailable",
      "The prediction service is unreachable. Check your connection and retry.",
    );
  }
  if (!response.ok) {
    const failure = await response.json().catch(() => null);
    const code = failure?.error?.code,
      message = failure?.error?.message;
    // Only text is shown to the reader; anything else is a service failure.
    const known = typeof code === "string" && !!code;
    throw new ApiError(
      known ? code : failure?.error ? "service_failure" : "http_failure",
      known && typeof message === "string" && message
        ? message
        : "Scientific request failed.",
      response.status,
    );
  }
  if (csv) return (await response.text()) as T;
  const result = await response.json().catch(() => null);
  if (
    !result ||
    typeof result !== "object" ||
    !SCHEMA_VERSIONS.includes(result.schema_version) ||
    ("mode" in result && result.mode !== "live")
  )
    throw new ApiError(
      "incompatible_response",
      "Expected a versioned live scientific response.",
    );
  return result as T;
}
function assertPrediction(response: unknown, rows?: number) {
  const problem = predictionProblem(response, rows);
  if (problem)
    throw new ApiError(
      "incompatible_response",
      `The prediction service returned a result Anisometric could not read (${problem}). Nothing was shown; please retry.`,
    );
}
/** A waiting UI request can be abandoned without pretending Python was cancelled.
 * Serialize this tab's scientific POSTs; another tab can still report an honest 429. */
let scientificTail: Promise<void> = Promise.resolve();
async function call<T>(
  path: string,
  body?: unknown,
  signal?: AbortSignal,
  csv = false,
  screening = false,
): Promise<T> {
  if (body === undefined) return transport<T>(path, body, signal, csv);
  const task = scientificTail.then(async () => {
    if (signal?.aborted) throw new DOMException("Cancelled", "AbortError");
    // Aborting an in-flight read releases fetch, but leaves the Python worker
    // occupied. Keep the queue locked until it answers, then drop stale results.
    const value = await transport<T>(path, body, undefined, csv, screening);
    if (signal?.aborted) throw new DOMException("Cancelled", "AbortError");
    return value;
  });
  scientificTail = task.then(
    () => undefined,
    () => undefined,
  );
  return task;
}
/** Research routes share this tab's serialised scientific queue (one worker). */
export const scientificPost = <T>(
  path: string,
  body: unknown,
  signal?: AbortSignal,
) => call<T>(path, body, signal);
export const live = {
  registry: (signal?: AbortSignal) =>
    import.meta.env?.VITE_HOSTED
      ? import("../../hosted/registry.json", { with: { type: "json" } }).then(
          (m) => m.default as RegistryResponse,
        )
      : call<RegistryResponse>("/v1/properties", undefined, signal),
  async predict(
    body: PredictionRequest,
    signal?: AbortSignal,
    workspace?: "discover",
  ) {
    const response = await call<PredictionResponse>(
      "/v1/predictions",
      body,
      signal,
      false,
      workspace === "discover",
    );
    if (
      response.property_id !== body.property_id ||
      (body.model_version && response.model_version !== body.model_version)
    )
      throw new ApiError(
        "incompatible_response",
        "Property/model response does not match the submitted request.",
      );
    assertPrediction(response, body.candidates.length);
    return response;
  },
  async compare(body: ComparisonRequest, signal?: AbortSignal) {
    const response = await call<ComparisonResponse>(
      "/v1/comparisons",
      body,
      signal,
    );
    const hashes = new Set(
      response.rankings.map((r) => r.candidate_pool_sha256),
    );
    if (
      hashes.size !== 1 ||
      !hashes.has(response.comparison.candidate_pool_sha256!) ||
      response.rankings.some(
        (r) =>
          r.mode !== "live" ||
          r.property_id !== body.property_id ||
          (body.model_version && r.model_version !== body.model_version) ||
          r.requested_budget !== body.budget ||
          r.input_summary.input_rows !== body.candidates.length,
      )
    )
      throw new ApiError(
        "incompatible_response",
        "Ranking comparisons require the same complete validated population and request.",
      );
    return response;
  },
  project: (
    body: Pick<
      PredictionRequest,
      "property_id" | "model_version" | "candidates"
    >,
    signal?: AbortSignal,
  ) => call<ProjectionResponse>("/v1/projections", body, signal),
  periodic: (
    body: Pick<
      PredictionRequest,
      "property_id" | "model_version" | "candidates"
    >,
    signal?: AbortSignal,
  ) => call<PeriodicTableResponse>("/v1/periodic-summary", body, signal),
  async network(
    body: Pick<
      PredictionRequest,
      "property_id" | "model_version" | "candidates"
    >,
    signal?: AbortSignal,
  ) {
    const response = await call<PredictionResponse>(
      "/v1/analogue-networks",
      body,
      signal,
    );
    if (
      !Array.isArray(response.results) ||
      response.results.some((row) => !row || typeof row !== "object")
    )
      assertPrediction(null);
    if (response.results.some((row) => row.point?.pure_strict != null))
      throw new ApiError(
        "unsafe_exploration_response",
        "Measurement-derived pure-copy values are not permitted in exploration responses.",
      );
    return response;
  },
  parseCsv: async (csv: string, signal?: AbortSignal) =>
    (await call<{ candidates: Candidate[] }>("/v1/candidates", { csv }, signal))
      .candidates,
  exportPredictions: (body: PredictionRequest, signal?: AbortSignal) =>
    call<string>("/v1/exports/predictions", body, signal, true),
  exportRankings: (body: RankingRequest, signal?: AbortSignal) =>
    call<string>("/v1/exports/rankings", body, signal, true),
};

/** Generation + abort guard. Aborting a browser request does not cancel Python work. */
export class RequestGate {
  private generation = 0;
  private controller?: AbortController;
  invalidate() {
    this.generation++;
    this.controller?.abort();
  }
  async run<T>(
    task: (signal: AbortSignal) => Promise<T>,
    commit: (value: T) => void,
    fail: (error: unknown) => void,
  ) {
    this.invalidate();
    const generation = this.generation;
    const controller = (this.controller = new AbortController());
    try {
      const value = await task(controller.signal);
      if (generation === this.generation && !controller.signal.aborted)
        commit(value);
    } catch (error) {
      if (generation === this.generation && !controller.signal.aborted)
        fail(error);
    }
  }
}
export function friendlyError(code: string, message: string): string {
  const explanations: Record<string, string> = {
    invalid_formula:
      "Anisometric couldn't read that formula. Use element symbols with optional counts, such as ZnO, GaAs or Ca(OH)2 — symbols are case-sensitive.",
    unsupported_formula_syntax:
      "Anisometric couldn't read that formula. Use element symbols with optional counts, such as ZnO, GaAs or Ca(OH)2 — symbols are case-sensitive.",
    unfeaturisable_formula:
      "This formula contains an element the model has no descriptor data for, so it can't be predicted.",
    formula_too_long: "That formula is longer than the supported input limit.",
    canonical_precision_limit:
      "This formula's coefficients are too precise for the band-gap model to tell apart from a simpler composition. Use fewer decimal places in each coefficient and try again.",
    excessive_nesting:
      "That formula has more nested groups than Anisometric can read.",
    unsupported_property:
      "This property is not available in the installed scientific model.",
    batch_limit:
      "That input contains more candidate rows than a single request supports.",
    workload_limit:
      "That request exceeds the number of rows supported for this operation.",
    input_size_limit: "The input file is larger than the allowed byte limit.",
    csv_parse:
      "Anisometric couldn't read this CSV; check its quoting and field sizes.",
    csv_schema:
      "This CSV needs a formula column, may include user_id, and cannot have duplicate or extra columns.",
    csv_size_limit: "This CSV is larger than the allowed byte limit.",
    busy: "The scientific worker is handling another request. Retry after it completes.",
    request_timeout: "The scientific request took too long. Try again.",
    service_unavailable:
      "The verified scientific runtime is unavailable. Try again in a minute.",
    service_failure:
      "The scientific service couldn't complete the request. Please retry.",
  };
  return explanations[code] ?? message;
}

export function failureText(error: unknown) {
  return error instanceof ApiError
    ? `${friendlyError(error.code, error.message)} (${error.code})`
    : `${friendlyError("service_failure", "Scientific request failed.")} (service_failure)`;
}
export function outputs(
  entry: RegistryEntry,
): PredictionRequest["requested_outputs"] {
  // Only outputs the registry declares; Version 2 has no ensemble or error scale.
  return [
    "base",
    "ensemble",
    "error_scale",
    "analogue",
    "intervals",
    "support",
    "projection",
    "network",
  ].filter((output) => entry.capabilities.includes(output));
}
export function downloadCsv(content: string, name: string) {
  const url = URL.createObjectURL(
    new Blob([content], { type: "text/csv;charset=utf-8" }),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  URL.revokeObjectURL(url);
}
export type SavedMaterial = {
  origin?: import("./discovery").CandidateOrigin;
  structure?: import("./projects").StructureSelection;
  sightings?: import("./discovery").CandidateOrigin[];
  note?: string;
  selectionContext?: {
    range: [number, number];
    budget: number;
    strategy: string;
    mode: string;
    poolHash?: string;
  };
  row: PredictionRow;
  response: PredictionResponse;
};
export const materialKey = (response: PredictionResponse, row: PredictionRow) =>
  `${response.property_id}:${response.model_version}:${row.canonical_id}`;
export function supportedStrategies(
  entry: RegistryEntry,
  range: [number, number],
): string[] {
  if (!entry.capabilities.includes("ranking")) return [];
  // The current model exposes point ranking and a seeded random reference.
  if ("strategies" in entry) return [...entry.strategies];
  const exact = Object.values(entry.windows).some(
    (window) =>
      Array.isArray(window) && window[0] === range[0] && window[1] === range[1],
  );
  return [
    "point",
    "ensemble_penalty",
    "random",
    ...(exact && entry.capabilities.includes("analogue")
      ? ["strict_corrected", "pure_strict"]
      : []),
    ...(exact && entry.capabilities.includes("classifiers")
      ? ["classifier"]
      : []),
  ];
}
