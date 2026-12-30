/** Runtime shape check for prediction responses. The interface renders these
 * values directly, so a contract-breaking body is refused before it reaches
 * React. Presentation safety only: no scientific value is altered. */
const LIMIT = 1e6;
const isObject = (value: unknown): value is Record<string, unknown> =>
  !!value && typeof value === "object" && !Array.isArray(value);
const isValue = (value: unknown): value is number =>
  typeof value === "number" &&
  Number.isFinite(value) &&
  Math.abs(value) <= LIMIT;
const optionalValue = (value: unknown) => value == null || isValue(value);

/** Returns a description of the first problem, or null for a usable response. */
export function predictionProblem(
  response: unknown,
  expectedRows?: number,
): string | null {
  if (!isObject(response)) return "response is not an object";
  if (typeof response.units !== "string") return "units are missing";
  if (!isObject(response.summary)) return "summary is missing";
  if (!isObject(response.provenance)) return "provenance is missing";
  for (const key of ["input_rows", "valid_rows"])
    if (!Number.isInteger(response.summary[key]))
      return `summary.${key} is not an integer`;
  const results = response.results;
  if (!Array.isArray(results)) return "results is not a list";
  if (expectedRows !== undefined && results.length !== expectedRows)
    return `expected ${expectedRows} result rows, received ${results.length}`;
  for (const [index, row] of results.entries()) {
    const where = `results[${index}]`;
    if (!isObject(row)) return `${where} is not an object`;
    if (row.row_index !== index) return `${where}.row_index is out of order`;
    if (typeof row.original_formula !== "string")
      return `${where}.original_formula is not text`;
    if (typeof row.user_id !== "string") return `${where}.user_id is not text`;
    if (!Array.isArray(row.warnings)) return `${where}.warnings is not a list`;
    if (row.error != null) {
      if (
        !isObject(row.error) ||
        typeof row.error.code !== "string" ||
        typeof row.error.message !== "string"
      )
        return `${where}.error is malformed`;
      continue;
    }
    if (typeof row.canonical_id !== "string" || !row.canonical_id)
      return `${where}.canonical_id is missing`;
    if (!isObject(row.point) || !isValue(row.point.base))
      return `${where}.point.base is not a finite number`;
    const base = row.point.base;
    // Both served properties are physically non-negative and clipped at zero.
    if (base < 0) return `${where}.point.base is negative`;
    for (const key of ["ensemble_mean", "analogue_corrected", "pure_strict"])
      if (!optionalValue(row.point[key]))
        return `${where}.point.${key} is not a finite number`;
    if (row.uncertainty == null) continue;
    if (!isObject(row.uncertainty) || !Array.isArray(row.uncertainty.intervals))
      return `${where}.uncertainty.intervals is not a list`;
    for (const key of ["ensemble_sd", "predicted_error_scale"])
      if (!optionalValue(row.uncertainty[key]))
        return `${where}.uncertainty.${key} is not a finite number`;
    for (const interval of row.uncertainty.intervals) {
      if (
        !isObject(interval) ||
        !isValue(interval.lower) ||
        !isValue(interval.upper) ||
        !isValue(interval.level)
      )
        return `${where} has a non-finite interval`;
      if (interval.lower > interval.upper)
        return `${where} has an inverted interval`;
      // Only the primary Version 2 interval is centred on the served point.
      if (
        interval.compatible_point === "e1a" &&
        (base < interval.lower - 1e-9 || base > interval.upper + 1e-9)
      )
        return `${where} interval does not contain the predicted value`;
    }
  }
  return null;
}
