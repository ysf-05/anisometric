/**
 * Local formula suggestion catalogue for search autocomplete.
 *
 * This is an independent, hand-curated list of familiar inorganic compounds
 * with their systematic (or widely used common) names. It is NOT derived from
 * the benchmark dataset: it contains no labels, no measurements and no
 * training/evaluation membership, and inclusion here says nothing about
 * whether a composition appears in any benchmark. Suggestion order reflects
 * text matching and a fixed familiarity tier only — never material likelihood,
 * stability or model confidence. Matching is entirely local; no keystroke is
 * sent to any service.
 */
import type { PropertyId } from "../brand";

export type CatalogueEntry = {
  formula: string;
  name: string;
  /** 1 = textbook-familiar, 2 = common. Fixed editorial order, not a score. */
  tier: 1 | 2;
  /** Documented superconductors: the only entries offered for the conditional Tc model. */
  superconductor?: boolean;
};

const entries: CatalogueEntry[] = [
  // Oxides
  { formula: "MgO", name: "Magnesium oxide", tier: 1 },
  { formula: "ZnO", name: "Zinc oxide", tier: 1 },
  { formula: "TiO2", name: "Titanium dioxide", tier: 1 },
  { formula: "Al2O3", name: "Aluminium oxide", tier: 1 },
  { formula: "SiO2", name: "Silicon dioxide", tier: 1 },
  { formula: "CaO", name: "Calcium oxide", tier: 1 },
  { formula: "Cu2O", name: "Copper(I) oxide", tier: 1 },
  { formula: "CuO", name: "Copper(II) oxide", tier: 1 },
  { formula: "Fe2O3", name: "Iron(III) oxide", tier: 1 },
  { formula: "SnO2", name: "Tin(IV) oxide", tier: 1 },
  { formula: "ZrO2", name: "Zirconium dioxide", tier: 1 },
  { formula: "Ga2O3", name: "Gallium(III) oxide", tier: 1 },
  { formula: "In2O3", name: "Indium(III) oxide", tier: 1 },
  { formula: "NiO", name: "Nickel(II) oxide", tier: 1 },
  { formula: "BaTiO3", name: "Barium titanate", tier: 1 },
  { formula: "SrTiO3", name: "Strontium titanate", tier: 1 },
  { formula: "CdO", name: "Cadmium oxide", tier: 2 },
  { formula: "BeO", name: "Beryllium oxide", tier: 2 },
  { formula: "SrO", name: "Strontium oxide", tier: 2 },
  { formula: "BaO", name: "Barium oxide", tier: 2 },
  { formula: "Li2O", name: "Lithium oxide", tier: 2 },
  { formula: "Na2O", name: "Sodium oxide", tier: 2 },
  { formula: "MnO", name: "Manganese(II) oxide", tier: 2 },
  { formula: "CoO", name: "Cobalt(II) oxide", tier: 2 },
  { formula: "FeO", name: "Iron(II) oxide", tier: 2 },
  { formula: "Cr2O3", name: "Chromium(III) oxide", tier: 2 },
  { formula: "V2O5", name: "Vanadium(V) oxide", tier: 2 },
  { formula: "WO3", name: "Tungsten trioxide", tier: 2 },
  { formula: "MoO3", name: "Molybdenum trioxide", tier: 2 },
  { formula: "Nb2O5", name: "Niobium(V) oxide", tier: 2 },
  { formula: "Ta2O5", name: "Tantalum(V) oxide", tier: 2 },
  { formula: "HfO2", name: "Hafnium dioxide", tier: 2 },
  { formula: "CeO2", name: "Cerium(IV) oxide", tier: 2 },
  { formula: "Y2O3", name: "Yttrium(III) oxide", tier: 2 },
  { formula: "Bi2O3", name: "Bismuth(III) oxide", tier: 2 },
  { formula: "PbO", name: "Lead(II) oxide", tier: 2 },
  { formula: "GeO2", name: "Germanium dioxide", tier: 2 },
  { formula: "B2O3", name: "Boron trioxide", tier: 2 },
  { formula: "MgAl2O4", name: "Magnesium aluminate", tier: 2 },
  { formula: "ZnAl2O4", name: "Zinc aluminate", tier: 2 },
  { formula: "Mg2SiO4", name: "Magnesium orthosilicate", tier: 2 },
  { formula: "MgSiO3", name: "Magnesium metasilicate", tier: 2 },
  { formula: "CaTiO3", name: "Calcium titanate", tier: 2 },
  { formula: "PbTiO3", name: "Lead titanate", tier: 2 },
  { formula: "LiNbO3", name: "Lithium niobate", tier: 2 },
  { formula: "KNbO3", name: "Potassium niobate", tier: 2 },
  { formula: "LaAlO3", name: "Lanthanum aluminate", tier: 2 },
  { formula: "BiVO4", name: "Bismuth vanadate", tier: 2 },
  { formula: "ZnFe2O4", name: "Zinc ferrite", tier: 2 },
  { formula: "Zn2SnO4", name: "Zinc stannate", tier: 2 },
  { formula: "CuAlO2", name: "Copper(I) aluminate", tier: 2 },
  // Chalcogenides
  { formula: "ZnS", name: "Zinc sulfide", tier: 1 },
  { formula: "ZnSe", name: "Zinc selenide", tier: 1 },
  { formula: "ZnTe", name: "Zinc telluride", tier: 1 },
  { formula: "CdS", name: "Cadmium sulfide", tier: 1 },
  { formula: "CdSe", name: "Cadmium selenide", tier: 1 },
  { formula: "CdTe", name: "Cadmium telluride", tier: 1 },
  { formula: "PbS", name: "Lead(II) sulfide", tier: 1 },
  { formula: "MoS2", name: "Molybdenum disulfide", tier: 1 },
  { formula: "PbSe", name: "Lead(II) selenide", tier: 2 },
  { formula: "PbTe", name: "Lead(II) telluride", tier: 2 },
  { formula: "MgS", name: "Magnesium sulfide", tier: 2 },
  { formula: "MgSe", name: "Magnesium selenide", tier: 2 },
  { formula: "MgTe", name: "Magnesium telluride", tier: 2 },
  { formula: "CaS", name: "Calcium sulfide", tier: 2 },
  { formula: "SrS", name: "Strontium sulfide", tier: 2 },
  { formula: "BaS", name: "Barium sulfide", tier: 2 },
  { formula: "HgS", name: "Mercury(II) sulfide", tier: 2 },
  { formula: "HgTe", name: "Mercury(II) telluride", tier: 2 },
  { formula: "SnS", name: "Tin(II) sulfide", tier: 2 },
  { formula: "SnS2", name: "Tin(IV) sulfide", tier: 2 },
  { formula: "SnSe", name: "Tin(II) selenide", tier: 2 },
  { formula: "GeS", name: "Germanium(II) sulfide", tier: 2 },
  { formula: "WS2", name: "Tungsten disulfide", tier: 2 },
  { formula: "MoSe2", name: "Molybdenum diselenide", tier: 2 },
  { formula: "WSe2", name: "Tungsten diselenide", tier: 2 },
  { formula: "Bi2S3", name: "Bismuth(III) sulfide", tier: 2 },
  { formula: "Bi2Se3", name: "Bismuth(III) selenide", tier: 2 },
  { formula: "Bi2Te3", name: "Bismuth(III) telluride", tier: 2 },
  { formula: "Sb2S3", name: "Antimony(III) sulfide", tier: 2 },
  { formula: "Sb2Se3", name: "Antimony(III) selenide", tier: 2 },
  { formula: "In2S3", name: "Indium(III) sulfide", tier: 2 },
  { formula: "Ga2S3", name: "Gallium(III) sulfide", tier: 2 },
  { formula: "FeS2", name: "Iron disulfide", tier: 2 },
  { formula: "Cu2S", name: "Copper(I) sulfide", tier: 2 },
  { formula: "Ag2S", name: "Silver sulfide", tier: 2 },
  { formula: "CuInS2", name: "Copper indium disulfide", tier: 2 },
  { formula: "CuInSe2", name: "Copper indium diselenide", tier: 2 },
  { formula: "CuGaS2", name: "Copper gallium disulfide", tier: 2 },
  { formula: "AgGaS2", name: "Silver gallium disulfide", tier: 2 },
  { formula: "Cu2ZnSnS4", name: "Copper zinc tin sulfide", tier: 2 },
  // Pnictides, nitrides, carbides and elements
  { formula: "Si", name: "Silicon", tier: 1 },
  { formula: "Ge", name: "Germanium", tier: 1 },
  { formula: "C", name: "Carbon", tier: 2 },
  { formula: "GaAs", name: "Gallium arsenide", tier: 1 },
  { formula: "GaN", name: "Gallium nitride", tier: 1 },
  { formula: "GaP", name: "Gallium phosphide", tier: 1 },
  { formula: "InP", name: "Indium phosphide", tier: 1 },
  { formula: "AlN", name: "Aluminium nitride", tier: 1 },
  { formula: "SiC", name: "Silicon carbide", tier: 1 },
  { formula: "BN", name: "Boron nitride", tier: 1 },
  { formula: "InAs", name: "Indium arsenide", tier: 2 },
  { formula: "InSb", name: "Indium antimonide", tier: 2 },
  { formula: "InN", name: "Indium nitride", tier: 2 },
  { formula: "GaSb", name: "Gallium antimonide", tier: 2 },
  { formula: "AlP", name: "Aluminium phosphide", tier: 2 },
  { formula: "AlAs", name: "Aluminium arsenide", tier: 2 },
  { formula: "AlSb", name: "Aluminium antimonide", tier: 2 },
  { formula: "BP", name: "Boron phosphide", tier: 2 },
  { formula: "Si3N4", name: "Silicon nitride", tier: 2 },
  { formula: "Mg3N2", name: "Magnesium nitride", tier: 2 },
  { formula: "Zn3P2", name: "Zinc phosphide", tier: 2 },
  { formula: "Cd3As2", name: "Cadmium arsenide", tier: 2 },
  { formula: "ZnGeP2", name: "Zinc germanium diphosphide", tier: 2 },
  { formula: "CdGeAs2", name: "Cadmium germanium diarsenide", tier: 2 },
  { formula: "Mg2Si", name: "Magnesium silicide", tier: 2 },
  { formula: "Mg2Ge", name: "Magnesium germanide", tier: 2 },
  { formula: "Mg2Sn", name: "Magnesium stannide", tier: 2 },
  { formula: "TiN", name: "Titanium nitride", tier: 2 },
  { formula: "B4C", name: "Boron carbide", tier: 2 },
  // Halides
  { formula: "NaCl", name: "Sodium chloride", tier: 1 },
  { formula: "KCl", name: "Potassium chloride", tier: 1 },
  { formula: "LiF", name: "Lithium fluoride", tier: 1 },
  { formula: "CaF2", name: "Calcium fluoride", tier: 1 },
  { formula: "MgF2", name: "Magnesium fluoride", tier: 1 },
  { formula: "MgCl2", name: "Magnesium chloride", tier: 1 },
  { formula: "AgCl", name: "Silver chloride", tier: 1 },
  { formula: "CuCl", name: "Copper(I) chloride", tier: 2 },
  { formula: "CuBr", name: "Copper(I) bromide", tier: 2 },
  { formula: "CuI", name: "Copper(I) iodide", tier: 2 },
  { formula: "AgBr", name: "Silver bromide", tier: 2 },
  { formula: "AgI", name: "Silver iodide", tier: 2 },
  { formula: "NaF", name: "Sodium fluoride", tier: 2 },
  { formula: "KF", name: "Potassium fluoride", tier: 2 },
  { formula: "KBr", name: "Potassium bromide", tier: 2 },
  { formula: "KI", name: "Potassium iodide", tier: 2 },
  { formula: "NaBr", name: "Sodium bromide", tier: 2 },
  { formula: "NaI", name: "Sodium iodide", tier: 2 },
  { formula: "LiCl", name: "Lithium chloride", tier: 2 },
  { formula: "CsCl", name: "Caesium chloride", tier: 2 },
  { formula: "CsI", name: "Caesium iodide", tier: 2 },
  { formula: "RbCl", name: "Rubidium chloride", tier: 2 },
  { formula: "MgBr2", name: "Magnesium bromide", tier: 2 },
  { formula: "MgI2", name: "Magnesium iodide", tier: 2 },
  { formula: "SrF2", name: "Strontium fluoride", tier: 2 },
  { formula: "BaF2", name: "Barium fluoride", tier: 2 },
  { formula: "PbI2", name: "Lead(II) iodide", tier: 2 },
  { formula: "BiI3", name: "Bismuth(III) iodide", tier: 2 },
  { formula: "CsPbBr3", name: "Caesium lead bromide", tier: 2 },
  { formula: "CsPbI3", name: "Caesium lead iodide", tier: 2 },
  { formula: "CsPbCl3", name: "Caesium lead chloride", tier: 2 },
  { formula: "ZnF2", name: "Zinc fluoride", tier: 2 },
  { formula: "AlF3", name: "Aluminium fluoride", tier: 2 },
  // Documented superconductors (conditional Tc model only)
  {
    formula: "MgB2",
    name: "Magnesium diboride",
    tier: 1,
    superconductor: true,
  },
  { formula: "Nb3Sn", name: "Triniobium tin", tier: 1, superconductor: true },
  { formula: "NbN", name: "Niobium nitride", tier: 1, superconductor: true },
  { formula: "NbTi", name: "Niobium–titanium", tier: 1, superconductor: true },
  {
    formula: "YBa2Cu3O7",
    name: "Yttrium barium copper oxide",
    tier: 1,
    superconductor: true,
  },
  {
    formula: "Nb3Ge",
    name: "Triniobium germanium",
    tier: 2,
    superconductor: true,
  },
  {
    formula: "Nb3Al",
    name: "Triniobium aluminium",
    tier: 2,
    superconductor: true,
  },
  {
    formula: "V3Si",
    name: "Trivanadium silicon",
    tier: 2,
    superconductor: true,
  },
  { formula: "NbC", name: "Niobium carbide", tier: 2, superconductor: true },
  { formula: "MoC", name: "Molybdenum carbide", tier: 2, superconductor: true },
  {
    formula: "PbMo6S8",
    name: "Lead molybdenum sulfide",
    tier: 2,
    superconductor: true,
  },
  {
    formula: "Bi2Sr2CaCu2O8",
    name: "Bismuth strontium calcium copper oxide",
    tier: 2,
    superconductor: true,
  },
  {
    formula: "La2CuO4",
    name: "Lanthanum copper oxide",
    tier: 2,
    superconductor: true,
  },
  { formula: "Nb", name: "Niobium", tier: 1, superconductor: true },
  { formula: "Pb", name: "Lead", tier: 2, superconductor: true },
  { formula: "V", name: "Vanadium", tier: 2, superconductor: true },
];

