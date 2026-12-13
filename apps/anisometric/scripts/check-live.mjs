import { checkCopy } from "./check-copy.mjs";
// Operator-only. Build with isolated API ports and run ONLY against disposable QA services.
import { chromium, expect } from "@playwright/test";
import path from "node:path";
import assert from "node:assert/strict";
if (process.env.ANISOMETRIC_ISOLATED_QA !== "1")
  throw Error("Requires isolated QA storage on 18891/18892.");
const browser = await chromium.launch({ channel: "chrome" });
const origin = "http://127.0.0.1:4173";
try {
  const page = await browser.newPage({
    viewport: { width: 390, height: 844 },
    reducedMotion: "reduce",
  });
  await page.context().grantPermissions(["local-network-access"], { origin });
  await page.addInitScript(() =>
    localStorage.setItem("anisometric.structuresOffline", "1"),
  );
  const errors = [],
    requests = [];
  page.on("pageerror", (e) => errors.push(e.message));
  let block = true;
  await page.route("**/*", (route) => {
    const req = route.request(),
      u = new URL(req.url());
    if (u.origin === origin) {
      const file = path.resolve(
        "dist",
        "." + (u.pathname === "/" ? "/index.html" : u.pathname),
      );
      assert(file.startsWith(path.resolve("dist") + path.sep));
      return route.fulfill({ path: file });
    }
    if (u.hostname === "127.0.0.1" && ["18891", "18892"].includes(u.port)) {
      if (block && u.pathname === "/v1/properties") return route.abort();
      if (u.pathname.endsWith("/predictions"))
        requests.push(req.postDataJSON());
      if (!u.pathname.includes("projects") && !u.pathname.includes("retrieve"))
        return route.continue();
    }
    errors.push(u.pathname);
    return route.abort();
  });
  const at = (s) => page.locator(s);
  const home = async () => {
    await page.goto(origin + "/#home");
    await expect(at(".search-submit")).toBeEnabled();
  };
  await page.goto(origin);
  await expect(at(".mode-indicator")).toHaveText(/Unavailable/);
  await expect(at(".landing-journeys button:enabled")).toHaveCount(0);
  block = false;
  await page.getByText("Retry local connection").click();
  await expect(at(".search-submit")).toBeEnabled();
  await at("#landing-property").selectOption("critical_temperature_K");
  await at(".landing-journeys button").first().click();
  await expect(at(".hero-number")).toContainText("eV");
  await checkCopy(page);
  assert.equal(requests.at(-1).property_id, "experimental_bandgap_eV");
  await expect(at("#workspace-property")).toHaveValue(
    "experimental_bandgap_eV",
  );
  await page.goBack();
  await expect(at("#landing-property")).toBeVisible();
  await at("#landing-property").selectOption("critical_temperature_K");
  await at(".example-formulas button").first().click();
  await expect(at(".hero-number")).toContainText("K");
  await checkCopy(page);
  assert.equal(requests.at(-1).candidates[0].formula, "MgB2");
  assert(!requests.at(-1).interval_level);
  await page.getByText("Add to comparison", { exact: true }).click();
  await page.goto(origin + "/#compare");
  await expect(at(".comparison-choices input:checked")).toHaveCount(1);
  await page.goto(origin + "/#discover");
  await at("textarea").first().fill("MgO\nGaAs");
  await at('[aria-label="Experimental budget"]').fill("2");
  await page.getByText("Predict candidate pool", { exact: true }).click();
  const mode = at('[aria-label="Ranking population mode"]');
  await mode.selectOption("research");
  await expect(at(".next-ranking")).toContainText("2 eligible");
  await page.getByText("Compare supported strategies").click();
  await expect(at(".strategy-comparison")).toBeFocused();
  await checkCopy(page);
  await home();
  await at(".landing-journeys button").last().click();
  await expect(at("textarea").first()).toHaveValue(/CdTe/);
  await page.getByText("Predict candidate pool", { exact: true }).click();
  await expect(mode).toHaveValue("discovery");
  await expect(at(".next-ranking")).toBeVisible();
  await page.getByText("Exit example").click();
  await expect(at("textarea").first()).toHaveValue("MgO\nGaAs");
  await expect(mode).toHaveValue("research");
  await expect(at(".strategy-comparison")).toBeVisible();
  await expect(at('[aria-label="Experimental budget"]')).toHaveValue("2");
  for (let i = 0; i < 2; i++) {
    await home();
    await at(".landing-journeys button").nth(1).click();
    await expect(at(".comparison-chart-row")).toHaveCount(2);
    if (i === 0) {
      const bytes = await page.pdf({ format: "A4", printBackground: true });
      assert.equal(
        bytes.toString("latin1").match(/\/Type\s*\/Page\b/g)?.length,
        1,
      );
    }
    await page.getByText("Exit example").click();
    await expect(at(".comparison-choices input")).toHaveCount(1);
    await expect(at(".comparison-choices input:checked")).toHaveCount(1);
    await expect(at(".comparison-choices")).toContainText("MgB2");
  }
  await home();
  await at(".tour-link").focus();
  await page.keyboard.press("Enter");
  await expect(at(".tour-atoms")).toContainText("50%");
  const point = await at(".tour-point").textContent();
  assert.equal(requests.at(-1).interval_level, 0.8);
  await page.getByText("Read interval", { exact: true }).click();
  await page.getByText("Try 95%", { exact: true }).click();
  await expect(at(".tour-point")).toHaveText(point);
  assert.equal(requests.at(-1).interval_level, 0.95);
  await page.getByText("See crystal").click();
  await expect(at(".guided")).toContainText("COD");
  await page.getByLabel("Supercell expansion").selectOption({ index: 1 });
  await expect(at(".tour-point")).toHaveText(point);
  await at(".guided nav button.primary").click();
  await expect(at(".comparison-chart-row")).toHaveCount(2);
  await at(".tour-answer summary").click();
  await expect(at(".tour-answer p")).toContainText("interval");
  await checkCopy(page);
  assert(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  await page.keyboard.press("Escape");
  await expect(at(".tour-link")).toHaveText("Take a tour");
  await checkCopy(page);
  await page.setViewportSize({ width: 320, height: 800 });
  await at(".tour-link").click();
  await expect(at(".tour-atoms")).toBeVisible();
  await at(".guided nav").getByText("Skip").click();
  await expect(at(".guided")).toContainText("80%");
  await at(".guided nav").getByText("Back").click();
  if (process.env.CAPTURES)
    await page.screenshot({ path: process.env.CAPTURES + "/tour-320.png" });
  assert(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
    "tour overflow",
  );
  await at(".guided nav").getByText("Exit").click();
  await page.evaluate(() => {
    const get = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (type, ...args) {
      return type.includes("webgl") ? null : get.call(this, type, ...args);
    };
  });
  await at(".tour-link").click();
  await expect(at(".tour-atoms")).toBeVisible();
  await at(".guided nav").getByText("Skip").click();
  await at(".guided nav").getByText("Skip").click();
  await expect(at(".guided")).toContainText("COD");
  await at(".guided nav button.primary").click();
  await expect(at(".comparison-chart-row")).toHaveCount(2);
  await page.keyboard.press("Escape");
  await page.emulateMedia({ colorScheme: "dark", reducedMotion: "reduce" });
  await page.goto(origin + "/#rx-reliability");
  await page.reload();
  await expect(at("#rx-reliability-title")).toBeFocused();
  await at(".rx-contents select").selectOption("rx-problem");
  await expect(at("#rx-problem-title")).toBeFocused();
  await checkCopy(page);
  await page.goBack();
  await expect(at("#rx-reliability-title")).toBeFocused();
  await page.goForward();
  await expect(at("#rx-problem-title")).toBeFocused();
  await checkCopy(page);
  await expect(at('.mini-table button[tabindex="0"]')).toHaveCount(1);
  await at(".mini-table button").first().focus();
  await page.keyboard.press("ArrowRight");
  await expect(at(".mini-table button").nth(1)).toBeFocused();
  assert.deepEqual(errors, []);
  console.log("Live example, registry, workspace and Research checks passed.");
} finally {
  await browser.close();
}
