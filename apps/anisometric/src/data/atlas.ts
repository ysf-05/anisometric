/** Atlas contracts and the pure logic behind the property map. No scientific fitting here. */
import { scientificPost } from "./live.ts";

export type Basis = "calculated" | "estimate" | "measured_estimate" | "derived";
export type Estimate = {
  value: number;
  lower: number;
  upper: number;
  level: number;
  units: string;
  basis: Basis;
  model_version: string;
};
export type Phase = {
  formula: string;
  mpid: string | null;
  fractions: number[];
  formation_energy: number;
  energy_above_hull: number;
};
export type Known = {
  mpid: string | null;
  formula: string;
  structures: number;
  formation_energy: number;
  energy_above_hull: number;
  pbe_gap: number;
  magnetisation_per_cell: number;
  bulk_modulus: number | null;
  shear_modulus: number | null;
};
/** A published measurement for this exact composition, one entry per crystal form. */
export type MeasuredForm = {
  value: number;
  doi: string;
  mpid: string;
  above_most_stable: number | null;
};
export type MeasuredGap = MeasuredForm & {
  /** False where the measured form is not the usual one, such as diamond for C. */
  typical: boolean;
  forms: MeasuredForm[];
};
export type Stability = {
  basis: Basis;
  energy_against_competitors: number;
  energy_above_hull: number;
  competing_energy: number;
  database_share_near_stable: number | null;
  competing_phases: {
    formula: string;
    mpid: string | null;
    atomic_share: number;
  }[];
};
export type Mechanics = {
  basis: Basis;
  bulk_modulus: number;
  shear_modulus: number;
  youngs_modulus: number;
  poisson_ratio: number;
  /** null where the most stable form is layered and the formula fails. */
  vickers_hardness: number | null;
  pugh_ratio: number;
};
export type Profile = {
  contract: "anisometric-atlas-profile-1";
  formula: string;
  canonical_id: string;
  chemical_system: string;
  atomic_fractions: Record<string, number>;
  interval_level: number;
  familiarity: {
    exact_composition: boolean;
    chemical_system: boolean;
    withheld: string;
  };
  known: Known | null;
  measured_gap?: MeasuredGap | null;
  estimates: Record<string, Estimate>;
  stability: Stability | null;
  mechanics: Mechanics | null;
  phases: { elements: string[]; compounds: Phase[]; total: number };
  warnings: { code: string; message: string }[];
  provenance: {
    atlas_manifest_sha256: string;
    snapshot: string;
    attribution: string;
  };
};

const profiles = new Map<string, Promise<Profile>>();
/** One request per formula and page load; a failed request can be retried. */
export function loadProfile(formula: string): Promise<Profile> {
  const key = formula.trim();
  let pending = profiles.get(key);
  if (!pending) {
    pending = scientificPost<Profile>("/v1/atlas/profile", { formula: key });
    if (profiles.size > 60) profiles.clear();
    profiles.set(key, pending);
    pending.catch(() => profiles.delete(key));
  }
  return pending;
}

/* ------------------------------------------------------------- property map */
export type MapResponse = {
  contract: "anisometric-atlas-map-1";
  rows: number;
  columns: Record<string, (number | string | null)[]>;
  scales: Record<string, { factor: number; units: string; basis: Basis }>;
  provenance: Profile["provenance"];
};
export type AxisId =
  | "gap"
  | "stability"
  | "bulk"
  | "shear"
  | "hardness"
  | "youngs"
  | "enthalpy"
  | "pbe_gap"
  | "formation"
  | "magnetisation";