export const formulaCatalogue: readonly CatalogueEntry[] = entries;

const elementTokens = (formula: string): string[] =>
  formula.match(/[A-Z][a-z]?/g) ?? [];

// Parse the fixed catalogue once. No typed query or project data is cached.
const searchIndex = entries.map((entry) => ({
  entry,
  elements: elementTokens(entry.formula),
  formula: entry.formula.toLowerCase(),
  name: entry.name.toLowerCase(),
}));
const superconductors = searchIndex.filter(({ entry }) => entry.superconductor);
const symbols = new Set(searchIndex.flatMap((row) => row.elements));

/** Readable name for an exact catalogue formula, if verified in this list. */
export function compoundName(formula: string): string | null {
  const exact = entries.find((e) => e.formula === formula.trim());
  return exact?.name ?? null;
}

export type Suggestion = CatalogueEntry & {
  match: "exact" | "prefix" | "element" | "name";
};

/**
 * Deterministic local suggestions. Order: exact formula, formula prefix
 * (case-sensitive before case-insensitive), formulas containing the typed
 * element, then name matches; within a group by familiarity tier, formula
 * length and alphabet. Purely textual — not a likelihood or confidence order.
 */
export function suggestFormulas(
  query: string,
  property: PropertyId,
  limit = 8,
): Suggestion[] {
  const q = query.trim();
  if (!q || q.length > 40) return [];
  const pool =
    property === "critical_temperature_K" ? superconductors : searchIndex;
  const lower = q.toLowerCase();
  const typedElement = /^[A-Z][a-z]?$/.test(q) && symbols.has(q) ? q : null;
  const ranked: {
    entry: CatalogueEntry;
    group: number;
    match: Suggestion["match"];
  }[] = [];
  for (const { entry, elements, formula, name } of pool) {
    const f = entry.formula;
    let group = -1,
      match: Suggestion["match"] = "prefix";
    if (f === q) {
      group = 0;
      match = "exact";
    } else if (f.startsWith(q)) {
      group = 1;
    } else if (formula.startsWith(lower) && q.length >= 2) {
      group = 2;
    } else if (typedElement && elements.includes(typedElement)) {
      group = 3;
      match = "element";
    } else if (q.length >= 3 && name.includes(lower)) {
      group = name.startsWith(lower) ? 4 : 5;
      match = "name";
    }
    if (group >= 0) ranked.push({ entry, group, match });
  }
  ranked.sort(
    (a, b) =>
      a.group - b.group ||
      a.entry.tier - b.entry.tier ||
      a.entry.formula.length - b.entry.formula.length ||
      a.entry.formula.localeCompare(b.entry.formula),
  );
  return ranked
    .slice(0, limit)
    .map(({ entry, match }) => ({ ...entry, match }));
}

