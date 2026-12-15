/** Crystal viewer input, separate from the prediction response.
 * Coordinates require an independently verified source and permission for local use.
 * A formula or property estimate alone cannot determine a crystal structure.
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
