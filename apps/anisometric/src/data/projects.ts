/** Application research records only. No scientific calculations or canonicalisation. */
import { ApiError, operatorEndpoint } from "./live.ts";
import type { PredictionResponse, SavedMaterial } from "./live.ts";
import type { PropertyId } from "../brand";
import type { LiveSession } from "../components/LiveDiscovery";
import type { Population } from "./discovery";
import type { RecordPacket } from "./structures";
export type SourceRecipe = {
  source: string;
  include: string;
  exclude: string;
  system: string;
  minimum: number;
  maximum: number;
  limit: number;
  seed: string;
  replace: string;
  targets: string;
  offline: boolean;
};
export const defaultRecipe = (): SourceRecipe => ({
  source: "manual",
  include: "",
  exclude: "",
  system: "",
  minimum: 1,
  maximum: 6,
  limit: 128,
  seed: "GaAs",
  replace: "Ga",
  targets: "Al,In",
  offline: false,
});
export type StructureSelection = {
  bundledId?: string;
  packet?: RecordPacket;
  cifBase64?: string;
  attachmentError?: string;
  /** Present when the record was chosen by the automatic selection policy. */
  selection?: import("./structureSelection").AutomaticSelection;
};
export type Investigation = {
  id: string;
  name: string;
  savedAt: string;
  response: PredictionResponse;
  rowIndex: number;
  origin?: SavedMaterial["origin"];
  structure?: StructureSelection;
};
export type ExplorationMemory = {
  key?: string;
  cached?: Record<
    string,
    {
      projection: import("./exploration").ProjectionResponse;
      periodic: import("./exploration").PeriodicTableResponse;
    }
  >;
  networks?: Record<string, import("./live").PredictionRow>;
  tab: string;
  element: string | null;
  system: string;
  camera: { x: number; y: number; zoom: number };
  colour: "property" | "sd";
};
export const defaultExploration = (): ExplorationMemory => ({
  tab: "space",
  element: null,
  system: "",
  camera: { x: 0, y: 0, zoom: 1 },
  colour: "property",
});
export type ResearchState = {
  version: 1;
  notes: string;
  investigations: Investigation[];
  screenings?: {
    id: string;
    name: string;
    savedAt: string;
    session: LiveSession;
    recipe: SourceRecipe;
  }[];
  structures: Record<string, StructureSelection>;
  shortlistName: string;
  lists: Record<string, Record<string, SavedMaterial>>;
  shortlist: Record<string, SavedMaterial>;
  recipe: SourceRecipe;
  exploration: ExplorationMemory;
  formula: string;
  property: PropertyId;
  response: PredictionResponse | null;
  analysisIndex: number;
  discoverySession: LiveSession;
  exploreSource: "investigate" | "discover";
  populations: Population[];
  comparisons: string[];
};
export type Packed = { state: unknown; packets: Record<string, unknown> };
export type Project = {
  id: string;
  name: string;
  revision: number;
  created: number;
  updated: number;
  archived: number;
  origin: "local_saved" | "imported_unverified";
  document: Packed;
};
export function pack(state: ResearchState): Packed {
  const packets: Record<string, unknown> = {},
    seen = new Map<string, string>();
  function walk(v: unknown): unknown {
    if (Array.isArray(v)) return v.map(walk);
    if (v && typeof v === "object") {
      const obj = v as Record<string, unknown>;
      if (obj.mode === "live" || typeof obj.contract === "string") {
        const text = JSON.stringify(obj);
        let id = seen.get(text);
        if (!id) {
          id = `p${seen.size}`;
          seen.set(text, id);
          packets[id] = obj;
        }
        return { $packet: id };
      }
      return Object.fromEntries(
        Object.entries(obj).map(([k, x]) => [k, walk(x)]),
      );
    }
    return v;
  }
  const document = { state: walk(state), packets };
  if (new TextEncoder().encode(JSON.stringify(document)).length > 15_500_000)
    throw new ApiError(
      "project_limit",
      "Research snapshot exceeds 15.5 MB; save smaller projects.",
    );
  return document;
}
export function unpack(document: Packed): ResearchState {
  function walk(v: unknown): unknown {
    if (Array.isArray(v)) return v.map(walk);
    if (v && typeof v === "object") {
      const obj = v as Record<string, unknown>;
      if (Object.keys(obj).length === 1 && typeof obj.$packet === "string") {
        if (!Object.hasOwn(document.packets, obj.$packet))
          throw new ApiError("project_schema", "Missing saved packet.");
        return document.packets[obj.$packet];
      }
      if (
        Object.keys(obj).some((k) =>
          ["__proto__", "constructor", "prototype"].includes(k),
        )
      )
        throw new ApiError("project_schema", "Unsupported object key.");
      return Object.fromEntries(
        Object.entries(obj).map(([k, x]) => [k, walk(x)]),
      );
    }
    return v;
  }
  const state = walk(document.state) as ResearchState;
  if (
    state.version !== 1 ||
    !Array.isArray(state.investigations) ||
    !state.discoverySession ||
    !state.shortlist ||
    !state.recipe ||
    !state.exploration
  )
    throw new ApiError(
      "project_schema",
      "Unsupported research project version.",
    );
  return state;
}
export async function projectCall<T>(
  route: string,
  body: unknown,
  text = false,
): Promise<T> {
  if (import.meta.env?.VITE_HOSTED) {
    try {
      const { browserProject } = await import("./browserProjects.ts");
      return (await browserProject(route, body)) as T;
    } catch (error) {
      if (error instanceof ApiError) throw error;
      throw new ApiError(
        "project_storage",
        "Check the project format and available browser storage. Your current draft is unchanged.",
      );
    }
  }
  let r: Response;
  try {
    r = await fetch(operatorEndpoint() + "/projects/v1/" + route, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      credentials: "omit",
      cache: "no-store",
      signal: AbortSignal.timeout(30000),
    });
  } catch {
    throw new ApiError(
      "project_storage",
      "Local project service is unavailable or timed out. Your draft remains here; export a recovery JSON before closing.",
    );
  }
  if (!r.ok) {
    const e = await r.json().catch(() => null);
    throw new ApiError(
      e?.error?.code ?? "project_storage",
      e?.error?.message ?? "Project operation failed; current draft retained.",
      r.status,
    );
  }
  return (text ? await r.text() : await r.json()) as T;
}
export function downloadFile(
  value: unknown,
  name: string,
  media = "application/json",
) {
  const content =
    typeof value === "string"
      ? value
      : JSON.stringify(value, null, import.meta.env?.VITE_HOSTED ? 0 : 2) +
        "\n";
  const url = URL.createObjectURL(new Blob([content], { type: media })),
    a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export function compatible(items: SavedMaterial[]) {
  return (
    items.length > 0 &&
    items.every(
      (v) =>
        v.response.property_id === items[0].response.property_id &&
        v.response.units === items[0].response.units &&
        v.response.model_version === items[0].response.model_version &&
        v.response.provenance.serving_manifest_sha256 ===
          items[0].response.provenance.serving_manifest_sha256,
    )
  );
}

export function fingerprintState(value: unknown): string {
  function sorted(v: unknown): unknown {
    if (Array.isArray(v)) return v.map(sorted);
    if (v && typeof v === "object")
      return Object.fromEntries(
        Object.entries(v)
          .sort(([a], [b]) => a.localeCompare(b))
          .map(([k, x]) => [k, sorted(x)]),
      );
    return v;
  }
  return JSON.stringify(sorted(value));
}
