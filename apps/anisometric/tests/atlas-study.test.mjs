import { test } from "node:test";
import assert from "node:assert/strict";
import {
  curve,
  errorAt,
  gapPoint,
  sizeFor,
  study,
} from "../src/data/atlasStudy.ts";

test("the public study file holds averages, never single compounds", () => {
  const names = new Set();
  for (const rows of Object.values(study.tables))
    for (const row of rows) {
      Object.keys(row).forEach((k) => names.add(k));
      // Every row that counts materials averages over at least 50 of them.
      if (typeof row.compositions === "number")
        assert.ok(row.compositions >= 50, JSON.stringify(row));
    }
  for (const key of ["canonical_id", "formula", "chemical_system", "mpid"])
    assert.ok(!names.has(key), key);
  assert.doesNotMatch(JSON.stringify(study), /[A-Z][a-z]?:\d+\/\d+/);
});
test("the rejected and the accepted models are not confused", () => {
  assert.equal(study.served_arm, "refined");
  const rejected = study.tables.first_run_band_gap_points.find(
    (r) => r.arm === "looked_up" && r.population === "all",
  );
  assert.ok(Number(rejected.mae) < gapPoint("looked_up").mae);
  assert.ok(Number(rejected.mae) < gapPoint(study.served_arm).mae);
});
test("the learning curve reads back its own points", () => {
  const alone = curve("measurements");
  assert.equal(alone.length, 6);
  for (const p of alone)
    assert.ok(Math.abs(errorAt(alone, p.n) - p.mae) < 1e-9);
  const target = curve("taught").find((p) => p.n === 400).mae;
  const n = sizeFor(alone, target);
  assert.ok(n > 800 && n < 1708);
  assert.equal(sizeFor(alone, 0.01), null);
});
