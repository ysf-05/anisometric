import { test, expect } from "@playwright/test";
test("reviewed presentation uses genuine compatible intervals and a mobile shortcut to the prediction", async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 844 });
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Investigate formula" }),
  ).toBeEnabled();
  await page.getByRole("combobox", { name: "Chemical formula" }).fill("GaAs");
  const pending = page.waitForResponse(
    (r) => r.url().endsWith("/v1/predictions") && r.status() === 200,
  );
  await page.getByRole("combobox", { name: "Chemical formula" }).press("Enter");
  const value = await (await pending).json();
  const row = value.results[0];
  await expect(page.locator(".crystal-canvas canvas")).toHaveAttribute(
    "data-renderer",
    "ready",
  );
  const interval = row.uncertainty.intervals.find(
    (i: { method: string; compatible_point: string; model_version: string }) =>
      i.method === "u4_mondrian_split_conformal" &&
      i.compatible_point === "e1a" &&
      i.model_version === value.model_version,
  );
  await expect(page.locator(".investigation-interval svg")).toHaveAttribute(
    "aria-label",
    new RegExp(`prediction interval ${interval.lower} to ${interval.upper}`),
  );
  await expect(page.locator(".hero-number")).toHaveText(
    `${row.point.base.toFixed(2)}eV`,
  );
  await expect(page.locator(".structure-fold")).toHaveAttribute("open", "");
  await expect(page.locator(".skip-estimate")).toContainText(
    row.point.base.toFixed(2),
  );
  await expect(page.locator(".crystal-camera button").first()).toBeVisible();
  const geometry = await page.evaluate(() => {
    const evidence = document.querySelector(
        ".investigation-grid > .viewer-prediction",
      )!,
      structure = document.querySelector(
        ".investigation-grid > .structure-fold",
      )!,
      button = document.querySelector(".crystal-camera button")!;
    return {
      first: !!(
        evidence.compareDocumentPosition(structure) &
        Node.DOCUMENT_POSITION_FOLLOWING
      ),
      above:
        document.querySelector(".skip-estimate")!.getBoundingClientRect()
          .bottom <= structure.getBoundingClientRect().top,
      tick: getComputedStyle(
        document.querySelector(".investigation-interval-ticks")!,
      ).fontSize,
      target: button.getBoundingClientRect().width,
      overflow: document.documentElement.scrollWidth > innerWidth,
    };
  });
  expect(geometry).toEqual({
    first: true,
    above: true,
    tick: "12px",
    target: 44,
    overflow: false,
  });
  await page
    .locator("#workspace-property")
    .selectOption("critical_temperature_K");
  await page.getByRole("combobox", { name: "Chemical formula" }).fill("MgB2");
  await page.getByRole("combobox", { name: "Chemical formula" }).press("Enter");
  await expect(page.locator(".hero-number")).toContainText("K");
  await expect(page.locator(".investigation-interval rect")).toHaveCount(0);
  await expect(page.locator(".analysis")).toContainText("None for Tc");
  await expect(page.locator(".prediction-plot")).toContainText(
    "Assumes the material is a known superconductor.",
  );
});
test("unmatched live structures remain compact below usable evidence", async ({
  page,
}) => {
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Investigate formula" }),
  ).toBeEnabled();
  await page.getByRole("combobox", { name: "Chemical formula" }).fill("Mg7Te3");
  await page.getByRole("combobox", { name: "Chemical formula" }).press("Enter");
  await expect(
    page.locator(".viewer-structure .structure-unavailable"),
  ).toBeVisible();
  await expect(page.locator(".hero-number")).toBeVisible();
  expect(
    await page
      .locator(".viewer-structure .structure-unavailable")
      .evaluate((e) => e.getBoundingClientRect().height),
  ).toBeLessThan(320);
});
