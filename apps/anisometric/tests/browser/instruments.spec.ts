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
  await page.locator(".dial button").last().click();
  await expect(page.locator(".dial small[aria-live]")).toContainText(
    "Group 12",
  );
  expect(await page.locator(".hero-number").textContent()).toBe(score);
  expect(requests).toBe(0);
});