/** The table can also be ordered by how many crystal structures are on record. */
export type SortId = AxisId | "studied";
export type AxisSpec = {
  id: AxisId;
  label: string;
  short: string;
  units: string;
  log?: boolean;
  /** Plain-language meaning, written for a first-year student. */
  meaning: string;
  digits: number;
};
export const axes: AxisSpec[] = [
  {
    id: "gap",
    label: "Band gap, measured scale",
    short: "Band gap",
    units: "eV",
    digits: 2,
    meaning:
      "Energy needed to free an electron. Zero for metals, about 1.1 for silicon, above 3 for most transparent materials.",
  },
  {
    id: "hardness",
    label: "Vickers hardness",
    short: "Hardness",
    units: "GPa",
    log: true,
    digits: 1,
    meaning:
      "Resistance to scratching and denting. Above 40 counts as superhard. Worked out from stiffness, so treat it as a guide. It overstates metals that deform easily.",
  },
  {
    id: "bulk",
    label: "Bulk modulus",
    short: "Bulk modulus",
    units: "GPa",
    log: true,
    digits: 0,
    meaning: "How hard it is to squeeze into a smaller volume.",
  },
  {
    id: "shear",
    label: "Shear modulus",
    short: "Shear modulus",
    units: "GPa",
    log: true,
    digits: 0,
    meaning: "How hard it is to change its shape without changing its volume.",
  },
  {
    id: "youngs",
    label: "Young’s modulus",
    short: "Young’s modulus",
    units: "GPa",
    log: true,
    digits: 0,
    meaning: "Stiffness when stretched. Steel is about 200.",
  },
  {
    id: "stability",
    label: "Energy above hull",
    short: "Above hull",
    units: "eV/atom",
    digits: 3,
    meaning:
      "Zero means no known mixture is lower in energy. Larger values mean a stronger tendency to decompose.",
  },
  {
    id: "enthalpy",
    label: "Formation enthalpy, measured scale",
    short: "Enthalpy",
    units: "eV/atom",
    digits: 2,
    meaning:
      "Heat released when the compound forms from its elements. More negative means more strongly bound.",
  },
  {
    id: "formation",
    label: "Formation energy, calculated",
    short: "Formation energy",
    units: "eV/atom",
    digits: 2,
    meaning:
      "The same idea as formation enthalpy, from a quantum calculation at absolute zero.",
  },
  {
    id: "pbe_gap",
    label: "Band gap, calculated (PBE)",
    short: "PBE gap",
    units: "eV",
    digits: 2,
    meaning:
      "A standard quantum calculation. It usually comes out well below the measured gap.",
  },
  {
    id: "magnetisation",
    label: "Magnetic moment per cell, calculated",
    short: "Moment",
    units: "μB",
    digits: 1,
    meaning:
      "Total magnetic moment of the calculated unit cell. Bigger cells can hold more, so compare similar compounds.",
  },
];
export const axis = (id: AxisId) => axes.find((a) => a.id === id)!;

export type Atlas = {
  rows: number;
  formula: string[];
  mpid: Int32Array;
  /** Bulk and shear come from a calculation rather than the model. */
  calculatedModulus: Uint8Array;
  /** 1 where the gap is a measurement, not an estimate. */
  measuredGap: Uint8Array;
  values: Record<AxisId, Float32Array>;
  /** Crystal structures on record: a fair guide to how well studied a composition is. */
  studied: Uint16Array;
  /** Element membership as four 32-bit words per row, indexed by atomic number. */
  elements: Uint32Array;
  count: Uint8Array;
  provenance: Profile["provenance"];
};

export const symbols =
  "H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og".split(
    " ",
  );
const numberOf = new Map(symbols.map((s, i) => [s, i + 1]));
export const isElement = (symbol: string) => numberOf.has(symbol);

export function elementsOf(formula: string): string[] {
  return [...new Set(formula.match(/[A-Z][a-z]?/g) ?? [])].filter(isElement);
}
export function elementMask(list: Iterable<string>): Uint32Array {
  const mask = new Uint32Array(4);
  for (const symbol of list) {
    const z = numberOf.get(symbol);
    if (z) mask[z >> 5] |= 1 << (z & 31);
  }
  return mask;
}

export const hardness = (bulk: number, shear: number) =>
  0.92 * (shear / bulk) ** 1.137 * shear ** 0.708;
