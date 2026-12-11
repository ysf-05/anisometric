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
    if (PROVIDER_CODES.test(error.code))
      return "The Crystallography Open Database could not be reached.";
    return error.message;
  }
  return "Structure lookup failed.";
}

async function runLookup(
  formula: string,
  property: string,
  offline: boolean,
  signal: AbortSignal,
  update: (state: LookupState) => void,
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
  if (!offline && !local.retrieved_at) {
    update({ status: "searching", ...base });
    // Uses cached metadata when fresh (<24 h); otherwise one bounded COD query.
    search = await whenIdle(
      () => structural.search(context, false, false, signal),
      signal,
    );
  }
  const ranked = rankMatches(search.matches, search.cached_records);
  if (!ranked.length)
    return {
      status: "none",
      ...base,
      search,
      reason:
        offline && !local.retrieved_at ? "offline_no_cache" : "no_records",
    };
  let attempts = 0,
    downloads = 0,
    fallback: { packet: RecordPacket; reasons: string[] } | null = null;
  for (const candidate of ranked) {
    if (attempts >= MAX_ATTEMPTS) break;
    if (!candidate.cached && (offline || downloads >= MAX_PROVIDER_RETRIEVALS))
      continue;
    attempts += 1;
    if (!candidate.cached) downloads += 1;
    update({ status: "verifying", ...base, attempt: attempts, search });
    let packet: RecordPacket;
    try {
      packet = await whenIdle(
        () =>
          structural.record(
            context,
            { cod_id: candidate.match.cod_id },
            offline,
            signal,
          ),
        signal,
      );
    } catch (error) {
      if (signal.aborted) throw error;
      // Provider/transport failures end the lookup; validation failures
      // (disorder, composition mismatch, unsupported CIF) try the next record.
      if (error instanceof ApiError && PROVIDER_CODES.test(error.code))
        return {
          status: "failed",
          ...base,
          search,
          message: lookupMessage(error),
        };
      continue;
    }
    const conditions = verifiedConditions(packet);
    const reasons = [...candidate.reasons];
    if (conditions === "non_ambient")
      reasons.push("CIF reports non-ambient temperature or pressure");
    if (candidate.ambient !== "non_ambient" && conditions !== "non_ambient")
      return selected(packet, reasons, ranked.length, attempts);
    fallback ??= { packet, reasons };
  }
  if (fallback)
    return selected(
      fallback.packet,
      [...fallback.reasons, "No ambient-condition record verified"],
      ranked.length,
      attempts,
    );
  return { status: "none", ...base, search, reason: "none_verified" };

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
    (formula: string, property: string, offline: boolean) => {
      generation.current += 1;
      controller.current?.abort();
      const mine = generation.current,
        abort = (controller.current = new AbortController());
      const update = (next: LookupState) => {
        if (mine === generation.current && !abort.signal.aborted)
          setState(next);
      };
      void runLookup(formula, property, offline, abort.signal, update).then(
        update,
        (error) => {
          if (abort.signal.aborted) return;
          update({
            status: "failed",
            formula,
            property,
            message: lookupMessage(error),
          });
        },
      );
    },
    [],
  );
  useEffect(() => () => controller.current?.abort(), []);
  return { state, start, cancel };
}
