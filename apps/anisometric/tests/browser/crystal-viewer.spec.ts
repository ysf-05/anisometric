import { test, expect } from "@playwright/test";
import type { Page } from "@playwright/test";
import path from "node:path";

const captures = path.resolve(
  process.env.ANISOMETRIC_RESULTS_DIR ?? "../../results/milestone8b/local",
  "crystal-viewer",
);
const canvas = (page: Page) => page.locator(".crystal-canvas canvas");
async function ready(page: Page) {
  await page.goto("/crystal-preview.html");
  await expect(canvas(page)).toHaveAttribute("data-renderer", "ready");
  await page.evaluate(() => document.fonts.ready);
}
test.beforeEach(async ({ page }) => {
  page.on("pageerror", (error) => {
    throw error;
  });
});

test("verified initial structure renders while the harness stays separate from scientific requests", async ({
  page,
}) => {
  const scientificRequests: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes(":8765") || r.url().includes("/v1/"))
      scientificRequests.push(r.url());
  });
  await page.emulateMedia({ colorScheme: "dark" });
  await ready(page);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("ZnO");
  await expect(canvas(page)).toHaveAttribute("data-sites", "32");
  await expect(
    page.getByText("Property values are synthetic.", { exact: false }),
  ).toBeVisible();
  const pixels = await canvas(page).evaluate(
    (c: HTMLCanvasElement) => c.toDataURL().length,
  );
  expect(pixels).toBeGreaterThan(12000);
  expect(scientificRequests).toEqual([]);
  await page.screenshot({
    path: path.join(captures, "zno-dark-desktop.png"),
    fullPage: true,
  });
});

test("element visibility, accessible site inspection and representations update the actual renderer", async ({
  page,
}) => {
  await ready(page);
  await page.getByRole("button", { name: "Show O sites", exact: true }).click();
  await expect(canvas(page)).toHaveAttribute("data-sites", "16");
  await expect(
    page.getByRole("button", { name: "Show O sites", exact: true }),
  ).toHaveAttribute("aria-pressed", "false");
  await page.getByRole("button", { name: "Wireframe", exact: true }).click();
  await expect(canvas(page)).toHaveAttribute(
    "data-representation",
    "wireframe",
  );
  await page.getByRole("button", { name: "Show O sites", exact: true }).click();
  await expect(canvas(page)).toHaveAttribute("data-sites", "32");
  await page
    .getByText("Atomic site inspector", { exact: false })
    .first()
    .click();
  await page
    .getByLabel("Inspect atomic site", { exact: true })
    .selectOption("0");
  await expect(page.getByRole("status")).toContainText("occupancy 1");
  await page
    .getByLabel("Supercell expansion", { exact: true })
    .selectOption("1");
  await expect(canvas(page)).toHaveAttribute("data-sites", "4");
  await expect(
    page.getByLabel("Inspect atomic site", { exact: true }),
  ).toHaveValue("");
  await page.getByLabel("Unit cells", { exact: true }).uncheck();
  await expect(
    page.getByLabel("Unit cells", { exact: true }),
  ).not.toBeChecked();
});