/** IUPAC periodic-table group (1–18) for main-group and transition elements. */
const GROUPS: Record<string, number> = {};
(
  [
    [1, "H Li Na K Rb Cs Fr"],
    [2, "Be Mg Ca Sr Ba Ra"],
    [3, "Sc Y"],
    [4, "Ti Zr Hf"],
    [5, "V Nb Ta"],
    [6, "Cr Mo W"],
    [7, "Mn Tc Re"],
    [8, "Fe Ru Os"],
    [9, "Co Rh Ir"],
    [10, "Ni Pd Pt"],
    [11, "Cu Ag Au"],
    [12, "Zn Cd Hg"],
    [13, "B Al Ga In Tl"],
    [14, "C Si Ge Sn Pb"],
    [15, "N P As Sb Bi"],
    [16, "O S Se Te Po"],
    [17, "F Cl Br I At"],
  ] as const
).forEach(([group, symbols]) =>
  symbols.split(" ").forEach((e) => (GROUPS[e] = group)),
);

export type RelatedCompound = CatalogueEntry & {
  relation: "same_group_swap" | "contains_all" | "other_swap";
  /** e.g. "Zn → Cd" for a single substitution. */
  swap?: string;
};

/**
 * Familiar catalogue compounds related to a formula by elements only.
 * `sameSystem`: exactly the same set of elements. `related`: a single
 * element swapped (same periodic group first), or every query element plus
 * others. A composition relationship for exploration — never a validated
 * neighbour, a similarity score or a basis for correction. Draws only on the
 * independent suggestion catalogue, not on benchmark or training data.
 */
