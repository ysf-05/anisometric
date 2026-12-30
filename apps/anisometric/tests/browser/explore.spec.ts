import { test, expect } from "@playwright/test";
import type { Page } from "@playwright/test";
import fs from "node:fs/promises";
import path from "node:path";

const csv =
  "formula,user_id\nGaAs,first\nGa2As2,alias-ID\nZnO,zinc\nZn2O2,zinc-alias\nFe2O3,iron\nZnO0,invalid";
async function predictPool(page: Page, text = csv) {
  await page.goto("/#discover");
  await expect(
    page.getByRole("button", { name: "Predict candidate pool", exact: true }),
  ).toBeEnabled();
  await page.getByLabel("Candidate input format").selectOption("csv");
  await page.getByLabel("Candidate formulas or CSV").fill(text);
  const event = page.waitForResponse(
    (response) =>
      response.url().endsWith("/v1/predictions") && response.status() === 200,
  );
  await page
    .getByRole("button", { name: "Predict candidate pool", exact: true })
    .click();
  const result = await (await event).json();
  await expect(page.locator(".candidate-detail")).toBeVisible();
  return result;
}
async function explore(page: Page) {
  const p = page.waitForResponse(
    (response) =>
      response.url().endsWith("/v1/projections") && response.status() === 200,
  );
  const e = page.waitForResponse(
    (response) =>
      response.url().endsWith("/v1/periodic-summary") &&
      response.status() === 200,
  );
  await page
    .getByRole("button", { name: "Explore candidate pool", exact: true })
    .click();
  const projection = await (await p).json(),
    periodic = await (await e).json();
  await expect(page.locator(".live-projection")).toBeVisible();
  return { projection, periodic };
}
async function hold(page: Page, routePath: string) {
  let release!: () => void, ready!: () => void, done!: () => void;
  const wait = new Promise<void>((resolve) => {
      release = resolve;
    }),
    available = new Promise<void>((resolve) => {
      ready = resolve;
    }),
    completed = new Promise<void>((resolve) => {
      done = resolve;
    });
  await page.route(
    `**${routePath}`,
    async (route) => {
      try {
        const response = await route.fetch();
        ready();
        await wait;
        await route.fulfill({ response });
      } catch {
        /* A deliberately cancelled request may be gone. */
      } finally {
        done();
      }
    },
    { times: 1 },
  );
  return { ready: available, release, done: completed };
}
const errors = new WeakMap<Page, string[]>();
test.beforeEach(async ({ page }) => {
  const found: string[] = [];
  errors.set(page, found);
  page.on("pageerror", (error) => found.push(error.message));
});
test.afterEach(async ({ page }) => {
  expect(errors.get(page)).toEqual([]);
});