export const youngs = (bulk: number, shear: number) =>
  (9 * bulk * shear) / (3 * bulk + shear);

/** Stable as stacks of weakly bound sheets, so an average stiffness says nothing about hardness. */
const layered = new Set(["C", "BN"]);

export function decodeMap(response: MapResponse): Atlas {
  const { columns, scales, rows } = response;
  if (
    response.contract !== "anisometric-atlas-map-1" ||
    Object.values(columns).some((c) => c.length !== rows)
  )
    throw new Error("The property map is incomplete.");
  const read = (name: string) => {
    const factor = scales[name]?.factor ?? 1;
    return Float32Array.from(columns[name] as (number | null)[], (v) =>
      v === null ? NaN : v / factor,
    );
  };
  const bulk = read("bulk"),
    shear = read("shear");
  const formula = columns.formula as string[];
  const elements = new Uint32Array(rows * 4),
    count = new Uint8Array(rows);
  formula.forEach((text, i) => {
    const list = elementsOf(text);
    elements.set(elementMask(list), i * 4);
    count[i] = list.length;
  });
  return {
    rows,
    formula,
    mpid: Int32Array.from(columns.mpid as number[]),
    calculatedModulus: Uint8Array.from(columns.known_modulus as number[]),
    measuredGap: Uint8Array.from((columns.known_gap ?? []) as number[]),
    elements,
    count,
    provenance: response.provenance,
    studied: Uint16Array.from((columns.structures ?? []) as number[]),
    values: {
      gap: read("gap"),
      stability: read("stability"),
      enthalpy: read("enthalpy"),
      formation: read("formation"),
      pbe_gap: read("pbe_gap"),
      magnetisation: read("magnetisation"),
      bulk,
      shear,
      hardness: bulk.map((b, i) =>
        // Past diamond’s ratio the fit is extrapolating and overstates soft solids such as beryllium.
        layered.has(formula[i]) || shear[i] > 1.25 * b
          ? NaN
          : hardness(b, shear[i]),
      ),
      youngs: bulk.map((b, i) => youngs(b, shear[i])),
    },
  };
}
let atlas: Promise<Atlas> | null = null;
export function loadAtlas(): Promise<Atlas> {
  atlas ??= scientificPost<MapResponse>("/v1/atlas/map", {}).then(decodeMap);
  atlas.catch(() => (atlas = null));
  return atlas;
}

/* ------------------------------------------------------------------ queries */
export type Range = { min?: number; max?: number };
export type Query = {
  ranges: Partial<Record<AxisId, Range>>;
  /** Every one of these must be present. */
  include: string[];
  /** None of these may be present. */
  exclude: string[];
  /** Only these elements may appear. Empty means any. */
  only: string[];
  maxElements: number;
};
export const emptyQuery = (): Query => ({
  ranges: {},
  include: [],
  exclude: [],
  only: [],
  maxElements: 8,
});
export function activeRanges(query: Query): [AxisId, Range][] {
  return (Object.entries(query.ranges) as [AxisId, Range][]).filter(
    ([, r]) => r.min !== undefined || r.max !== undefined,
  );
}
/** Row numbers that satisfy every condition. A missing value never satisfies a range. */
export function search(data: Atlas, query: Query): Uint32Array {
  const ranges = activeRanges(query).map(([id, r]) => ({
    values: data.values[id],
    min: r.min ?? -Infinity,
    max: r.max ?? Infinity,
  }));
  const include = elementMask(query.include),
    exclude = elementMask(query.exclude),
    only = query.only.length ? elementMask(query.only) : null;
  const out = new Uint32Array(data.rows);
  let n = 0;
  rows: for (let i = 0; i < data.rows; i++) {
    if (data.count[i] > query.maxElements) continue;
    for (let w = 0; w < 4; w++) {
      const have = data.elements[i * 4 + w];
      if ((have & include[w]) >>> 0 !== include[w]) continue rows;
      if (have & exclude[w]) continue rows;
      if (only && have & ~only[w]) continue rows;
    }
    for (const r of ranges) {
      const v = r.values[i];
      if (!(v >= r.min && v <= r.max)) continue rows;
    }
    out[n++] = i;
  }
  return out.slice(0, n);
}
export function sortRows(
  data: Atlas,
  rows: Uint32Array,
  by: SortId,
  descending: boolean,
): Uint32Array {
  const values = by === "studied" ? data.studied : data.values[by],
    sign = descending ? -1 : 1;
  // Ties are common, above all at zero energy above hull. Familiar compounds come first.
  const familiar = (a: number, b: number) =>
    (data.studied[b] ?? 0) - (data.studied[a] ?? 0);
  return Uint32Array.from(rows).sort((a, b) => {
    const x = values[a],
      y = values[b];
    if (Number.isNaN(x) || Number.isNaN(y))
      return Number(Number.isNaN(x)) - Number(Number.isNaN(y));
    return sign * (x - y) || familiar(a, b) || a - b;
  });
}

