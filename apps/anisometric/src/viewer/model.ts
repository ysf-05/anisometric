import type { StructureDisplayState } from "../integration/structureDisplay";

export type AvailableStructure = Extract<
  StructureDisplayState,
  { status: "available" }
>;
export type Vec3 = [number, number, number];
export type Representation = "sites" | "wireframe";
export type CameraAction =
  | "reset"
  | "zoom-in"
  | "zoom-out"
  | "left"
  | "right"
  | "up"
  | "down"
  | "pan-left"
  | "pan-right";
export type CrystalRecord = {
  id: string;
  phase: string;
  spaceGroup: string;
  crystalSystem: string | null;
  cellParameters: number[];
  qualification: string;
  occupancyNote: string;
  sourceSha256: string;
  retrievedFrom: string;
  reference: string;
  state: AvailableStructure;
};

const vector = (v: unknown): v is Vec3 =>
  Array.isArray(v) &&
  v.length === 3 &&
  v.every((n) => typeof n === "number" && Number.isFinite(n));
const text = (v: unknown) => typeof v === "string" && v.trim().length > 0;

export function validateStructure(input: unknown): string | null {
  if (!input || typeof input !== "object")
    return "No structural state was supplied.";
  const value = input as AvailableStructure;
  if (value.status !== "available") {
    return value.status === "unavailable" &&
      text((input as { reason?: string }).reason)
      ? null
      : "The structural state is invalid.";
  }
  if (
    value.displayOnly !== true ||
    value.relationshipToPrediction !== "not_model_input_or_predicted_structure"
  )
    return "The required display-only scientific boundary is missing.";
  if (
    !text(value.formulaLabel) ||
    !value.source ||
    !Object.values({
      title: value.source.title,
      reference: value.source.reference,
      attribution: value.source.attribution,
      permission: value.source.localUsePermission,
    }).every(text)
  )
    return "Source attribution and local-use permission are required.";
  const cell = value.cellVectorsAngstrom;
  if (!Array.isArray(cell) || cell.length !== 3 || !cell.every(vector))
    return "Three finite lattice vectors are required.";
  const [a, b, c] = cell;
  const determinant =
    a[0] * (b[1] * c[2] - b[2] * c[1]) -
    a[1] * (b[0] * c[2] - b[2] * c[0]) +
    a[2] * (b[0] * c[1] - b[1] * c[0]);
  if (!Number.isFinite(determinant) || Math.abs(determinant) < 1e-6)
    return "The supplied lattice is degenerate.";
  if (
    !Array.isArray(value.sites) ||
    !value.sites.length ||
    value.sites.length > 512
  )
    return "This viewer accepts 1–512 supplied sites per cell.";
  if (
    value.sites.some(
      (s) =>
        !s ||
        !/^[A-Z][a-z]?$/.test(s.elementLabel) ||
        !vector(s.fractionalPosition) ||
        !Number.isFinite(s.occupancy) ||
        s.occupancy <= 0 ||
        s.occupancy > 1,
    )
  )
    return "A site has invalid coordinates, element label or occupancy.";
  return null;
}

export function cartesian(
  position: Vec3,
  cell: AvailableStructure["cellVectorsAngstrom"],
): Vec3 {
  return [0, 1, 2].map((axis) =>
    position.reduce((sum, f, i) => sum + f * cell[i][axis], 0),
  ) as Vec3;
}

export function displaySites(structure: AvailableStructure, repeats: 1 | 2) {
  return Array.from({ length: repeats ** 3 }, (_, n) => {
    const translation: Vec3 = [
      n % repeats,
      Math.floor(n / repeats) % repeats,
      Math.floor(n / repeats ** 2),
    ];
    return structure.sites.map((site, sourceIndex) => ({
      ...site,
      sourceIndex,
      translation,
      position: cartesian(
        site.fractionalPosition.map((v, i) => v + translation[i]) as Vec3,
        structure.cellVectorsAngstrom,
      ),
    }));
  }).flat();
}

export const elementColours: Record<string, string> = {
  Zn: "#87aecd",
  O: "#d3a48f",
  Ga: "#8eafd0",
  As: "#c6b68e",
  Mg: "#b4a8cd",
  B: "#91b8a6",
  Ti: "#91b2c8",
};
