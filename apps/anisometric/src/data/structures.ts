import { specimenHeaders } from "./specimenHeaders.ts";
/** Independent local structural transport. No model inputs or prediction values. */
import type { StructureDisplayState } from "../integration/structureDisplay";
import { validateStructure } from "../viewer/model.ts";
import { ApiError } from "./live.ts";
export const STRUCTURAL_CONTRACT = "anisometric-structures-v1";
export const MAX_CIF_BYTES = 1_000_000;
export type StructureContext = {
  formula: string;
  property_id: string;
  canonical_id: string;
};
export type StructuralRecord = {
  kind: "cod" | "user";
  provider_id: string;
  provider_destination: string | null;
  source_url: string | null;
  retrieval_url: string | null;
  retrieved_at: string;
  cif_sha256: string;
  conversion_version: string;
  canonical_by_property: Record<string, string>;
  filename: string | null;
  display: Extract<StructureDisplayState, { status: "available" }>;
  metadata: {
    name: string | null;
    space_group: string;
    cell_parameters: number[];
    reference: string;
    doi: string | null;
    licence: string;
    conditions: { tag: string; value: string; units: string }[];
    qualifications: string[];
  };
};
export type RecordPacket = {
  contract: string;
  property_id: string;
  canonical_id: string;
  record: StructuralRecord;
  record_key: string;
  status: string;
  offline: boolean;
};
export type CachedStructure = {
  record_key: string;
  kind: "cod" | "user";
  provider_id: string;
  name: string | null;
  cif_sha256: string;
  retrieved_at: string;
  source_url: string | null;
};
export type StructureMatch = {
  cod_id: string;
  name: string | null;
  formula: string;
  space_group: string | null;
  reference: string;
  temperature_K: string | null;
  cif_verification: "pending";
  source_url: string;
};
export type SearchPacket = {
  contract: string;
  property_id: string;
  canonical_id: string;
  matches: StructureMatch[];
  cached_records: CachedStructure[];
  status: string;
  retrieved_at: string | null;
  total_matches: number;
  query_formula: string;
  provider: string;
  qualification: string;
};
export function structureEndpoint(
  value = import.meta.env?.VITE_STRUCTURE_API_PORT ?? "8770",
) {
  if (import.meta.env?.VITE_HOSTED) return "/api";
  if (!/^\d{1,5}$/.test(value) || Number(value) < 1 || Number(value) > 65535)
    throw new ApiError(
      "operator_configuration",
      "Structural API port must be an integer on loopback.",
    );
  return `http://127.0.0.1:${Number(value)}`;
}
function envelope(
  value: { contract: string; property_id: string; canonical_id: string },
  context: StructureContext,
) {
  if (
    value.contract !== STRUCTURAL_CONTRACT ||
    value.property_id !== context.property_id ||
    // An empty canonical_id is only used by locate(), which adopts the
    // service identity and requires the caller to match it to the prediction.
    (context.canonical_id !== "" && value.canonical_id !== context.canonical_id)
  )
    throw new ApiError(
      "incompatible_structure_response",
      "Structural response does not match the current validated composition.",
    );
}
export function checkRecord(packet: RecordPacket, context: StructureContext) {
  envelope(packet, context);
  const record = packet.record;
  if (
    !/^structure_[0-9a-f]{64}$/.test(packet.record_key) ||
    !record ||
    !["cod", "user"].includes(record.kind) ||
    record.canonical_by_property?.[context.property_id] !==
      context.canonical_id ||
    validateStructure(record.display) ||
    record.display.status !== "available" ||
    !record.display.displayOnly ||
    record.display.relationshipToPrediction !==
      "not_model_input_or_predicted_structure" ||
    !/^[0-9a-f]{64}$/.test(record.cif_sha256) ||
    "point" in record
  )
    throw new ApiError(
      "incompatible_structure_response",
      "The structural record failed independent display/identity validation.",
    );
  if (record.kind === "user" && record.source_url !== null)
    throw new ApiError(
      "incompatible_structure_response",
      "User-supplied structures must remain clearly local.",
    );
  if (
    record.kind === "cod" &&
    (!/^[1-9][0-9]{6}$/.test(record.provider_id) ||
      ![
        `https://qiserver.ugr.es/cod/${record.provider_id}.html`,
        `https://www.crystallography.net/cod/${record.provider_id}.html`,
      ].includes(record.source_url ?? ""))
  )
    throw new ApiError(
      "incompatible_structure_response",
      "The returned structural source is outside the supported COD destinations.",
    );
  return packet;
}
async function call(
  path: string,
  context: StructureContext,
  extra: Record<string, unknown>,
  signal: AbortSignal,
  binary = false,
) {
  let response: Response;
  try {
    response = await fetch(structureEndpoint() + "/structures/v1/" + path, {
      method: "POST",
      headers: specimenHeaders(),
      body: JSON.stringify({
        formula: context.formula,
        property_id: context.property_id,
        ...extra,
      }),
      signal: AbortSignal.any([signal, AbortSignal.timeout(85000)]),
      cache: "no-store",
    });
  } catch (error) {
    if (signal.aborted) throw error;
    throw new ApiError(
      "structural_transport_unavailable",
      "The independent structural service is unavailable or timed out. Your scientific prediction remains separate.",
    );
  }
  if (!response.ok) {
    let value;
    try {
      value = await response.json();
    } catch {
      throw new ApiError(
        "structural_failure",
        "The structural service returned an invalid error response.",
        response.status,
      );
    }
    throw new ApiError(
      value.error?.code ?? "structural_failure",
      value.error?.message ?? "Structural request failed.",
      response.status,
    );
  }
  if (binary) {
    if (response.headers.get("Content-Type") !== "chemical/x-cif")
      throw new ApiError(
        "invalid_export",
        "The structural export was not a CIF.",
      );
    const bytes = await response.arrayBuffer();
    if (bytes.byteLength > MAX_CIF_BYTES)
      throw new ApiError(
        "invalid_export",
        "Structural export exceeds the local byte limit.",
      );
    return bytes;
  }
  const value = await response.json();
  envelope(value, context);
  return value;
}
/**
 * Local-only first step of automatic lookup, issued in parallel with the
 * prediction: reads cached COD metadata and verified records without any
 * provider request, and learns the structural service's canonical identity.
 * The caller must confirm that identity equals the prediction row's before use.
 */
