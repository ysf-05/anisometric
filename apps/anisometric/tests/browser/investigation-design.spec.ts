import { test, expect } from "@playwright/test";

test("mobile reading order, readable ticks and camera target sizes use the actual design preview", async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 844 });
  await page.goto("/crystal-preview.html");
  await expect(page.locator(".crystal-canvas canvas")).toHaveAttribute(
    "data-renderer",
    "ready",
  );
  const layout = await page.evaluate(() => {
    const prediction = document.querySelector(".viewer-prediction")!;
    const structure = document.querySelector(".viewer-structure")!;
    const button = document.querySelector(".crystal-camera button")!;
    const ticks = document.querySelector(".investigation-interval-ticks")!;
    return {
      predictionFirst: !!(
        prediction.compareDocumentPosition(structure) &
        Node.DOCUMENT_POSITION_FOLLOWING
      ),
      predictionAbove:
        prediction.getBoundingClientRect().bottom <=
        structure.getBoundingClientRect().top,
      target: button.getBoundingClientRect().width,
      height: button.getBoundingClientRect().height,
      tickFont: getComputedStyle(ticks).fontSize,
      overflow: document.documentElement.scrollWidth > innerWidth,
    };
  });
  expect(layout).toEqual({
    predictionFirst: true,
    predictionAbove: true,
    target: 44,
    height: 44,
    tickFont: "12px",
    overflow: false,
  });
  await page
    .getByLabel("Review composition", { exact: true })
    .selectOption("CdSe");
  await expect(page.getByRole("status")).toContainText(
    "No independently verified structure",
  );
  expect(
    await page
      .locator(".viewer-structure > .crystal-empty")
      .evaluate((e) => e.getBoundingClientRect().height),
  ).toBeLessThan(320);
});

test("orientation key follows supplied basis through camera changes without changing numerical evidence", async ({
  page,
}) => {
  const requests: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/v1/")) requests.push(r.url());
  });
  await page.goto("/crystal-preview.html");
  await expect(page.locator(".crystal-canvas canvas")).toHaveAttribute(
    "data-renderer",
    "ready",
  );
  const evidence = await page.locator(".viewer-prediction").innerText();
  const axis = page.locator(".crystal-basis line").first();
  const initial = await axis.getAttribute("x2");
  await page.getByRole("button", { name: "Rotate left", exact: true }).click();
  await expect(axis).not.toHaveAttribute("x2", initial!);
  await page.getByRole("button", { name: "Reset camera", exact: true }).click();
  await expect(axis).toHaveAttribute("x2", initial!);
  expect(await page.locator(".viewer-prediction").innerText()).toBe(evidence);
  expect(requests).toEqual([]);
  await page
    .getByLabel("Review composition", { exact: true })
    .selectOption("TiO2");
  await page.getByRole("button", { name: "Anatase COD 5000223" }).click();
  await expect(page.locator(".viewer-record-condition")).toContainText(
    "300 °C",
  );
  await expect(page.locator(".viewer-source-details")).not.toHaveAttribute(
    "open",
  );
});
