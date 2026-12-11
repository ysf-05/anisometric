/** Deterministic COD doubles; genuine frozen scientific HTTP inference/ranking. */
import { test, expect, type Page } from "@playwright/test";
import { spawn, type ChildProcess } from "node:child_process";
import fs from "node:fs/promises";
import path from "node:path";
const root = path.resolve("../..");
let fixture: ChildProcess, port: number;
async function forward(route: any) {
  return route.fetch({
    url: route
      .request()
      .url()
      .replace(
        `:${process.env.VITE_STRUCTURE_API_PORT ?? "8772"}/`,
        `:${port}/`,
      ),
  });
}
test.beforeAll(async () => {
  fixture = spawn(
    path.join(root, ".venv/bin/python"),
    ["tests/discovery_provider_fixture.py"],
    {
      cwd: root,
      env: {
        ...process.env,
        PYTHONPATH: [".cache/structural-deps", "src", "secondary", "inference"]
          .map((p) => path.join(root, p))
          .join(path.delimiter),
      },
      stdio: ["ignore", "pipe", "pipe"],
    },
  );
  port = await new Promise<number>((resolve, reject) => {
    let output = "",
      diagnostics = "";
    const timer = setTimeout(
      () =>
        reject(new Error("Test-only provider failed to start: " + diagnostics)),
      15000,
    );
    fixture.stderr!.on("data", (b) => (diagnostics += b));
    fixture.once("exit", (code) => {
      clearTimeout(timer);
      reject(new Error(`Test provider exited ${code}: ${diagnostics}`));
    });
    fixture.stdout!.on("data", (b) => {
      output += b;
      if (output.includes("\n")) {
        clearTimeout(timer);
        resolve(JSON.parse(output.split("\n")[0]).fixture_port);
      }
    });
  });
});
test.afterAll(async () => {
  if (fixture && fixture.exitCode === null)
    await new Promise<void>((resolve) => {
      fixture.once("exit", () => resolve());
      fixture.kill("SIGTERM");
    });
});
test.beforeEach(async ({ page }) => {
  await page.route(/\/(?:structures|discovery)\/v1\//, async (route) => {
    const response = await forward(route);
    await route.fulfill({ response });
  });
});

