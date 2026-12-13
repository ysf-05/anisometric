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
  assert.equal(requests.at(-1).property_id, "experimental_bandgap_eV");
  await expect(at("#workspace-property")).toHaveValue(
    "experimental_bandgap_eV",
  );
  await page.goBack();
  await expect(at("#landing-property")).toBeVisible();
  await at("#landing-property").selectOption("critical_temperature_K");
  await at(".example-formulas button").first().click();
  await expect(at(".hero-number")).toContainText("K");
  assert.equal(requests.at(-1).candidates[0].formula, "MgB2");
  assert(!requests.at(-1).interval_level);
  await page.goto(origin + "/#discover");
  await at("textarea").first().fill("MgO\nGaAs");
  await home();
  await at(".landing-journeys button").last().click();
  await expect(at("textarea").first()).toHaveValue(/CdTe/);
  await page.getByText("Exit example").click();
  await expect(at("textarea").first()).toHaveValue("MgO\nGaAs");
  for (let i = 0; i < 2; i++) {
    await home();
    await at(".landing-journeys button").nth(1).click();
    await expect(at(".comparison-chart-row")).toHaveCount(2);
    await page.getByText("Exit example").click();
    await expect(at(".comparison-choices input")).toHaveCount(0);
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
  assert(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  await page.keyboard.press("Escape");
  await expect(at(".tour-link")).toContainText("Replay");
  await page.goto(origin + "/#rx-reliability");
  await page.reload();
  await expect(at("#rx-reliability-title")).toBeFocused();
  await at('.rx-nav a[href="#rx-problem"]').click();
  await expect(at("#rx-problem-title")).toBeFocused();
  await page.goBack();
  await expect(at("#rx-reliability-title")).toBeFocused();
  await page.goForward();
  await expect(at("#rx-problem-title")).toBeFocused();
  await expect(at('.mini-table button[tabindex="0"]')).toHaveCount(1);
  await at(".mini-table button").first().focus();
  await page.keyboard.press("ArrowRight");
  await expect(at(".mini-table button").nth(1)).toBeFocused();
  assert.deepEqual(errors, []);
  console.log(
    "Live V2 example, registry, workspace and Research checks passed.",
  );
} finally {
  await browser.close();
}
