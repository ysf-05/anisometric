/** Hosted project files never travel to a worker. IndexedDB serialises edits
 * across tabs. A checksum detects damage but never authenticates an import. */
import { ApiError } from "./live.ts";
import { unpack } from "./projects.ts";
import type { Project, Packed, ResearchState } from "./projects.ts";
import { safeCsv } from "./safeCsv.ts";

type Input = {
  id: string;
  name: string;
  revision: number;
  source_project_id?: string;
  document: Packed;
  package: { contract: string; name: string; sha256: string; document: Packed };
  kind: string;
  selection: string;
};
const contract = "anisometric-project-v1";
const warning =
  "Historical snapshot. Predictions have not been reverified. Composition alone does not establish physical properties or stability.";
function ensure(ok: unknown): asserts ok {
  if (!ok)
    throw new ApiError(
      "project_schema",
      "The project is incomplete, damaged or incompatible.",
    );
}
export async function hash(bytes: Uint8Array<ArrayBuffer>) {
  const result = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(result), (n) =>
    n.toString(16).padStart(2, "0"),
  ).join("");
}
// Match the sorted, ASCII-escaped JSON in the local Python project format.
function canonical(x: unknown): string {
  if (Array.isArray(x)) return "[" + x.map(canonical).join(",") + "]";
  if (x && typeof x === "object")
    return (
      "{" +
      Object.keys(x)
        .sort()
        .map(
          (k) =>
            canonical(k) + ":" + canonical((x as Record<string, unknown>)[k]),
        )
        .join(",") +
      "}"
    );
  if (typeof x === "number") {
    ensure(Number.isFinite(x));
    if (Number.isInteger(x)) return BigInt(x).toString();
    if (Math.abs(x) < 0.0001)
      return x.toExponential().replace(/e-(\d)$/, "e-0$1");
  }
  return JSON.stringify(x).replace(
    /[\u007f-\uffff]/g,
    (c) => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0"),
  );
}
async function checksum(d: Packed) {
  return hash(new TextEncoder().encode(canonical(d)));
}

function snapshotCSV(s: ResearchState, kind: string, selection: string) {
  const output: Record<string, unknown>[] = [];
  if (kind === "ranking") {
    const rank = s.discoverySession.comparison?.rankings.find(
      (r) => r.strategy === selection,
    );
    ensure(rank);
    for (const row of rank.rankings) {
      const interval = "interval" in row ? row.interval : null;
      output.push({
        user_id: row.user_id,
        formula: row.formula,
        canonical_id: row.canonical_id,
        rank: row.rank,
        selected: row.selected,
        prediction: row.prediction,
        interval_level: interval?.level,
        interval_lower: interval?.lower,
        interval_upper: interval?.upper,
        scientific_status: rank.scientific_status,
        support_cautions: "cautions" in row ? row.cautions.join(";") : "",
        score: row.score,
        strategy: rank.strategy,
        model_version: rank.model_version,
        schema_version: rank.schema_version,
        serving_manifest_sha256: rank.provenance.serving_manifest_sha256,
        pool_hash: rank.candidate_pool_sha256,
        details_json: JSON.stringify(row),
      });
    }
  } else {
    const inv = s.investigations.find((i) => i.id === selection);
    const entries =
      kind === "shortlist"
        ? Object.values(s.shortlist).filter(
            (i) => i.response.property_id === selection,
          )
        : [];
    const response =
      kind === "batch"
        ? s.discoverySession.response
        : kind === "investigation"
          ? inv?.response
          : null;
    if (response)
      for (const row of response.results)
        if (kind === "batch" || row.row_index === inv?.rowIndex)
          entries.push({ response, row });
    for (const { row, response: r } of entries) {
      const interval = row.uncertainty?.intervals?.[0];
      output.push({
        row_index: row.row_index,
        user_id: row.user_id,
        formula: row.original_formula,
        canonical_id: row.canonical_id,
        property_id: r.property_id,
        units: r.units,
        prediction: row.point?.base,
        interval_level: interval?.level,
        interval_lower: interval?.lower,
        interval_upper: interval?.upper,
        interval_group: interval && "group" in interval ? interval.group : "",
        identity_cohorts: row.identity_status?.cohorts.join(";"),
        warnings_json: JSON.stringify(row.warnings),
        support_cautions:
          row.chemical_support && "cautions" in row.chemical_support
            ? row.chemical_support.cautions.join(";")
            : "",
        imputed_descriptor_count:
          row.chemical_support &&
          "imputed_descriptor_count" in row.chemical_support
            ? row.chemical_support.imputed_descriptor_count
            : "",
        application_reference_sha256:
          "application_reference_sha256" in r.provenance
            ? r.provenance.application_reference_sha256
            : "",
        error_code: row.error?.code,
        schema_version: r.schema_version,
        model_version: r.model_version,
        dataset_doi: r.provenance.dataset_doi,
        serving_manifest_sha256: r.provenance.serving_manifest_sha256,
        details_json: JSON.stringify(row),
      });
    }
  }
  ensure(output.length);
  return (
    [
      Object.keys(output[0]).join(",") + ",snapshot_status",
      ...output.map(
        (row) =>
          Object.values(row).map(safeCsv).join(",") +
          ",historical_snapshot_not_reverified",
      ),
    ].join("\n") + "\n"
  );
}

