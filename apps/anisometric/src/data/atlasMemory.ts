/** What the property map remembers while the visitor moves around the site. Kept apart from the
 * map itself so the first page load does not include it. */
import type { AxisId, Query } from "./atlas";

export type AtlasMemory = {
  query: Query;
  x: AxisId;
  y: AxisId;
  sort: AxisId;
  descending: boolean;
  recipe: string | null;
  selected: string | null;
};
export const defaultAtlas = (): AtlasMemory => ({
  query: { ranges: {}, include: [], exclude: [], only: [], maxElements: 8 },
  x: "gap",
  y: "bulk",
  sort: "stability",
  descending: false,
  recipe: null,
  selected: null,
});
