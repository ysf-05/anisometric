import { test, expect } from "@playwright/test";

test("default mode uses genuine single predictions and conditional Tc; editing clears old values", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Investigate formula" }),
  ).toBeEnabled();
  await expect(page.locator(".landing-disclosure")).toContainText(
    "not experimental measurements",
  );
  const input = page.getByRole("combobox", { name: "Chemical formula" });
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
  await page.getByRole("combobox", { name: "Chemical formula" }).fill("ZnO0");
  await expect(page.locator(".hero-number")).toHaveCount(0);
  await page.getByRole("combobox", { name: "Chemical formula" }).press("Enter");
  await expect(page.locator(".analysis")).toHaveCount(0);
  await expect(page.locator(".notice")).toContainText(/formula|stoichiometr/i);
  await page
    .locator("#workspace-property")
    .selectOption("critical_temperature_K");
  await page.getByRole("combobox", { name: "Chemical formula" }).fill("MgB2");
  await page.getByRole("combobox", { name: "Chemical formula" }).press("Enter");
  await expect(page.locator(".hero-number")).toContainText("K");
  await expect(page.locator(".analysis")).toContainText(
    "It cannot tell whether this composition superconducts",
  );
  await expect(page.locator(".analysis")).toContainText("None for Tc");
  expect(errors).toEqual([]);
});