const signposts =
  "Si GaAs GaN ZnO TiO2 MgO Al2O3 SiO2 NaCl CdTe WC Fe Cu W Pb TiN LiF PbTe Fe2O3 SiC TiB2 InSb KBr".split(
    " ",
  );
/** Rows worth naming on the map: familiar materials in the crowd, or the best known of a short list. */
export function namedRows(data: Atlas, rows: Uint32Array): number[] {
  if (rows.length > 600) {
    const wanted = new Map(signposts.map((f, i) => [f, i]));
    return Array.from(rows)
      .filter((i) => wanted.has(data.formula[i]))
      .sort(
        (a, b) => wanted.get(data.formula[a])! - wanted.get(data.formula[b])!,
      );
  }
  return Array.from(sortRows(data, rows, "studied", true).slice(0, 16));
}

export type Recipe = {
  id: string;
  title: string;
  why: string;
  query: Query;
  x: AxisId;
  y: AxisId;
  sort: SortId;
  descending: boolean;
};
const toxic = ["Pb", "Cd", "Hg", "As", "Tl"];
const radioactive = symbols.filter(
  (s, i) => i + 1 >= 84 || s === "Tc" || s === "Pm",
);
export const recipes: Recipe[] = [
  {
    id: "solar",
    title: "Lead-free solar absorbers",
    why: "A 1.0 to 1.6 eV gap suits sunlight. Compounds of sulfur, selenium, tellurium, phosphorus, nitrogen or a halogen with little sign of decomposing. No oxides, and no lead, cadmium, mercury, arsenic or thallium.",
    query: {
      ...emptyQuery(),
      ranges: { gap: { min: 1, max: 1.6 }, stability: { max: 0.025 } },
      exclude: [...toxic, ...radioactive, "O", "H", "F"],
      maxElements: 4,
    },
    x: "gap",
    y: "enthalpy",
    sort: "studied",
    descending: true,
  },
  {
    id: "hard",
    title: "Very hard materials",
    why: "Estimated hardness of 25 GPa or more, for cutting and grinding. Without beryllium, whose dust is toxic. Tungsten carbide and titanium diboride are here.",
    query: {
      ...emptyQuery(),
      ranges: { hardness: { min: 25 }, stability: { max: 0.1 } },
      exclude: [...radioactive, "Be"],
    },
    x: "bulk",
    y: "shear",
    sort: "hardness",
    descending: true,
  },
  {
    id: "clear",
    title: "Clear and scratch-resistant",
    why: "A gap above 3.3 eV lets visible light through. Hardness of 15 GPa or more resists scratches, as sapphire does.",
    query: {
      ...emptyQuery(),
      ranges: {
        gap: { min: 3.3 },
        hardness: { min: 15 },
        stability: { max: 0.05 },
      },
      exclude: [...toxic, ...radioactive, "Be"],
    },
    x: "gap",
    y: "hardness",
    sort: "hardness",
    descending: true,
  },
  {
    id: "magnet",
    title: "Magnets without rare earths",
    why: "A calculated magnetic moment, a stable compound and no lanthanides.",
    query: {
      ...emptyQuery(),
      ranges: { magnetisation: { min: 2 }, stability: { max: 0.025 } },
      include: ["Fe"],
      exclude: [...toxic, ...radioactive, ...symbols.slice(56, 71), "Y", "Sc"],
      maxElements: 3,
    },
    x: "formation",
    y: "magnetisation",
    sort: "studied",
    descending: true,
  },
  {
    id: "blue",
    title: "Blue and violet emitters",
    why: "A gap of 2.6 to 3.3 eV matches blue to violet light. Gallium nitride sits at the top of this range.",
    query: {
      ...emptyQuery(),
      ranges: { gap: { min: 2.6, max: 3.3 }, stability: { max: 0.025 } },
      exclude: [...toxic, ...radioactive],
      maxElements: 3,
    },
    x: "gap",
    y: "bulk",
    sort: "studied",
    descending: true,
  },
];