const prepared = (page: Page) => page.locator(".prepared-population");
async function start(page: Page, source = "generate") {
  await page.goto("/#discover");
  await expect(
    page.getByRole("button", { name: "Predict candidate pool", exact: true }),
  ).toBeEnabled();
  await page.locator("details.source-finder").waitFor({ state: "attached" });
  await page.evaluate(() =>
    document
      .querySelectorAll("details.source-finder")
      .forEach((d) => ((d as HTMLDetailsElement).open = true)),
  );
  await page
    .getByLabel("Candidate source", { exact: true })
    .selectOption(source);
}
async function prepare(page: Page) {
  const response = page.waitForResponse(
    (r) =>
      r.url().includes("/discovery/v1/") &&
      r.request().method() === "POST" &&
      r.status() === 200,
  );
  await page.locator("details.source-finder").waitFor({ state: "attached" });
  await page.evaluate(() =>
    document
      .querySelectorAll("details.source-finder")
      .forEach((d) => ((d as HTMLDetailsElement).open = true)),
  );
  await page
    .getByRole("button", { name: "Prepare candidate population", exact: true })
    .click();
  const value = await (await response).json();
  await expect(prepared(page)).toBeVisible();
  return value;
}
async function predictPool(page: Page) {
  const response = page.waitForResponse(
    (r) => r.url().endsWith("/v1/predictions") && r.status() === 200,
  );
  await page
    .getByRole("button", { name: "Predict candidate pool", exact: true })
    .click();
  const value = await (await response).json();
  expect(value.mode).toBe("live");
  await expect(page.locator(".discovery-overview")).toBeVisible();
  return value;
}
async function fileJson(page: Page, button: string) {
  const pending = page.waitForEvent("download");
  await page.getByRole("button", { name: button, exact: true }).click();
  return JSON.parse(await fs.readFile((await (await pending).path())!, "utf8"));
}
test("hypothetical suggestions use genuine complete-pool ranking and removal creates a new identity", async ({
  page,
}) => {
  await start(page);
  const pool = await prepare(page);
  expect(pool.candidates.map((c: any) => c.formula)).toEqual(["AlAs", "AsIn"]);
  await expect(prepared(page)).toContainText("2 reviewed unique compositions");
  const values = await predictPool(page);
  expect(values.results.map((r: any) => r.canonical_id)).toEqual(
    pool.candidates.map((c: any) => c.canonical_id),
  );
  await page.getByLabel("Experimental budget", { exact: true }).fill("1");
  await page.getByLabel("Ranking population mode").selectOption("research");
  const pending = page.waitForResponse(
    (r) => r.url().endsWith("/v1/comparisons") && r.status() === 200,
  );
  await page
    .getByRole("button", { name: "Compare supported strategies" })
    .click();
  const comparison = await (await pending).json();
  // Version 2: point-based ranking and the seeded random reference.
  expect(comparison.rankings.map((r: any) => r.strategy).sort()).toEqual([
    "point",
    "random",
  ]);
  expect(
    new Set(comparison.rankings.map((r: any) => r.candidate_pool_sha256)).size,
  ).toBe(1);
  for (const ranking of comparison.rankings) {
    expect(ranking.candidate_compositions).toBe(2);
    expect(ranking.input_summary.input_rows).toBe(2);
    expect(ranking.requested_budget).toBe(1);
  }
  const removed = page.waitForResponse(
    (r) => r.url().endsWith("/discovery/v1/review") && r.status() === 200,
  );
  await page.getByRole("button", { name: "Remove AlAs", exact: true }).click();
  const revised = await (await removed).json();
  expect(revised.population_id).not.toBe(pool.population_id);
  expect(revised.candidates[0].user_id).toBe("candidate-0002");
  await expect(page.locator(".discovery-overview")).toHaveCount(0);
  await expect(page.locator(".strategy-comparison")).toHaveCount(0);
  const result = await predictPool(page);
  expect(result.results[0].user_id).toBe("candidate-0002");
});
test("COD records deduplicate without losing source provenance through Investigation, Explore and shortlist export", async ({
  page,
}) => {
  await start(page, "cod");
  await page.getByLabel("Exact candidate chemical system").fill("Ti,O");
  const source = await prepare(page);
  expect(source.context.metadata_rows_received).toBe(2);
  expect(source.candidates).toHaveLength(1);
  expect(source.candidates[0].sources).toHaveLength(2);
  expect(
    source.candidates[0].sources.every(
      (s: any) => s.verification === "provider_metadata_only",
    ),
  ).toBe(true);
  const manifest = await fileJson(page, "Export population provenance JSON");
  expect(manifest).toEqual(source);
  const response = await predictPool(page);
  expect(response.summary.input_rows).toBe(1);
  await page.locator(".candidate-detail .candidate-provenance summary").click();
  await expect(page.locator(".candidate-detail")).toContainText(
    "provider metadata only",
  );
  await page
    .locator(".candidate-list")
    .getByRole("button", { name: "Add to shortlist", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Inspect material", exact: true })
    .click();
  await expect(page.locator(".hero-number")).toHaveText(
    `${response.results[0].point.base.toFixed(2)}eV`,
  );
  await expect(page.locator(".analysis + .candidate-provenance")).toContainText(
    "2 source associations",
  );
  await page
    .getByRole("button", {
      name: "Explore related materials",
      exact: true,
    })
    .click();
  await expect(page.locator(".live-projection")).toBeVisible();
  await page
    .getByRole("button", { name: "Inspect selected material", exact: true })
    .click();
  await expect(page.locator(".analysis + .candidate-provenance")).toContainText(
    "2 source associations",
  );
  await page.getByRole("button", { name: /Experimental shortlist/ }).click();
  await expect(page.locator(".planner .candidate-provenance")).toContainText(
    "2 source associations",
  );
  const shortlist = await fileJson(page, "Export shortlist provenance JSON");
  expect(shortlist.populations[0].population_id).toBe(source.population_id);
  expect(shortlist.populations[0].candidates[0].sources).toHaveLength(2);
  const download = page.waitForEvent("download");
  await page
    .getByRole("button", { name: "Export band-gap shortlist CSV", exact: true })
    .click();
  const csv = await fs.readFile((await (await download).path())!, "utf8");
  expect(csv).toContain(source.candidates[0].canonical_id);
});
test("manual review preserves aliases, invalid rows and original user IDs in the companion manifest", async ({
  page,
}) => {
  await start(page, "manual");
  await page.getByLabel("Candidate input format").selectOption("csv");
  await page
    .getByLabel("Candidate formulas or CSV")
    .fill("formula,user_id\nZnO,=unsafe\nZn2O2,alias\nZnO0,bad\nGaAs,gallium");
  const pool = await prepare(page);
  expect(pool.summary.population_size).toBe(2);
  expect(pool.summary.invalid_records).toBe(1);
  expect(pool.summary.merged_equivalent_records).toBe(1);
  const exported = await fileJson(page, "Export population provenance JSON");
  expect(
    exported.candidates[0].sources.map((s: any) => s.original_user_id),
  ).toEqual(["=unsafe", "alias"]);
  const result = await predictPool(page);
  expect(result.summary.valid_rows).toBe(2);
});
test("element constraints and limits are explicit, including an empty prepared population", async ({
  page,
}) => {
  await start(page);
  await page.getByLabel("Unique candidate limit").fill("1");
  let pool = await prepare(page);
  expect(pool.summary.truncated_compositions).toBe(1);
  await expect(prepared(page)).toContainText("1 truncated");
  await page.getByLabel("Exclude candidate elements").fill("Al");
  pool = await prepare(page);
  expect(pool.candidates[0].formula).toBe("AsIn");
  expect(pool.summary.filtered_records).toBe(1);
  await page.getByLabel("Include candidate elements").fill("O");
  await prepare(page);
  await expect(prepared(page)).toContainText("No candidates remain");
  await expect(
    page.getByRole("button", { name: "Predict candidate pool", exact: true }),
  ).toBeDisabled();
});
test("verified cached CIF composition is distinguished from metadata without a new scientific request", async ({
  page,
}) => {
  const verified = await page.request.post(
    `http://127.0.0.1:${port}/structures/v1/records`,
    {
      data: {
        formula: "TiO2",
        property_id: "experimental_bandgap_eV",
        cod_id: "5000223",
      },
    },
  );
  expect(verified.ok()).toBe(true);
  await start(page, "cache");
  await page.getByLabel("Exact candidate chemical system").fill("Ti,O");
  const pool = await prepare(page);
  expect(pool.candidates).toHaveLength(1);
  expect(pool.candidates[0].sources[0].kind).toBe("cod_cif");
  expect(pool.candidates[0].sources[0].verification).toBe(
    "cif_composition_verified",
  );
  await expect(prepared(page)).toContainText("1 reviewed unique compositions");
});
test("provider failure, broad queries and expired manifests stay errors while manual inference remains functional", async ({
  page,
}) => {
  await start(page, "cod");
  await page.getByLabel("Include candidate elements").fill("O");
  await page.route("**/discovery/v1/documented", (route) =>
    route.fulfill({
      status: 422,
      contentType: "application/json",
      body: JSON.stringify({
        error: {
          code: "query_too_broad",
          message: "Controlled broad query; narrow constraints.",
        },
      }),
    }),
  );
  await page.locator("details.source-finder").waitFor({ state: "attached" });
  await page.evaluate(() =>
    document
      .querySelectorAll("details.source-finder")
      .forEach((d) => ((d as HTMLDetailsElement).open = true)),
  );
  await page
    .getByRole("button", { name: "Prepare candidate population", exact: true })
    .click();
  await expect(page.locator(".candidate-sources [role=alert]")).toContainText(
    "query_too_broad",
  );
  await page.route("**/discovery/v1/documented", (route) => route.abort());
  await page.locator("details.source-finder").waitFor({ state: "attached" });
  await page.evaluate(() =>
    document
      .querySelectorAll("details.source-finder")
      .forEach((d) => ((d as HTMLDetailsElement).open = true)),
  );
  await page
    .getByRole("button", { name: "Prepare candidate population", exact: true })
    .click();
  await expect(page.locator(".candidate-sources [role=alert]")).toContainText(
    "candidate_service_unavailable",
  );
  const result = await predictPool(page);
  expect(result.summary.valid_rows).toBe(3);
  await page.locator("details.source-finder").waitFor({ state: "attached" });
  await page.evaluate(() =>
    document
      .querySelectorAll("details.source-finder")
      .forEach((d) => ((d as HTMLDetailsElement).open = true)),
  );
  await page
    .getByLabel("Candidate source", { exact: true })
    .selectOption("generate");
  await page.getByLabel("Include candidate elements").fill("");
  await prepare(page);
  await page.route("**/discovery/v1/export", (route) =>
    route.fulfill({
      status: 404,
      contentType: "application/json",
      body: JSON.stringify({
        error: {
          code: "population_expired",
          message: "Controlled expired population.",
        },
      }),
    }),
  );
  await page
    .getByRole("button", {
      name: "Export population provenance JSON",
      exact: true,
    })
    .click();
  await expect(page.locator(".candidate-sources [role=alert]")).toContainText(
    "population_expired",
  );
});
test("stale source responses cannot replace edited seed or new manual input", async ({
  page,
}) => {
  await start(page);
  let release!: () => void, arrived!: () => void;
  const wait = new Promise<void>((r) => (release = r)),
    ready = new Promise<void>((r) => (arrived = r));
  await page.route(
    "**/discovery/v1/generate",
    async (route) => {
      const response = await forward(route);
      arrived();
      await wait;
      try {
        await route.fulfill({ response });
      } catch {
        /* intentionally cancelled */
      }
    },
    { times: 1 },
  );
  await page.locator("details.source-finder").waitFor({ state: "attached" });
  await page.evaluate(() =>
    document
      .querySelectorAll("details.source-finder")
      .forEach((d) => ((d as HTMLDetailsElement).open = true)),
  );
  await page
    .getByRole("button", { name: "Prepare candidate population", exact: true })
    .click();
  await ready;
  await page.getByLabel("Suggestion seed formula").fill("GaP");
  release();
  await expect(prepared(page)).toHaveCount(0);
  const pool = await prepare(page);
  expect(pool.context.seed).toBe("GaP");
  await predictPool(page);
  await page.getByLabel("Candidate formulas or CSV").fill("ZnO");
  await expect(prepared(page)).toHaveCount(0);
  await expect(page.locator(".discovery-overview")).toHaveCount(0);
});
test("Tc sourcing remains unavailable and an unsupported classifier window is never advertised", async ({
  page,
}) => {
  await start(page);
  await prepare(page);
  await predictPool(page);
  await page.getByLabel("Target lower bound in eV").fill("1.1");
  await page.getByLabel("Target upper bound in eV").fill("2.2");
  await expect(
    page.getByLabel("Ranking strategy").locator('option[value="classifier"]'),
  ).toHaveCount(0);
  await page
    .getByLabel("Batch material property")
    .selectOption("critical_temperature_K");
  await expect(page.locator(".candidate-sources")).toHaveCount(0);
  await expect(page.locator(".discovery")).toContainText(
    "Candidate sourcing and hypothetical generation are unavailable for Tc",
  );
  await page.getByLabel("Candidate formulas or CSV").fill("MgB2");
  const result = await predictPool(page);
  expect(result.property_id).toBe("critical_temperature_K");
  await expect(
    page.getByRole("button", { name: "Compare supported strategies" }),
  ).toHaveCount(0);
});
test("reviewed sources remain usable on narrow mobile without document overflow", async ({
  page,
}) => {
  await start(page);
  await prepare(page);
  await predictPool(page);
  for (const width of [390, 320]) {
    await page.setViewportSize({ width, height: 844 });
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth + 1,
      ),
    ).toBe(true);
    const controls = await page
      .locator(".discovery-controls")
      .evaluate((element) =>
        [...element.children].map((child) => {
          const rect = child.getBoundingClientRect();
          return { top: rect.top, bottom: rect.bottom };
        }),
      );
    for (let i = 1; i < controls.length; i++)
      expect(controls[i].top).toBeGreaterThanOrEqual(
        controls[i - 1].bottom - 1,
      );
    const dir = path.resolve(process.env.ANISOMETRIC_RESULTS_DIR!, "discovery");
    await fs.mkdir(dir, { recursive: true });
    await page.screenshot({
      path: path.join(dir, `generated-${width}.png`),
      fullPage: true,
      animations: "disabled",
    });
  }
});
