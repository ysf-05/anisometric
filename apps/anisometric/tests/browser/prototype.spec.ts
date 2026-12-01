import { test, expect } from "@playwright/test";
import type { Page } from "@playwright/test";
import fs from "node:fs/promises";
import path from "node:path";
const screenshots = path.resolve("../../results/milestone8a/local/screenshots");
async function ready(page: Page) {
  await page.evaluate(() => document.fonts.ready);
  await expect(page.locator("main h1")).toBeVisible();
}
async function capture(page: Page, name: string) {
  await ready(page);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({
    path: path.join(screenshots, name + ".png"),
    fullPage: true,
    animations: "disabled",
  });
}
const errors = new WeakMap<Page, string[]>();
test.beforeEach(async ({ page }) => {
  const list: string[] = [];
  errors.set(page, list);
  page.on("pageerror", (e) => list.push(e.message));
});
test.afterEach(async ({ page }) => {
  expect(errors.get(page)).toEqual([]);
});
test("light/dark landing and accent studies remain one application", async ({
  page,
}) => {
  await page.emulateMedia({ colorScheme: "dark" });
  await page.goto("/");
  await capture(page, "landing-dark");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(
    "anisometric.",
  );
  await page
    .getByRole("button", { name: "Switch to light appearance" })
    .click();
  await capture(page, "landing-light");
  await page
    .getByRole("button", { name: "Provisional design controls" })
    .click();
  await page.getByRole("button", { name: "blue accent palette" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-accent", "blue");
  await page.getByRole("button", { name: "violet accent palette" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-accent", "violet");
  await page.getByRole("button", { name: "Close design controls" }).click();
});
test("formula lookup, unsupported inputs, keyboard submission and interval distinctions", async ({
  page,
}) => {
  await page.emulateMedia({ colorScheme: "light" });
  await page.goto("/");
  await page.getByRole("textbox", { name: "Chemical formula" }).fill("Fe2O3");
  await page.getByRole("textbox", { name: "Chemical formula" }).press("Enter");
  await expect(page.getByRole("alert")).toContainText(
    "No saved band-gap preview",
  );
  await expect(page.locator(".hero-number")).toHaveCount(0);
  await page.getByRole("textbox", { name: "Chemical formula" }).fill("ZnO");
  await page.getByRole("textbox", { name: "Chemical formula" }).press("Enter");
  await expect(page.locator(".hero-number")).toHaveText("1.25eV");
  await expect(page.locator(".fixture-banner")).toContainText(
    "invented fixtures",
  );
  await expect(page.locator(".interval-explanation")).toContainText(
    "Attached to the conventional base point",
  );
  await capture(page, "analysis-light");
  await page
    .getByRole("button", { name: "Add to shortlist", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Experimental shortlist, 1 compositions" })
    .click();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export preview CSV" }).click();
  const file = await download;
  expect(await fs.readFile((await file.path())!, "utf8")).toContain(
    "SYNTHETIC DESIGN PREVIEW",
  );
});
test("Tc stays conditional and never inherits band-gap intervals", async ({
  page,
}) => {
  await page.goto("/");
  await page
    .locator("#landing-property")
    .selectOption("critical_temperature_K");
  await page.getByRole("textbox", { name: "Chemical formula" }).fill("MgB2");
  await page.getByRole("textbox", { name: "Chemical formula" }).press("Enter");
  await expect(page.locator(".hero-number")).toHaveText("42.00K");
  await expect(page.locator(".analysis")).toContainText(
    "cannot determine whether this composition is superconducting",
  );
  await expect(page.locator(".analysis")).toContainText(
    "No calibrated Tc intervals exist",
  );
  await expect(page.locator(".interval-explanation")).toHaveCount(0);
  await expect(page.locator(".analysis")).toContainText(
    "Strict analogue residual correction is unavailable for Tc",
  );
  await expect(page.locator(".analysis .analogue-view")).toHaveCount(0);
  await capture(page, "conditional-tc");
});
test("discovery coordinates points, candidates, filters, saved budgets and unsupported configurations", async ({
  page,
}) => {
  await page.emulateMedia({ colorScheme: "dark" });
  await page.goto("/#discover");
  await page
    .getByRole("button", { name: "Inspect candidate GaAs", exact: true })
    .click();
  await expect(page.locator(".candidate-detail h2")).toHaveText("GaAs");
  await page
    .locator(".space-item")
    .filter({ has: page.locator("title", { hasText: "CdSe:" }) })
    .locator(".space-point")
    .click();
  await expect(page.locator(".candidate-detail h2")).toHaveText("CdSe");
  await expect(page.locator("tr.active")).toContainText("CdSe");
  await page
    .getByLabel("EXPERIMENTAL BUDGET", { exact: true })
    .selectOption("5");
  await expect(page.locator(".discovery-overview")).toContainText(
    "5 budget-selected",
  );
  await page
    .getByLabel("SAVED RANKING STRATEGY", { exact: true })
    .selectOption("classifier");
  await expect(page.locator("tbody tr").first()).toContainText("GaAs");
  await page.getByLabel("Element filter").selectOption("O");
  await expect(page.locator(".candidate-detail h2")).toHaveText("ZnO");
  await expect(page.locator("tbody tr")).toHaveCount(3);
  await page.getByLabel("Element filter").selectOption("");
  await capture(page, "discovery-dark");
  await page.getByLabel("Target lower bound in eV").fill("1.1");
  await expect(page.getByRole("table")).toHaveCount(0);
  await expect(
    page.getByText("This configuration has no saved preview."),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Restore example pool & range" })
    .click();
  await expect(page.getByRole("table")).toBeVisible();
  await page.getByRole("button", { name: "Edit candidate pool" }).click();
  await page.getByLabel("Candidate formulas or simple CSV").fill("Fe2O3\nZnO");
  await page.getByRole("button", { name: "Apply saved fixture pool" }).click();
  await expect(page.getByRole("table")).toHaveCount(0);
  await expect(page.getByLabel("Candidate formulas or simple CSV")).toHaveValue(
    "Fe2O3\nZnO",
  );
  await page
    .getByRole("button", { name: "Restore example", exact: true })
    .click();
  await expect(page.getByRole("table")).toBeVisible();
  const csv =
    "formula,user_id\nZnO,a\nZnS,b\nCdSe,c\nGaAs,d\nTiO2,e\nIn2O3,f\nZnSe,g\nCdS,h\nZn2O2,alias";
  await page.getByLabel("Import candidate CSV").setInputFiles({
    name: "pool.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(csv),
  });
  await page.getByRole("button", { name: "Apply saved fixture pool" }).click();
  await expect(
    page
      .getByRole("status")
      .filter({ hasText: "8 unique preview compositions" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Explore", exact: true }).click();
  await page.getByRole("button", { name: "Discover", exact: true }).click();
  await expect(
    page.getByLabel("EXPERIMENTAL BUDGET", { exact: true }),
  ).toHaveValue("5");
});
test("periodic selection, substitution detail, chemical-space zoom and research evidence", async ({
  page,
}) => {
  await page.goto("/#explore");
  await page
    .getByRole("button", { name: "Periodic table", exact: true })
    .click();
  await expect(page.locator(".element")).toHaveCount(118);
  const oxygen = page.getByRole("button", {
    name: "Oxygen, O, atomic number 8, fraction 0.5",
    exact: true,
  });
  await oxygen.focus();
  await oxygen.press("Space");
  await expect(oxygen).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator(".element-inspector")).toContainText("Oxygen");
  await capture(page, "periodic-table");
  await page
    .getByRole("button", { name: "Substitution network", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Query composition", exact: true })
    .click();
  await expect(page.locator(".network-explanation")).toContainText(
    "Query composition",
  );
  await page
    .getByRole("button", { name: "Selected anchor", exact: true })
    .click();
  await expect(page.locator(".network-explanation")).toContainText(
    "S replaced by O",
  );
  await capture(page, "analogue-network");
  await page
    .getByRole("button", { name: "Chemical space", exact: true })
    .click();
  const before = await page.locator(".space-chart>g").getAttribute("transform");
  await page
    .getByRole("button", { name: "Zoom in chemical-space projection" })
    .click();
  expect(
    await page.locator(".space-chart>g").getAttribute("transform"),
  ).not.toBe(before);
  const chart = await page.locator(".space-chart").boundingBox();
  const zoomed = await page.locator(".space-chart>g").getAttribute("transform");
  await page.mouse.move(chart!.x + 25, chart!.y + 25);
  await page.mouse.down();
  await page.mouse.move(chart!.x + 65, chart!.y + 55);
  await page.mouse.up();
  expect(
    await page.locator(".space-chart>g").getAttribute("transform"),
  ).not.toBe(zoomed);
  await page.getByLabel("Colour by").selectOption("dispersion");
  await expect(page.locator(".space-view")).toContainText(
    "0–0.5 eV ensemble SD",
  );
  await capture(page, "chemical-space");
  await page.getByRole("button", { name: "Research", exact: true }).click();
  await expect(page.locator(".fixture-banner")).toContainText(
    "Verified aggregate evidence",
  );
  await expect(page.locator(".research")).toContainText(
    "does not establish superiority",
  );
  await expect(
    page.getByRole("link", { name: /Read the paper/ }),
  ).toHaveAttribute("href", /\.pdf/);
  await capture(page, "research-evidence");
});
test("small viewports, keyboard focus, no document overflow and reduced motion", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ colorScheme: "light", reducedMotion: "reduce" });
  await page.goto("/");
  await capture(page, "landing-mobile");
  await page.mouse.move(300, 300);
  expect(
    await page
      .locator(".coordinate-mesh")
      .evaluate((e) => getComputedStyle(e).transform),
  ).toBe("none");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.keyboard.press("Tab");
  await expect(
    page.getByRole("link", { name: "Skip to content" }),
  ).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("main")).toBeFocused();
  await page.getByRole("button", { name: "ZnO", exact: true }).click();
  await capture(page, "analysis-mobile");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.getByRole("button", { name: "Discover", exact: true }).click();
  await capture(page, "discovery-mobile");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  const scrollRegion = page.getByRole("region", {
    name: "Candidate priorities table; scroll horizontally on smaller screens",
  });
  await scrollRegion.focus();
  await page.keyboard.press("ArrowRight");
  await page.keyboard.press("ArrowRight");
  await expect
    .poll(() => scrollRegion.evaluate((e) => e.scrollLeft))
    .toBeGreaterThan(0);
  expect(
    await page
      .locator(".page-enter")
      .evaluate((e) => getComputedStyle(e).animationName),
  ).toBe("none");
});
test("search-first landing keeps its boundaries visible and responds without implying data", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.locator(".backdrop-caption")).toHaveCount(0);
  await expect(page.locator(".app-footer")).toHaveCount(0);
  await expect(
    page.getByRole("img", { name: /Abstract unequal-coordinate branding/ }),
  ).toBeVisible();
  await expect(page.locator(".landing-disclosure")).toContainText(
    "No live predictions",
  );
  await page
    .getByRole("button", { name: "Pause background animation" })
    .click();
  await expect(page.locator(".backdrop")).toHaveAttribute("data-motion", "off");
  expect(
    await page
      .locator(".coordinate-form")
      .first()
      .evaluate((e) => getComputedStyle(e).animationPlayState),
  ).toBe("paused");
  await page
    .getByRole("button", { name: "Resume background animation" })
    .click();
  await page.getByRole("button", { name: "Pause background animation" }).blur();
  expect(
    await page
      .locator(".coordinate-form")
      .first()
      .evaluate((e) => getComputedStyle(e).animationPlayState),
  ).toBe("running");
  await page.mouse.move(80, 450);
  await expect(page.locator(".backdrop")).toHaveAttribute("data-plane", "left");
  await expect(page.locator(".backdrop")).not.toHaveAttribute(
    "style",
    /--pointer-x: 0px/,
  );
  await page.getByRole("textbox", { name: "Chemical formula" }).focus();
  await expect
    .poll(() =>
      page
        .locator(".coordinate-mesh")
        .evaluate((e) => getComputedStyle(e).opacity),
    )
    .toBe("0.32");
  await page.mouse.move(20, 20);
  await expect(page.locator(".backdrop")).toHaveAttribute("data-plane", "");
  for (const width of [390, 320]) {
    await page.setViewportSize({ width, height: 844 });
    await page.getByRole("textbox", { name: "Chemical formula" }).blur();
    await expect(page.locator("h1")).toHaveText("anisometric.");
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    const search = await page.locator(".landing-search").boundingBox();
    const disclosure = await page.locator(".landing-disclosure").boundingBox();
    expect(search!.y + search!.height).toBeLessThan(600);
    expect(disclosure!.y + disclosure!.height).toBeLessThan(700);
    await capture(page, `landing-${width}`);
  }
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.mouse.move(80, 450);
  expect(
    await page
      .locator(".coordinate-form")
      .first()
      .evaluate((e) => getComputedStyle(e).animationName),
  ).toBe("none");
  await expect(page.locator(".backdrop")).toHaveAttribute("data-plane", "");
  expect(
    await page
      .locator(".coordinate-mesh")
      .evaluate((e) => getComputedStyle(e).transform),
  ).toBe("none");
});
test("researcher can compare wordmark typography and punctuation without changing scientific views", async ({
  page,
}) => {
  await page.goto("/");
  await page
    .getByRole("button", { name: "Provisional design controls" })
    .click();
  for (const [label, value] of [
    ["Editorial serif", "serif"],
    ["Modern sans", "sans"],
    ["Technical mono", "mono"],
  ]) {
    await page.getByRole("button", { name: label, exact: true }).click();
    await expect(page.locator(".app")).toHaveAttribute("data-wordmark", value);
    await page.getByRole("button", { name: "Close design controls" }).click();
    await capture(page, `type-${value}-light`);
    await page
      .getByRole("button", { name: "Switch to dark appearance" })
      .click();
    await capture(page, `type-${value}-dark`);
    await page
      .getByRole("button", { name: "Switch to light appearance" })
      .click();
    await page.setViewportSize({ width: 320, height: 844 });
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await page.setViewportSize({ width: 1440, height: 1000 });
    await page
      .getByRole("button", { name: "Provisional design controls" })
      .click();
  }
  await page.getByRole("button", { name: "anisometric", exact: true }).click();
  await expect(page.locator("h1")).toHaveText("anisometric");
  await page.getByRole("button", { name: "anisometric.", exact: true }).click();
  await page
    .getByRole("button", { name: "Editorial serif", exact: true })
    .click();
  await page.getByRole("button", { name: "Close design controls" }).click();
  await page.getByRole("button", { name: "ZnO", exact: true }).click();
  await expect(page.locator(".hero-number")).toHaveText("1.25eV");
  await expect(page.locator(".fixture-banner")).toContainText(
    "invented fixtures",
  );
  await expect(page.locator(".app-footer")).toBeVisible();
});
