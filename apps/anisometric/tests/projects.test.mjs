/** Test-only application data; these objects are not scientific evidence or server-accepted packets. */
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  pack,
  unpack,
  compatible,
  fingerprintState,
} from "../src/data/projects.ts";
function state() {
  return {
    version: 1,
    investigations: [],
    discoverySession: {},
    shortlist: {},
    recipe: {},
    exploration: {},
  };
}
test("snapshot interning preserves repeated packet identity and ordered original inputs", () => {
  const item = {
    contract: "test-only-packet",
    original_ids: ["second", "first"],
  };
  const s = { ...state(), a: item, b: item };
  const document = pack(s);
  assert.equal(Object.keys(document.packets).length, 1);
  const result = unpack(document);
  assert.deepEqual(result.a.original_ids, ["second", "first"]);
  assert.deepEqual(result.a, result.b);
});
test("snapshot corruption and unsupported versions fail without a replacement population", () => {
  assert.throws(
    () => unpack({ state: { $packet: "missing" }, packets: {} }),
    /Missing/,
  );
  assert.throws(
    () => unpack({ state: { ...state(), version: 99 }, packets: {} }),
    /version/,
  );
  assert.throws(
    () => unpack({ state: JSON.parse('{"__proto__":{"x":1}}'), packets: {} }),
    /Unsupported/,
  );
});
test("dirty comparison ignores object key order while preserving candidate order", () => {
  assert.equal(
    fingerprintState({ b: 2, a: 1 }),
    fingerprintState({ a: 1, b: 2 }),
  );
  assert.notEqual(
    fingerprintState(["first", "second"]),
    fingerprintState(["second", "first"]),
  );
});
test("material comparison rejects different properties, units, models and native artifacts", () => {
  const m = {
    response: {
      property_id: "test-property",
      units: "test-unit",
      model_version: "test-version",
      provenance: { serving_manifest_sha256: "test-artifact" },
    },
  };
  assert.equal(compatible([m, m]), true);
  for (const field of ["property_id", "units", "model_version"])
    assert.equal(
      compatible([m, { response: { ...m.response, [field]: "other" } }]),
      false,
    );
  assert.equal(
    compatible([
      m,
      {
        response: {
          ...m.response,
          provenance: { serving_manifest_sha256: "different" },
        },
      },
    ]),
    false,
  );
});
