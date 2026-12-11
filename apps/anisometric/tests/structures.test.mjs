import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {
  structureEndpoint,
  checkRecord,
  structural,
  MAX_CIF_BYTES,
} from "../src/data/structures.ts";
const original = JSON.parse(
  fs.readFileSync(
    new URL("../src/viewer/structures.json", import.meta.url),
    "utf8",
  ),
)[0];
const context = {
  formula: "Zn2O2",
  property_id: "experimental_bandgap_eV",
  canonical_id: "O:1/2|Zn:1/2",
};
function packet() {
  return {
    contract: "anisometric-structures-v1",
    property_id: context.property_id,
    canonical_id: context.canonical_id,
    record_key: "structure_" + "a".repeat(64),
    status: "provider_verified",
    offline: false,
    record: {
      kind: "cod",
      provider_id: original.id,
      source_url: original.state.source.reference,
      cif_sha256: original.sourceSha256,
      canonical_by_property: { [context.property_id]: context.canonical_id },
      display: structuredClone(original.state),
    },
  };
}
test("independent structural transport stays on loopback and has a bounded import size", () => {
  assert.equal(structureEndpoint("8770"), "http://127.0.0.1:8770");
  for (const value of ["0", "65536", "https://outside.example", "8770/path"])
    assert.throws(() => structureEndpoint(value));
  assert.equal(MAX_CIF_BYTES, 1_000_000);
});
test("structural packets bind property/canonical identity, source kind, source URL and display-only geometry", () => {
  const good = packet();
  assert.equal(checkRecord(good, context), good);
  for (const mutate of [
    (p) => (p.contract = "synthetic_fixture"),
    (p) => (p.property_id = "critical_temperature_K"),
    (p) => (p.canonical_id = "other"),
    (p) => (p.record.kind = "synthetic"),
    (p) => (p.record.source_url = "javascript:alert(1)"),
    (p) => (p.record.display.displayOnly = false),
    (p) =>
      (p.record.display.cellVectorsAngstrom = [
        [0, 0, 0],
        [0, 0, 0],
        [0, 0, 0],
      ]),
    (p) => (p.record.point = { base: 1 }),
  ]) {
    const bad = packet();
    mutate(bad);
    assert.throws(() => checkRecord(bad, context));
  }
});
test("a response cannot silently select a different structural record", async () => {
  const old = globalThis.fetch;
  try {
    globalThis.fetch = async () =>
      new Response(JSON.stringify(packet()), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    await assert.rejects(
      structural.record(
        context,
        { cod_id: "9008845" },
        false,
        new AbortController().signal,
      ),
      (error) => error.code === "incompatible_structure_response",
    );
    await assert.rejects(
      structural.record(
        context,
        { record_key: "structure_" + "b".repeat(64) },
        true,
        new AbortController().signal,
      ),
      (error) => error.code === "incompatible_structure_response",
    );
  } finally {
    globalThis.fetch = old;
  }
});
test("structural import rejects oversized bytes before any local or external request", async () => {
  const old = globalThis.fetch;
  let calls = 0;
  try {
    globalThis.fetch = async () => {
      calls++;
      throw new Error("No request permitted");
    };
    await assert.rejects(
      structural.import(
        context,
        new File([new Uint8Array(MAX_CIF_BYTES + 1)], "large.cif"),
        new AbortController().signal,
      ),
      (error) => error.code === "cif_size_or_format",
    );
    assert.equal(calls, 0);
  } finally {
    globalThis.fetch = old;
  }
});