test("live PCA selection, hover, zoom, pan, colour, filters, shortlist and original IDs stay linked", async ({
  page,
}) => {
  const source = await predictPool(page);
  const { projection } = await explore(page);
  expect(projection.mode).toBe("live");
  await expect(page.locator(".exploration-point")).toHaveCount(
    source.summary.unique_valid_compositions,
  );
  const point = projection.points.find(
    (point: { user_id: string }) => point.user_id === "alias-ID",
  );
  const candidate = page.getByRole("button", {
    name: "Select projected candidate Ga2As2, user alias-ID",
    exact: true,
  });
  await candidate.hover();
  await expect(page.getByRole("tooltip")).toContainText(
    point.base_prediction.toFixed(3),
  );
  await candidate.press("Enter");
  await expect(page.locator(".exploration-detail")).toContainText(
    "Input row 1 · user alias-ID",
  );
  await page
    .getByRole("button", { name: "Add selected to shortlist", exact: true })
    .click();
  await expect(page.locator(".exploration-point.shortlisted")).toHaveCount(1);
  const camera = page.getByTestId("projection-camera"),
    initial = await camera.getAttribute("transform");
  await page.getByRole("button", { name: "Zoom projection in" }).click();
  await expect(camera).not.toHaveAttribute("transform", initial!);
  await page.getByRole("button", { name: "Pan projection right" }).click();
  await expect(camera).toHaveAttribute("transform", /translate\(35 /);
  await page
    .getByRole("button", { name: "Reset projection", exact: true })
    .click();
  await expect(camera).toHaveAttribute("transform", initial!);
  // Version 2 has no ensemble spread: colouring by predicted value only.
  await expect(
    page.getByLabel("Projection colour").locator("option"),
  ).toHaveText(["Predicted value"]);
  const zinc = projection.points.find(
    (point: { user_id: string }) => point.user_id === "zinc-alias",
  );
  await page
    .getByLabel("Chemical-system display filter")
    .selectOption(zinc.chemical_system);
  await expect(page.locator(".exploration-point")).toHaveCount(1);
  await expect(page.locator(".exploration-detail")).toContainText(
    "hidden by display filters",
  );
  await page
    .getByRole("button", { name: "Clear display filters", exact: true })
    .click();
  await page.getByRole("button", { name: "Discover", exact: true }).click();
  await expect(page.locator(".candidate-detail h2")).toHaveText("Ga2As2");
  await expect(page.locator(".candidate-detail")).toContainText(
    "user alias-ID",
  );
  await page
    .getByRole("button", { name: "Inspect material", exact: true })
    .click();
  await page.getByText("Data sources and limitations", { exact: true }).click();
  await expect(page.locator(".technical-grid")).toContainText(
    "Input row 1 / user ID: alias-ID",
  );
});

test("periodic data show genuine fractions, complete-pool counts, training availability and group context", async ({
  page,
}) => {
  const source = await predictPool(page);
  const { periodic } = await explore(page);
  await page.getByLabel("Explore selected input row").selectOption("3");
  await page
    .getByRole("button", { name: "Periodic table", exact: true })
    .click();
  await expect(page.locator(".live-periodic .element")).toHaveCount(118);
  const oxygen = periodic.elements.find(
    (e: { symbol: string }) => e.symbol === "O",
  );
  await page
    .getByRole("button", {
      name: new RegExp(
        `^Oxygen, O, atomic number 8, candidate compositions ${oxygen.candidate_compositions}`,
      ),
    })
    .click();
  const inspector = page.locator(".exploration-element-inspector");
  await expect(inspector).toContainText(
    `${(source.results[3].atomic_fractions.O * 100).toFixed(2)}%`,
  );
  await expect(inspector).toContainText(
    `${oxygen.candidate_compositions} / ${periodic.candidate_compositions} unique`,
  );
  await expect(inspector).toContainText(
    `${oxygen.training_compositions} compositions`,
  );
  await expect(inspector).toContainText("not an eligibility calculation");
  await expect(page.locator(".live-periodic")).toContainText(
    "not property predictions, importance scores or calibrated reliability",
  );
  await page
    .getByRole("button", { name: "Chemical space", exact: true })
    .click();
  await expect(page.locator(".exploration-point")).toHaveCount(2);
});

test("genuine eligible analogue graph shows descriptive relationships and distances without correction or measurements", async ({
  page,
}) => {
  await predictPool(page);
  await explore(page);
  const event = page.waitForResponse(
    (response) =>
      response.url().endsWith("/v1/analogue-networks") &&
      response.status() === 200,
  );
  await page
    .getByRole("button", { name: "Analogue network", exact: true })
    .click();
  const result = await (await event).json(),
    row = result.results[0];
  expect(row.point.pure_strict).toBeNull();
  expect(row.analogue.experimental_anchor_values_exposed).toBe(false);
  expect(row.network.edges.length).toBeGreaterThan(0);
  expect(row.analogue.numerical_correction).toBe(false);
  expect(row.analogue.applied_point_change).toBeNull();
  expect(row.point.analogue_corrected).toBeNull();
  await expect(page.locator(".exploration-anchor-inspector")).toContainText(
    row.analogue.selected_anchor.canonical_id,
  );
  await expect(page.locator(".live-network")).not.toContainText(
    "analogue-corrected",
  );
  const other = row.network.edges.find(
    (edge: { selected: boolean }) => !edge.selected,
  );
  if (other) {
    const node = row.network.nodes.find(
      (node: { id: string }) => node.id === other.target,
    );
    await page
      .getByRole("button", {
        name: `Inspect eligible analogue ${node.formula}`,
        exact: true,
      })
      .click();
    await expect(page.locator(".exploration-anchor-inspector")).toContainText(
      "Closest by descriptor distance?",
    );
  }
  await expect(page.locator(".live-network")).toContainText(
    "does not imply a shared structure, phase, mechanism or oxidation state",
  );
  await expect(page.locator(".live-network")).toContainText(
    "Measured values of related compounds are not shown or used",
  );
});

test("Investigate uses its current population and can transfer exact original IDs into Discover", async ({
  page,
}) => {
  await predictPool(page);
  await explore(page);
  await page.getByRole("button", { name: "Anisometric home" }).click();
  await page.getByRole("combobox", { name: "Chemical formula" }).fill("TiO2");
  await page.getByRole("combobox", { name: "Chemical formula" }).press("Enter");
  await expect(page.locator(".hero-number")).toBeVisible();
  await page
    .getByRole("button", {
      name: "Explore related materials",
      exact: true,
    })
    .click();
  await expect(page.locator(".exploration-point")).toHaveCount(1);
  await expect(page.getByLabel("Exploration population")).toHaveValue(
    "investigate",
  );
  await expect(page.locator(".exploration-detail h2")).toHaveText("TiO2");
  await page
    .getByRole("button", {
      name: "Screen these materials in Discover",
      exact: true,
    })
    .click();
  await expect(page.getByLabel("Candidate formulas or CSV")).toContainText(
    '"TiO2","single"',
  );
  await expect(page.locator(".candidate-detail")).toContainText("user single");
  await page
    .getByRole("button", { name: "Predict candidate pool", exact: true })
    .click();
  await expect(page.locator(".candidate-detail")).toContainText(
    "Input row 0 · user single",
  );
});

test("Tc gets its own projection and elemental summary with explicit unsupported analogue capability", async ({
  page,
}) => {
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Investigate formula" }),
  ).toBeEnabled();
  await page
    .locator("#landing-property")
    .selectOption("critical_temperature_K");
  await page.getByRole("combobox", { name: "Chemical formula" }).fill("MgB2");
  await page.getByRole("combobox", { name: "Chemical formula" }).press("Enter");
  await expect(page.locator(".hero-number")).toContainText("K");
  await page
    .getByRole("button", {
      name: "Explore related materials",
      exact: true,
    })
    .click();
  await expect(page.locator(".live-projection")).toBeVisible();
  await expect(page.locator(".exploration-detail")).toContainText("K");
  await page
    .getByRole("button", { name: "Analogue network", exact: true })
    .click();
  await expect(page.locator(".live-explore")).toContainText(
    "unavailable for Tc",
  );
  await expect(page.locator(".live-network")).toHaveCount(0);
  await page
    .getByRole("button", { name: "Periodic table", exact: true })
    .click();
  await expect(page.locator(".live-periodic .element")).toHaveCount(118);
});