const csvCell = (value: string | number) => {
  const text = String(value);
  return /^[=+\-@]/.test(text) && typeof value === "string"
    ? `"'${text.replace(/"/g, '""')}"`
    : /[",\n]/.test(text)
      ? `"${text.replace(/"/g, '""')}"`
      : text;
};
export function atlasCsv(data: Atlas, rows: Uint32Array, limit = 2000) {
  const head = [
    "formula",
    "materials_project_id",
    ...axes.map((a) => `${a.id} (${a.units})`),
    "stiffness_source",
    "gap_source",
  ];
  const body = Array.from(rows.slice(0, limit), (i) =>
    [
      data.formula[i],
      data.mpid[i] >= 0 ? `mp-${data.mpid[i]}` : "",
      ...axes.map((a) => {
        const v = data.values[a.id][i];
        return Number.isNaN(v) ? "" : Number(v.toFixed(4));
      }),
      data.calculatedModulus[i] ? "calculated" : "estimated",
      data.measuredGap[i] ? "measured" : "estimated",
    ]
      .map(csvCell)
      .join(","),
  );
  return [head.map(csvCell).join(","), ...body].join("\n") + "\n";
}

/* ------------------------------------------------------------ plain language */
const landmarks: [number, string][] = [
  [46, "lead"],
  [76, "aluminium"],
  [140, "copper"],
  [160, "steel"],
  [250, "sapphire"],
  [443, "diamond"],
];
/** The familiar material whose bulk modulus is nearest on a ratio scale. */
export function stiffnessLikeness(bulk: number): string {
  if (bulk < 30) return "much easier to compress than lead";
  const [value, name] = landmarks.reduce((best, item) =>
    Math.abs(Math.log(item[0] / bulk)) < Math.abs(Math.log(best[0] / bulk))
      ? item
      : best,
  );
  const ratio = bulk / value;
  return ratio > 1.15
    ? `harder to compress than ${name}`
    : ratio < 0.87
      ? `easier to compress than ${name}`
      : `about as hard to compress as ${name}`;
}
export function stabilityVerdict(s: Stability): {
  tone: "good" | "edge" | "poor";
  title: string;
} {
  const above = s.energy_above_hull;
  if (s.basis === "calculated") {
    if (above <= 0.001) return { tone: "good", title: "Stable" };
    if (above <= 0.05) return { tone: "edge", title: "Nearly stable" };
    if (above <= 0.2) return { tone: "edge", title: "Could decompose" };
    return { tone: "poor", title: "Unstable" };
  }
  const relative = s.energy_against_competitors;
  if (relative <= -0.1) return { tone: "good", title: "Promising" };
  if (relative <= 0.1) return { tone: "edge", title: "Too close to call" };
  return { tone: "poor", title: "Likely to decompose" };
}
