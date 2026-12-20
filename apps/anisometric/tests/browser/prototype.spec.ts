import { test, expect } from "@playwright/test";
import type { Page } from "@playwright/test";
import fs from "node:fs/promises";
import path from "node:path";
const screenshots = path.resolve(
  process.env.ANISOMETRIC_RESULTS_DIR ?? "../../results/api/local",
  "screenshots",
);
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
test("light and dark appearances remain one application", async ({ page }) => {
  await page.addInitScript(() => {
    if (!localStorage.getItem("anisometric.theme"))
      localStorage.setItem("anisometric.theme", "dark");
  });
  await page.goto("/?mode=synthetic");
  await capture(page, "landing-dark");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(
    "anisometric.",
  );
  await expect(page.locator(".header-actions button")).toHaveCount(3);
  await expect(page.locator(".preview-label")).toHaveCount(0);
  await page.getByRole("button", { name: "Personalise", exact: true }).click();
  const panel = page.getByRole("complementary", { name: "Personalise" });
  await expect(panel.getByRole("heading")).toHaveText("Personalise");
  await expect(panel).toContainText("Light");
  await expect(panel).toContainText("Dark");
  await expect(panel).not.toContainText(
    /RESEARCHER|Make it your space|remembered locally|serif wordmark|Mineral Dawn|Optical Depth/,
  );
  for (const mode of ["Light", "Dark"]) {
    await expect(
      panel.getByRole("button", { name: `${mode} appearance` }).locator("svg"),
    ).toHaveCount(1);
  }
  await expect(
    panel.getByRole("button", { name: "Dark appearance" }),
  ).toHaveAttribute("aria-pressed", "true");
  await panel.getByRole("button", { name: "Light appearance" }).click();
  await expect(
    panel.getByRole("button", { name: "Light appearance" }),
  ).toHaveAttribute("aria-pressed", "true");
  await capture(page, "personalise-light");
  await page.getByRole("button", { name: "Close personalisation" }).click();
  await capture(page, "landing-light");
  await page.getByRole("button", { name: "Personalise", exact: true }).click();
  await expect(panel.locator(".accent-options")).toHaveCount(0);
  await page.getByRole("button", { name: "Close personalisation" }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
});
test("formula lookup, unsupported inputs, keyboard submission and interval distinctions", async ({
  page,
}) => {
  await page.emulateMedia({ colorScheme: "light" });
  await page.goto("/?mode=synthetic");
  await expect(
    page.getByRole("option", { name: "Electronic band gap (eV)", exact: true }),
  ).toHaveCount(1);
  await expect(
    page.getByRole("option", { name: "Critical temperature (K)", exact: true }),
  ).toHaveCount(1);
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
    "All material values and rankings here are invented",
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
  await page.goto("/?mode=synthetic");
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
  await page.addInitScript(() => {
    if (!localStorage.getItem("anisometric.theme"))
      localStorage.setItem("anisometric.theme", "dark");
  });
  await page.goto("/?mode=synthetic#discover");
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
  await page.goto("/?mode=synthetic#explore");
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
  await page.goto("/?mode=synthetic");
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
test("search-first landing has clear spacing, fixed serif and motion preferences without implying data", async ({
  page,
}) => {
  await page.goto("/?mode=synthetic");
  await expect(page.locator(".backdrop-caption")).toHaveCount(0);
  await expect(page.locator(".app-footer")).toHaveCount(0);
  await expect(
    page.getByRole("group", { name: /Abstract unequal-coordinate branding/ }),
  ).toBeVisible();
  await expect(page.locator(".landing-disclosure")).toContainText(
    "No live predictions",
  );
  await page
    .getByRole("button", { name: "Pause background animation" })
    .click();
  await expect(page.locator(".backdrop")).toHaveAttribute("data-motion", "off");
  const geometry = () =>
    page.locator(".coordinate-form polygon").first().getAttribute("points");
  const paused = await geometry();
  await page.waitForTimeout(140);
  expect(await geometry()).toBe(paused);
  await page
    .getByRole("button", { name: "Resume background animation" })
    .click();
  await page.getByRole("button", { name: "Pause background animation" }).blur();
  await expect.poll(geometry).not.toBe(paused);
  await expect(page.locator(".landing-content > .eyebrow")).toHaveCount(0);
  await expect(page.locator(".landing-description")).toHaveText(
    "Predict material properties from a chemical formula.",
  );
  const spacing = await page.locator(".landing-content").evaluate((element) => {
    const style = (selector: string) =>
      getComputedStyle(element.querySelector(selector)!);
    return {
      descriptor: style(".landing-description").marginTop,
      search: style(".search-block").marginTop,
      disclosure: style(".landing-disclosure").marginTop,
      actions: style(".landing-secondary").marginTop,
    };
  });
  expect(spacing).toEqual({
    descriptor: "14px",
    search: "40px",
    disclosure: "24px",
    actions: "16px",
  });
  await page.getByRole("textbox", { name: "Chemical formula" }).focus();
  await expect(page.locator(".backdrop")).toHaveAttribute("data-motion", "off");
  await expect
    .poll(() =>
      page
        .locator(".coordinate-mesh")
        .evaluate((e) => getComputedStyle(e).opacity),
    )
    .toBe("0.32");
  const focused = await geometry();
  await page.waitForTimeout(140);
  expect(await geometry()).toBe(focused);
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
  await expect(page.locator(".backdrop")).toHaveAttribute("data-motion", "off");
  const reduced = await geometry();
  await page.waitForTimeout(140);
  expect(await geometry()).toBe(reduced);
});
test("hover keeps forms moving and direct rotation gently moves the connected form", async ({
  page,
}) => {
  await page.goto("/?mode=synthetic");
  const left = page.getByRole("button", { name: "Rotate left abstract form" });
  const right = page.getByRole("button", {
    name: "Rotate right abstract form",
  });
  await left.hover();
  await expect(left).toHaveAttribute("data-active", "true");
  await expect(left).toHaveCSS("opacity", "1");
  await expect(page.locator(".form-hint, .coordinate-mesh text")).toHaveCount(
    0,
  );
  const leftGeometry = () =>
    left.locator("polygon").first().getAttribute("points");
  const rightGeometry = () =>
    right.locator("polygon").first().getAttribute("points");
  const hoveredLeft = await leftGeometry();
  const movingRight = await rightGeometry();
  await expect.poll(leftGeometry).not.toBe(hoveredLeft);
  await expect.poll(rightGeometry).not.toBe(movingRight);
  await left.focus();
  const focusedLeft = await leftGeometry();
  await expect.poll(leftGeometry).not.toBe(focusedLeft);
  await page
    .getByRole("button", { name: "Pause background animation" })
    .click();
  const connections = () =>
    page.locator(".form-connections path").first().getAttribute("d");
  const before = await connections();
  const neighbourBefore = await rightGeometry();
  const target = await left.locator(".form-hit-target").boundingBox();
  await page.mouse.move(
    target!.x + target!.width / 2,
    target!.y + target!.height / 2,
  );
  await page.mouse.down();
  await page.mouse.move(
    target!.x + target!.width / 2 + 90,
    target!.y + target!.height / 2 + 40,
    { steps: 8 },
  );
  await page.mouse.up();
  await expect(left).toHaveAttribute("data-yaw", "0.720");
  await expect(left).toHaveAttribute("data-pitch", "0.320");
  await expect(right).toHaveAttribute("data-yaw", "0.000");
  expect(await rightGeometry()).not.toBe(neighbourBefore);
  expect(await connections()).not.toBe(before);
  await right.focus();
  await page.keyboard.press("ArrowRight");
  await page.keyboard.press("ArrowUp");
  await expect(right).toHaveAttribute("data-yaw", "0.150");
  await expect(right).toHaveAttribute("data-pitch", "-0.150");
  await expect(left).toHaveAttribute("data-yaw", "0.720");
  await page.keyboard.press("Home");
  await expect(right).toHaveAttribute("data-yaw", "0.000");
  await expect(right).toHaveAttribute("data-pitch", "0.000");
  await page.emulateMedia({ reducedMotion: "reduce" });
  await left.focus();
  await page.keyboard.press("Home");
  await page.keyboard.press("ArrowLeft");
  await expect(left).toHaveAttribute("data-yaw", "-0.150");
  await expect(page.locator(".form-trace")).toHaveCount(0);
  await capture(page, "independent-forms");
});
test("touch rotates linked mobile forms without intercepting search", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/?mode=synthetic");
  await page
    .getByRole("button", { name: "Pause background animation" })
    .click();
  const left = page.getByRole("button", { name: "Rotate left abstract form" });
  const right = page.getByRole("button", {
    name: "Rotate right abstract form",
  });
  await left.scrollIntoViewIfNeeded();
  const box = await left.locator(".form-hit-target").boundingBox();
  const x = box!.x + box!.width / 2;
  const y = box!.y + box!.height / 2;
  const session = await page.context().newCDPSession(page);
  await session.send("Emulation.setTouchEmulationEnabled", { enabled: true });
  await session.send("Input.dispatchTouchEvent", {
    type: "touchStart",
    touchPoints: [{ x, y }],
  });
  await session.send("Input.dispatchTouchEvent", {
    type: "touchMove",
    touchPoints: [{ x: x + 50, y: y - 20 }],
  });
  await session.send("Input.dispatchTouchEvent", {
    type: "touchEnd",
    touchPoints: [],
  });
  await expect(left).toHaveAttribute("data-yaw", "0.400");
  await expect(left).toHaveAttribute("data-pitch", "-0.160");
  await expect(right).toHaveAttribute("data-yaw", "0.000");
  await page.getByRole("textbox", { name: "Chemical formula" }).fill("ZnO");
  await page.getByRole("textbox", { name: "Chemical formula" }).press("Enter");
  await expect(page.locator(".hero-number")).toHaveText("1.25eV");
});
test("serif identity stays fixed with both appearances and unchanged scientific views", async ({
  page,
}) => {
  await page.goto("/?mode=synthetic");
  await page.getByRole("button", { name: "Personalise", exact: true }).click();
  await expect(
    page.getByRole("button", {
      name: /Editorial serif|Modern sans|Technical mono|forest accent/,
    }),
  ).toHaveCount(0);
  await expect(page.locator(".type-options")).toHaveCount(0);
  await expect(page.locator(".accent-options button")).toHaveCount(0);
  for (const value of ["light", "dark"]) {
    await page
      .getByRole("button", {
        name: value === "light" ? "Light appearance" : "Dark appearance",
      })
      .click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", value);
    await page.getByRole("button", { name: "Close personalisation" }).click();
    expect(
      await page.locator("h1").evaluate((e) => getComputedStyle(e).fontFamily),
    ).toContain("Newsreader");
    await capture(page, `serif-${value}-light`);
    await page
      .getByRole("button", { name: "Personalise", exact: true })
      .click();
    await page.getByRole("button", { name: "Dark appearance" }).click();
    await page.getByRole("button", { name: "Close personalisation" }).click();
    await capture(page, `serif-${value}-dark`);
    await page
      .getByRole("button", { name: "Personalise", exact: true })
      .click();
    await page.getByRole("button", { name: "Light appearance" }).click();
    await page.getByRole("button", { name: "Close personalisation" }).click();
    await page.setViewportSize({ width: 320, height: 844 });
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await page
      .getByRole("button", { name: "Personalise", exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name: "Personalise" }),
    ).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await capture(page, `personalise-${value}-320`);
    await page.setViewportSize({ width: 1440, height: 1000 });
  }
  await expect(page.locator("h1")).toHaveText("anisometric.");
  await page.getByRole("button", { name: "Close personalisation" }).click();
  await page.getByRole("button", { name: "ZnO", exact: true }).click();
  await expect(page.locator(".hero-number")).toHaveText("1.25eV");
  await expect(page.locator(".fixture-banner")).toContainText(
    "All material values and rankings here are invented",
  );
  await expect(page.locator(".app-footer")).toBeVisible();
});
test("themed currents flow through the title and connected forms and respect motion preferences", async ({
  page,
}) => {
  await page.goto("/?mode=synthetic");
  const title = page.locator("main h1");
  const current = page.locator(".form-current").first();
  const connection = page.locator(".connection-current").first();
  await expect(page.locator(".form-current")).toHaveCount(4);
  await expect(page.locator(".connection-current")).toHaveCount(3);
  await expect(title).toHaveCSS("animation-name", "wordmark-current");
  const titlePosition = () =>
    title.evaluate((node) => getComputedStyle(node).backgroundPosition);
  const strokeOffset = () =>
    current.evaluate((node) => getComputedStyle(node).strokeDashoffset);
  const titleBefore = await titlePosition();
  const strokeBefore = await strokeOffset();
  await expect.poll(titlePosition).not.toBe(titleBefore);
  await expect.poll(strokeOffset).not.toBe(strokeBefore);
  const original = await current.evaluate(
    (node) => getComputedStyle(node).stroke,
  );
  await page.getByRole("button", { name: "Personalise", exact: true }).click();
  const next =
    (await page.locator("html").getAttribute("data-theme")) === "light"
      ? "Dark appearance"
      : "Light appearance";
  await page.getByRole("button", { name: next }).click();
  await page.getByRole("button", { name: "Close personalisation" }).click();
  const changed = await current.evaluate(
    (node) => getComputedStyle(node).stroke,
  );
  expect(changed).not.toBe(original);
  expect(
    await connection.evaluate((node) => getComputedStyle(node).stroke),
  ).toBe(changed);
  expect(
    await title.evaluate((node) => getComputedStyle(node).backgroundImage),
  ).toContain(changed);
  await page
    .getByRole("button", { name: "Pause background animation" })
    .click();
  await expect(title).toHaveCSS("animation-play-state", "paused");
  await expect(current).toHaveCSS("animation-play-state", "paused");
  await expect(connection).toHaveCSS("animation-play-state", "paused");
  // CSS reports the requested pause before the compositor's pending pause
  // task necessarily settles. Keep the exact stillness assertion below.
  await page
    .locator("main h1, .form-current, .connection-current")
    .evaluateAll((nodes) =>
      Promise.all(
        nodes.flatMap((node) =>
          node.getAnimations().map((animation) => animation.ready),
        ),
      ),
    );
  const stillTitle = await titlePosition();
  const stillStroke = await strokeOffset();
  await page.waitForTimeout(140);
  expect(await titlePosition()).toBe(stillTitle);
  expect(await strokeOffset()).toBe(stillStroke);
  await ready(page);
  await title.evaluate((node) => {
    for (const animation of node.getAnimations()) animation.currentTime = 3500;
  });
  await page.screenshot({
    path: path.join(screenshots, "appearance-current-paused.png"),
    fullPage: true,
    animations: "allow",
  });
  await page
    .getByRole("button", { name: "Resume background animation" })
    .click();
  await page.getByRole("textbox", { name: "Chemical formula" }).focus();
  await expect(title).toHaveCSS("animation-play-state", "paused");
  await expect(current).toHaveCSS("animation-play-state", "paused");
  await page.getByRole("textbox", { name: "Chemical formula" }).blur();
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect(title).toHaveCSS("animation-name", "none");
  await expect(current).toHaveCSS("display", "none");
  await expect(connection).toHaveCSS("display", "none");
  expect(await title.evaluate((node) => getComputedStyle(node).color)).not.toBe(
    "rgba(0, 0, 0, 0)",
  );
});

test("keyboard navigation resets transient search focus and retains deliberate motion choices", async ({
  page,
}) => {
  await page.goto("/?mode=synthetic");
  const input = page.getByRole("textbox", { name: "Chemical formula" });
  for (const paused of [false, true]) {
    if (paused)
      await page
        .getByRole("button", { name: "Pause background animation" })
        .click();
    await input.fill("ZnO");
    await input.press("Enter");
    await expect(page.locator(".analysis")).toBeVisible();
    await page.getByRole("button", { name: "Anisometric home" }).click();
    await expect(page.locator(".backdrop")).toHaveAttribute(
      "data-motion",
      paused ? "off" : "on",
    );
    await expect(page.locator(".landing-motion")).toHaveText(
      paused ? /Resume motion/ : /Pause motion/,
    );
  }
  await page
    .getByRole("button", { name: "Resume background animation" })
    .click();
  await page.emulateMedia({ reducedMotion: "reduce" });
  await input.fill("ZnO");
  await input.press("Enter");
  await expect(page.locator(".analysis")).toBeVisible();
  await page.evaluate(() => {
    location.hash = "home";
  });
  await expect(page.locator(".backdrop")).toHaveAttribute("data-motion", "off");
  await expect(page.locator(".landing-motion")).toBeHidden();
});
