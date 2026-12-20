/** Real frozen scientific API; private reference examples stay runtime-local. */
import { test, expect, type Page } from "@playwright/test";
import { execFileSync } from "node:child_process";
import fs from "node:fs/promises";
import path from "node:path";
const root = path.resolve("../..");
let inputs: { fitting: string; evaluated: string };
test.beforeAll(() => {
  inputs = JSON.parse(
    execFileSync(
      path.join(root, ".venv/bin/python"),
      ["tests/eligibility_browser_inputs.py"],
      {
        cwd: root,
        env: {
          ...process.env,
          PYTHONPATH: ["src", "secondary", "inference"]
            .map((p) => path.join(root, p))
            .join(path.delimiter),
          DYLD_FALLBACK_LIBRARY_PATH: path.join(
            root,
            ".cache/openmp/libomp/23.1.6/lib",
          ),
        },
        encoding: "utf8",
      },
    ),
  );
});
async function start(page: Page, onlyKnown = false) {
  await page.goto("/#discover");
  await expect(
    page.getByRole("button", { name: "Predict candidate pool", exact: true }),
  ).toBeEnabled();
  await page.getByLabel("Candidate input format").selectOption("csv");
  await page
    .getByLabel("Candidate formulas or CSV")
    .fill(
      `formula,user_id\n${inputs.fitting},fitting\n${inputs.evaluated},evaluated${onlyKnown ? "" : "\nNaGa3O7,query\nNa2Ga6O14,alias\nZnO0,bad"}`,
    );
}
async function predict(page: Page) {
  const pending = page.waitForResponse(
    (r) => r.url().endsWith("/v1/discovery/eligibility") && r.status() === 200,
  );
  await page
    .getByRole("button", { name: "Predict candidate pool", exact: true })
    .click();
  const report = await (await pending).json();
  await expect(page.locator(".discovery-overview")).toBeVisible();
  return report;
}
test("historical Version 1 evidence stays labelled and current predictions carry Version 2 interval context", async ({
  page,
}) => {
  await page.goto("/#research");
  await page.getByText("Earlier study: band-gap screening results").click();
  const evidence = page.getByRole("region", {
    name: "Historical operational band-gap performance",
  });
  await expect(evidence).toContainText("0.4757 eV");
  await expect(evidence).toContainText("0.7155 eV, R² 0.1886");
  await expect(evidence).toContainText("0.7075 eV");
  await expect(evidence).toContainText("83.96% / n=318");
  await expect(evidence).toContainText("2.6483 eV");
  await expect(page.locator(".rx-archive")).toContainText(
    "A different model and evaluation split",
  );
  await page.getByRole("button", { name: "Investigate", exact: true }).click();
  await expect(
    page.getByRole("button", { name: "Investigate formula" }),
  ).toBeEnabled();
  await page
    .getByRole("combobox", { name: "Chemical formula" })
    .fill("NaGa3O7");
  await page.getByRole("combobox", { name: "Chemical formula" }).press("Enter");
  await expect(page.locator(".hero-number")).toBeVisible();
  // Version 1 historical interval strata are not attached to Version 2 predictions.
  await expect(page.locator(".interval-history")).toHaveCount(0);
  await page.getByText("How reliable is this prediction?").click();
  await expect(page.locator(".version-evidence")).toContainText(
    "Independent accuracy of the serving model remains unknown",
  );
  await expect(page.locator(".identity-chip")).toHaveCount(0);
  await page.getByText("Data sources and limitations", { exact: true }).click();
  await expect(page.locator(".input-provenance")).toContainText(
    "Not in the reference data",
  );
  await page.getByRole("button", { name: "About benchmark status" }).click();
  await expect(page.locator(".input-provenance [role=note]")).toContainText(
    "may already be known",
  );
});
test("default discovery excludes actual fitting/evaluated identities before one complete ranked population", async ({
  page,
}) => {
  await start(page);
  const report = await predict(page);
  expect(report.mode).toBe("discovery");
  expect(report.rows.map((r: any) => r.category)).toEqual([
    "fitting",
    "evaluated",
    "not_identified",
    "not_identified",
    "invalid",
  ]);
  expect(report.summary.eligible_rows).toBe(2);
  expect(report.summary.eligible_compositions).toBe(1);
  await expect(page.locator(".eligibility-review")).toContainText(
    "1 eligible unique compositions",
  );
  await expect(page.locator(".discovery-overview")).toContainText("5");
  const pending = page.waitForResponse(
    (r) => r.url().endsWith("/v1/discovery/comparisons") && r.status() === 200,
  );
  await page
    .getByRole("button", { name: "Compare supported strategies" })
    .click();
  const value = await (await pending).json();
  expect(value.eligibility.review_sha256).toBe(report.review_sha256);
  expect(
    new Set(value.comparison.rankings.map((r: any) => r.candidate_pool_sha256))
      .size,
  ).toBe(1);
  for (const rank of value.comparison.rankings) {
    expect(rank.input_summary.input_rows).toBe(2);
    expect(rank.candidate_compositions).toBe(1);
    expect(rank.rankings.every((r: any) => r.user_id === "query")).toBe(true);
  }
  const download = page.waitForEvent("download");
  await page
    .getByRole("button", { name: "Export ranking eligibility JSON" })
    .click();
  const manifest = JSON.parse(
    await fs.readFile((await (await download).path())!, "utf8"),
  );
  expect(
    manifest.eligible_input_mapping.map((r: any) => r.original_row_index),
  ).toEqual([2, 3]);
});
test("unrestricted research is explicit and preserves original full-pool comparison behaviour", async ({
  page,
}) => {
  await start(page);
  await predict(page);
  await page.getByLabel("Ranking population mode").selectOption("research");
  await expect(page.locator(".eligibility-review")).toContainText(
    "Mode: research",
  );
  const pending = page.waitForResponse(
    (r) => r.url().endsWith("/v1/comparisons") && r.status() === 200,
  );
  await page
    .getByRole("button", { name: "Compare supported strategies" })
    .click();
  const value = await (await pending).json();
  for (const rank of value.rankings) {
    expect(rank.input_summary.input_rows).toBe(5);
    expect(rank.candidate_compositions).toBe(3);
  }
  await expect(page.locator(".eligibility-review")).toContainText(
    "Invalid rows stay listed",
  );
  await page.getByLabel("Ranking population mode").selectOption("discovery");
  await expect(page.locator(".strategy-comparison")).toHaveCount(0);
  await expect(page.locator(".eligibility-review")).toContainText(
    "Mode: discovery",
  );
});
test("empty discovery eligibility blocks ranking without replacing successful known-compound predictions", async ({
  page,
}) => {
  await start(page, true);
  const report = await predict(page);
  expect(report.summary.eligible_compositions).toBe(0);
  await expect(
    page.getByRole("button", { name: "Compare supported strategies" }),
  ).toBeDisabled();
  await expect(page.locator(".eligibility-review")).toContainText(
    "No eligible compositions remain",
  );
  await expect(page.locator(".candidate-detail")).toBeVisible();
  await page
    .getByRole("button", { name: "Inspect material", exact: true })
    .click();
  await expect(page.locator(".identity-chip")).toContainText(
    "In the training data",
  );
  await expect(page.locator(".technical-grid")).toContainText(
    "Reference membershipIn the training data",
  );
});
test("late identity review cannot restore an edited original population", async ({
  page,
}) => {
  await start(page);
  let arrived!: () => void, release!: () => void;
  const ready = new Promise<void>((r) => (arrived = r)),
    wait = new Promise<void>((r) => (release = r));
  await page.route(
    "**/v1/discovery/eligibility",
    async (route) => {
      const response = await route.fetch();
      arrived();
      await wait;
      try {
        await route.fulfill({ response });
      } catch {
        /* edited original pool */
      }
    },
    { times: 1 },
  );
  await page
    .getByRole("button", { name: "Predict candidate pool", exact: true })
    .click();
  await ready;
  await page
    .getByLabel("Candidate formulas or CSV")
    .fill("formula,user_id\nNaGa3O7,new");
  release();
  await expect(page.locator(".candidate-detail")).toHaveCount(0);
  const report = await predict(page);
  expect(report.summary.input_rows).toBe(1);
  expect(report.rows[0].user_id).toBe("new");
});
test("identity service failure preserves successful predictions and never enables unreviewed ranking", async ({
  page,
}) => {
  await start(page);
  await page.route("**/v1/discovery/eligibility", (route) =>
    route.fulfill({
      status: 503,
      contentType: "application/json",
      body: JSON.stringify({
        schema_version: "1.0.0",
        error: {
          code: "service_unavailable",
          message: "Controlled identity-review failure.",
        },
      }),
    }),
  );
  await page
    .getByRole("button", { name: "Predict candidate pool", exact: true })
    .click();
  await expect(page.locator(".candidate-detail")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Compare supported strategies" }),
  ).toBeDisabled();
  await expect(page.locator(".discovery")).toContainText("service_unavailable");
  await expect(page.locator(".mode-indicator")).toContainText("Live");
});
test("unsupported chemical heuristics yield explicit rejections while accepted suggestions remain exploratory", async ({
  page,
}) => {
  await page.goto("/#discover");
  await page.locator("details.source-finder").waitFor({ state: "attached" });
  await page.evaluate(() =>
    document
      .querySelectorAll("details.source-finder")
      .forEach((d) => ((d as HTMLDetailsElement).open = true)),
  );
  await page
    .getByLabel("Candidate source", { exact: true })
    .selectOption("generate");
  await page.getByLabel("Suggestion seed formula").fill("ClO3");
  await page.getByLabel("Replace seed element").fill("Cl");
  await page.getByLabel("Suggestion replacement elements").fill("F");
  await page.locator("details.source-finder").waitFor({ state: "attached" });
  await page.evaluate(() =>
    document
      .querySelectorAll("details.source-finder")
      .forEach((d) => ((d as HTMLDetailsElement).open = true)),
  );
  await page
    .getByRole("button", { name: "Prepare candidate population", exact: true })
    .click();
  await expect(page.locator(".prepared-population")).toContainText(
    "electronegativity_order_reversal",
  );
  await expect(
    page.getByRole("button", { name: "Predict candidate pool", exact: true }),
  ).toBeDisabled();
  await page.getByLabel("Suggestion seed formula").fill("GaAs");
  await page.getByLabel("Replace seed element").fill("Ga");
  await page.getByLabel("Suggestion replacement elements").fill("Al");
  await page.locator("details.source-finder").waitFor({ state: "attached" });
  await page.evaluate(() =>
    document
      .querySelectorAll("details.source-finder")
      .forEach((d) => ((d as HTMLDetailsElement).open = true)),
  );
  await page
    .getByRole("button", { name: "Prepare candidate population", exact: true })
    .click();
  await page
    .locator(".prepared-population .candidate-provenance summary")
    .click();
  await expect(page.locator(".prepared-population")).toContainText(
    "Shared tabulated states",
  );
  await expect(page.locator(".prepared-population")).toContainText(
    "Charge balance and stability remain unverified",
  );
});
test("review summaries and eligibility controls remain readable on 320px mobile", async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 844 });
  await start(page);
  await predict(page);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  ).toBe(true);
  await page.getByLabel("Ranking population mode").scrollIntoViewIfNeeded();
  const dir = path.resolve(process.env.ANISOMETRIC_RESULTS_DIR!, "review1");
  await fs.mkdir(dir, { recursive: true });
  await page.screenshot({
    path: path.join(dir, "eligibility-320-viewport.png"),
    animations: "disabled",
  });
});
