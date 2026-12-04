/** Separate application identity policy; all flags/filtering come from Python. */
import { ApiError, operatorEndpoint } from "./live.ts";
import type {
  Candidate,
  PredictionResponse,
  ComparisonResponse,
} from "./live.ts";
import type {
  ComparisonRequest,
  RankingRequest,
} from "../../../../inference/schemas/v1.0.0";
export const REVIEW_CONTRACT = "anisometric-discovery-review-v1";
export type RankingMode = "discovery" | "research";
export type EligibilityReport = {
  contract: string;
  review_sha256: string;
  source_input_sha256: string;
  mode: RankingMode;
  property_id: string;
  model_version: string;
  serving_manifest_sha256: string;
  policy: string;
  qualification: string;
  rows: {
    row_index: number;
    user_id: string | null;
    original_formula: string | null;
    canonical_id: string | null;
    category: string;
    eligible: boolean;
    identity_status: PredictionResponse["results"][number]["identity_status"];
    error: unknown;
  }[];
  eligible_candidates: Candidate[];
  summary: {
    input_rows: number;
    input_valid_compositions: number;
    eligible_rows: number;
    eligible_compositions: number;
    excluded_rows: number;
    categories: Record<string, { rows: number; compositions: number }>;
    frozen_flag_rows_may_overlap?: Record<string, number>;
  };
};
export function checkEligibility(
  value: EligibilityReport,
  candidates: Candidate[],
  mode: RankingMode,
  model?: string,
  prediction?: PredictionResponse,
) {
  if (
    value.contract !== REVIEW_CONTRACT ||
    value.mode !== mode ||
    value.property_id !== "experimental_bandgap_eV" ||
    (model && value.model_version !== model) ||
    !/^[a-f0-9]{64}$/.test(value.review_sha256) ||
    !Array.isArray(value.rows) ||
    value.rows.length !== candidates.length ||
    value.summary.input_rows !== candidates.length ||
    value.eligible_candidates.length !== value.summary.eligible_rows ||
    value.summary.eligible_rows > 128
  )
    throw new ApiError(
      "incompatible_eligibility",
      "Identity review is not bound to this complete population/mode/model.",
    );
  for (let i = 0; i < candidates.length; i++) {
    const row = value.rows[i],
      candidate = candidates[i];
    if (
      row.row_index !== i ||
      row.original_formula !== candidate.formula ||
      row.user_id !== (candidate.user_id ?? String(i)) ||
      (prediction && row.canonical_id !== prediction.results[i].canonical_id)
    )
      throw new ApiError(
        "incompatible_eligibility",
        "Identity review does not preserve original input identities.",
      );
  }
  return value;
}
async function call(
  route: string,
  body: unknown,
  signal: AbortSignal,
  csv = false,
) {
  let response: Response;
  try {
    response = await fetch(operatorEndpoint() + route, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: AbortSignal.any([signal, AbortSignal.timeout(60000)]),
      credentials: "omit",
      cache: "no-store",
    });
  } catch (error) {
    if (signal.aborted) throw error;
    throw new ApiError(
      "eligibility_unavailable",
      "Local authoritative identity review is unavailable; rankings stay disabled without changing successful predictions.",
    );
  }
  if (!response.ok) {
    const value = await response.json().catch(() => null);
    throw new ApiError(
      value?.error?.code ?? "eligibility_failure",
      value?.error?.message ?? "Identity review failed.",
      response.status,
    );
  }
  if (csv) return response.text();
  const value = await response.json();
  if (value.contract !== REVIEW_CONTRACT)
    throw new ApiError(
      "incompatible_eligibility",
      "Expected the separate discovery-review contract.",
    );
  return value;
}
export const reviewed = {
  review: async (
    candidates: Candidate[],
    mode: RankingMode,
    model: string,
    signal: AbortSignal,
    prediction?: PredictionResponse,
  ) =>
    checkEligibility(
      await call(
        "/v1/discovery/eligibility",
        {
          property_id: "experimental_bandgap_eV",
          candidates,
          eligibility_mode: mode,
          model_version: model,
        },
        signal,
      ),
      candidates,
      mode,
      model,
      prediction,
    ),
  compare: async (
    body: ComparisonRequest,
    report: EligibilityReport,
    signal: AbortSignal,
  ) => {
    const value = await call(
      "/v1/discovery/comparisons",
      {
        ...body,
        eligibility_mode: report.mode,
        review_sha256: report.review_sha256,
      },
      signal,
    );
    checkEligibility(
      value.eligibility,
      body.candidates,
      report.mode,
      body.model_version,
    );
    const comparison = value.comparison as ComparisonResponse;
    const hashes = new Set(
      comparison.rankings.map((r) => r.candidate_pool_sha256),
    );
    if (
      value.eligibility.review_sha256 !== report.review_sha256 ||
      hashes.size !== 1 ||
      !hashes.has(comparison.comparison.candidate_pool_sha256!) ||
      comparison.rankings.some(
        (r) =>
          r.mode !== "live" ||
          r.property_id !== body.property_id ||
          r.model_version !== report.model_version ||
          r.input_summary.input_rows !== report.summary.eligible_rows ||
          r.requested_budget !== body.budget,
      )
    )
      throw new ApiError(
        "incompatible_eligibility",
        "Rankings must share exactly the acknowledged complete eligible population and budget.",
      );
    return comparison;
  },
  exportRanking: (
    body: RankingRequest,
    report: EligibilityReport,
    signal: AbortSignal,
  ) =>
    call(
      "/v1/discovery/exports/rankings",
      {
        ...body,
        eligibility_mode: report.mode,
        review_sha256: report.review_sha256,
      },
      signal,
      true,
    ) as Promise<string>,
};