test("late projection after an edited pool cannot restore stale candidates", async ({
  page,
}) => {
  await predictPool(page);
  const delayed = await hold(page, "/v1/projections");
  await page
    .getByRole("button", { name: "Explore candidate pool", exact: true })
    .click();
  await delayed.ready;
  await page.getByRole("button", { name: "Discover", exact: true }).click();
  await page
    .getByLabel("Candidate formulas or CSV")
    .fill("formula,user_id\nFe2O3,new");
  delayed.release();
  await delayed.done;
  await page.getByRole("button", { name: "Explore", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Nothing to explore yet" }),
  ).toBeVisible();
  await expect(page.locator(".exploration-point")).toHaveCount(0);
  await page.getByRole("button", { name: "Discover", exact: true }).click();
  await page
    .getByRole("button", { name: "Predict candidate pool", exact: true })
    .click();
  await expect(page.locator(".candidate-detail")).toBeVisible();
  await explore(page);
  await expect(page.locator(".exploration-detail h2")).toHaveText("Fe2O3");
});

test("late analogue response is discarded after changing the selected query", async ({
  page,
}) => {
  await predictPool(page, "formula,user_id\nGaAs,gallium\nZnO,zinc");
  await explore(page);
  const delayed = await hold(page, "/v1/analogue-networks");
  await page
    .getByRole("button", { name: "Analogue network", exact: true })
    .click();
  await delayed.ready;
  await page.getByLabel("Explore selected input row").selectOption("1");
  await expect(page.locator(".exploration-detail")).toContainText("user zinc");
  delayed.release();
  await delayed.done;
  await expect(page.locator(".live-network")).toContainText("user zinc");
  await expect(page.locator(".live-network")).not.toContainText("user gallium");
});

test("late band-gap data cannot overwrite a changed property population", async ({
  page,
}) => {
  await predictPool(page);
  const delayed = await hold(page, "/v1/projections");
  await page
    .getByRole("button", { name: "Explore candidate pool", exact: true })
    .click();
  await delayed.ready;
  await page.getByRole("button", { name: "Anisometric home" }).click();
  await page
    .locator("#landing-property")
    .selectOption("critical_temperature_K");
  await page.getByRole("combobox", { name: "Chemical formula" }).fill("MgB2");
  await page.getByRole("combobox", { name: "Chemical formula" }).press("Enter");
  await expect(page.locator(".hero-number")).toHaveCount(0);
  delayed.release();
  await expect(page.locator(".hero-number")).toContainText("K");
  await delayed.done;
  await page
    .getByRole("button", {
      name: "Explore related materials",
      exact: true,
    })
    .click();
  await expect(page.locator(".exploration-detail h2")).toHaveText("MgB2");
  await expect(page.locator(".exploration-detail")).toContainText("K");
  await expect(page.locator(".exploration-point")).toHaveCount(1);
});

test("visible unavailable and busy errors never activate synthetic fixtures and can be retried", async ({
  page,
}) => {
  await predictPool(page);
  // Controlled transport-fault injection, never substituted scientific values.
  await page.route(
    "**/v1/projections",
    (route) =>
      route.fulfill({
        status: 503,
        contentType: "application/json",
        body: JSON.stringify({
          schema_version: "1.0.0",
          error: {
            code: "service_unavailable",
            message: "Verified scientific service unavailable.",
          },
        }),
      }),
    { times: 1 },
  );
  await page
    .getByRole("button", { name: "Explore candidate pool", exact: true })
    .click();
  await expect(page.getByRole("alert")).toContainText("service_unavailable");
  await expect(page.locator(".exploration-point")).toHaveCount(0);
  expect(page.url()).not.toContain("mode=synthetic");
  await page
    .getByRole("button", { name: "Retry exploration data", exact: true })
    .click();
  await expect(page.locator(".live-projection")).toBeVisible();
  await page.route(
    "**/v1/analogue-networks",
    (route) =>
      route.fulfill({
        status: 429,
        contentType: "application/json",
        body: JSON.stringify({
          schema_version: "1.0.0",
          error: { code: "busy", message: "Scientific worker is busy." },
        }),
      }),
    { times: 1 },
  );
  await page
    .getByRole("button", { name: "Analogue network", exact: true })
    .click();
  await expect(page.getByRole("alert")).toContainText("busy");
  await expect(page.locator(".live-network")).toHaveCount(0);
  await page
    .getByRole("button", { name: "Retry analogue network", exact: true })
    .click();
  await expect(page.locator(".live-network")).toBeVisible();
});

test("all-invalid source shows honest empty projection and row errors without manufactured points", async ({
  page,
}) => {
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Investigate formula" }),
  ).toBeEnabled();
  await page.getByRole("combobox", { name: "Chemical formula" }).fill("ZnO0");
  await page.getByRole("combobox", { name: "Chemical formula" }).press("Enter");
  await expect(page.locator(".notice")).toContainText(/formula|stoichiometr/i);
  await page.getByRole("button", { name: "Explore", exact: true }).click();
  await page.getByRole("button", { name: "Your materials" }).click();
  await expect(page.locator(".live-projection")).toHaveCount(0);
  await expect(
    page.getByText("No valid projection points were returned.", {
      exact: true,
    }),
  ).toBeVisible();
  await page
    .getByText("Input validation: 1 invalid rows", { exact: true })
    .click();
  await expect(page.locator(".live-explore")).toContainText("user single");
});

