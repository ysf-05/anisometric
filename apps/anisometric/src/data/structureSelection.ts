/**
 * Deterministic automatic structure-reference selection (policy
 * "anisometric-structure-selection-v1"). Display-only: the chosen record is an
 * independent crystallographic reference and is never a model input. The
 * policy expresses a documentation/conditions preference, not phase
 * stability, accuracy or a link to the predicted measurement.
 *
 * Order of sources:
 *   1. An attributed bundled reference for this exact composition.
 *   2. COD metadata (locally cached first; provider only when online),
 *      ranked below, then verified through the existing trusted CIF pipeline.
 * The structural service already admits only exact-composition,
 * non-theoretical, non-duplicate COD entries, and verification rejects
 * disordered/partial-occupancy or unsupported geometry.
 */
import type {
  CachedStructure,
  RecordPacket,
  StructureMatch,
} from "./structures.ts";

export const SELECTION_POLICY = "anisometric-structure-selection-v1";
/** Upper bound on new CIF downloads per automatic lookup (provider pacing ~10 s each). */
export const MAX_PROVIDER_RETRIEVALS = 3;
/** Total verification attempts, including already-cached records. */
export const MAX_ATTEMPTS = 5;
export const AMBIENT_K: [number, number] = [273, 313];
/** CIF pressures are reported in kPa; above this is treated as non-ambient. */
export const AMBIENT_MAX_KPA = 1000;

export type Ambient = "ambient" | "unreported" | "non_ambient";

/** Leading numeric value of a reported temperature such as "293(2)". */
export function reportedNumber(value: string | null | undefined) {
  if (value === null || value === undefined) return null;
  const match = /^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))/.exec(String(value));
  return match ? Number(match[1]) : null;
}

export function temperatureClass(value: string | null | undefined): Ambient {
  const t = reportedNumber(value);
  if (t === null || !Number.isFinite(t)) return "unreported";
  return t >= AMBIENT_K[0] && t <= AMBIENT_K[1] ? "ambient" : "non_ambient";
}

const ambientRank: Record<Ambient, number> = {
  ambient: 0,
  unreported: 1,
  non_ambient: 2,
};

export type RankedMatch = {
  match: StructureMatch;
  ambient: Ambient;
  documentation: number;
  cached: boolean;
  reasons: string[];
};

/** Rank provisional COD metadata deterministically. */
export function rankMatches(
  matches: StructureMatch[],
  cached: CachedStructure[],
): RankedMatch[] {
  const cachedIds = new Set(
    cached.filter((c) => c.kind === "cod").map((c) => c.provider_id),
  );
  return matches
    .map((match) => {
      const ambient = temperatureClass(match.temperature_K);
      const named = !!match.name?.trim();
      const dated = /\b(1[89]|20)\d\d\b/.test(match.reference ?? "");
      const documentation = (named ? 1 : 0) + (dated ? 1 : 0);
      const reasons = [
        ambient === "ambient"
          ? `Measured near room temperature (${reportedNumber(match.temperature_K)} K)`
          : ambient === "unreported"
            ? "Measurement temperature not reported"
            : `Non-ambient measurement (${reportedNumber(match.temperature_K)} K)`,
      ];
      if (named) reasons.push(`Named phase: ${match.name}`);
      if (dated) reasons.push("Dated literature reference");
      if (cachedIds.has(match.cod_id)) reasons.push("Already verified locally");
      return {
        match,
        ambient,
        documentation,
        cached: cachedIds.has(match.cod_id),
        reasons,
      };
    })
    .sort(
      (a, b) =>
        ambientRank[a.ambient] - ambientRank[b.ambient] ||
        b.documentation - a.documentation ||
        Number(b.cached) - Number(a.cached) ||
        Number(a.match.cod_id) - Number(b.match.cod_id),
    );
}

/** COD records persist independently of search metadata, including across
 * provider changes. Never auto-select a user's private CIF. */
export function cachedCandidates(
  matches: StructureMatch[],
  cached: CachedStructure[],
) {
  const ranked = rankMatches(matches, cached).filter((item) => item.cached);
  const ids = new Set(ranked.map((item) => item.match.cod_id));
  const candidates = ranked.map((item) => ({
    id: item.match.cod_id,
    ambient: item.ambient,
    reasons: item.reasons,
  }));
  for (const record of [...cached].sort(
    (a, b) => Number(a.provider_id) - Number(b.provider_id),
  )) {
    if (
      record.kind !== "cod" ||
      !/^[1-9]\d{6}$/.test(record.provider_id) ||
      ids.has(record.provider_id)
    )
      continue;
    ids.add(record.provider_id);
    candidates.push({
      id: record.provider_id,
      ambient: "unreported",
      reasons: ["Verified local COD record for this composition"],
    });
  }
  return candidates;
}

/** Conditions reported inside the verified CIF itself. */
export function verifiedConditions(packet: RecordPacket): Ambient {
  let result: Ambient = "unreported";
  for (const c of packet.record.metadata.conditions) {
    const value = reportedNumber(c.value);
    if (value === null) continue;
    if (c.tag.includes("temperature")) {
      if (value < AMBIENT_K[0] || value > AMBIENT_K[1]) return "non_ambient";
      result = "ambient";
    } else if (c.tag.includes("pressure")) {
      if (value > AMBIENT_MAX_KPA) return "non_ambient";
    }
  }
  return result;
}

export type AutomaticSelection = {
  method: "automatic";
  policy: typeof SELECTION_POLICY;
  /** Plain-language reasons shown to the user and retained in projects. */
  reasons: string[];
  /** Ranked COD candidates considered, and how many were verified. */
  considered: number;
  attempted: number;
  decidedAt: string;
};

export const policySummary =
  "Exact composition only; ordered, fully occupied CIFs that pass local verification; " +
  "local references first; then COD records measured near room temperature " +
  "(273–313 K), then those without a reported temperature; named phases and dated " +
  "literature references preferred; lowest COD ID breaks ties. Up to 24 COD records are " +
  "ranked and at most three new CIFs are downloaded per lookup. This is a documentation " +
  "preference — it does not establish that the phase is stable or the one behind the " +
  "predicted value.";