test("camera button, pointer, keyboard, zoom, pan, reset and expanded view work", async ({
  page,
}) => {
  await ready(page);
  const initial = await canvas(page).getAttribute("data-camera");
  await page.getByRole("button", { name: "Rotate left", exact: true }).click();
  await expect(canvas(page)).not.toHaveAttribute("data-camera", initial!);
  await page.getByRole("button", { name: "Reset camera", exact: true }).click();
  await expect(canvas(page)).toHaveAttribute("data-camera", initial!);
  await canvas(page).focus();
  await page.keyboard.press("ArrowUp");
  await expect(canvas(page)).not.toHaveAttribute("data-camera", initial!);
  await page.keyboard.press("Home");
  await expect(canvas(page)).toHaveAttribute("data-camera", initial!);
  await page.getByRole("button", { name: "Zoom in", exact: true }).click();
  await expect(canvas(page)).not.toHaveAttribute("data-camera", initial!);
  await page.getByRole("button", { name: "Pan right", exact: true }).click();
  await page.getByRole("button", { name: "Reset camera", exact: true }).click();
  await expect(canvas(page)).toHaveAttribute("data-camera", initial!);
  const box = (await canvas(page).boundingBox())!;
  await page.mouse.move(box.x + box.width * 0.4, box.y + box.height * 0.5);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * 0.6, box.y + box.height * 0.6, {
    steps: 8,
  });
  await page.mouse.up();
  await expect(canvas(page)).not.toHaveAttribute("data-camera", initial!);
  await page.getByRole("button", { name: "Expand crystal view" }).click();
  await expect(
    page.getByRole("button", { name: "Collapse crystal view" }),
  ).toHaveAttribute("aria-expanded", "true");
  await page.keyboard.press("Escape");
  await expect(
    page.getByRole("button", { name: "Expand crystal view" }),
  ).toHaveAttribute("aria-expanded", "false");
});

test("switching verified polymorphs never changes the composition prediction", async ({
  page,
}) => {
  await ready(page);
  await page
    .getByLabel("Review composition", { exact: true })
    .selectOption("TiO2");
  await expect(
    page.getByRole("heading", { name: "Rutile", exact: true }),
  ).toBeVisible();
  const prediction = await page
    .getByRole("complementary", { name: "Synthetic composition prediction" })
    .innerText();
  await page.getByRole("button", { name: "Anatase COD 5000223" }).click();
  await expect(
    page.getByRole("heading", { name: "Anatase", exact: true }),
  ).toBeVisible();
  await expect(canvas(page)).toHaveAttribute("data-sites", "96");
  expect(
    await page
      .getByRole("complementary", { name: "Synthetic composition prediction" })
      .innerText(),
  ).toBe(prediction);
  await page.getByText("Structural source & experimental details").click();
  await expect(page.getByText(/Measured at 573.15 K/)).toBeVisible();
  await page.screenshot({
    path: path.join(captures, "anatase-desktop.png"),
    fullPage: true,
  });
});

test("both appearances and accents preserve the camera and scientific boundaries", async ({
  page,
}) => {
  await ready(page);
  await page.getByRole("button", { name: "Rotate right", exact: true }).click();
  const view = await canvas(page).getAttribute("data-camera");
  await page.getByRole("button", { name: "Personalise", exact: true }).click();
  for (const theme of ["Dark", "Light"]) {
    await page.getByRole("button", { name: `${theme} appearance` }).click();
    await expect(page.locator("html")).toHaveAttribute(
      "data-theme",
      theme.toLowerCase(),
    );
    await expect(canvas(page)).toHaveAttribute("data-camera", view!);
  }
  await page.getByRole("button", { name: "Purple", exact: true }).click();
  await expect(page.locator("html")).toHaveAttribute("data-accent", "violet");
  await expect(canvas(page)).toHaveAttribute("data-camera", view!);
  await page.getByRole("button", { name: "Blue", exact: true }).click();
  await page.getByRole("button", { name: "Personalise", exact: true }).click();
  await page.screenshot({
    path: path.join(captures, "zno-light-desktop.png"),
    fullPage: true,
  });
});

test("missing, invalid and failed structural states do not fabricate replacements", async ({
  page,
}) => {
  await ready(page);
  await page.getByText("Design review states", { exact: true }).click();
  await page
    .getByLabel("Structural state study", { exact: true })
    .selectOption("invalid");
  await expect(page.getByRole("alert")).toContainText("lattice is degenerate");
  await expect(canvas(page)).toHaveCount(0);
  await page
    .getByLabel("Structural state study", { exact: true })
    .selectOption("load-failure");
  await expect(page.getByRole("alert")).toContainText("No alternative crystal");
  await page.getByRole("button", { name: "Retry structural record" }).click();
  await expect(canvas(page)).toHaveCount(1);
  await page
    .getByLabel("Review composition", { exact: true })
    .selectOption("CdSe");
  await expect(page.getByRole("status")).toContainText(
    "No independently verified structure",
  );
  await expect(canvas(page)).toHaveCount(0);
  await expect(page.getByTestId("prediction-point")).toBeVisible();
  await page.screenshot({
    path: path.join(captures, "unavailable-structure.png"),
    fullPage: true,
  });
});