function database(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open("anisometric-projects", 1);
    request.onupgradeneeded = () =>
      request.result.createObjectStore("projects", { keyPath: "id" });
    request.onerror = () => reject(request.error);
    request.onsuccess = () => resolve(request.result);
  });
}
function transaction(
  db: IDBDatabase,
  route: string,
  b: Input,
): Promise<unknown> {
  return new Promise((resolve, reject) => {
    const tx = db.transaction(
      "projects",
      ["get", "list", "export", "summary"].includes(route)
        ? "readonly"
        : "readwrite",
    );
    const table = tx.objectStore("projects");
    let result: unknown;
    tx.oncomplete = () => resolve(result);
    tx.onabort = () => reject(tx.error);
    const now = Math.floor(Date.now() / 1000);
    if (route === "list") {
      const projects: Omit<Project, "document">[] = [];
      const cursor = table.openCursor();
      cursor.onsuccess = () => {
        const entry = cursor.result;
        if (entry) {
          const { document: _, ...meta } = entry.value as Project;
          projects.push(meta);
          entry.continue();
        } else
          result = { projects: projects.sort((a, b) => b.updated - a.updated) };
      };
      return;
    }
    const create = ["create", "import", "recovery"].includes(route);
    const id = create ? b.source_project_id : b.id;
    const read = table.get(id || "");
    read.onsuccess = () => {
      try {
        const prev = read.result as Project | undefined;
        if (id && !prev)
          throw new ApiError("project_missing", "Saved project not found.");
        if (create) {
          const p: Project = {
            id: crypto.randomUUID(),
            revision: 1,
            name: b.name,
            document: b.document,
            origin:
              route === "create"
                ? (prev?.origin ?? "local_saved")
                : "imported_unverified",
            created: now,
            updated: now,
            archived: 0,
          };
          table.add(p);
          result = p;
          return;
        }
        ensure(prev);
        if (["get", "export", "summary"].includes(route)) {
          result = prev;
          return;
        }
        if (prev.revision !== b.revision)
          throw new ApiError(
            "project_conflict",
            "This project changed in another tab. Export your draft before reopening.",
          );
        if (route === "save" && !prev.archived) prev.document = b.document;
        else if (route === "rename") prev.name = b.name;
        else if (route === "archive" || route === "restore")
          prev.archived = Number(route === "archive");
        else ensure(false);
        prev.updated = now;
        prev.revision++;
        table.put(prev);
        result = prev;
      } catch (e) {
        reject(e);
        tx.abort();
      }
    };
  });
}
export async function browserProject(
  route: string,
  input: unknown,
): Promise<unknown> {
  const b = { ...(input as Input) };
  if (route === "csv")
    return snapshotCSV(unpack(b.document), b.kind, b.selection);
  if (route === "import" || route === "recovery") {
    if (route === "import") {
      ensure(b.package?.contract === contract);
      b.name = b.package.name.slice(0, 109) + " (imported)";
      b.document = b.package.document;
    }
    const { validateImport } = await import("./validateImport.ts");
    await validateImport(b.document);
    if (route === "import")
      ensure((await checksum(b.document)) === b.package.sha256);
  }
  if (["create", "save", "recovery", "import"].includes(route))
    unpack(b.document);
  if (["create", "rename", "recovery", "import"].includes(route)) {
    ensure(
      typeof b.name === "string" &&
        b.name.trim().length &&
        b.name.length <= 120,
    );
    b.name = b.name.trim();
  }
  const db = await database();
  try {
    const p = (await transaction(db, route, b)) as Project;
    if (route === "export")
      return {
        contract,
        name: p.name,
        document: p.document,
        sha256: await checksum(p.document),
        limitations: warning,
      };
    if (route === "summary") {
      const s = unpack(p.document);
      const lines = [
        p.name,
        "Revision " + p.revision + " · " + p.origin,
        warning,
        "Investigations",
      ];
      for (const inv of s.investigations) {
        const r = inv.response,
          row = r.results.find((x) => x.row_index === inv.rowIndex);
        lines.push(
          [
            row?.original_formula,
            row?.point?.base,
            r.units,
            r.model_version,
            r.provenance.serving_manifest_sha256,
          ].join(" · "),
        );
      }
      lines.push(
        "Screenings: " + (s.screenings?.length ?? 0),
        "Shortlist: " + Object.keys(s.shortlist).length,
        "Notes",
        s.notes,
      );
      return lines
        .map((v) => String(v).replace(/[<>]/g, "").replace(/\n/g, "\n    "))
        .join("\n\n");
    }
    return p;
  } finally {
    db.close();
  }
}