export function relatedCompounds(
  formula: string,
  property: PropertyId,
  limit = 6,
) {
  const query = new Set(elementTokens(formula.trim()));
  const pool =
    property === "critical_temperature_K"
      ? entries.filter((e) => e.superconductor)
      : entries;
  const sameSystem: CatalogueEntry[] = [],
    related: RelatedCompound[] = [];
  if (!query.size) return { sameSystem, related };
  for (const entry of pool) {
    if (entry.formula === formula.trim()) continue;
    const elements = new Set(elementTokens(entry.formula));
    const shared = [...elements].filter((e) => query.has(e)).length;
    if (shared === query.size && elements.size === query.size) {
      sameSystem.push(entry);
    } else if (elements.size === query.size && shared === query.size - 1) {
      const from = [...query].find((e) => !elements.has(e))!,
        to = [...elements].find((e) => !query.has(e))!;
      const sameGroup =
        GROUPS[from] !== undefined && GROUPS[from] === GROUPS[to];
      // A different element alone is not a meaningful relationship.
      if (query.size === 1 && !sameGroup) continue;
      related.push({
        ...entry,
        relation: sameGroup ? "same_group_swap" : "other_swap",
        swap: `${from} → ${to}`,
      });
    } else if (
      query.size > 1 &&
      shared === query.size &&
      elements.size > query.size
    ) {
      related.push({ ...entry, relation: "contains_all" });
    }
  }
  const rank = { same_group_swap: 0, contains_all: 1, other_swap: 2 };
  const order = (a: CatalogueEntry, b: CatalogueEntry) =>
    a.tier - b.tier ||
    a.formula.length - b.formula.length ||
    a.formula.localeCompare(b.formula);
  return {
    sameSystem: sameSystem.sort(order).slice(0, limit),
    related: related
      .sort((a, b) => rank[a.relation] - rank[b.relation] || order(a, b))
      .slice(0, limit),
  };
}
