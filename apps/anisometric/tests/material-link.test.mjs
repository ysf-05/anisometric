import { test } from "node:test";
import assert from "node:assert/strict";
import { materialLink, parseMaterialLink } from "../src/data/materialLink.ts";

const gap = "experimental_bandgap_eV",
  tc = "critical_temperature_K";
test("a material link survives the round trip and keeps the formula after the hash", () => {
  for (const item of [
    { formula: "GaAs", property: gap },
    { formula: "Ca(OH)2", property: gap },
    { formula: "La1.85Sr0.15CuO4", property: tc },
  ]) {
    const url = new URL(materialLink("https://x.test/#explore", item));
    assert.equal(url.search, "");
    assert.deepEqual(parseMaterialLink(url.hash), item);
  }
});
test("other hashes and unsafe text are ignored", () => {
  for (const hash of [
    "",
    "#analysis",
    "#material=",
    "#material=<b>x</b>",
    "#material=" + "A".repeat(200),
    "#material=GaAs%0AInP",
  ])
    assert.equal(parseMaterialLink(hash), null, hash);
});