test("desktop and mobile Explore are readable with bounded plots/table and inspected genuine screenshots", async ({
  page,
}) => {
  await predictPool(page);
  await explore(page);
  const directory = path.resolve(
    process.env.ANISOMETRIC_RESULTS_DIR ?? "../../results/explore/local",
    "screenshots",
  );
  await fs.mkdir(directory, { recursive: true });
  const capture = async (name: string) => {
    await page.evaluate(() => {
      window.scrollTo(0, 0);
      return document.fonts.ready;
    });
    await page.screenshot({
      path: path.join(directory, name + ".png"),
      fullPage: true,
      animations: "disabled",
    });
  };
  await capture("explore-space-desktop");
  await page
    .getByRole("button", { name: "Periodic table", exact: true })
    .click();
  await page.getByLabel("Element display filter").selectOption("As");
  await capture("explore-elements-desktop");
  await page
    .getByRole("button", { name: "Clear display filters", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Analogue network", exact: true })
    .click();
  await expect(page.locator(".live-network")).toBeVisible();
  await capture("explore-network-desktop");
  await page.setViewportSize({ width: 390, height: 844 });
  for (const [tab, name] of [
    ["Chemical space", "space"],
    ["Periodic table", "elements"],
    ["Analogue network", "network"],
  ]) {
    await page.getByRole("button", { name: tab, exact: true }).click();
    if (name === "network")
      await expect(page.locator(".live-network")).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth + 1,
      ),
    ).toBe(true);
    await capture(`explore-${name}-mobile`);
  }
});
