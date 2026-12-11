import { test } from "node:test";
import assert from "node:assert/strict";
import { niceScale, scaleTickDecimals } from "../src/components/chartScale.ts";
import { ApiError, failureText, friendlyError } from "../src/data/live.ts";

test("nice chart scales use round ticks and cover positive and negative domains", () => {
  const bandGap = niceScale(0, 4.72);
  assert.equal(bandGap.max, 5);
  assert.deepEqual(bandGap.ticks, [0, 1, 2, 3, 4, 5]);

  const tc = niceScale(0, 38.42);
  assert.ok(tc.max > 38.42);
  assert.ok(tc.ticks.every((tick) => Number.isFinite(tick)));
  assert.ok(
    tc.ticks.every((tick, index) => index === 0 || Number.isInteger(tick)),
  );
  assert.equal(niceScale(0, 4.95).max, 6);

  const zero = niceScale(0, 0);
  assert.ok(zero.max > zero.min);
  assert.ok(zero.ticks.every(Number.isFinite));

  const negative = niceScale(-3.4, 0.2);
  assert.ok(negative.min <= -3.4);
  assert.ok(negative.max >= 0.2);

  assert.equal(scaleTickDecimals(niceScale(0, 1).ticks), 2);
  assert.equal(scaleTickDecimals(bandGap.ticks), 0);
});

test("friendly errors explain known failures and preserve unknown server messages", () => {
  assert.match(
    friendlyError("invalid_formula", "Formula parsing failed."),
    /Anisometric couldn't read that formula/,
  );
  assert.equal(
    failureText(new ApiError("invalid_formula", "Formula parsing failed.")),
    "Anisometric couldn't read that formula. Use element symbols with optional counts, such as ZnO, GaAs or Ca(OH)2 — symbols are case-sensitive. (invalid_formula)",
  );
  assert.match(
    friendlyError("unfeaturisable_formula", "Raw server text"),
    /no descriptor data/,
  );
  assert.equal(
    friendlyError("future_error", "Server explanation."),
    "Server explanation.",
  );
});
