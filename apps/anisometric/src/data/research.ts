/**
 * Research-page evidence and demonstrations. Aggregates come from
 * researchV2.json (built by scripts/m10d_build_research_aggregates.py from
 * committed result tables and suppressed local aggregates). Live values come
 * only from the local Version 2 service. Nothing here invents a number.
 */
import raw from "./researchV2.json" with { type: "json" };
import { live, scientificPost } from "./live.ts";
import type {
  PredictionResponse,
  PredictionResponseV1,
  PredictionResponseV2,
} from "./adapter.ts";

export type Cell = {
  x: number;
  y: number;
  n: number;
  median: number;
  zero_fraction?: number;
};
export type Landscape = {
  grid: number;
  x_range: [number, number];
  y_range: [number, number];
  variance_ratio: number[];
  cells: Cell[];
  compositions: number;
  in_range: number;
  withheld_in_small_cells: number;
};
export type PointRow = {
  candidate: string;
  label: string;
  population: string;
  compositions: number;
  mae: number;
  mae_min: number;
  mae_max: number;
  rmse: number;
  bias: number;
  r2: number | null;
};
export type IntervalRow = {
  base: string;
  method: string;
  level: number;
  population: string;
  coverage: number;
  coverage_min?: number;
  coverage_max?: number;
  mean_width: number;
};
export type ScreeningRow = {
  window: string;
  candidate: string;
  label: string;
  K: number;
  precision: number;
  precision_min: number;
  precision_max: number;
  enrichment: number;
  hits: number;
  random_expected_hits: number;
  distinct_systems: number;
  reported_zero_selected: number;
};
export type TcPoint = {
  pipeline: string;
  label: string;
  population: string;
  compositions: number;
  suppressed: boolean;
  mae: number;
  mae_min: number;
  mae_max: number;
  bias: number;
  r2: number | null;
  weighted_mae: number;
};
export type Unit = {
  repeat: number;
  fold: number;
  O0: number;
  delta: Record<string, number>;
};
type Aggregates = {
  landscape: Landscape;
  elements: Record<string, { n: number | null; median: number | null }>;
  complexity: Record<string, number | null>;
  descriptors: Record<string, { group: string; q: number[]; n: number }>;
  training_compositions: number;
  calibration_compositions: number;
};

export const research = raw as unknown as {
  k_min: number;
  statement: string;
  dataset: {
    band_gap: {
      records: number;
      compositions: number;
      systems: number;
      source: string;
    };
    tc: {
      measurements: number;
      compositions: number;
      systems: number;
      source: string;
    };
    total_source_records: number;
  };
  u4: {
    threshold_eV: number;
    levels: Record<
      string,
      { predicted_zero: number; predicted_positive: number }
    >;
    groups: Record<string, { unique_compositions: number }>;
    calibration_compositions: number;
    construction_check_cb_mae_eV: number;
    tc_construction_check_mae_K: number;
  };
  performance: Record<string, number>;
  band_gap_stage_b: {
    points: PointRow[];
    intervals: IntervalRow[];
    screening: ScreeningRow[];
    units: Unit[];
  };
  band_gap_stage_a: {
    points: { candidate: string; label: string; n: number; mae: number }[];
    ablation: {
      ablation: string;
      population: string;
      delta: number;
      ci95_low: number;
      ci95_high: number;
    }[];
  };
  tc: {
    points: TcPoint[];
    stage_a: { pipeline: string; mae: number }[];
    units: Unit[];
    high_tc: Record<string, string | number>[];
    intervals: IntervalRow[];
  };
  aggregates: {
    band_gap: Aggregates & {
      labels: {
        reported_zero: number;
        positive: { lo: number; hi: number; n: number | null }[];
      };
    };
    tc: Aggregates & {
      labels: { histogram: { lo: number; hi: number; n: number | null }[] };
      families: Record<string, { n: number | null; median: number | null }>;
    };
  };
};

export const BG = "experimental_bandgap_eV" as const;
export const TC = "critical_temperature_K" as const;

/** Readable names for evaluated procedures (labels as in the result reports). */
export const procedures: Record<string, { name: string; note: string }> = {
  O0: { name: "Version 1 method", note: "Original XGBoost, refit" },
  F1_lgbm_D3: { name: "LightGBM · D3", note: "Filtered D2 descriptors" },
  F1_lgbm_D2: { name: "LightGBM · D2", note: "Chemistry descriptors" },
  E1a_mean: { name: "E1a ensemble", note: "Mean of D3 and D2 models" },
  A1_E1a_mean: { name: "E1a + analogue", note: "Strict analogue correction" },
  Z1_lgbm_D0: { name: "Hurdle model", note: "Zero / magnitude split" },
  E1b_stack: { name: "Stacked ensemble", note: "Cross-fitted stack" },
  O0_Tc: { name: "Version 1 method", note: "Original Tc model" },
  FR_Tc: { name: "Fractions only", note: "Elemental fractions" },
  T_lgbm_D3: { name: "LightGBM · D3", note: "Version 2 Tc model" },
  T_lgbm_D2: { name: "LightGBM · D2", note: "Chemistry descriptors" },
  T_xgb_D2: { name: "XGBoost · D2", note: "Chemistry descriptors" },
  E1_Tc: { name: "Ensemble", note: "Tc ensemble" },
};

export const bandGapPopulations: [string, string][] = [
  ["all", "All compositions"],
  ["reported_positive", "Reported positive gap"],
  ["reported_zero", "Reported zero gap"],
  ["O0_predicted_window_fixed", "Screening window (0.8–2.5 eV)"],
  ["reported_gt3", "Wide gap (> 3 eV)"],
  ["tag_oxide", "Oxides"],
  ["tag_halide", "Halides"],
  ["tag_chalcogenide", "Chalcogenides"],
  ["tag_pnictide", "Pnictides"],
  ["tag_transition_metal", "Transition metals"],
  ["tag_f_block", "f-block"],
  ["tag_no_common_anion", "No common anion"],
  ["n_elements_2", "Binary"],
  ["n_elements_3", "Ternary"],
  ["n_elements_4plus", "Quaternary +"],
  ["nearest_distance_tertile", "Nearest-distance third"],
  ["farthest_distance_tertile", "Farthest-distance third"],
];

export const tcPopulations: [string, string][] = [
  ["all", "All compositions"],
  ["Tc_0-10", "Tc 0–10 K"],
  ["Tc_10-30", "Tc 10–30 K"],
  ["Tc_30-60", "Tc 30–60 K"],
  ["Tc_60-100", "Tc 60–100 K"],
  ["Tc_>=100", "Tc ≥ 100 K"],
  ["family_Cu_and_O", "Cuprates (Cu and O)"],
  ["family_Fe_and_pnictogen_or_chalcogen", "Iron-based"],
  ["family_other", "Other superconductors"],
  ["nearest_distance_tertile", "Nearest-distance third"],
  ["farthest_distance_tertile", "Farthest-distance third"],
];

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

export const fmt = (value: number | null | undefined, digits = 2) =>
  value == null || !Number.isFinite(value) ? "—" : value.toFixed(digits);
export const pct = (value: number, digits = 0) =>
  `${(value * 100).toFixed(digits)}%`;
