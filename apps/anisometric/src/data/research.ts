export * from "./aggregates.ts";
import { BG, TC } from "./aggregates.ts";
import { live, scientificPost } from "./live.ts";
import type {
  PredictionResponse,
  PredictionResponseV1,
  PredictionResponseV2,
} from "./adapter.ts";

export type Representation = {
  formula: string;
  canonical_id: string;
  chemical_system: string;
  atomic_fractions: Record<string, number>;
  descriptor_set: string;
  model_version: string;
  features: { name: string; value: number | null }[];
  imputed_count: number;
  qualification: string;
};
export type VersionComparison = {
  property_id: string;
  version2: PredictionResponseV2;
  version1: PredictionResponseV1 | null;
  version1_status: "available" | "unavailable";
  qualification: string;
};

const post = <T>(path: string, body: unknown, signal?: AbortSignal) =>
  scientificPost<T>(path, body, signal);

export const researchApi = {
  representation: (formula: string, signal?: AbortSignal) =>
    post<Representation>("/v1/research/representation", { formula }, signal),
  compareVersions: (
    property_id: string,
    formulas: string[],
    signal?: AbortSignal,
  ) =>
    post<VersionComparison>(
      "/v1/research/version-comparison",
      {
        property_id,
        candidates: formulas.map((formula, i) => ({
          formula,
          user_id: String(i),
        })),
      },
      signal,
    ),
  predict: (
    property_id: typeof BG | typeof TC,
    formulas: string[],
    outputs: string[],
    signal?: AbortSignal,
    level?: 0.8 | 0.9 | 0.95,
  ) =>
    live.predict(
      {
        property_id,
        candidates: formulas.map((formula, i) => ({
          formula,
          user_id: String(i),
        })),
        requested_outputs: outputs,
        ...(level ? { interval_level: level } : {}),
      },
      signal,
    ) as Promise<PredictionResponse>,
};
