import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { identityText } from "../src/data/version.ts";
import raw from "../src/data/researchV2.json" with { type: "json" };
import evidence from "../src/data/reviewed.json" with { type: "json" };

test("held-out Tc is a construction check and V1 keeps its own language", () => {
  const row = {
    identity_status: { known_training: false, previously_evaluated: true },
  };
  const current = { schema_version: "2.0.0" };
  assert.match(
    identityText(row, { ...current, units: "K" }).text,
    /Serving construction holdout/,
  );
  assert.match(
    identityText(row, { ...current, units: "eV" }).detail,
    /calibrate/,
  );
  assert.equal(
    identityText(row, { schema_version: "1.0.0", units: "K" }),
    null,
  );
});
test("reviewed source files and precomputed headlines agree", () => {
  for (const source of Object.values(evidence.sources)) {
    const bytes = readFileSync(
      new URL("../../../" + source.path, import.meta.url),
    );
    assert.equal(
      createHash("sha256").update(bytes).digest("hex"),
      source.sha256,
    );
  }
  const { gaps, tc, coverage } = evidence;
  assert.equal(
    Math.round((1 - gaps.all.selected / gaps.all.reference) * 100),
    20,
  );
  assert.equal(evidence.wins, 15);
  for (const [population, gap] of Object.entries(gaps)) {
    for (const candidate of ["O0", "E1a_mean"]) {
      const row = raw.band_gap_stage_b.points.find(
        (r) => r.candidate === candidate && r.population === population,
      );
      if (!row) {
        assert.equal(population, "reported_window");
        continue;
      }
      assert.equal(row.compositions, gap.n);
      assert.equal(
        row.mae.toFixed(4),
        (candidate === "O0" ? gap.reference : gap.selected).toFixed(4),
      );
    }
  }
  assert.deepEqual(
    Object.values(gaps).map((g) => [
      g.n,
      g.reference.toFixed(3),
      g.selected.toFixed(3),
    ]),
    [
      [1674, "0.460", "0.368"],
      [610, "0.708", "0.561"],
      [425, "0.414", "0.393"],
    ],
  );
  assert(gaps.reported_window.lower < 0 && gaps.reported_window.upper > 0);
  assert(gaps.O0_predicted_window_fixed.upper < 0);
  assert.deepEqual(
    [tc.fractions, tc.selected, tc.reference].map((v) => v.toFixed(2)),
    ["10.72", "10.76", "12.09"],
  );
  assert(tc.posthoc.lower < 0 && tc.posthoc.upper > 0);
  assert.deepEqual(
    [coverage.all, coverage.reported_gt3].map((c) =>
      (100 * c.coverage_mean).toFixed(1),
    ),
    ["90.7", "75.5"],
  );
});
test("reviewed data withhold small cells and identities", () => {
  assert.equal(raw.k_min, 5);
  for (const a of Object.values(raw.aggregates)) {
    for (const e of Object.values(a.elements))
      assert(e.n === null ? e.median === null : e.n >= 5);
    assert(a.landscape.cells.every((c) => c.n >= 5));
    assert(Object.values(a.complexity).every((n) => n === null || n >= 5));
    assert(
      (a.labels.histogram ?? a.labels.positive).every(
        (c) => c.n === null || c.n >= 5,
      ),
    );
  }
  for (const p of [...raw.tc.points, ...raw.band_gap_stage_b.points])
    assert(p.compositions >= 5);
  assert.doesNotMatch(
    JSON.stringify([raw, evidence]),
    /canonical_id|original_formula|sample_id|"formula"|[A-Z][a-z]?:\d+\/\d+/,
  );
});