async function locate(
  formula: string,
  property_id: string,
  signal: AbortSignal,
): Promise<SearchPacket> {
  const provisional = { formula, property_id, canonical_id: "" };
  const value = (await call(
    "search",
    provisional,
    { offline: true, refresh: false, limit: 24 },
    signal,
  )) as SearchPacket;
  if (
    typeof value.canonical_id !== "string" ||
    !value.canonical_id ||
    !Array.isArray(value.matches) ||
    value.matches.length > 24 ||
    !Array.isArray(value.cached_records) ||
    value.cached_records.length > 24
  )
    throw new ApiError(
      "incompatible_structure_response",
      "Structural lookup returned an incomplete identity or exceeded its bounded scope.",
    );
  return value;
}
export const structural = {
  locate,
  search: async (
    context: StructureContext,
    offline: boolean,
    refresh: boolean,
    signal: AbortSignal,
  ) => {
    const value = (await call(
      "search",
      context,
      { offline, refresh, limit: 24 },
      signal,
    )) as SearchPacket;
    if (
      !Array.isArray(value.matches) ||
      value.matches.length > 24 ||
      !Array.isArray(value.cached_records) ||
      value.cached_records.length > 24
    )
      throw new ApiError(
        "incompatible_structure_response",
        "Structural search exceeded its bounded record scope.",
      );
    return value;
  },
  cache: async (context: StructureContext, signal: AbortSignal) => {
    const value = (await call("cache", context, {}, signal)) as {
      records: CachedStructure[];
    };
    if (!Array.isArray(value.records) || value.records.length > 24)
      throw new ApiError(
        "incompatible_structure_response",
        "Local structural cache exceeded its bounded record scope.",
      );
    return value;
  },
  record: async (
    context: StructureContext,
    selection: { cod_id?: string; record_key?: string; refresh?: boolean },
    offline: boolean,
    signal: AbortSignal,
  ) => {
    const packet = checkRecord(
      (await call(
        "records",
        context,
        { ...selection, offline },
        signal,
      )) as RecordPacket,
      context,
    );
    if (
      (selection.cod_id &&
        (packet.record.kind !== "cod" ||
          packet.record.provider_id !== selection.cod_id)) ||
      (selection.record_key && packet.record_key !== selection.record_key)
    )
      throw new ApiError(
        "incompatible_structure_response",
        "The structural response does not match the selected source record.",
      );
    return packet;
  },
  import: async (
    context: StructureContext,
    file: File,
    signal: AbortSignal,
  ) => {
    if (!file.size || file.size > MAX_CIF_BYTES)
      throw new ApiError(
        "cif_size_or_format",
        "Select one nonempty text CIF no larger than 1,000,000 bytes.",
      );
    const bytes = new Uint8Array(await file.arrayBuffer());
    if (signal.aborted) throw new DOMException("Cancelled", "AbortError");
    let text = "";
    for (let i = 0; i < bytes.length; i += 32768)
      text += String.fromCharCode(...bytes.subarray(i, i + 32768));
    return checkRecord(
      (await call(
        "import",
        context,
        { cif_base64: btoa(text), filename: file.name },
        signal,
      )) as RecordPacket,
      context,
    );
  },
  export: async (context: StructureContext, key: string, signal: AbortSignal) =>
    (await call(
      "export",
      context,
      { record_key: key },
      signal,
      true,
    )) as ArrayBuffer,
};
export function downloadCif(bytes: ArrayBuffer, record: StructuralRecord) {
  const url = URL.createObjectURL(
      new Blob([bytes], { type: "chemical/x-cif" }),
    ),
    link = document.createElement("a");
  link.href = url;
  link.download =
    record.kind === "cod"
      ? `cod-${record.provider_id}.cif`
      : `user-${record.cif_sha256.slice(0, 12)}.cif`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
