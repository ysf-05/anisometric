import { expect, test } from "@playwright/test";

// Exercise the ordinary interface on development and production builds.
test.beforeEach(async ({ page }) => {
  await page.addInitScript(() =>
    localStorage.setItem("anisometric.structuresOffline", "1"),
  );
});

test("switching themes preserves the exact scored row and does not issue another prediction", async ({
  page,
}) => {
  let calls = 0;
  page.on("request", (request) => {
    if (request.url().endsWith("/predictions")) calls++;
  });
  await page.goto("/#discover");
  await page
    .getByLabel("Candidate formulas or CSV")
    .fill("ZnO\nGaAs\nTiO2\nSi\nCdTe\nGaN\nAlN\nMgO\nInP\nZnS\nCdS\nGe");
  await page.getByRole("button", { name: "Predict candidate pool" }).click();
  const lens = page.locator(".distribution-readout");
  await expect(lens).toBeVisible();
  const original = (await lens.textContent())!;
  const slider = page.getByRole("slider", { name: /ascending prediction/ });
  await slider.focus();
  await page.keyboard.press("ArrowRight");
  await expect(lens).not.toHaveText(original);
  const chosen = (await lens.textContent())!;
  const active = page.locator(".pool-scroll button[aria-pressed=true]");
  await expect(active).toHaveCount(1);
  const formula = await lens.locator(".formula").innerText();
  await expect(active.locator(".formula")).toHaveText(formula);
  const bounds = () =>
    page
      .locator(
        ".distribution,.distribution-graph,.distribution-readout,.workspace-intro",
      )
      .evaluateAll((els) =>
        els.map((el) => el.getBoundingClientRect().toJSON()),
      );
  await page.evaluate(() => document.fonts.ready);
  // Compare the same document position after returning to the header.
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: "instant" }));
  const geometry = await bounds();
  for (const name of ["Light appearance", "Dark appearance"]) {
    await page
      .getByRole("button", { name: "Personalise", exact: true })
      .click();
    const button = page.getByRole("button", { name, exact: true });
    await button.click();
    await expect(button).toHaveAttribute("aria-pressed", "true");
    await page.getByRole("button", { name: "Close personalisation" }).click();
    await expect(lens).toHaveText(chosen);
    expect(await bounds()).toEqual(geometry);
  }
  await lens.getByRole("button", { name: "Investigate" }).click();
  await expect(page.locator(".material-head h1")).toHaveText(formula);
  await page.getByRole("button", { name: "Discover", exact: true }).click();
  await expect(lens).toHaveText(chosen);
  expect(calls).toEqual(1);
  await page.getByLabel("Candidate formulas or CSV").fill("ZnO0");
  await expect(lens).toHaveCount(0);
});

test("the bundled specimen survives a theme change, rotation and a narrow viewport", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("button", { name: "ZnO", exact: true }).click();
  const canvas = page.locator(".crystal-stage canvas");
  await expect(canvas).toHaveAttribute("data-sites", "32");
  await expect(
    page.getByRole("button", { name: "Auto-rotation" }),
  ).toBeDisabled();
  const before = await canvas.getAttribute("data-camera");
  await page.getByRole("button", { name: "Rotate left" }).click();
  await expect(canvas).not.toHaveAttribute("data-camera", before!);
  const estimate = await page.locator(".hero-number").innerText();
  await page.evaluate(() => document.fonts.ready);
  const layout = async () => {
    const [stage, controls, result] = await Promise.all(
      [".crystal-stage", ".crystal-camera", ".hero-number"].map((selector) =>
        page.locator(selector).first().boundingBox(),
      ),
    );
    expect(stage!.x + stage!.width).toBeLessThan(result!.x);
    expect(controls!.y).toBeGreaterThanOrEqual(stage!.y + stage!.height);
    return [stage, controls, result];
  };
  const initial = await layout();
  await page.locator(".theme-toggle").click();
  expect(await layout()).toEqual(initial);
  await page.locator(".theme-toggle").click();
  await page.getByRole("button", { name: "Personalise", exact: true }).click();
  await page.getByRole("button", { name: "Dark appearance" }).press("Enter");
  await page.getByRole("button", { name: "Light appearance" }).press("Enter");
  await page.getByRole("button", { name: "Close personalisation" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await expect(canvas).toHaveAttribute("data-sites", "32");
  await page.setViewportSize({ width: 320, height: 760 });
  await page.locator(".skip-estimate").click();
  await expect(page.locator(".viewer-prediction")).toBeFocused();
  await expect(page.locator(".hero-number")).toHaveText(estimate);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    320,
  );
});

test("a tied estimate has one step and keeps both input identities", async ({
  page,
}) => {
  await page.goto("/#discover");
  await page.getByLabel("Candidate input format").selectOption("csv");
  await page
    .getByLabel("Candidate formulas or CSV")
    .fill("formula,user_id\nGaAs,first\nGa2As2,second\nZnO0,bad");
  await page.getByRole("button", { name: "Predict candidate pool" }).click();
  const field = page.locator(".distribution-field");
  await expect(field.locator("i")).toHaveCount(1);
  await expect(field.locator(".distribution-y")).toHaveText(["0", "1", "2"]);
  await field.hover();
  await expect(field.locator(".probe")).toBeVisible();
  await page.getByRole("button", { name: "Next estimate" }).click();
  await expect(page.locator(".distribution-readout")).toContainText(
    "Candidate 2",
  );
  await expect(page.locator(".candidate-detail")).toContainText("user second");
});

