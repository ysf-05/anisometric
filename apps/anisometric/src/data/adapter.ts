import raw from "./fixtures.json" with { type: "json" };
import evidenceData from "./evidence.json" with { type: "json" };
import type {
  PredictionResponse as SchemaPredictionResponse,
  PredictionRow as SchemaPredictionRow,
  RankingResponse as RankingResponseV1,
  PeriodicTableResponse,
} from "../../../../inference/schemas/v1.0.0";
import type {
  PredictionResponse as SchemaPredictionResponseV2,
  PredictionRow as SchemaPredictionRowV2,
  RankingResponse as RankingResponseV2,
} from "../../../../inference/schemas/v2.0.0";
import type { PropertyId } from "../brand.ts";
/** Version 1 (schema 1.0.0): historical records only; never recomputed. */
export type PredictionRowV1 = Omit<SchemaPredictionRow, "atomic_fractions"> & {
  atomic_fractions: Record<string, number> | null;
};
/** Version 2 (schema 2.0.0): current predictions from the trusted M10C.1 bundle. */
export type PredictionRowV2 = Omit<
  SchemaPredictionRowV2,
  "atomic_fractions"
> & {
  atomic_fractions: Record<string, number> | null;
};
export type PredictionResponseV1 = Omit<SchemaPredictionResponse, "results"> & {
  results: PredictionRowV1[];
};
export type PredictionResponseV2 = Omit<
  SchemaPredictionResponseV2,
  "results"
> & {
  results: PredictionRowV2[];
};
export type PredictionRow = PredictionRowV1 | PredictionRowV2;
export type PredictionResponse = PredictionResponseV1 | PredictionResponseV2;
export type RankingResponse = RankingResponseV1 | RankingResponseV2;
export type { RankingResponseV1, RankingResponseV2 };
export const fixtures = raw as unknown as {
  fixture_mode: "synthetic_fixture";
  available_formulas: string[];
  predictions: Record<string, PredictionResponseV1>;
  rankings: Record<string, RankingResponseV1>;
  periodic: PeriodicTableResponse;
};
export const evidence = evidenceData;
export const samplePool = fixtures.available_formulas;
export type Lookup =
  | { ok: true; response: PredictionResponse }
  | { ok: false; code: string; message: string };
/** Explicit lookup only: no formula completion, canonicalisation or inference in JavaScript. */
export function lookupPreview(formula: string, property: PropertyId): Lookup {
  const key = formula.trim() === "Zn2O2" ? "ZnO" : formula.trim();
  if (!key)
    return {
      ok: false,
      code: "empty_formula",
      message: "Enter a chemical formula to begin.",
    };
  if (key.length > 2000)
    return {
      ok: false,
      code: "formula_length",
      message: "The formula exceeds the local input limit.",
    };
  const response = fixtures.predictions[key];
  if (!response || response.property_id !== property)
    return {
      ok: false,
      code: "preview_unavailable",
      message: `No saved ${property === "critical_temperature_K" ? "critical-temperature" : "band-gap"} preview for “${key}”. Try ${property === "critical_temperature_K" ? "MgB2" : "ZnO, GaAs, CdSe or TiO2"}. Live predictions arrive in Milestone 8B.`,
    };
  return { ok: true, response };
}
export function savedRanking(
  strategy: string,
  budget: number,
  formulas: string[],
  range: [number, number],
): RankingResponseV1 | null {
  const keys = [
    ...new Set(formulas.map((f) => (f === "Zn2O2" ? "ZnO" : f))),
  ].sort();
  if (
    range[0] !== 0.8 ||
    range[1] !== 2.5 ||
    keys.join("|") !== [...samplePool].sort().join("|")
  )
    return null;
  return fixtures.rankings[`${strategy}:${budget}`] ?? null;
}
export function parseCandidateInput(text: string): {
  formulas: string[];
  errors: string[];
} {
  if (text.length > 12000)
    return {
      formulas: [],
      errors: ["The design preview accepts at most 12,000 characters."],
    };
  const lines = text
    .replace(/^\uFEFF/, "")
    .split(/\r?\n/)
    .map((x) => x.trim())
    .filter(Boolean);
  const hasHeader = lines[0]?.split(",").includes("formula");
  if (hasHeader) {
    const headers = lines
      .shift()!
      .split(",")
      .map((x) => x.trim());
    if (
      headers.some((x) => !["formula", "user_id"].includes(x)) ||
      new Set(headers).size !== headers.length
    )
      return {
        formulas: [],
        errors: ["Use formula and optional user_id CSV columns."],
      };
    const index = headers.indexOf("formula");
    if (
      lines.some(
        (line) =>
          /[";]/.test(line) || line.split(",").length !== headers.length,
      )
    )
      return {
        formulas: [],
        errors: [
          "This preview accepts simple unquoted CSV. Complex CSV handling belongs to the Python service.",
        ],
      };
    return {
      formulas: lines.map((line) => line.split(",")[index].trim()),
      errors: [],
    };
  }
  if (lines.some((x) => /[";]/.test(x)))
    return {
      formulas: [],
      errors: [
        "Use one explicit formula per line, or formula,user_id CSV columns.",
      ],
    };
  return {
    formulas: lines.flatMap((x) =>
      x
        .split(",")
        .map((y) => y.trim())
        .filter(Boolean),
    ),
    errors: [],
  };
}
export function safeCsv(value: unknown): string {
  const text = String(value ?? "");
  const safe =
    /^[\t\r\n]/.test(text) || /^[\s]*[=+@-]/.test(text) ? `'${text}` : text;
  return `"${safe.replaceAll('"', '""')}"`;
}
export function exportShortlist(rows: PredictionRow[]): string {
  return [
    "mode,formula,property_units,illustrative_base_prediction,canonical_id",
    ...rows.map((row) =>
      [
        "SYNTHETIC DESIGN PREVIEW",
        row.original_formula,
        row.original_formula === "MgB2" ? "K" : "eV",
        row.point?.base,
        row.canonical_id,
      ]
        .map(safeCsv)
        .join(","),
    ),
  ].join("\n");
}