test("WebGL absence and context loss leave metadata and prediction accessible", async ({
  page,
}) => {
  await page.addInitScript(() => {
    const original = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (
      this: HTMLCanvasElement,
      ...args: Parameters<typeof original>
    ) {
      if (String(args[0]).startsWith("webgl")) return null;
      return original.apply(this, args);
    } as typeof original;
  });
  await page.goto("/crystal-preview.html");
  await expect(page.getByRole("alert")).toContainText("WebGL is unavailable");
  await expect(page.getByTestId("prediction-point")).toBeVisible();
  await expect(
    page.getByText("Structural source & experimental details"),
  ).toBeVisible();
});

test("runtime WebGL context loss has a retryable fallback", async ({
  page,
}) => {
  await ready(page);
  await canvas(page).evaluate((c) =>
    c.dispatchEvent(new Event("webglcontextlost", { cancelable: true })),
  );
  await expect(page.getByRole("alert")).toContainText("renderer stopped");
  await page
    .getByRole("button", { name: "Retry 3D view", exact: true })
    .click();
  await expect(canvas(page)).toHaveAttribute("data-renderer", "ready");
});

test("auto-rotation is opt-in, stops, and respects dynamic reduced-motion preferences", async ({
  page,
}) => {
  await ready(page);
  const initial = await canvas(page).getAttribute("data-camera");
  await page.waitForTimeout(150);
  await expect(canvas(page)).toHaveAttribute("data-camera", initial!);
  await page
    .getByRole("button", { name: "Auto-rotation", exact: true })
    .click();
  await expect(canvas(page)).not.toHaveAttribute("data-camera", initial!);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect(
    page.getByRole("button", { name: "Auto-rotation", exact: true }),
  ).toBeDisabled();
  const stopped = await canvas(page).getAttribute("data-camera");
  await page.waitForTimeout(200);
  await expect(canvas(page)).toHaveAttribute("data-camera", stopped!);
  await page.getByRole("button", { name: "Rotate left", exact: true }).click();
  await expect(canvas(page)).not.toHaveAttribute("data-camera", stopped!);
});

test("mobile and narrow layouts reflow; touch rotation and resize remain usable", async ({
  browser,
}) => {
  const context = await browser.newContext({
    viewport: { width: 390, height: 844 },
    isMobile: true,
    hasTouch: true,
    deviceScaleFactor: 1,
  });
  const page = await context.newPage();
  await ready(page);
  for (const width of [390, 320]) {
    await page.setViewportSize({ width, height: 844 });
    await expect
      .poll(() =>
        page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
      )
      .toBe(true);
    await expect(canvas(page)).toHaveAttribute("data-renderer", "ready");
  }
  await page.screenshot({
    path: path.join(captures, "zno-mobile-320.png"),
    fullPage: true,
  });
  await canvas(page).scrollIntoViewIfNeeded();
  const start = await canvas(page).getAttribute("data-camera");
  const box = (await canvas(page).boundingBox())!;
  const client = await context.newCDPSession(page);
  await client.send("Input.dispatchTouchEvent", {
    type: "touchStart",
    touchPoints: [{ x: box.x + box.width * 0.4, y: box.y + box.height * 0.5 }],
  });
  await client.send("Input.dispatchTouchEvent", {
    type: "touchMove",
    touchPoints: [{ x: box.x + box.width * 0.7, y: box.y + box.height * 0.6 }],
  });
  await client.send("Input.dispatchTouchEvent", {
    type: "touchEnd",
    touchPoints: [],
  });
  await expect(canvas(page)).not.toHaveAttribute("data-camera", start!);
  await context.close();
});
