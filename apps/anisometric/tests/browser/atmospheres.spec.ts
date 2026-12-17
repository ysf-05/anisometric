import { expect, test } from "@playwright/test";

// These studies only exist on the Vite development server.
test.beforeEach(async ({ page, baseURL }) => {
  test.skip(baseURL?.endsWith(":4173") === true, "Development preview only");
  await page.addInitScript(() =>
    localStorage.setItem("anisometric.structuresOffline", "1"),
  );
});

test("switching studies preserves the exact scored row and does not issue another prediction", async ({
  page,
}) => {
  let calls = 0;
  page.on("request", (request) => {
    if (request.url().endsWith("/predictions")) calls++;
  });
  await page.goto("/?studio=optical&sample=pool#discover");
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
  for (const name of [
    "Mineral Dawn",
    "Crystalline Atmospheres",
    "Optical Depth",
  ]) {
    const button = page.getByRole("button", { name, exact: true });
    await button.click();
    await expect(button).toHaveAttribute("aria-pressed", "true");
    await expect(lens).toHaveText(chosen);
  }
  await lens.getByRole("button", { name: "Investigate" }).click();
  await expect(page.locator(".material-head h1")).toHaveText(formula);
  await page.getByRole("button", { name: "Discover", exact: true }).click();
  await expect(lens).toHaveText(chosen);
  expect(calls).toEqual(1);
  await page.getByLabel("Candidate formulas or CSV").fill("ZnO0");
  await expect(lens).toHaveCount(0);
});

test("the bundled specimen survives a direction change, rotation and a narrow viewport", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?studio=crystal&sample=zno#analysis");
  const canvas = page.locator(".crystal-stage canvas");
  await expect(canvas).toHaveAttribute("data-sites", "32");
  await expect(
    page.getByRole("button", { name: "Auto-rotation" }),
  ).toBeDisabled();
  const before = await canvas.getAttribute("data-camera");
  await page.getByRole("button", { name: "Rotate left" }).click();
  await expect(canvas).not.toHaveAttribute("data-camera", before!);
  const estimate = await page.locator(".hero-number").innerText();
  await page.getByRole("button", { name: "Mineral Dawn" }).press("Enter");
  await expect(page.locator(".app")).toHaveAttribute("data-look", "dawn");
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
  await page.goto("/?studio=dawn#discover");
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
    "Input row 2",
  );
  await expect(page.locator(".candidate-detail")).toContainText("user second");
});
