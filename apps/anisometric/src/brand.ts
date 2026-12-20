export const brand = {
  name: "Anisometric",
  wordmark: "anisometric",
  description: "Predict material properties from a chemical formula.",
  subtitle: "Predictive Materials Informatics",
  tagline: "Beyond familiar chemistry.",
  proposition:
    "Predict material properties. Explore chemical space. Prioritise experiments.",
} as const;
export const properties = [
  {
    id: "experimental_bandgap_eV",
    label: "Electronic band gap",
    short: "Band gap",
    units: "eV",
    examples: ["ZnO", "GaAs", "CdSe", "TiO2"],
  },
  {
    id: "critical_temperature_K",
    label: "Critical temperature",
    short: "Critical temperature",
    units: "K",
    examples: ["MgB2"],
  },
] as const;
export type PropertyId = (typeof properties)[number]["id"];
export type View =
  | "home"
  | "analysis"
  | "discover"
  | "explore"
  | "research"
  | "planner"
  | "projects"
  | "compare";
export type Theme = "light" | "dark";
