/**
 * Automatic independent structure lookup, started alongside (never before or
 * blocking) the composition prediction. Bounded, cancellable and stale-safe:
 * every new formula invalidates the previous lookup, and results are only
 * used after the caller confirms the canonical identity matches the
 * prediction row. No fabricated or unrelated structure is ever substituted.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "./live.ts";
import { structural } from "./structures.ts";
import type {
  RecordPacket,
  SearchPacket,
  StructureContext,
} from "./structures.ts";
import { hasBundledReference } from "../integration/curatedCatalogue.ts";
import {
  MAX_ATTEMPTS,
  MAX_PROVIDER_RETRIEVALS,
  SELECTION_POLICY,
  rankMatches,
  cachedCandidates,
  verifiedConditions,
} from "./structureSelection.ts";
import type { AutomaticSelection } from "./structureSelection.ts";

export type LookupState =
  | { status: "idle" }
  | { status: "checking"; formula: string; property: string }
  | {
      status: "searching";
      formula: string;
      property: string;
      canonical: string;
    }
  | {
      status: "verifying";
      formula: string;
      property: string;
      canonical: string;
      attempt: number;
      search: SearchPacket;
    }
  | { status: "bundled"; formula: string; property: string; canonical: string }
  | {
      status: "selected";
      formula: string;
      property: string;
      canonical: string;
      packet: RecordPacket;
      selection: AutomaticSelection;
      search: SearchPacket;
    }
  | {
      status: "none";
      formula: string;
      property: string;
      canonical: string;
      reason: "offline_no_cache" | "no_records" | "none_verified";
      search: SearchPacket;
    }
  | {
      status: "failed";
      formula: string;
      property: string;
      canonical?: string;
      message: string;
      search?: SearchPacket;
    };

const PROVIDER_CODES = /^provider_|structural_transport_unavailable/;
/** Local worker contention only (HTTP 429 "busy"); never a provider retry. */
const BUSY_WAIT_MS = 2000,
  BUSY_ATTEMPTS = 25;

function pause(ms: number, signal: AbortSignal) {
  return new Promise<void>((resolve, reject) => {
    const timer = setTimeout(resolve, ms);
    signal.addEventListener(
      "abort",
      () => {
        clearTimeout(timer);
        reject(new DOMException("Cancelled", "AbortError"));
      },
      { once: true },
    );
  });
}

/**
 * The structural service has one worker, and an abandoned request (for
 * example after rapid formula switching) can keep it busy until its provider
 * call finishes. Wait for the local worker, bounded to about 50 seconds. The
 * busy response is returned before any provider request is made.
 */
async function whenIdle<T>(task: () => Promise<T>, signal: AbortSignal) {
  for (let attempt = 1; ; attempt++) {
    try {
      return await task();
    } catch (error) {
      if (
        !(error instanceof ApiError) ||
        error.code !== "busy" ||
        attempt >= BUSY_ATTEMPTS ||
        signal.aborted
      )
        throw error;
      await pause(BUSY_WAIT_MS, signal);
    }
  }
}

export function lookupMessage(error: unknown) {
  if (error instanceof ApiError) {
    if (error.code === "busy")
      return "The local structure service stayed busy with an earlier request.";
    if (error.code === "structural_transport_unavailable")
      return "The local structure service is not running.";
    if (error.code === "provider_rate_limit")
      return "The crystal database is busy. Try again later.";
    if (error.code === "provider_timeout")
      return "The crystal database took too long to respond.";
    if (error.code === "provider_schema" || error.code === "provider_limit")
      return "The database returned more records than the viewer can safely process.";
    if (PROVIDER_CODES.test(error.code))
      return "The Crystallography Open Database could not be reached.";
    return error.message;
  }
  return "Structure lookup failed.";
}

// Only failures specific to the submitted CIF justify trying a different
// crystal. Unknown errors, server failures and timeouts are not evidence
// about the crystal, regardless of the HTTP status.
const INVALID_RECORD = new Set([
  "ambiguous_element",
  "cif_size_or_format",
  "composition_mismatch",
  "incompatible_cell_symmetry",
  "inconsistent_symmetry",
  "invalid_cell",
  "invalid_cif",
  "invalid_coordinates",
  "invalid_structure",
  "overlapping_sites",
  "parser_limit",
  "structure_limit",
  "record_id_mismatch",
  "unsupported_blocks",
  "unsupported_composition",
  "unsupported_disorder",
  "unsupported_frames",
  "unsupported_occupancy",
  "unsupported_representation",
  "unsupported_sites",
  "unsupported_symmetry",
]);

