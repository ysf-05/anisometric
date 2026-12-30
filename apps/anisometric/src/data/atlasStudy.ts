/** Read-only access to the atlas study's aggregate tables. Nothing is estimated in the browser. */
import raw from "./atlasStudy.json" with { type: "json" };

type Row = Record<string, number | string | null>;
export const study = raw as unknown as {
  served_arm: "taught" | "looked_up" | "filtered" | "refined";
  compositions: number;
  chemical_systems: number;
  decision: {
    band_gap: {
      primary: {
        version2_mae: number;
        taught_mae: number;
        splits_improved: number;
        splits: number;
      };
      promoted: boolean;
    };
  };
  tables: Record<string, Row[]>;
  sources: Record<string, string>;
};
export function pick(table: string, where: Row): Record<string, number> {
  const found = study.tables[table].filter((r) =>
    Object.entries(where).every(([k, v]) => r[k] === v),
  );
  if (found.length !== 1)
    throw new Error(
      `${table}: ${JSON.stringify(where)} matches ${found.length} rows`,
    );
  return found[0] as Record<string, number>;
}
export const gapPoint = (arm: string, population = "all") =>
  pick("band_gap_points", { arm, population });
export const gapDelta = (arm: string, against: string, population = "all") =>
  pick("band_gap_paired", { arm, against, population });
export const enthalpyPoint = (arm: string, population = "all") =>
  pick("enthalpy_points", { arm, population });
export const enthalpyDelta = (
  arm: string,
  against: string,
  population = "all",
) => pick("enthalpy_paired", { arm, against, population });
export function curve(arm: string) {
  return study.tables.enthalpy_learning_curve
    .filter((r) => r.arm === arm)
    .map((r) => ({
      n: Number(r.training_compositions),
      mae: Number(r.mae),
      low: Number(r.mae_min),
      high: Number(r.mae_max),
    }))
    .sort((a, b) => a.n - b.n);
}
/** Error at any training size between the measured ones, straight on a log-size axis. */
export function errorAt(points: { n: number; mae: number }[], n: number) {
  if (n <= points[0].n) return points[0].mae;
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1],
      b = points[i];
    if (n <= b.n) {
      const t = Math.log(n / a.n) / Math.log(b.n / a.n);
      return a.mae + t * (b.mae - a.mae);
    }
  }
  return points.at(-1)!.mae;
}
/** Smallest training size on the curve that reaches an error, or null if it never does. */
export function sizeFor(points: { n: number; mae: number }[], mae: number) {
  if (points[0].mae <= mae) return points[0].n;
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1],
      b = points[i];
    if (b.mae <= mae) {
      const t = (a.mae - mae) / (a.mae - b.mae);
      return Math.round(a.n * (b.n / a.n) ** t);
    }
  }
  return null;
}
