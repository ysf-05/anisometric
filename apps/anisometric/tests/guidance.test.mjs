/** guidance: autocomplete catalogue, structure-selection policy and display helpers. */
import { test } from "node:test";
import assert from "node:assert/strict";
import path from "node:path";
import { createServer } from "vite";

async function load(modules) {
  const server = await createServer({
    root: path.resolve(import.meta.dirname, ".."),
    cacheDir: "node_modules/.vite-tests",
    server: { middlewareMode: true, hmr: false },
    appType: "custom",
  });
  try {
    return await Promise.all(modules.map((m) => server.ssrLoadModule(m)));
  } finally {
    await server.close();
  }
}

test("formula suggestions are local, deterministic and favour exact/prefix matches", async () => {
  const [{ suggestFormulas, formulaCatalogue, compoundName }] = await load([
    "/src/data/formulaCatalogue.ts",
  ]);
  const mg = suggestFormulas("Mg", "experimental_bandgap_eV").map(
    (s) => s.formula,
  );
  assert.deepEqual(mg.slice(0, 4), ["MgO", "MgB2", "MgF2", "MgCl2"]);
  assert.deepEqual(
    suggestFormulas("mg", "experimental_bandgap_eV").map((s) => s.formula),
    mg,
    "lower-case input matches the same formulas",
  );
  assert.equal(
    suggestFormulas("ZnO", "experimental_bandgap_eV")[0].match,
    "exact",
  );
  assert.ok(
    suggestFormulas("O", "experimental_bandgap_eV").every((s) =>
      /O(?![a-z])/.test(s.formula),
    ),
    "a typed element only matches formulas containing that element",
  );
  assert.equal(suggestFormulas("", "experimental_bandgap_eV").length, 0);
  assert.ok(suggestFormulas("Mg", "experimental_bandgap_eV").length <= 8);
  // Tc suggestions are limited to documented superconductors.
  assert.ok(
    suggestFormulas("Nb", "critical_temperature_K").every(
      (s) => s.superconductor,
    ),
  );
  // The catalogue carries no labels, measurements or benchmark membership.
  for (const entry of formulaCatalogue)
    assert.deepEqual(
      Object.keys(entry).filter(
        (k) => !["formula", "name", "tier", "superconductor"].includes(k),
      ),
      [],
    );
  assert.equal(
    new Set(formulaCatalogue.map((e) => e.formula)).size,
    formulaCatalogue.length,
    "no duplicate formulas",
  );
  assert.equal(compoundName("MgO"), "Magnesium oxide");
  assert.equal(compoundName("Mg7Te3"), null);
});

const match = (cod_id, temperature_K, name = null, reference = "") => ({
  cod_id,
  name,
  formula: "- Mg O -",
  space_group: null,
  reference,
  temperature_K,
  cif_verification: "pending",
  source_url: `https://qiserver.ugr.es/cod/${cod_id}.html`,
});

test("structure selection prefers ambient, documented records with deterministic ties", async () => {
  const [{ rankMatches, temperatureClass, verifiedConditions }] = await load([
    "/src/data/structureSelection.ts",
  ]);
  assert.equal(temperatureClass("293(2)"), "ambient");
  assert.equal(temperatureClass("100"), "non_ambient");
  assert.equal(temperatureClass(null), "unreported");
  const ranked = rankMatches(
    [
      match("9000003", "100", "Periclase", "Smith 1990"),
      match("9000002", null, null, ""),
      match("9000005", "295", null, ""),
      match("9000004", "298", "Periclase", "Smith 1990"),
      match("9000001", "298", "Periclase", "Smith 1990"),
    ],
    [
      {
        record_key: "structure_" + "a".repeat(64),
        kind: "cod",
        provider_id: "9000004",
        name: "Periclase",
        cif_sha256: "b".repeat(64),
        retrieved_at: "2026-12-05T00:00:00+00:00",
        source_url: null,
      },
    ],
  ).map((r) => r.match.cod_id);
  // Ambient + documented first; cached breaks the tie before COD ID;
  // unreported temperature before non-ambient.
  assert.deepEqual(ranked, [
    "9000004",
    "9000001",
    "9000005",
    "9000002",
    "9000003",
  ]);
  const packet = (conditions) => ({ record: { metadata: { conditions } } });
  assert.equal(
    verifiedConditions(
      packet([
        { tag: "_diffrn_ambient_temperature", value: "297.15", units: "K" },
      ]),
    ),
    "ambient",
  );
  assert.equal(
    verifiedConditions(
      packet([
        {
          tag: "_diffrn_ambient_pressure",
          value: "5000000",
          units: "as supplied in CIF",
        },
      ]),
    ),
    "non_ambient",
  );
  assert.equal(verifiedConditions(packet([])), "unreported");
});

test("canonical identities render as readable integer formulas", async () => {
  const [{ formulaFromCanonical }] = await load([
    "/src/components/LiveAnalysis.tsx",
  ]);
  assert.equal(formulaFromCanonical("O:1/2|Zn:1/2"), "ZnO");
  assert.equal(formulaFromCanonical("O:2/3|Ti:1/3"), "TiO2");
  assert.equal(formulaFromCanonical("As:1/2|Ga:1/2"), "GaAs");
  assert.equal(formulaFromCanonical("garbage"), "garbage");
});
