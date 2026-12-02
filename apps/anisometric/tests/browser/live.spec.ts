import { test, expect } from "@playwright/test";

test("default mode uses genuine single predictions and conditional Tc; editing clears old values", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Request local material prediction" }),
  ).toBeEnabled();
  await expect(page.locator(".landing-disclosure")).toContainText(
    "LIVE LOCAL SCIENTIFIC MODE",
  );
  const input = page.getByRole("textbox", { name: "Chemical formula" });
  await input.fill("ZnO");
  const prediction = page.waitForResponse(
    (response) =>
      response.url().endsWith("/v1/predictions") && response.status() === 200,
  );
  await input.press("Enter");
  const result = await (await prediction).json();
  expect(result.mode).toBe("live");
  await expect(page.locator(".hero-number")).toHaveText(
    `${result.results[0].point.base.toFixed(2)}eV`,
  );
  await expect(page.locator(".analysis")).toContainText(
    result.provenance.serving_manifest_sha256,
  );
  await expect(page.locator(".analysis")).not.toContainText(
    /fixture|illustrative/i,
  );
  await page.getByRole("textbox", { name: "Chemical formula" }).fill("ZnO0");
  await expect(page.locator(".hero-number")).toHaveCount(0);
  await page.getByRole("textbox", { name: "Chemical formula" }).press("Enter");
  await expect(page.locator(".analysis")).toHaveCount(0);
  await expect(page.locator(".notice")).toContainText(/formula|stoichiometr/i);
  await page
    .locator("#workspace-property")
    .selectOption("critical_temperature_K");
  await page.getByRole("textbox", { name: "Chemical formula" }).fill("MgB2");
  await page.getByRole("textbox", { name: "Chemical formula" }).press("Enter");
  await expect(page.locator(".hero-number")).toContainText("K");
  await expect(page.locator(".analysis")).toContainText(
    "cannot determine whether this composition is superconducting",
  );
  await expect(page.locator(".analysis")).toContainText(
    "No calibrated Tc intervals exist",
  );
  expect(errors).toEqual([]);
});

test("unavailable registry is visible and never activates synthetic mode", async ({
  page,
}) => {
  await page.route("**/v1/properties", (route) => route.abort());
  await page.goto("/");
  await expect(page.getByRole("alert")).toContainText("transport_unavailable");
  await expect(
    page.getByRole("button", { name: "Request local material prediction" }),
  ).toBeDisabled();
  await expect(page.locator(".hero-number")).toHaveCount(0);
  await expect(page.locator(".landing-disclosure")).toContainText(
    "LIVE LOCAL SCIENTIFIC MODE",
  );
});

test("genuine mixed CSV batch preserves IDs, duplicate identities, errors and safe shortlist exports", async ({
  page,
}) => {
  await page.goto("/#discover");
  await expect(
    page.getByRole("button", { name: "Predict candidate pool" }),
  ).toBeEnabled();
  await page.getByLabel("Candidate input format").selectOption("csv");
  await page
    .getByLabel("Candidate formulas or CSV")
    .fill('formula,user_id\nZnO,"=a,b"\nZn2O2,alias\nFe2O3,new\nZnO0,bad');
  await page.getByRole("button", { name: "Predict candidate pool" }).click();
  await expect(page.getByRole("table")).toBeVisible();
  await expect(page.locator("tbody tr")).toHaveCount(4);
  await expect(page.locator("tbody tr").first()).toContainText("=a,b");
  await expect(page.locator("tbody tr").nth(1)).toContainText("alias");
  await expect(page.locator("tbody tr").last()).toContainText(
    /formula|stoichiometr/i,
  );
  await expect(page.locator(".discovery-overview")).toContainText("3 / 1 / 1");
  await page.getByRole("button", { name: "Inspect candidate row 2" }).click();
  await expect(page.locator(".candidate-detail h2")).toHaveText("Fe2O3");
  await page
    .locator("tbody tr")
    .first()
    .getByRole("button", { name: "Add to shortlist", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Experimental shortlist, 1 compositions" })
    .click();
  await expect(page.getByRole("table")).toContainText("ZnO");
  const event = page.waitForEvent("download");
  await page
    .getByRole("button", { name: "Export band-gap shortlist CSV" })
    .click();
  const file = await event;
  const fs = await import("node:fs/promises");
  const csv = await fs.readFile((await file.path())!, "utf8");
  expect(csv).toContain("'=a,b");
  expect(csv).toContain("serving_manifest_sha256");
  expect(csv).not.toContain("SYNTHETIC");
  await page.getByRole("button", { name: "Discover", exact: true }).click();
  await expect(page.locator("tbody tr")).toHaveCount(4);
  await page.getByLabel("Candidate formulas or CSV").fill('formula\n"ZnO');
  await expect(page.getByRole("table")).toHaveCount(0);
  await page.getByRole("button", { name: "Predict candidate pool" }).click();
  await expect(page.getByRole("alert")).toContainText("csv_parse");
});
