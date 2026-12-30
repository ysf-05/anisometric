import { test, expect } from "@playwright/test";

const bandGap = "experimental_bandgap_eV";
const temperature = "critical_temperature_K";
const identity = (original_formula: string, row_index = 0) => ({
  original_formula,
  row_index,
  user_id: String(row_index),
  canonical_id: original_formula,
  warnings: [],
});
const packet = {
  schema_version: "2.0.0",
  mode: "live",
  units: "eV",
  summary: { input_rows: 1, valid_rows: 1 },
  provenance: {},
};
const estimate = (base: number, known_training = false) => ({
  point: { base },
  identity_status: { known_training, previously_evaluated: false },
});

test.beforeEach(async ({ page }) => {
  // Adjacent demonstrations can enter the viewport during scroll or resize.
  await page.route("**/v1/**", (route) => route.abort());
  await page.route("**/v1/properties", (route) =>
    route.fulfill({
      json: {
        ...packet,
        properties: [bandGap, temperature].map((property_id) => ({
          property_id,
          model_version: "test",
          capabilities: ["base"],
        })),
      },
    }),
  );
  await page.goto("/#rx-laboratory");
  await expect(page.locator("#lab-input")).toBeVisible();
});

test("mobile references, explicit overrides, restoration and failed reruns", async ({
  page,
}) => {
  await page.setViewportSize({ width: 375, height: 812 });
  const lab = page.locator(".prediction-lab");
  const input = lab.locator("textarea");
  const run = lab.getByRole("button", { name: "Run live prediction" });
  let fail = false;
  await page.route("**/v1/predictions", (route) => {
    if (fail)
      return route.fulfill({
        status: 503,
        json: { error: { code: "service_failure" } },
      });
    const { property_id, candidates } = route.request().postDataJSON();
    return route.fulfill({
      json: {
        ...packet,
        property_id,
        results: candidates.map(
          ({ formula }: { formula: string }, i: number) => ({
            ...identity(formula, i),
            ...estimate(1),
          }),
        ),
      },
    });
  });
  await input.fill("GaAs, 1.424\nSi, 0\nTiO2");
  await run.click();
  await expect(lab.getByText("Your measurement")).toHaveCount(2);
  await expect(lab.getByText("No reference supplied")).toBeVisible();
  await expect(lab.locator("[data-label='Absolute error']").nth(1)).toHaveText(
    "1.00 eV",
  );
  await expect(lab.locator(".lab-table tbody tr").first()).toHaveCSS(
    "display",
    "block",
  );
  await input.fill("TiO2");
  await run.click();
  await expect(lab.getByText(/Estimates only/)).toBeVisible();
  await expect(lab.locator("[data-label='Reference']")).toHaveCount(0);
  await lab.getByText("Restore examples").click();
  await run.click();
  await expect(lab.locator(".lab-table a")).toHaveCount(6);
  fail = true;
  await run.click();
  await expect(lab.getByRole("alert")).toContainText("service_failure");
  await expect(lab.locator(".lab-results")).toHaveCount(0);
});

test("model comparisons share a population, excluding either training set", async ({
  page,
}) => {
  const lab = page.locator(".prediction-lab");
  let corrupt = false;
  const identified = (r: object, i: number) => ({
    ...identity(["Si", "GaAs", "ZnO", "CdTe"][i], i),
    ...r,
  });
  await page.route("**/v1/research/version-comparison", (route) =>
    route.fulfill({
      json: {
        ...packet,
        property_id: bandGap,
        version1_status: "available",
        version2: {
          property_id: bandGap,
          results: [estimate(1), estimate(3), estimate(8), estimate(9)].map(
            identified,
          ),
        },
        version1: {
          property_id: bandGap,
          results: [
            { ...estimate(2), ...(corrupt ? { user_id: "1" } : {}) },
            estimate(4),
            estimate(6, true),
            { point: null },
          ].map(identified),
        },
      },
    }),
  );
  await lab.getByText(/Compare with baseline/).click();
  await lab.locator("textarea").fill("Si,1\nGaAs,1\nZnO,1\nCdTe,1");
  await lab.getByText("Run live prediction").click();
  const values = lab.locator(".lab-metrics dd");
  await expect(values.nth(0)).toHaveText("2");
  await expect(values.nth(1)).toHaveText("1.00 eV");
  await expect(values.nth(2)).toHaveText("2.00 eV");
  await lab.getByRole("checkbox").check();
  await expect(values.nth(0)).toHaveText("3");
  corrupt = true;
  await lab.getByText("Run live prediction").click();
  await expect(lab.getByRole("alert")).toContainText("unmatched_rows");
  await expect(lab.locator(".lab-results")).toHaveCount(0);
});

test("switching properties preserves drafts but discards late results", async ({
  page,
}) => {
  const lab = page.locator(".prediction-lab");
  const input = lab.locator("textarea");
  let release!: () => void;
  const pending = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/v1/predictions", async (route) => {
    const { property_id } = route.request().postDataJSON();
    if (property_id === bandGap) await pending;
    await route.fulfill({
      json: {
        ...packet,
        property_id,
        results: [
          {
            ...identity(property_id === temperature ? "MgB2" : "Si"),
            ...estimate(property_id === temperature ? 37 : 1),
          },
        ],
      },
    });
  });
  await input.fill("Si, 1.1");
  const dispatched = page.waitForRequest(
    (r) => r.method() === "POST" && r.url().endsWith("/v1/predictions"),
  );
  await lab.getByText("Run live prediction").click();
  await dispatched;
  await lab.getByRole("button", { name: "Critical temperature" }).click();
  await input.fill("MgB2");
  await lab.getByText("Run live prediction").click();
  release();
  await expect(lab.locator(".lab-value")).toHaveText("37.0 K");
  await lab.getByRole("button", { name: "Band gap" }).click();
  await expect(input).toHaveValue("Si, 1.1");
  await expect(lab.locator(".lab-results")).toHaveCount(0);
});

test("changing mode discards an in-flight example and a single reference has no MAE", async ({
  page,
}) => {
  const lab = page.locator(".prediction-lab");
  let release!: () => void;
  const pending = new Promise<void>((r) => (release = r));
  await page.route("**/v1/predictions", async (route) => {
    await pending;
    await route.fulfill({
      json: {
        ...packet,
        property_id: bandGap,
        results: [{ ...identity("Si"), ...estimate(7) }],
      },
    });
  });
  const request = page.waitForRequest((r) =>
    r.url().endsWith("/v1/predictions"),
  );
  await lab.locator("textarea").fill("Si,1");
  await lab.getByText("Run live prediction").click();
  await request;
  await lab.getByText(/Compare with baseline/).click();
  const response = page.waitForResponse((r) =>
    r.url().endsWith("/v1/predictions"),
  );
  release();
  await response;
  await expect(lab.locator(".lab-results")).toHaveCount(0);
  await lab.getByText(/Evaluate a set/).click();
  await lab.getByText("Run live prediction").click();
  await expect(lab.locator("[data-label='Absolute error']")).toHaveText(
    "6.00 eV",
  );
  await expect(lab.getByText("MAE", { exact: true })).toHaveCount(0);
});
