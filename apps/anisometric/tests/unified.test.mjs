import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { createHash } from "node:crypto";
import { curatedRecords } from "../src/integration/curatedCatalogue.ts";
const associations = JSON.parse(
  fs.readFileSync(
    new URL("../src/integration/curatedStructures.json", import.meta.url),
    "utf8",
  ),
);
// Identity-only boundary doubles; no invented scientific inference.
function source(entry) {
  return {
    mode: "live",
    property_id: entry.property_id,
    provenance: {
      serving_manifest_sha256: associations.serving_manifest_sha256,
    },
  };
}
function row(entry) {
  return {
    canonical_id: entry.canonical_id,
    point: {},
    error: null,
    user_id: "original-input",
  };
}
test("curated display association is bound to the exact independently sourced catalogue bytes", () => {
  assert.equal(
    associations.catalogue_sha256,
    createHash("sha256")
      .update(
        fs.readFileSync(
          new URL("../src/viewer/structures.json", import.meta.url),
        ),
      )
      .digest("hex"),
  );
  assert.equal(associations.associations.length, 8);
});
test("all Python-produced property/identity associations select only the explicit retained records", () => {
  for (const entry of associations.associations) {
    const result = curatedRecords(source(entry), row(entry));
    assert.deepEqual(
      result.map((r) => r.id),
      entry.record_ids,
    );
    assert.equal(row(entry).user_id, "original-input");
  }
  const entry = associations.associations.find(
    (r) => r.record_ids.length === 2,
  );
  assert.match(
    curatedRecords(source(entry), row(entry))[1].qualification,
    /300 °C/,
  );
});
test("catalogue lookup never parses a formula, invents a record or accepts a stale scientific version", () => {
  const entry = associations.associations[0],
    value = row(entry),
    response = source(entry);
  assert.deepEqual(
    curatedRecords(response, {
      ...value,
      canonical_id: "not-curated",
      original_formula: "ZnO",
    }),
    [],
  );
  assert.deepEqual(
    curatedRecords({ ...response, mode: "synthetic_fixture" }, value),
    [],
  );
  assert.deepEqual(
    curatedRecords(response, { ...value, error: { code: "invalid_formula" } }),
    [],
  );
  assert.throws(
    () =>
      curatedRecords(
        { ...response, provenance: { serving_manifest_sha256: "different" } },
        value,
      ),
    /scientific version/,
  );
});
