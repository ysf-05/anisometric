import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import {
  cartesian,
  displaySites,
  validateStructure,
} from "../src/viewer/model.ts";

const root = path.resolve(import.meta.dirname, "..");
const records = JSON.parse(
  fs.readFileSync(path.join(root, "src/viewer/structures.json"), "utf8"),
);
const structure = records[0].state;

test("all five independently sourced records satisfy the unchanged display contract", () => {
  assert.equal(records.length, 5);
  for (const record of records) {
    assert.equal(validateStructure(record.state), null, record.id);
    assert.equal(
      record.state.relationshipToPrediction,
      "not_model_input_or_predicted_structure",
    );
    assert.ok(record.reference.length > 80);
    assert.ok(record.state.source.localUsePermission.includes("attribution"));
  }
});

test("original CIF checksums, source identifiers and occupancy-weighted cell compositions agree", () => {
  const counts = {
    2300450: { Zn: 2, O: 2 },
    9008845: { Ga: 4, As: 4 },
    1526507: { Mg: 1, B: 2 },
    9009083: { Ti: 2, O: 4 },
    5000223: { Ti: 4, O: 8 },
  };
  for (const record of records) {
    const bytes = fs.readFileSync(
      path.join(root, "public/structures/cod", `${record.id}.cif`),
    );
    assert.equal(
      createHash("sha256").update(bytes).digest("hex"),
      record.sourceSha256,
    );
    assert.match(
      bytes.toString(),
      new RegExp(`_cod_database_code\\s+${record.id}`),
    );
    const actual = {};
    for (const site of record.state.sites)
      actual[site.elementLabel] =
        (actual[site.elementLabel] ?? 0) + site.occupancy;
    assert.deepEqual(actual, counts[record.id]);
  }
});

test("unavailable state needs a reason and never creates coordinates", () => {
  assert.equal(
    validateStructure({ status: "unavailable", reason: "Not supplied." }),
    null,
  );
  assert.ok(validateStructure({ status: "unavailable" }));
  assert.ok(validateStructure(null));
  assert.ok(validateStructure({ status: "loading" }));
});

test("invalid permission, scientific relationship, lattice, coordinates and occupancies are rejected", () => {
  for (const mutate of [
    (s) => {
      s.source.localUsePermission = "";
    },
    (s) => {
      s.source.attribution = "";
    },
    (s) => {
      s.relationshipToPrediction = "model_input";
    },
    (s) => {
      s.displayOnly = false;
    },
    (s) => {
      s.cellVectorsAngstrom = [
        [0, 0, 0],
        [0, 0, 0],
        [0, 0, 0],
      ];
    },
    (s) => {
      s.cellVectorsAngstrom[0][0] = Infinity;
    },
    (s) => {
      s.sites[0].fractionalPosition[0] = NaN;
    },
    (s) => {
      s.sites[0].occupancy = 1.1;
    },
    (s) => {
      s.sites[0].elementLabel = "<script>";
    },
    (s) => {
      s.sites = [];
    },
  ]) {
    const state = structuredClone(structure);
    mutate(state);
    assert.ok(validateStructure(state));
  }
});

test("fractional-to-Cartesian display transforms preserve non-orthogonal supplied vectors", () => {
  assert.deepEqual(
    cartesian([0, 0, 0], structure.cellVectorsAngstrom),
    [0, 0, 0],
  );
  assert.deepEqual(
    cartesian([0, 1, 0], structure.cellVectorsAngstrom),
    structure.cellVectorsAngstrom[1],
  );
  const cell = [
    [2, 0, 0],
    [-1, 3, 0],
    [0, 0, 5],
  ];
  assert.deepEqual(cartesian([0.5, 0.5, 0.25], cell), [0.5, 1.5, 1.25]);
});

test("supercell expansion only translates supplied sites and never mutates the source", () => {
  const before = JSON.stringify(structure);
  const original = displaySites(structure, 1);
  const expanded = displaySites(structure, 2);
  assert.equal(original.length, 4);
  assert.equal(expanded.length, 32);
  assert.deepEqual(expanded[4].translation, [1, 0, 0]);
  assert.equal(expanded[4].sourceIndex, 0);
  assert.deepEqual(
    expanded[4].fractionalPosition,
    structure.sites[0].fractionalPosition,
  );
  assert.equal(JSON.stringify(structure), before);
});

test("verified TiO2 alternatives preserve conditions and do not contain any prediction field", () => {
  const phases = records.filter(
    (record) => record.state.formulaLabel === "TiO2",
  );
  assert.deepEqual(
    phases.map((r) => r.phase),
    ["Rutile", "Anatase"],
  );
  assert.match(phases[1].qualification, /573.15 K.*300 °C/);
  assert.ok(!JSON.stringify(phases).includes('"point"'));
  assert.ok(!JSON.stringify(phases).includes('"bandgap"'));
});
