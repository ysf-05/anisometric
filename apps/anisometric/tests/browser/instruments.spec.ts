import { test, expect } from "@playwright/test";

test("the target plot preserves aliases and links to an exact row", async ({
  page,
}) => {
  await page.goto("/#discover");
  await page.getByLabel("Candidate input format").selectOption("csv");
  await page
    .getByLabel("Candidate formulas or CSV")
    .fill("formula,user_id\nGaAs,first\nGa2As2,second\nZnO,third\nZnO0,bad");
  await page.getByRole("button", { name: "Predict candidate pool" }).click();
  const marks = page.locator(".pool-scroll button");
  await expect(marks).toHaveCount(3);
  await marks.nth(1).focus();
  await page.keyboard.press("Enter");
  await expect(page.locator(".candidate-detail")).toBeFocused();
  await expect(page.locator(".candidate-detail")).toContainText("user second");
  await expect(page.locator(".candidate-list tr.active")).toHaveCount(1);
  await page.getByRole("button", { name: "Explore candidate pool" }).click();
  await page.getByRole("button", { name: "Filter by Zn, 1 rows" }).click();
  await expect(page.getByLabel("Element display filter")).toHaveValue("Zn");
});

test("the composition inspector does not rescore a material", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "ZnO", exact: true }).click();
  await expect(page.locator(".hero-number")).toBeVisible();
  const score = await page.locator(".hero-number").textContent();
  let requests = 0;
  page.on("request", (r) => {
    if (r.url().endsWith("/predictions")) requests++;
  });
  await page.getByRole("button", { name: "Composition", exact: true }).click();
  await page
    .locator(".plate-elements button")
    .filter({ hasText: "Zn" })
    .click();
  await expect(page.locator(".plate-dial small")).toContainText("Group 12");
  expect(await page.locator(".hero-number").textContent()).toBe(score);
  expect(requests).toBe(0);
});

test("Research shows fractions before predictions and retries an unchanged formula", async ({
  page,
}) => {
  let release!: () => void;
  const wait = new Promise<void>((resolve) => {
    release = resolve;
  });
  let attempts = 0;
  await page.route("**/v1/research/representation", async (route) => {
    if (++attempts === 1)
      await route.fulfill({
        status: 503,
        json: {
          error: { code: "service_failure", message: "Temporary failure" },
        },
      });
    else await route.continue();
  });
  await page.route("**/v1/predictions", async (route) => {
    await wait;
    await route.continue();
  });
  await page.goto("/#rx-representation");
  const lab = page.locator(".representation-lab");
  await lab.scrollIntoViewIfNeeded();
  try {
    await expect(lab.getByRole("alert")).toBeVisible();
    await lab.getByRole("button", { name: "Represent", exact: true }).click();
    await expect(lab.locator(".stage-fractions em")).toHaveText([
      "50.0%",
      "50.0%",
    ]);
    await expect(lab.locator(".stage-predictions b")).toHaveCount(0);
    expect(attempts).toBe(2);
    for (const width of [1440, 390]) {
      await page.setViewportSize({ width, height: 900 });
      const stages = await lab
        .locator(".pipeline-stage")
        .evaluateAll((nodes) =>
          nodes.map((el) => el.getBoundingClientRect().top),
        );
      expect(stages).toHaveLength(4);
      expect(stages[0]).toBeLessThanOrEqual(stages[1]);
      expect(stages[1]).toBeLessThan(stages[2]);
      expect(stages[2]).toBeLessThan(stages[3]);
    }
  } finally {
    release();
  }
  await expect(lab.locator(".stage-predictions b")).toHaveCount(2);
});

test("Investigate property control keeps the caption clear of the arrow and highlights the entire segment", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "ZnO", exact: true }).click();
  await expect(page.locator(".hero-number")).toBeVisible();
  const select = page.locator("#workspace-property");
  for (const width of [1366, 390, 320]) {
    await page.setViewportSize({ width, height: 900 });
    for (const property of [
      "experimental_bandgap_eV",
      "critical_temperature_K",
    ]) {
      await select.selectOption(property);
      await select.focus();
      const field = page.locator(".compact-search .property-field");
      const metrics = await field.evaluate((el) => {
        const caption = el.querySelector(".property-caption")!;
        const range = document.createRange();
        range.selectNode(caption.firstChild!);
        const text = range.getBoundingClientRect(),
          arrow = caption.querySelector("svg")!.getBoundingClientRect();
        const box = el.getBoundingClientRect(),
          hit = el.querySelector("select")!.getBoundingClientRect();
        return [
          arrow.left - text.right,
          box.right - arrow.right,
          text.left - box.left,
          box.height - hit.height,
          box.width - hit.width,
        ];
      });
      expect(Math.min(...metrics.slice(0, 3))).toBeGreaterThan(6);
      expect(Math.max(...metrics.slice(3))).toBeLessThanOrEqual(2);
    }
  }
});
