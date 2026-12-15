import { test } from "node:test";
import assert from "node:assert/strict";
import {
  reviewEvidence as e,
  historicalIntervalContext,
  identityLabel,
} from "../src/data/reviewEvidence.ts";
import { checkEligibility, reviewed } from "../src/data/eligibility.ts";
function scientific(point = 1.75) {
  return {
    mode: "live",
    property_id: e.property_id,
    model_version: e.model_version,
    provenance: { serving_manifest_sha256: e.serving_manifest_sha256 },
    results: [],
  };
}
function row(point = 1.75) {
  return {
    point: { base: point },
    uncertainty: {
      intervals: [
        {
          method: "standard_base",
          compatible_point: "base",
          level: 0.9,
          model_version: e.model_version,
          lower: 0,
          upper: 3,
        },
      ],
    },
  };
}
test("reviewed original subgroup evidence keeps endpoints, populations and widths distinct", () => {
  assert.equal(e.primary.values.compositions, 921);
  assert.equal(e.operational.values.compositions, 318);
  assert.equal(e.operational.values.mae_eV, 0.7154920942153571);
  assert.equal(e.operational.values.r2, 0.1885998218771503);
  assert.equal(
    e.operational_fractions_same_mask.values.mae_eV,
    0.70748366565262,
  );
  assert.equal(e.overall_interval.values.mean_width_eV, 2.0782401183373715);
  assert.equal(e.operational_interval.values.mean_width_eV, 2.648345586001498);
  assert.equal(
    e.bins.reduce((n, b) => n + b.values.compositions, 0),
    921,
  );
});
test("coverage lookup obeys frozen lower-inclusive bins and separately inclusive operational boundary", () => {
  for (const [point, index] of [
    [0, 0],
    [0.249999, 0],
    [0.25, 1],
    [0.75, 2],
    [1.5, 3],
    [2.49999, 3],
    [2.5, 4],
    [4, 4],
  ])
    assert.equal(
      historicalIntervalContext(scientific(), row(point)).bin,
      e.bins[index],
    );
  for (const point of [0.8, 2.5])
    assert.ok(historicalIntervalContext(scientific(), row(point)).operational);
  for (const point of [0.79, 2.5001])
    assert.equal(
      historicalIntervalContext(scientific(), row(point)).operational,
      null,
    );
});
test("historical interval contexts never attach to Tc, corrected/ensemble points, wrong model/provenance or other nominal levels", () => {
  for (const mutate of [
    (v) => (v.property_id = "critical_temperature_K"),
    (v) => (v.model_version = "other"),
    (v) => (v.mode = "synthetic_fixture"),
    (v) => (v.provenance.serving_manifest_sha256 = "other"),
  ]) {
    const value = scientific();
    mutate(value);
    assert.equal(historicalIntervalContext(value, row()), null);
  }
  for (const mutate of [
    (v) => (v.uncertainty.intervals[0].compatible_point = "corrected"),
    (v) => (v.uncertainty.intervals[0].method = "ensemble"),
    (v) => (v.uncertainty.intervals[0].level = 0.95),
    (v) => (v.uncertainty.intervals[0].model_version = "other"),
  ]) {
    const value = row();
    mutate(value);
    assert.equal(historicalIntervalContext(scientific(), value), null);
  }
});
test("identity labels do not equate unidentified benchmark queries with novelty", () => {
  const flags = {
    known_training: false,
    previously_evaluated: false,
    new_to_dataset: true,
    cohorts: [],
  };
  assert.match(identityLabel(flags), /not a novelty claim/);
  assert.match(
    identityLabel({ ...flags, known_training: true }),
    /Known fitting/,
  );
  assert.match(
    identityLabel({ ...flags, previously_evaluated: true }),
    /Previously evaluated/,
  );
  assert.match(
    identityLabel({
      ...flags,
      new_to_dataset: false,
      cohorts: ["development"],
    }),
    /Other known/,
  );
  assert.match(identityLabel(null), /unavailable/);
});
const candidates = [{ formula: "GaAs", user_id: "a" }];
function review() {
  return {
    contract: "anisometric-discovery-review-v1",
    mode: "discovery",
    property_id: "experimental_bandgap_eV",
    model_version: "model",
    review_sha256: "a".repeat(64),
    rows: [
      {
        row_index: 0,
        user_id: "a",
        original_formula: "GaAs",
        canonical_id: "id",
        category: "not_identified",
        eligible: true,
      },
    ],
    eligible_candidates: candidates,
    summary: { input_rows: 1, eligible_rows: 1, eligible_compositions: 1 },
  };
}
test("identity reviews bind complete original input IDs, mode and model", () => {
  assert.equal(
    checkEligibility(review(), candidates, "discovery", "model").rows.length,
    1,
  );
  for (const mutate of [
    (v) => (v.mode = "research"),
    (v) => (v.rows[0].user_id = "other"),
    (v) => (v.summary.input_rows = 2),
    (v) => (v.model_version = "other"),
    (v) => (v.contract = "synthetic"),
    (v) => (v.eligible_candidates = []),
  ]) {
    const value = review();
    mutate(value);
    assert.throws(() =>
      checkEligibility(value, candidates, "discovery", "model"),
    );
  }
});
test("review transport remains loopback, explicit and fail-closed without a fixture fallback", async () => {
  const old = globalThis.fetch,
    requests = [];
  try {
    globalThis.fetch = async (url, options) => {
      requests.push([url, JSON.parse(options.body)]);
      return new Response(JSON.stringify(review()), { status: 200 });
    };
    await reviewed.review(
      candidates,
      "discovery",
      "model",
      new AbortController().signal,
    );
    assert.match(
      requests[0][0],
      /^http:\/\/127\.0\.0\.1:\d+\/v1\/discovery\/eligibility$/,
    );
    assert.equal(requests[0][1].eligibility_mode, "discovery");
    globalThis.fetch = async () => {
      throw Error("offline");
    };
    await assert.rejects(
      reviewed.review(
        candidates,
        "discovery",
        "model",
        new AbortController().signal,
      ),
      /rankings stay disabled/,
    );
  } finally {
    globalThis.fetch = old;
  }
});
