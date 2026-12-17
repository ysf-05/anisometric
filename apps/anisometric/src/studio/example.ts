// Developer-only direct links for review, never accepted as arbitrary formulas.
const id =
  import.meta.env?.DEV && typeof window !== "undefined"
    ? new URLSearchParams(location.search).get("sample")
    : null;
export const sample = id === "zno" || id === "pool" ? id : null;
export const candidates =
  "ZnO\nGaAs\nTiO2\nSi\nCdTe\nGaN\nAlN\nMgO\nInP\nZnS\nCdS\nGe";
