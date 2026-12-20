import { Validator } from "@cfworker/json-schema";
import type { Schema } from "@cfworker/json-schema";
import v1 from "../../../../inference/schemas/v1.0.0.json" with { type: "json" };
import v2 from "../../../../inference/schemas/v2.0.0.json" with { type: "json" };
import { ApiError } from "./live.ts";
import { hash } from "./browserProjects.ts";
import type { Packed, SourceRecipe, StructureSelection } from "./projects.ts";
import { unpack, fingerprintState } from "./projects.ts";
import { checkRecord } from "./structures.ts";
import { checkPopulation } from "./discovery.ts";
import { checkEligibility } from "./eligibility.ts";
import type { LiveSession } from "../components/LiveDiscovery";

function check(valid: unknown): asserts valid {
  if (!valid)
    throw new ApiError(
      "project_schema",
      "The file failed the project integrity or scientific schema checks.",
    );
}
const validators = new Map<string, Validator>();
function science(x: unknown, kind: string) {
  const item = x as { schema_version: string; mode: string };
  check(
    item?.mode === "live" && ["1.0.0", "2.0.0"].includes(item.schema_version),
  );
  const key = item.schema_version + kind;
  let validator = validators.get(key);
  if (!validator) {
    const schema = item.schema_version === "1.0.0" ? v1 : v2;
    validator = new Validator(
      { $defs: schema.$defs, $ref: "#/$defs/" + kind } as Schema,
      "2020-12",
      true,
    );
    validators.set(key, validator);
  }
  check(validator.validate(item).valid);
}
function tree(x: unknown, depth = 0) {
  check(depth < 65);
  if (typeof x === "number") check(Number.isFinite(x));
  if (Array.isArray(x)) check(x.length <= 4096);
  if (x && typeof x === "object")
    for (const [k, v] of Object.entries(x)) {
      check(!["__proto__", "prototype", "constructor"].includes(k));
      if (k === "source_url" && v != null)
        check(
          typeof v === "string" &&
            /^https:\/\/(?:qiserver\.ugr\.es|www\.crystallography\.net)\/cod\/[1-9]\d{6}\.html$/.test(
              v,
            ),
        );
      tree(v, depth + 1);
    }
}
function session(s: LiveSession, r: SourceRecipe) {
  check(
    ["manual", "generate", "cod", "cache"].includes(r.source) &&
      typeof r.offline === "boolean",
  );
  for (const x of [
    r.include,
    r.exclude,
    r.seed,
    r.targets,
    r.replace,
    r.system,
  ])
    check(typeof x === "string" && x.length <= 2000);
  check([r.minimum, r.maximum, r.limit, s.budget].every(Number.isFinite));
  check(
    ["experimental_bandgap_eV", "critical_temperature_K"].includes(
      s.property,
    ) &&
      typeof s.text === "string" &&
      s.text.length <= 2000000,
  );
  check(
    ["formulas", "csv"].includes(s.format) &&
      ["discovery", "research"].includes(s.rankingMode) &&
      typeof s.strategy === "string",
  );
  check(
    Array.isArray(s.range) &&
      s.range.length === 2 &&
      s.range.every(Number.isFinite),
  );
  if (s.candidates)
    check(Array.isArray(s.candidates) && s.candidates.length <= 128);
  if (s.response) {
    science(s.response, "PredictionResponse");
    check(s.response.property_id === s.property);
  }
  if (s.comparison) science(s.comparison, "ComparisonResponse");
  if (s.population) checkPopulation(s.population);
  if (s.eligibility && s.candidates)
    checkEligibility(
      s.eligibility,
      s.candidates,
      s.rankingMode,
      s.response?.model_version,
      s.response ?? undefined,
    );
}
async function structure(v: StructureSelection) {
  if (v.packet)
    checkRecord(v.packet, {
      formula: "",
      canonical_id: v.packet.canonical_id,
      property_id: v.packet.property_id,
    });
  if (v.cifBase64) {
    const bytes = Uint8Array.from(atob(v.cifBase64), (c) => c.charCodeAt(0));
    check(
      bytes.length > 0 &&
        bytes.length <= 1000000 &&
        (await hash(bytes)) === v.packet?.record.cif_sha256,
    );
  }
}
export async function validateImport(doc: Packed) {
  tree(doc);
  check(Object.keys(doc.packets).length <= 512);
  const s = unpack(doc);
  check(
    typeof s.notes === "string" &&
      s.notes.length <= 100000 &&
      typeof s.formula === "string" &&
      typeof s.shortlistName === "string",
  );
  check(
    ["experimental_bandgap_eV", "critical_temperature_K"].includes(
      s.property,
    ) &&
      Number.isInteger(s.analysisIndex) &&
      ["investigate", "discover"].includes(s.exploreSource),
  );
  check(
    Array.isArray(s.comparisons) &&
      s.comparisons.length <= 4 &&
      Array.isArray(s.populations) &&
      s.populations.length <= 256,
  );
  s.populations.forEach(checkPopulation);
  check(
    Object.keys(s.structures).length <= 256 &&
      s.investigations.length <= 256 &&
      Object.keys(s.lists).length <= 32,
  );
  if (s.response) {
    science(s.response, "PredictionResponse");
    check(s.response.results.some((row) => row.row_index === s.analysisIndex));
  }
  session(s.discoverySession, s.recipe);
  check((s.screenings ?? []).length <= 64);
  for (const run of s.screenings ?? []) session(run.session, run.recipe);
  for (const inv of s.investigations) {
    check(
      typeof inv.name === "string" &&
        typeof inv.id === "string" &&
        typeof inv.savedAt === "string",
    );
    science(inv.response, "PredictionResponse");
    check(inv.response.results.some((r) => r.row_index === inv.rowIndex));
    if (inv.structure) await structure(inv.structure);
  }
  for (const list of [s.shortlist, ...Object.values(s.lists)]) {
    check(Object.keys(list).length <= 1024);
    for (const item of Object.values(list)) {
      science(item.response, "PredictionResponse");
      check(
        item.row.point &&
          !item.row.error &&
          item.response.results.some(
            (r) =>
              r.row_index === item.row.row_index &&
              fingerprintState(r) === fingerprintState(item.row),
          ),
      );
      if (item.structure) await structure(item.structure);
    }
  }
  for (const value of Object.values(s.structures)) await structure(value);
  const e = s.exploration;
  check(
    ["space", "elements", "analogue"].includes(e.tab) &&
      ["property", "sd"].includes(e.colour) &&
      typeof e.system === "string" &&
      [e.camera.x, e.camera.y, e.camera.zoom].every(Number.isFinite),
  );
  check(Object.keys(e.cached ?? {}).length <= 8);
  for (const value of Object.values(e.cached ?? {})) {
    science(value.projection, "ProjectionResponse");
    science(value.periodic, "PeriodicTableResponse");
    check(value.projection.model_version === value.periodic.model_version);
  }
}