test("the projection lens inspects only the displayed points without recomputing the projection", async ({
  page,
}) => {
  await page.goto("/#discover");
  await page
    .getByLabel("Candidate formulas or CSV")
    .fill("ZnO\nGaAs\nTiO2\nSi\nCdTe\nGaN\nAlN\nMgO\nInP\nZnS\nCdS\nGe");
  await page.getByRole("button", { name: "Predict candidate pool" }).click();
  await expect(page.locator(".distribution")).toBeVisible();
  await page
    .getByRole("button", { name: "Explore candidate pool", exact: true })
    .click();
  const plot = page.locator(".live-projection svg[tabindex]");
  await expect(plot).toBeVisible();
  let requests = 0;
  page.on("request", (r) => {
    if (/\/v1\/(projections|predictions)$/.test(r.url())) requests++;
  });
  const points = () =>
    plot
      .locator(".exploration-data-point")
      .evaluateAll((items) =>
        items.map((p) => [p.getAttribute("cx"), p.getAttribute("cy")]),
      );
  const before = await points();
  await page.getByRole("button", { name: "Inspect region" }).click();
  await expect(page.locator(".lens-results button").first()).toBeVisible();
  const ring = page.locator(".region-ring circle");
  const x = await ring.getAttribute("cx");
  await plot.press("ArrowRight");
  await expect(ring).not.toHaveAttribute("cx", x!);
  await plot.click({ position: { x: 120, y: 120 } });
  await plot.press("Escape");
  await expect(ring).toHaveCount(0);
  expect(await points()).toEqual(before);
  expect(requests).toBe(0);
});

test("theme and comparison highlight survive each other without a new estimate", async ({
  page,
}) => {
  await page.emulateMedia({ colorScheme: "light", reducedMotion: "reduce" });
  await page.goto("/");
  const toggle = page.locator(".theme-toggle");
  await toggle.press("Enter");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  for (const formula of ["ZnO", "GaAs"]) {
    await page
      .getByRole("button", { name: "Investigate", exact: true })
      .first()
      .click();
    const search = page.getByRole("combobox", { name: "Chemical formula" });
    await search.fill(formula);
    await search.press("Enter");
    await page
      .getByRole("button", { name: "Add to comparison", exact: true })
      .first()
      .click();
  }
  await page
    .getByRole("button", { name: "Compare", exact: true })
    .first()
    .click();
  const rows = page.locator(".comparison-chart-row");
  await expect(rows).toHaveCount(2);
  const values = await rows.allTextContents();
  let calls = 0;
  page.on("request", (r) => {
    if (r.url().endsWith("/predictions")) calls++;
  });
  await rows.first().press("Enter");
  const column = page.locator('th[data-highlight="true"]').first();
  await expect(column).toHaveText("ZnO");
  await toggle.click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await expect(column).toHaveText("ZnO");
  await rows.last().press("Space");
  await expect(column).toHaveText("GaAs");
  expect(await rows.allTextContents()).toEqual(values);
  expect(calls).toBe(0);
});

test("screening steps follow keyboard navigation below the site header", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#discover");
  for (const width of [1440, 820, 390, 320]) {
    await page.setViewportSize({ width, height: 900 });
    for (const step of ["materials", "objective"]) {
      const link = page.locator('.stage-nav a[href="#discover-' + step + '"]');
      await link.press("Enter");
      await expect(link).toHaveAttribute("aria-current", "location");
      const stage = page.locator("#discover-" + step);
      await expect(stage).toBeFocused();
      const bar = (await page.locator(".stage-nav").boundingBox())!;
      const header = (await page.locator(".app-header").boundingBox())!;
      expect(bar.y).toBeGreaterThanOrEqual(header.y + header.height);
      expect((await stage.boundingBox())!.y).toBeGreaterThanOrEqual(
        bar.y + bar.height,
      );
    }
  }
});

test("element focus lights only corresponding reference sites and preserves the camera and outputs", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "ZnO", exact: true }).click();
  const canvas = page.locator(".crystal-stage canvas");
  await expect(canvas).toHaveAttribute("data-sites", "32");
  const before = await page.locator(".hero-number").innerText();
  const camera = await canvas.getAttribute("data-camera");
  let requests = 0;
  page.on("request", (r) => {
    if (r.url().endsWith("/predictions")) requests++;
  });
  await page.locator(".dial-controls button").filter({ hasText: "Zn" }).click();
  await expect(canvas).toHaveAttribute("data-highlight", "Zn");
  await expect(page.locator(".site-link")).toContainText(
    "16 Zn sites highlighted",
  );
  await expect(canvas).toHaveAttribute("data-camera", camera!);
  await page.getByRole("button", { name: "Show Zn sites" }).click();
  await expect(canvas).toHaveAttribute("data-highlight", "");
  await expect(page.locator(".site-link")).toContainText("Zn sites hidden");
  await page.getByRole("button", { name: "Clear highlight" }).click();
  await page.locator(".descriptor-readout summary").click();
  await expect(page.locator(".descriptor-readout")).toContainText(
    "Descriptors · RMS",
  );
  await expect(page.locator(".hero-number")).toHaveText(before);
  expect(requests).toBe(0);
});

test("aggregate histogram separates zero and tail counts and supports keyboard reading", async ({
  page,
}) => {
  await page.goto("/#rx-problem");
  const hist = page.locator(".explorer-hist");
  await expect(hist).toContainText("1,944 reported zeros");
  await expect(hist.locator(".hist-bars i")).toHaveCount(24);
  await hist.getByRole("slider").press("End");
  await expect(hist.locator("output")).toContainText("6 to 13 eV · 38");
  await hist.getByRole("slider").press("ArrowLeft");
  await expect(hist.locator("output")).toContainText("fewer than 5");
});
