export const placementLimit = 12;

export function preparePlacement(text: string) {
  const entries = text
    .split(/[,\n]/)
    .map((formula) => formula.trim())
    .filter(Boolean);
  return {
    formulas: entries.slice(0, placementLimit),
    omitted: Math.max(0, entries.length - placementLimit),
  };
}

export function unplottedFormulas(
  formulas: readonly string[],
  points: readonly { user_id: string }[],
) {
  const plotted = new Set(points.map(({ user_id }) => user_id));
  return formulas.filter((_, index) => !plotted.has(String(index)));
}
