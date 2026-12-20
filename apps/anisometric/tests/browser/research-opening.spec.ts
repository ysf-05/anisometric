import { test, expect } from "@playwright/test";

test("research overview links both studies, the tour, papers and the live laboratory", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("button", { name: "Research", exact: true }).click();
  const opening = page.locator(".research-opening");
  const chart = opening.locator(".opening-chart");
  await expect(chart).toContainText("0.368 eV");
  await expect(page.locator(".study-lab")).toBeVisible();
  await expect(opening.locator(".review-files a")).toHaveCount(3);
  for (const a of await opening.locator(".review-files a").all()) {
    const response = await page.request.get((await a.getAttribute("href"))!);
    expect((await response.body()).subarray(0, 5).toString()).toBe("%PDF-");
  }
  await opening.getByText("Critical temperature", { exact: true }).click();
  await expect(chart).toContainText("10.76 K");
  await opening.getByText("Inspect the evidence").click();
  await expect(page.locator("#rx-properties-title")).toBeFocused();
  await page.goBack();
  await expect(chart).toContainText("10.76 K");
  await opening.getByText("Take a tour").click();
  await expect(page.locator("#rx-problem-title")).toBeFocused();
  await expect(page.locator(".explorer-drop")).toBeVisible();
  const nav = page.locator(".study-nav");
  await nav.getByText("Next").click();
  await expect(page.locator("#rx-representation-title")).toBeFocused();
  await nav.getByText("Exit tour").click();
  await nav.getByText("Prediction lab").click();
  await expect(page.locator("#rx-laboratory-title")).toBeFocused();
  await expect(page.locator("#lab-input")).toBeVisible();
  await nav.locator("select").selectOption("research");
  await expect(opening.locator("h1")).toBeFocused();
});
test("research remains readable at phone width with the service offline", async ({
  page,
}) => {
  await page.route("**/v1/**", (route) => route.abort());
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 320, height: 840 });
  await page.goto("/#research");
  await expect(page.locator(".study-nav")).toContainText("Precomputed results");
  await expect(page.locator(".opening-chart")).toContainText("0.460 eV");
  await page.getByText("Take a tour", { exact: true }).click();
  await expect(page.locator("#rx-problem-title")).toBeFocused();
  await expect(page.locator(".mini-table button")).toHaveCount(118);
  await expect(page.locator(".explorer-drop")).toHaveCount(0);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  expect(
    await page
      .locator(".study-nav")
      .evaluate((el) => el.scrollWidth <= el.clientWidth),
  ).toBe(true);
});
