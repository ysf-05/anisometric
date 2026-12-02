/** Replit-owned viewer input only. Separate from frozen scientific v1.0.0 DTOs.
 * No structure is inferred from a formula or a model prediction. No provider
 * or viewer is implemented by M8B. Coordinates, if later supplied, require
 * their own verified source and local-use permission.
 */
export type StructureDisplayState =
  | { status: "unavailable"; reason: string }
  | {
      status: "available";
      displayOnly: true;
      relationshipToPrediction: "not_model_input_or_predicted_structure";
      source: {
        title: string;
        reference: string;
        attribution: string;
        localUsePermission: string;
      };
      formulaLabel: string;
      // Supplied crystallographic metadata only; viewer may transform coordinates
      // for display, never assign a structure, phase, property or confidence.
      cellVectorsAngstrom: [
        [number, number, number],
        [number, number, number],
        [number, number, number],
      ];
      sites: {
        elementLabel: string;
        fractionalPosition: [number, number, number];
        occupancy: number;
      }[];
    };
export const unavailableStructure: StructureDisplayState = {
  status: "unavailable",
  reason:
    "No verified crystallographic structure was supplied. Composition-only inference cannot determine one.",
};
