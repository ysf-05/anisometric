/** Links that open one material. The formula sits after the "#", which browsers never send to a server. */
import type { PropertyId } from "../brand";

export type LinkedMaterial = { formula: string; property: PropertyId };

export function materialLink(
  base: string,
  { formula, property }: LinkedMaterial,
): string {
  const query = new URLSearchParams({ material: formula });
  if (property === "critical_temperature_K") query.set("property", "tc");
  return `${base.split("#")[0]}#${query}`;
}
export function parseMaterialLink(hash: string): LinkedMaterial | null {
  if (!hash.startsWith("#material=")) return null;
  const query = new URLSearchParams(hash.slice(1));
  const formula = query.get("material") ?? "";
  // A link is somebody else's text: accept only what a formula can contain.
  if (!/^[A-Za-z0-9().[\]]{1,100}$/.test(formula)) return null;
  return {
    formula,
    property:
      query.get("property") === "tc"
        ? "critical_temperature_K"
        : "experimental_bandgap_eV",
  };
}
