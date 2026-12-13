/**
 * Model-generation helpers. Presentation only: every value comes from a saved or
 * live scientific packet, and a packet is always shown with the contract that
 * produced it. Version 1 (schema 1.0.0) packets are historical records and are
 * never recomputed or merged with Version 2 (schema 2.0.0) values.
 */
import type {
  PredictionResponse,
  PredictionResponseV2,
  PredictionRow,
  PredictionRowV2,
} from "./adapter.ts";

export const CURRENT_SCHEMA = "2.0.0";

export function isV2(response: {
  schema_version: string;
}): response is PredictionResponseV2 {
  return response.schema_version === CURRENT_SCHEMA;
}

export function generationLabel(response: { schema_version: string }) {
  return response.schema_version === CURRENT_SCHEMA
    ? "Version 2"
    : "Version 1 · historical";
}

/** The one interval that belongs to the displayed point, or undefined. */
export function compatibleInterval(
  response: PredictionResponse,
  row: PredictionRow,
) {
  return row.uncertainty?.intervals.find((i) =>
    response.schema_version === CURRENT_SCHEMA
      ? i.method === "u4_mondrian_split_conformal" &&
        i.compatible_point === "e1a" &&
        i.model_version === response.model_version
      : i.method === "standard_base" &&
        i.compatible_point === "base" &&
        i.model_version === response.model_version,
  );
}

export type Caution =
  "unseen_elements" | "heavily_imputed" | "imputed_descriptors";

/** Support cautions reported by the Version 2 service (none for Version 1 packets). */
export function cautions(row: PredictionRow): Caution[] {
  const support = row.chemical_support as
    PredictionRowV2["chemical_support"] | undefined;
  return support && "cautions" in support ? [...support.cautions] : [];
}

/** Short user-facing caution for a row; null when support raises no caution. */
export function cautionSummary(row: PredictionRow): {
  severity: "strong" | "moderate";
  title: string;
  text: string;
} | null {
  const support = row.chemical_support as PredictionRowV2["chemical_support"];
  const list = cautions(row);
  if (!support || !list.length) return null;
  const unseen = support.unseen_elements;
  const parts: string[] = [];
  if (list.includes("unseen_elements"))
    parts.push(
      `${unseen.join(", ")} ${unseen.length === 1 ? "does" : "do"} not occur in any training composition`,
    );
  if (support.imputed_descriptor_count)
    parts.push(
      `${support.imputed_descriptor_count} of ${support.descriptor_count} elemental descriptors were unavailable and filled with training medians`,
    );
  const strong =
    list.includes("unseen_elements") || list.includes("heavily_imputed");
  return {
    severity: strong ? "strong" : "moderate",
    title: strong
      ? "Weakly supported prediction"
      : "Some descriptors filled in",
    text:
      parts.join("; ") +
      (strong
        ? ". The model has little direct evidence here, so treat this value as a rough indication only."
        : ". The prediction relies on slightly less composition information."),
  };
}

export function identityText(row: PredictionRow, response: PredictionResponse) {
  const status = row.identity_status;
  if (!status) return null;
  if (response.schema_version !== CURRENT_SCHEMA) return null;
  if (status.known_training)
    return {
      text: "In the training data",
      detail:
        "The Version 2 model was fitted on this composition, so the prediction is in-sample and likely to look more accurate than for a new material.",
    };
  if (response.units === "K")
    return status.previously_evaluated
      ? {
          text: "Held out for a construction check",
          detail:
            "This composition was excluded from fitting and used to check the Tc model during construction. No Tc interval is served.",
        }
      : {
          text: "Not in the reference data",
          detail:
            "Outside the Tc training and construction-check sets. This does not establish novelty.",
        };
  if (status.previously_evaluated)
    return {
      text: "In the calibration set",
      detail:
        "Held out from fitting and used to calibrate the prediction intervals. It is not new independent validation.",
    };
  return {
    text: "Not in the reference data",
    detail:
      "Not among the Version 2 training or calibration compositions. This is not a novelty claim — the material may be well known elsewhere.",
  };
}