test("unavailable registry is visible and never activates synthetic mode", async ({
  page,
}) => {
  await page.route("**/v1/properties", (route) => route.abort());
  await page.goto("/");
  await expect(page.getByRole("alert")).toContainText("transport_unavailable");
  await expect(
    page.getByRole("button", { name: "Investigate formula" }),
  ).toBeDisabled();
  await expect(page.locator(".hero-number")).toHaveCount(0);
  await expect(page.locator(".landing-disclosure")).toContainText(
    "not experimental measurements",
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

test("live rankings compare the same complete validated pool and keep unsupported capabilities unavailable", async ({
  page,
}) => {
  await page.goto("/#discover");
  await expect(
    page.getByRole("button", { name: "Predict candidate pool" }),
  ).toBeEnabled();
  await page
    .getByLabel("Candidate formulas or CSV")
    .fill("ZnO\nZn2O2\nGaAs\nFe2O3\nZnO0");
  await page.getByRole("button", { name: "Predict candidate pool" }).click();
  await expect(page.locator(".discovery-overview")).toContainText("4 / 1 / 1");
  await page.getByLabel("Experimental budget", { exact: true }).fill("2");
  const event = page.waitForResponse(
    (response) =>
      response.url().endsWith("/v1/comparisons") && response.status() === 200,
  );
  await page.getByLabel("Ranking population mode").selectOption("research");
  await page
    .getByRole("button", { name: "Compare supported strategies" })
    .click();
  const result = await (await event).json();
  // Version 2 supports point-based ranking and the seeded random reference only.
  expect(result.rankings).toHaveLength(2);
  expect(
    result.rankings.map((r: { strategy: string }) => r.strategy).sort(),
  ).toEqual(["point", "random"]);
  expect(
    new Set(
      result.rankings.map(
        (r: { candidate_pool_sha256: string }) => r.candidate_pool_sha256,
      ),
    ).size,
  ).toBe(1);
  for (const ranking of result.rankings) {
    expect(ranking.candidate_compositions).toBe(3);
    expect(ranking.input_summary.input_rows).toBe(5);
    expect(ranking.requested_budget).toBe(2);
  }
  await expect(page.locator(".strategy-comparison")).toContainText(
    result.comparison.candidate_pool_sha256,
  );
  await page
    .getByLabel("Ranking strategy", { exact: true })
    .selectOption("random");
  await expect(page.getByLabel("Live candidate ranking")).toContainText(
    "dimensionless",
  );
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export ranking CSV" }).click();
  const file = await download;
  const fs = await import("node:fs/promises");
  const csv = await fs.readFile((await file.path())!, "utf8");
  expect(csv).toContain(result.comparison.candidate_pool_sha256);
  expect(csv).toContain("random");
  expect(csv).toContain("2.0.0");
  await page.getByLabel("Target lower bound in eV").fill("1.1");
  await expect(page.locator(".strategy-comparison")).toHaveCount(0);
  await expect(
    page
      .getByLabel("Ranking strategy")
      .getByRole("option", { name: "Direct window classifier" }),
  ).toHaveCount(0);
  await expect(page.locator(".discovery")).toContainText(
    "a seeded random order is shown alongside",
  );
  await page.getByLabel("Ranking population mode").selectOption("research");
  await page
    .getByRole("button", { name: "Compare supported strategies" })
    .click();
  await expect(page.locator(".strategy-rows > div")).toHaveCount(2);
  await page.getByLabel("Experimental budget", { exact: true }).fill("0");
  await page.getByLabel("Ranking population mode").selectOption("research");
  await expect(
    page.getByRole("button", { name: "Compare supported strategies" }),
  ).toBeDisabled();
  await expect(page.getByRole("alert")).toContainText(
    "integer budget from 1 to 128",
  );
  await page
    .getByLabel("Batch material property")
    .selectOption("critical_temperature_K");
  await expect(page.locator(".strategy-comparison")).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Compare supported strategies" }),
  ).toHaveCount(0);
  await expect(page.locator(".discovery")).toContainText(
    "Tc discovery ranking is unavailable",
  );
});

// Delay genuine upstream responses, rather than substituting material values.
async function holdResponse(
  page: import("@playwright/test").Page,
  path: string,
) {
  let release!: () => void, ready!: () => void, done!: () => void;
  const released = new Promise<void>((resolve) => {
    release = resolve;
  });
  const upstreamReady = new Promise<void>((resolve) => {
    ready = resolve;
  });
  const completed = new Promise<void>((resolve) => {
    done = resolve;
  });
  await page.route(
    `**${path}`,
    async (route) => {
      try {
        const response = await route.fetch();
        ready();
        await released;
        await route.fulfill({ response });
      } catch {
        /* A deliberately cancelled browser request may already be gone. */
      } finally {
        done();
      }
    },
    { times: 1 },
  );
  return { ready: upstreamReady, release, done: completed };
}
for (const change of ["formula", "property", "navigation"] as const) {
  test(`late genuine single response is discarded after ${change} changes`, async ({
    page,
  }) => {
    await page.goto("/");
    await expect(
      page.getByRole("button", { name: "Investigate formula" }),
    ).toBeEnabled();
    const held = await holdResponse(page, "/v1/predictions");
    await page.getByRole("combobox", { name: "Chemical formula" }).fill("ZnO");
    await page
      .getByRole("combobox", { name: "Chemical formula" })
      .press("Enter");
    await held.ready;
    await expect(page.getByText("Calculating prediction…")).toBeVisible();
    if (change === "formula")
      await page
        .getByRole("combobox", { name: "Chemical formula" })
        .fill("GaAs");
    else if (change === "property")
      await page
        .locator("#workspace-property")
        .selectOption("critical_temperature_K");
    else await page.getByRole("button", { name: "Anisometric home" }).click();
    held.release();
    await held.done;
    await expect(page.locator(".hero-number")).toHaveCount(0);
    await expect(page.getByText("Calculating prediction…")).toHaveCount(0);
    if (change === "navigation")
      await expect(page.locator(".backdrop")).toHaveAttribute(
        "data-motion",
        "on",
      );
  });
}

test("late batch and ranking responses cannot restore an edited pool or range", async ({
  page,
}) => {
  await page.goto("/#discover");
  await expect(
    page.getByRole("button", { name: "Predict candidate pool" }),
  ).toBeEnabled();
  const held = await holdResponse(page, "/v1/predictions");
  await page.getByRole("button", { name: "Predict candidate pool" }).click();
  await held.ready;
  await page.getByLabel("Candidate formulas or CSV").fill("Fe2O3");
  held.release();
  await held.done;
  await expect(page.getByRole("table")).toHaveCount(0);
  await expect(page.locator(".candidate-detail")).toHaveCount(0);
  await page.getByRole("button", { name: "Predict candidate pool" }).click();
  await expect(page.locator(".candidate-detail h2")).toHaveText("Fe2O3");
  const rank = await holdResponse(page, "/v1/comparisons");
  await page.getByLabel("Ranking population mode").selectOption("research");
  await page
    .getByRole("button", { name: "Compare supported strategies" })
    .click();
  await rank.ready;
  await page.getByLabel("Target lower bound in eV").fill("1.1");
  rank.release();
  await rank.done;
  await expect(page.locator(".strategy-comparison")).toHaveCount(0);
  await expect(
    page.getByText(
      "Comparing strategies on the same complete validated population…",
    ),
  ).toHaveCount(0);
});

test("live desktop and small-screen views retain readable results and bounded tables", async ({
  page,
}) => {
  const fs = await import("node:fs/promises");
  const directory = `${process.env.ANISOMETRIC_RESULTS_DIR ?? "../../results/milestone8b/local"}/screenshots`;
  await fs.mkdir(directory, { recursive: true });
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Investigate formula" }),
  ).toBeEnabled();
  await page.evaluate(() => document.fonts.ready);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({
    path: `${directory}/live-landing.png`,
    fullPage: true,
    animations: "disabled",
  });
  await page.getByRole("combobox", { name: "Chemical formula" }).fill("GaAs");
  await page.getByRole("combobox", { name: "Chemical formula" }).press("Enter");
  await expect(page.locator(".hero-number")).toBeVisible();
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({
    path: `${directory}/live-analysis.png`,
    fullPage: true,
    animations: "disabled",
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page
    .getByText("Model, support & scientific boundaries", { exact: true })
    .click();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  ).toBe(true);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({
    path: `${directory}/live-analysis-mobile.png`,
    fullPage: true,
    animations: "disabled",
  });
  await page.getByRole("button", { name: "Discover", exact: true }).click();
  await page.getByRole("button", { name: "Predict candidate pool" }).click();
  await expect(page.locator(".candidate-detail")).toBeVisible();
  await page.getByLabel("Ranking population mode").selectOption("research");
  await page
    .getByRole("button", { name: "Compare supported strategies" })
    .click();
  await expect(page.locator(".strategy-comparison")).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  ).toBe(true);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({
    path: `${directory}/live-discovery-mobile.png`,
    fullPage: true,
    animations: "disabled",
  });
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({
    path: `${directory}/live-discovery.png`,
    fullPage: true,
    animations: "disabled",
  });
});

test("opening a batch material keeps its service row identity and user ID", async ({
  page,
}) => {
  await page.goto("/#discover");
  await expect(
    page.getByRole("button", { name: "Predict candidate pool" }),
  ).toBeEnabled();
  await page.getByLabel("Candidate input format").selectOption("csv");
  await page
    .getByLabel("Candidate formulas or CSV")
    .fill("formula,user_id\nGaAs,first\nZnO,second-ID");
  await page.getByRole("button", { name: "Predict candidate pool" }).click();
  await page.getByRole("button", { name: "Inspect candidate row 1" }).click();
  await page
    .getByRole("button", { name: "Inspect material", exact: true })
    .click();
  await expect(page.locator(".analysis h1")).toHaveText("ZnO");
  await page
    .getByText("Model, support & scientific boundaries", { exact: true })
    .click();
  await expect(page.locator(".technical-grid")).toContainText(
    "Input row 1 / user ID: second-ID",
  );
  await page
    .getByRole("button", { name: "Add to shortlist", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Experimental shortlist, 1 compositions" })
    .click();
  await expect(page.getByRole("table")).toContainText("second-ID");
});
