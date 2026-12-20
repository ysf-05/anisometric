import { specimenHeaders } from "./specimenHeaders.ts";
/** Candidate preparation has a separate contract; no scientific calculations. */
import { ApiError } from "./live.ts";
import type { Candidate, PredictionResponse, PredictionRow } from "./live.ts";
import { structureEndpoint } from "./structures.ts";
export const DISCOVERY_CONTRACT = "anisometric-discovery-v1";
export type Source = {
  kind:
    | "user_composition"
    | "hypothetical_suggestion"
    | "cod_metadata"
    | "cod_cif"
    | "user_cif";
  compatibility?: {
    accepted: boolean;
    tabulated_common_state_overlap?: number[];
    actual_oxidation_states_assigned?: boolean;
    charge_balance_or_stability_verified?: boolean;
    qualification: string;
  };
  source_id: string;
  original_formula: string;
  qualification: string;
  source_url?: string | null;
  reference?: string;
  retrieved_at?: string;
  licence?: string;
  verification?: string;
  provider_id?: string;
  cif_sha256?: string | null;
  original_user_id?: string | null;
  input_index?: number;
  seed_formula?: string;
  method?: string;
  replace_element?: string;
  replacement?: string;
};
export type PreparedCandidate = Candidate & {
  user_id: string;
  canonical_id: string;
  chemical_system: string;
  sources: Source[];
};
export type Population = {
  contract: string;
  population_id: string;
  property_id: string;
  candidates: PreparedCandidate[];
  constraints: Constraints;
  context: Record<string, unknown>;
  qualification: string;
  summary: {
    input_records: number;
    invalid_records: number;
    filtered_records: number;
    unique_before_limit: number;
    population_size: number;
    truncated_compositions: number;
    merged_equivalent_records: number;
    reviewed_removals?: number;
  };
  issues: {
    source_index: number;
    compatibility?: {
      accepted: boolean;
      tabulated_common_state_overlap?: number[];
      actual_oxidation_states_assigned?: boolean;
      charge_balance_or_stability_verified?: boolean;
      qualification: string;
    };
    source_id: string;
    formula: string;
    code: string;
  }[];
  export_selection?: string[];
};
export type Constraints = {
  include?: string[];
  exclude?: string[];
  exact_system?: string[];
  min_elements?: number;
  max_elements?: number;
};
export type CandidateOrigin = {
  population_id: string;
  candidate: PreparedCandidate;
};
export function checkPopulation(value: Population) {
  if (
    value.contract !== DISCOVERY_CONTRACT ||
    value.property_id !== "experimental_bandgap_eV" ||
    !/^population_[a-f0-9]{64}$/.test(value.population_id) ||
    !Array.isArray(value.candidates) ||
    value.candidates.length > 128 ||
    !value.summary ||
    (!value.export_selection &&
      value.summary.population_size !== value.candidates.length)
  )
    throw new ApiError(
      "incompatible_population",
      "Expected one complete bounded band-gap population with provenance.",
    );
  const ids = new Set(),
    canonical = new Set();
  let sources = 0;
  for (const row of value.candidates) {
    if (
      typeof row.formula !== "string" ||
      !row.formula ||
      typeof row.user_id !== "string" ||
      !row.user_id ||
      typeof row.canonical_id !== "string" ||
      !row.canonical_id ||
      ids.has(row.user_id) ||
      canonical.has(row.canonical_id) ||
      !Array.isArray(row.sources) ||
      !row.sources.length
    )
      throw new ApiError(
        "incompatible_population",
        "Prepared candidates must retain unique Python identities, input IDs and provenance.",
      );
    ids.add(row.user_id);
    canonical.add(row.canonical_id);
    sources += row.sources.length;
    for (const source of row.sources) {
      if (
        ![
          "user_composition",
          "hypothetical_suggestion",
          "cod_metadata",
          "cod_cif",
          "user_cif",
        ].includes(source.kind) ||
        !source.source_id ||
        !source.qualification ||
        (source.source_url &&
          !/^https:\/\/(qiserver\.ugr\.es|www\.crystallography\.net)\/cod\/[1-9][0-9]{6}\.html$/.test(
            source.source_url,
          )) ||
        "point" in source ||
        "band_gap" in source
      )
        throw new ApiError(
          "incompatible_population",
          "Candidate source metadata is unsupported or contains scientific values.",
        );
    }
  }
  if (sources > 512)
    throw new ApiError(
      "incompatible_population",
      "Source provenance exceeds the bounded record population.",
    );
  return value;
}
export function checkPopulationPrediction(
  value: PredictionResponse,
  pool: Population,
) {
  if (
    value.mode !== "live" ||
    value.property_id !== pool.property_id ||
    value.summary.input_rows !== pool.candidates.length ||
    value.results.length !== pool.candidates.length ||
    value.results.some(
      (row, i) =>
        row.user_id !== pool.candidates[i].user_id ||
        row.original_formula !== pool.candidates[i].formula ||
        row.canonical_id !== pool.candidates[i].canonical_id ||
        !!row.error,
    )
  )
    throw new ApiError(
      "incompatible_population",
      "Inference does not match the complete reviewed Python population.",
    );
  return value;
}
async function request(
  route: string,
  body: Record<string, unknown>,
  signal: AbortSignal,
) {
  let response: Response;
  try {
    response = await fetch(structureEndpoint() + "/discovery/v1/" + route, {
      method: "POST",
      headers: specimenHeaders(),
      body: JSON.stringify({ property_id: "experimental_bandgap_eV", ...body }),
      credentials: "omit",
      cache: "no-store",
      signal: AbortSignal.any([signal, AbortSignal.timeout(85000)]),
    });
  } catch (error) {
    if (signal.aborted) throw error;
    throw new ApiError(
      "candidate_service_unavailable",
      "Candidate preparation failed or timed out. Manual discovery and scientific inference remain separate.",
    );
  }
  const value = await response.json().catch(() => null);
  if (!response.ok)
    throw new ApiError(
      value?.error?.code ?? "candidate_failure",
      value?.error?.message ?? "Candidate preparation failed.",
      response.status,
    );
  if (!value)
    throw new ApiError(
      "incompatible_population",
      "Candidate preparation returned invalid JSON.",
    );
  return checkPopulation(value);
}
export const discovery = {
  manual: (
    candidates: Candidate[],
    constraints: Constraints,
    limit: number,
    signal: AbortSignal,
  ) => request("manual", { candidates, constraints, limit }, signal),
  generate: async (
    seed: string,
    replace_element: string,
    replacements: string[],
    constraints: Constraints,
    limit: number,
    signal: AbortSignal,
  ) => {
    const pool = await request(
      "generate",
      { seed, replace_element, replacements, constraints, limit },
      signal,
    );
    if (
      pool.context.seed !== seed ||
      pool.context.replace_element !== replace_element
    )
      throw new ApiError(
        "incompatible_population",
        "Suggestion response does not match this seed/substitution request.",
      );
    return pool;
  },
  documented: (
    constraints: Constraints,
    limit: number,
    offline: boolean,
    refresh: boolean,
    signal: AbortSignal,
  ) => request("documented", { constraints, limit, offline, refresh }, signal),
  cached: (constraints: Constraints, limit: number, signal: AbortSignal) =>
    request("cached", { constraints, limit }, signal),
  review: async (pool: Population, keep_ids: string[], signal: AbortSignal) => {
    const value = await request(
      "review",
      { population_id: pool.population_id, keep_ids },
      signal,
    );
    if (
      value.context.parent_population_id !== pool.population_id ||
      value.candidates.length !== keep_ids.length ||
      value.candidates.some((row) => !keep_ids.includes(row.user_id))
    )
      throw new ApiError(
        "incompatible_population",
        "Review response does not match the selected original row IDs.",
      );
    return value;
  },
  export: async (
    population_id: string,
    signal: AbortSignal,
    canonical_ids?: string[],
  ) => {
    const value = await request(
      "export",
      { population_id, ...(canonical_ids ? { canonical_ids } : {}) },
      signal,
    );
    if (
      value.population_id !== population_id ||
      (canonical_ids &&
        (value.candidates.length !== new Set(canonical_ids).size ||
          value.candidates.some(
            (row) => !canonical_ids.includes(row.canonical_id),
          )))
    )
      throw new ApiError(
        "incompatible_population",
        "Export does not match the selected source population and compositions.",
      );
    return value;
  },
};
export function originForRow(
  pool: Population | null | undefined,
  row: PredictionRow,
): CandidateOrigin | undefined {
  const candidate = pool?.candidates.find(
    (c) =>
      c.user_id === row.user_id &&
      c.formula === row.original_formula &&
      c.canonical_id === row.canonical_id,
  );
  return candidate && pool
    ? { population_id: pool.population_id, candidate }
    : undefined;
}
export function downloadProvenance(
  value: unknown,
  name = "anisometric_candidate_provenance.json",
) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(value, null, 2) + "\n"], {
      type: "application/json",
    }),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
