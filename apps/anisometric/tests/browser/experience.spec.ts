import { expect, test } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.addInitScript(() =>
    localStorage.setItem("anisometric.structuresOffline", "1"),
  );
});

test("research study controls clear the question on mobile and desktop", async ({
  page,
}) => {
  await page.goto("/#research");
  const toggle = page.locator(".study-toggle");
  await expect(toggle).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  for (const width of [390, 1440]) {
    await page.setViewportSize({ width, height: 844 });
    const gap = await toggle.evaluate(
      (el) =>
        el.getBoundingClientRect().top -
        el.previousElementSibling!.getBoundingClientRect().bottom,
    );
    expect(gap).toBeGreaterThanOrEqual(18);
    expect(gap).toBeLessThanOrEqual(28);
  }
});

test("the opening samples the same published landscape as the chapter", async ({
  page,
}) => {
  await page.goto("/#research");
  const opening = page.locator(".terrain");
  const pin = opening.locator(".terrain-pin circle").first();
  const x = await pin.getAttribute("cx");
  const y = await pin.getAttribute("cy");
  const chart = page.locator(".opening-chart");
  await expect(chart).toContainText("0.368 eV");
  await opening
    .getByRole("button", { name: "Next training cell" })
    .press("Enter");
  expect([
    await pin.getAttribute("cx"),
    await pin.getAttribute("cy"),
  ]).not.toEqual([x, y]);
  await opening.getByRole("button", { name: "Previous training cell" }).click();
  await expect(pin).toHaveAttribute("cx", x!);
  await expect(pin).toHaveAttribute("cy", y!);
  await page.locator(".study-toggle button").last().click();
  await expect(chart).toContainText("10.76 K");
  await expect(opening.locator(".terrain-control")).toContainText(" K");
  await expect(opening.locator(".terrain-title")).toContainText(
    "Superconductors",
  );
});

test("switching specimen views highlights real sites without replacing the camera or estimating again", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "ZnO", exact: true }).click();
  const canvas = page.locator(".crystal-stage canvas");
  await expect(canvas).toHaveAttribute("data-sites", "32");
  const camera = await canvas.getAttribute("data-camera");
  let calls = 0;
  page.on("request", (r) => {
    if (r.url().endsWith("/predictions")) calls++;
  });
  const modes = page.locator(".specimen-modes");
  await modes.getByText("Support").click();
  await expect(page.locator(".support-plate")).toContainText(
    "Descriptors · RMS",
  );
  await modes.getByText("Composition").click();
  await page
    .locator(".plate-elements button")
    .filter({ hasText: /^Zn/ })
    .first()
    .click();
  await page.getByText("Inspect Zn in structure").click();
  await expect(canvas).toBeVisible();
  await expect(canvas).toHaveAttribute("data-camera", camera!);
  await expect(page.locator(".site-link")).toContainText(
    "16 Zn sites highlighted",
  );
  expect(calls).toBe(0);
});

test("scoring reveals the objective and both plots, then fitting changes only the camera", async ({
  page,
}) => {
  await page.goto("/#discover");
  await page.getByLabel("Candidate formulas or CSV").fill("GaAs\nZnO\nGe\nSi");
  await page.getByRole("button", { name: "Predict candidate pool" }).click();
  await expect(page.locator("#discover-screen")).toBeFocused();
  await expect(page.locator(".screen-guide")).toContainText(
    "4 distinct valid compositions",
  );
  await expect(page.locator("#discover-screen .distribution")).toBeInViewport();
  await page.getByRole("button", { name: "Explore candidate pool" }).click();
  const points = () =>
    page
      .locator(".exploration-data-point")
      .evaluateAll((nodes) =>
        nodes.map((p) => [p.getAttribute("cx"), p.getAttribute("cy")]),
      );
  const fit = page.getByRole("button", { name: "Fit candidates" });
  await expect(fit).toBeVisible();
  for (const width of [320, 390, 820, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    const boxes = await page
      .locator(".live-projection .explore-toolbar button")
      .evaluateAll((buttons) =>
        buttons.map((button) => button.getBoundingClientRect().toJSON()),
      );
    for (const [i, b] of boxes.entries()) {
      expect(b.left).toBeGreaterThanOrEqual(0);
      expect(b.right).toBeLessThanOrEqual(width);
      for (const a of boxes.slice(0, i)) {
        expect(
          b.left >= a.right ||
            b.top >= a.bottom ||
            b.right <= a.left ||
            b.bottom <= a.top,
        ).toBeTruthy();
      }
    }
  }
  const original = await points();
  const cam = page.getByTestId("projection-camera");
  const start = await cam.getAttribute("transform");
  await fit.click();
  await expect(cam).not.toHaveAttribute("transform", start!);
  expect(await points()).toEqual(original);
  await page.getByRole("button", { name: "Reset projection" }).click();
  await expect(cam).toHaveAttribute("transform", start!);
});

test("folding Material views gives the estimate the full workspace and keeps the camera", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 960 });
  await page.goto("/");
  await page.getByRole("button", { name: "ZnO", exact: true }).click();
  const canvas = page.locator(".crystal-stage canvas");
  await expect(canvas).toHaveAttribute("data-renderer", "ready");
  await page.getByRole("button", { name: "Rotate left" }).click();
  const camera = await canvas.getAttribute("data-camera");
  const estimate = await page.locator(".hero-number").innerText();
  const fold = page.locator(".structure-fold > summary");
  // Focusing the controls can scroll the page. Compare document coordinates.
  const box = (selector: string) =>
    page.locator(selector).evaluate((el) => {
      const { top, bottom, left, right, height, width } =
        el.getBoundingClientRect();
      return {
        top: top + scrollY,
        bottom: bottom + scrollY,
        left,
        right,
        height,
        width,
      };
    });
  const stage = await box(".crystal-stage");
  const prediction = await box(".prediction-card");
  const composition = await box(".composition-fold");
  expect(stage.height).toBeGreaterThanOrEqual(550);
  expect(stage.right).toBeLessThan(prediction.left);
  expect(composition.left).toBeCloseTo(prediction.left, 0);
  expect(composition.top - prediction.bottom).toBeLessThan(30);
  const calls: string[] = [];
  page.on("request", (r) => {
    if (r.url().endsWith("/predictions")) calls.push(r.url());
  });
  await fold.press("Enter");
  await expect(canvas).toBeHidden();
  const full = await box(".prediction-card");
  expect(full.width).toBeCloseTo((await box(".investigation-grid")).width, 0);
  expect(
    full.top - (await box(".structure-fold > summary")).bottom,
  ).toBeLessThan(25);
  expect((await box(".prediction-plot")).right).toBeLessThan(
    (await box(".prediction-context")).left,
  );
  expect((await box(".composition-fold")).top).toBeLessThan(composition.top);
  await fold.press("Enter");
  await expect(canvas).toBeVisible();
  await expect(canvas).toHaveAttribute("data-camera", camera!);
  await expect(page.locator(".hero-number")).toHaveText(estimate);
  for (const width of [1024, 768, 390, 320]) {
    await page.setViewportSize({ width, height: 844 });
    expect((await box(".material-head h1")).bottom).toBeLessThanOrEqual(
      (await box(".structure-fold")).top,
    );
    await fold.press("Enter");
    await expect(canvas).toBeHidden();
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(width);
    await fold.press("Enter");
    await expect(canvas).toBeVisible();
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(width);
  }
  expect(calls).toEqual([]);
});
