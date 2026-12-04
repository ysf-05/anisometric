export const brand = {
  name: "Anisometric",
  wordmark: "anisometric",
  description:
    "Explore material properties and discover promising compositions.",
  subtitle: "Predictive Materials Informatics",
  tagline: "Beyond familiar chemistry.",
  proposition:
    "Predict material properties. Explore chemical space. Prioritise experiments.",
  phase: "M8A · Local design preview",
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
export type Accent = "blue" | "violet";
