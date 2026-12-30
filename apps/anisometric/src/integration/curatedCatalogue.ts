/** Exact lookup of Python-validated display associations; no formula parsing. */
import type { PredictionResponse, PredictionRow } from "../data/live";
import type { CrystalRecord } from "../viewer/model.ts";
import { validateStructure } from "../viewer/model.ts";
import records from "../viewer/structures.json" with { type: "json" };
import association from "./curatedStructures.json" with { type: "json" };
import version2 from "./curatedStructuresV2.json" with { type: "json" };
import atlas from "./curatedStructuresAtlas.json" with { type: "json" };

/** Serving manifests whose identity policy matches the validated association. */
const identityCompatible = new Set([
  association.serving_manifest_sha256,
  ...[version2, atlas]
    .filter(
      (binding) =>
        binding.contract ===
          "curated-composition-display-identity-binding-v2" &&
        binding.base_serving_manifest_sha256 ===
          association.serving_manifest_sha256 &&
        binding.catalogue_sha256 === association.catalogue_sha256 &&
        JSON.stringify(binding.canonicalisation_sources_sha256) ===
          JSON.stringify(association.canonicalisation_sources_sha256),
    )
    .map((binding) => binding.serving_manifest_sha256),
]);

export function curatedRecords(
  response: PredictionResponse,
  row: PredictionRow,
): CrystalRecord[] {
  if (response.mode !== "live" || row.error || !row.point || !row.canonical_id)
    return [];
  if (
    association.contract !== "curated-composition-display-v1" ||
    !identityCompatible.has(response.provenance.serving_manifest_sha256)
  )
    throw new Error(
      "No validated catalogue association is available for this scientific version.",
    );
  const matches = association.associations.filter(
    (entry) =>
      entry.property_id === response.property_id &&
      entry.canonical_id === row.canonical_id,
  );
  if (matches.length > 1)
    throw new Error("The curated catalogue association is ambiguous.");
  return (matches[0]?.record_ids ?? []).map((id) => {
    const found = records.filter((record) => record.id === id);
    if (found.length !== 1 || validateStructure(found[0].state))
      throw new Error(
        "The curated structural record failed display validation.",
      );
    return found[0] as CrystalRecord;
  });
}

/** Whether attributed bundled references exist for this identity (no display validation). */
export function hasBundledReference(property_id: string, canonical_id: string) {
  return association.associations.some(
    (entry) =>
      entry.property_id === property_id &&
      entry.canonical_id === canonical_id &&
      entry.record_ids.length > 0,
  );
}
