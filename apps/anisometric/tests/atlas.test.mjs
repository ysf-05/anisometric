import { test } from "node:test";
import assert from "node:assert/strict";
import {
  atlasCsv,
  decodeMap,
  elementMask,
  elementsOf,
  emptyQuery,
  hardness,
  recipes,
  search,
  sortRows,
  stabilityVerdict,
  stiffnessLikeness,
  symbols,
  youngs,
} from "../src/data/atlas.ts";
import { lowerHull } from "../src/components/atlas/hull.ts";
import { ticksFor } from "../src/components/atlas/scale.ts";

const scale = (factor) => ({ factor, units: "x", basis: "calculated" });
const map = (rows) => ({
  contract: "anisometric-atlas-map-1",
  rows: rows.length,
  columns: {
    formula: rows.map((r) => r[0]),
    mpid: rows.map((_, i) => i + 1),
    known_modulus: rows.map(() => 1),
    gap: rows.map((r) => r[1]),
    stability: rows.map((r) => r[2]),
    bulk: rows.map((r) => r[3]),
    shear: rows.map((r) => r[4]),
    enthalpy: rows.map(() => -100),
    formation: rows.map(() => -100),
    pbe_gap: rows.map(() => 0),
    magnetisation: rows.map(() => 0),
  },
  scales: {
    gap: scale(100),
    stability: scale(1000),
    bulk: scale(1),
    shear: scale(1),
    enthalpy: scale(100),
    formation: scale(100),
    pbe_gap: scale(100),
    magnetisation: scale(10),
  },
  provenance: { attribution: "a", snapshot: "b", atlas_manifest_sha256: "c" },
});
const data = decodeMap(
  map([
    ["ZnO", 340, 0, 140, 45],
    ["GaAs", 140, 0, 70, 45],
    ["CdTe", 150, 0, 40, 14],
    ["C", 550, 130, 443, 535],
    ["CsPbI3", 170, 20, null, null],
  ]),
);
const names = (rows) => Array.from(rows, (i) => data.formula[i]);

test("elements are read from formulas without confusing Co with C and O", () => {
  assert.deepEqual(elementsOf("Co3O4"), ["Co", "O"]);
  assert.deepEqual(elementsOf("Ca(OH)2"), ["Ca", "O", "H"]);
  assert.equal(symbols.length, 118);
  assert.equal(new Set(symbols).size, 118);
  // Element 118 must not spill out of the four-word mask.
  assert.notEqual(elementMask(["Og"])[3], 0);
});

test("a search applies ranges, required and excluded elements together", () => {
  assert.equal(search(data, emptyQuery()).length, 5);
  const solar = { ...emptyQuery(), ranges: { gap: { min: 1.1, max: 1.6 } } };
  assert.deepEqual(names(search(data, solar)), ["GaAs", "CdTe"]);
  assert.deepEqual(names(search(data, { ...solar, exclude: ["Cd"] })), [
    "GaAs",
  ]);
  assert.deepEqual(
    names(search(data, { ...emptyQuery(), include: ["O", "Zn"] })),
    ["ZnO"],
  );
  assert.deepEqual(
    names(search(data, { ...emptyQuery(), only: ["Zn", "O", "C"] })),
    ["ZnO", "C"],
  );
  assert.deepEqual(names(search(data, { ...emptyQuery(), maxElements: 1 })), [
    "C",
  ]);
});

test("a missing value never satisfies a range and always sorts last", () => {
  const q = { ...emptyQuery(), ranges: { bulk: { min: 0 } } };
  assert.ok(!names(search(data, q)).includes("CsPbI3"));
  const all = search(data, emptyQuery());
  assert.equal(names(sortRows(data, all, "bulk", true)).at(-1), "CsPbI3");
  assert.equal(names(sortRows(data, all, "bulk", false)).at(-1), "CsPbI3");
  assert.equal(names(sortRows(data, all, "bulk", true))[0], "C");
});

test("elastic relations match worked values", () => {
  // Diamond: bulk 443 GPa, shear 535 GPa gives a hardness near the measured 96 GPa.
  assert.ok(Math.abs(hardness(443, 535) - 97) < 3);
  assert.ok(Math.abs(youngs(160, 79) - 203.5) < 1);
  assert.equal(stiffnessLikeness(160), "about as hard to compress as steel");
  assert.equal(stiffnessLikeness(5), "much easier to compress than lead");
});

test("a formation-energy hull keeps only the lowest envelope", () => {
  const hull = lowerHull([
    { x: 0, y: 0 },
    { x: 1, y: 0 },
    { x: 0.5, y: -1 },
    { x: 0.25, y: -0.4 },
    { x: 0.75, y: -0.7 },
  ]);
  assert.deepEqual(
    hull.map((p) => p.x),
    [0, 0.5, 0.75, 1],
  );
});

test("axis ticks stay inside the domain and read cleanly", () => {
  assert.deepEqual(
    ticksFor([0, 1], false, 5).map((t) => t.text),
    ["0.0", "0.2", "0.4", "0.6", "0.8", "1.0"],
  );
  assert.deepEqual(
    ticksFor([1, 3], true).map((t) => t.text),
    ["10", "20", "50", "100", "200", "500", "1000"],
  );
  assert.ok(ticksFor([-0.4, 0.1]).every((t) => !t.text.startsWith("-")));
});

test("an estimate is never called stable, only a calculation is", () => {
  const base = {
    energy_above_hull: 0,
    competing_energy: -1,
    database_share_near_stable: 0.8,
    competing_phases: [],
  };
  assert.equal(
    stabilityVerdict({
      ...base,
      basis: "calculated",
      energy_against_competitors: -0.2,
    }).title,
    "Stable",
  );
  assert.equal(
    stabilityVerdict({
      ...base,
      basis: "estimate",
      energy_against_competitors: -0.2,
    }).title,
    "Promising",
  );
  assert.equal(
    stabilityVerdict({
      ...base,
      basis: "estimate",
      energy_against_competitors: 0.02,
    }).title,
    "Too close to call",
  );
});

test("example searches use valid elements and downloads cannot start a spreadsheet formula", () => {
  for (const r of recipes) {
    assert.ok(
      [...r.query.include, ...r.query.exclude].every((e) =>
        symbols.includes(e),
      ),
    );
    assert.notEqual(r.x, r.y);
  }
  const csv = atlasCsv(data, search(data, emptyQuery()));
  assert.equal(csv.trim().split("\n").length, 6);
  assert.match(csv, /^ZnO,mp-1,3\.4,/m);
});

test("an incomplete map is refused", () => {
  const broken = map([["ZnO", 1, 0, 1, 1]]);
  broken.columns.gap = [];
  assert.throws(() => decodeMap(broken), /incomplete/);
});

test("a measured gap is marked as measured on the map and in the download", () => {
  const response = map([
    ["ZnO", 344, 0, 140, 45],
    ["CsPbI3", 170, 20, null, null],
  ]);
  response.columns.known_gap = [1, 0];
  const marked = decodeMap(response);
  assert.deepEqual([...marked.measuredGap], [1, 0]);
  const lines = atlasCsv(marked, Uint32Array.from([0, 1]))
    .trim()
    .split("\n");
  assert.match(lines[0], /gap_source$/);
  assert.match(lines[1], /,measured$/);
  assert.match(lines[2], /,estimated$/);
  // An older service sends no such column, and then nothing is marked.
  assert.equal(data.measuredGap[0], undefined);
});