export async function runLookup(
  formula: string,
  property: string,
  offline: boolean,
  signal: AbortSignal,
  update: (state: LookupState) => void,
  refresh = false,
): Promise<LookupState> {
  update({ status: "checking", formula, property });
  const local = await whenIdle(
    () => structural.locate(formula, property, signal),
    signal,
  );
  const canonical = local.canonical_id;
  const base = { formula, property, canonical };
  if (hasBundledReference(property, canonical))
    return { status: "bundled", ...base };
  const context: StructureContext = {
    formula,
    property_id: property,
    canonical_id: canonical,
  };
  let search = local;
  const considered = new Set<string>();
  const checked = new Set<string>();
  let attempts = 0,
    downloads = 0;
  let fallback: { packet: RecordPacket; reasons: string[] } | undefined;
  let failure: string | undefined;

  // A normal lookup can finish locally. An explicit retry asks for fresh
  // metadata first, but a provider outage never invalidates verified CIFs.
  const phases = offline
    ? ["local"]
    : refresh
      ? ["refresh"]
      : ["local", "online"];
  lookup: for (const phase of phases) {
    signal.throwIfAborted();
    if (attempts >= MAX_ATTEMPTS) break;
    let online = false;
    if (phase !== "local") {
      update({ status: "searching", ...base });
      try {
        search = await whenIdle(
          () => structural.search(context, false, refresh, signal),
          signal,
        );
        online = true;
      } catch (error) {
        if (signal.aborted) throw error;
        failure = lookupMessage(error);
        if (!(error instanceof ApiError && error.code.startsWith("provider_")))
          break;
      }
    }
    const cached = cachedCandidates(search.matches, search.cached_records);
    const ranked = cached.map((item) => ({ ...item, cached: true }));
    if (online) {
      for (const { match, ...info } of rankMatches(
        search.matches,
        search.cached_records,
      )) {
        if (!info.cached) ranked.push({ ...info, id: match.cod_id });
      }
    }
    for (const candidate of ranked) {
      if (considered.size < 24) considered.add(candidate.id);
    }
    for (const candidate of ranked) {
      signal.throwIfAborted();
      if (attempts >= MAX_ATTEMPTS) break;
      if (!considered.has(candidate.id) || checked.has(candidate.id)) continue;
      if (!candidate.cached && downloads >= MAX_PROVIDER_RETRIEVALS) continue;
      checked.add(candidate.id);
      attempts++;
      if (!candidate.cached) downloads++;
      update({ status: "verifying", ...base, attempt: attempts, search });
      let packet: RecordPacket;
      try {
        packet = await whenIdle(
          () =>
            structural.record(
              context,
              { cod_id: candidate.id },
              candidate.cached,
              signal,
            ),
          signal,
        );
      } catch (error) {
        if (signal.aborted) throw error;
        if (error instanceof ApiError && INVALID_RECORD.has(error.code))
          continue;
        failure = lookupMessage(error);
        if (
          candidate.cached &&
          error instanceof ApiError &&
          ["offline_missing", "cache_missing"].includes(error.code)
        ) {
          // Evicted between listing and reading. A later online search may
          // legitimately offer the same ID for a new, budgeted download.
          checked.delete(candidate.id);
          continue;
        }
        if (!fallback)
          return { status: "failed", ...base, search, message: failure };
        break lookup;
      }
      const conditions = verifiedConditions(packet);
      const reasons = [...candidate.reasons];
      if (conditions === "non_ambient")
        reasons.push("CIF reports non-ambient temperature or pressure");
      if (candidate.ambient !== "non_ambient" && conditions !== "non_ambient") {
        if (!online && phase === "refresh" && failure) reasons.push(failure);
        return selected(packet, reasons, considered.size, attempts);
      }
      fallback ??= { packet, reasons };
    }
  }
  if (fallback)
    return selected(
      fallback.packet,
      [
        ...fallback.reasons,
        failure ??
          "No ambient-condition record verified among the candidates checked",
      ],
      considered.size,
      attempts,
    );
  if (failure) return { status: "failed", ...base, search, message: failure };
  return {
    status: "none",
    ...base,
    search,
    reason: attempts
      ? "none_verified"
      : offline
        ? "offline_no_cache"
        : "no_records",
  };

  function selected(
    packet: RecordPacket,
    reasons: string[],
    considered: number,
    attempted: number,
  ): LookupState {
    return {
      status: "selected",
      ...base,
      packet,
      search,
      selection: {
        method: "automatic",
        policy: SELECTION_POLICY,
        reasons,
        considered,
        attempted,
        decidedAt: new Date().toISOString(),
      },
    };
  }
}

/** One lookup at a time; starting a new one cancels and invalidates the last. */
export function useStructureLookup() {
  const [state, setState] = useState<LookupState>({ status: "idle" });
  const generation = useRef(0),
    controller = useRef<AbortController | null>(null);
  const cancel = useCallback(() => {
    generation.current += 1;
    controller.current?.abort();
    controller.current = null;
    setState({ status: "idle" });
  }, []);
  const start = useCallback(
    (formula: string, property: string, offline: boolean, refresh = false) => {
      generation.current += 1;
      controller.current?.abort();
      const mine = generation.current,
        abort = (controller.current = new AbortController());
      const update = (next: LookupState) => {
        if (mine === generation.current && !abort.signal.aborted)
          setState(next);
      };
      void runLookup(
        formula,
        property,
        offline,
        abort.signal,
        update,
        refresh,
      ).then(update, (error) => {
        if (abort.signal.aborted) return;
        update({
          status: "failed",
          formula,
          property,
          message: lookupMessage(error),
        });
      });
    },
    [],
  );
  useEffect(() => () => controller.current?.abort(), []);
  return { state, start, cancel };
}
