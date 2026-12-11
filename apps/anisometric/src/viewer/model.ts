import { jmolColours } from "./elementColours.ts";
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

/** Tones approved in the M9A/M9B visual review; kept for continuity. */
const approvedTones: Record<string, string> = {
  Zn: "#87aecd",
  O: "#d3a48f",
  Ga: "#8eafd0",
  As: "#c6b68e",
  Mg: "#b4a8cd",
  B: "#91b8a6",
  Ti: "#91b2c8",
};
const NEUTRAL = "#b9c3c9",
  SOFTEN = 0.28,
  /** Minimum CIELAB ΔE76 between elements shown together. */
  MIN_DELTA_E = 28,
  UNKNOWN = "#aab7bd";

type Rgb = [number, number, number];
const hexRgb = (hex: string): Rgb => [
  parseInt(hex.slice(1, 3), 16),
  parseInt(hex.slice(3, 5), 16),
  parseInt(hex.slice(5, 7), 16),
];
const rgbHex = (rgb: Rgb) =>
  "#" +
  rgb
    .map((v) =>
      Math.round(Math.min(255, Math.max(0, v)))
        .toString(16)
        .padStart(2, "0"),
    )
    .join("");
function rgbLab([r, g, b]: Rgb): Rgb {
  const lin = (c: number) => {
    c /= 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  const [R, G, B] = [lin(r), lin(g), lin(b)];
  const x = (0.4124 * R + 0.3576 * G + 0.1805 * B) / 0.95047,
    y = 0.2126 * R + 0.7152 * G + 0.0722 * B,
    z = (0.0193 * R + 0.1192 * G + 0.9505 * B) / 1.08883;
  const f = (t: number) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
  return [116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))];
}
function labRgb([L, a, b]: Rgb): Rgb {
  const fy = (L + 16) / 116,
    fx = fy + a / 500,
    fz = fy - b / 200;
  const inv = (t: number) =>
    t ** 3 > 0.008856 ? t ** 3 : (t - 16 / 116) / 7.787;
  const x = inv(fx) * 0.95047,
    y = inv(fy),
    z = inv(fz) * 1.08883;
  const gam = (c: number) =>
    255 * (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055);
  return [
    gam(3.2406 * x - 1.5372 * y - 0.4986 * z),
    gam(-0.9689 * x + 1.8758 * y + 0.0415 * z),
    gam(0.0557 * x - 0.204 * y + 1.057 * z),
  ];
}
export const deltaE = (a: string, b: string) => {
  const [p, q] = [rgbLab(hexRgb(a)), rgbLab(hexRgb(b))];
  return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
};

/** Base display tone for one element (approved tone, else softened Jmol). */
export function elementTone(element: string): string {
  if (approvedTones[element]) return approvedTones[element];
  const jmol = jmolColours[element];
  if (!jmol) return UNKNOWN;
  const [c, n] = [hexRgb(jmol), hexRgb(NEUTRAL)];
  return rgbHex(c.map((v, i) => v * (1 - SOFTEN) + n[i] * SOFTEN) as Rgb);
}

/**
 * Colours for the elements of one structure. Deterministic: approved tones
 * first, then other elements, each group alphabetically; when a tone is closer than MIN_DELTA_E to
 * one already assigned, its hue is rotated in fixed 40° steps (then its
 * lightness shifted) until it is distinct. Renderer, legend and inspector all
 * use this map, so they always agree.
 */
export function elementPalette(elements: Iterable<string>) {
  const palette: Record<string, string> = {};
  const unique = [...new Set(elements)].sort();
  // Approved tones keep priority; other elements adapt around them.
  const order = [
    ...unique.filter((e) => approvedTones[e]),
    ...unique.filter((e) => !approvedTones[e]),
  ];
  for (const element of order) {
    const base = elementTone(element);
    let chosen = base;
    const clash = (hex: string) =>
      Object.values(palette).some((other) => deltaE(hex, other) < MIN_DELTA_E);
    if (clash(chosen)) {
      const [L, a, b] = rgbLab(hexRgb(base));
      const chroma = Math.max(Math.hypot(a, b), 28),
        hue = Math.atan2(b, a);
      search: for (const shift of [0, -18, 18]) {
        for (let step = 1; step <= 8; step++) {
          const h = hue + (step * 40 * Math.PI) / 180;
          const candidate = rgbHex(
            labRgb([
              Math.min(88, Math.max(35, L + shift)),
              chroma * Math.cos(h),
              chroma * Math.sin(h),
            ]),
          );
          if (!clash(candidate)) {
            chosen = candidate;
            break search;
          }
        }
      }
    }
    palette[element] = chosen;
  }
  return palette;
}
