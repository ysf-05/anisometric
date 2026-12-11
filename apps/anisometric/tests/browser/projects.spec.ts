import { test, expect } from "@playwright/test";
import type { Page } from "@playwright/test";
import fs from "node:fs/promises";
import path from "node:path";
const BG = "experimental_bandgap_eV";
async function predict(page: Page, formula: string, property = BG) {
  if (!page.url().startsWith("http")) await page.goto("/");
  if (
    !(await page
      .getByRole("combobox", { name: "Chemical formula" })
      .isVisible())
  )
    await page
      .getByRole("button", { name: "Investigate", exact: true })
      .click();
  await expect(
    page.getByRole("button", { name: "Investigate formula" }),
  ).toBeEnabled();
  await page
    .locator(
      page.url().includes("#analysis")
        ? "#workspace-property"
        : "#landing-property",
    )
    .selectOption(property);
  const input = page.getByRole("combobox", { name: "Chemical formula" });
  await input.fill(formula);
  const event = page.waitForResponse(
    (r) => r.url().endsWith("/v1/predictions") && r.status() === 200,
  );
  await input.press("Enter");
  const value = await (await event).json();
  await expect(page.locator(".hero-number")).toHaveText(
    value.results[0].point.base.toFixed(2) + value.units,
  );
  return value;
}
async function projects(page: Page) {
  await page.getByRole("button", { name: "Projects", exact: true }).click();
}
async function create(page: Page, title: string) {
  await projects(page);
  await page.getByLabel("Project name", { exact: true }).fill(title);
  await page
    .getByRole("button", { name: "Create project from session" })
    .click();
  await expect(page.locator(".research-projects")).toContainText(
    "Project created",
  );
}
async function file(page: Page, label: string) {
  const event = page.waitForEvent("download");
  await page.getByRole("button", { name: label, exact: true }).click();
  return fs.readFile((await (await event).path())!, "utf8");
}
async function capture(page: Page, name: string) {
  const dir = path.resolve(process.env.ANISOMETRIC_RESULTS_DIR!, "projects");
  await fs.mkdir(dir, { recursive: true });
  await page.screenshot({
    path: path.join(dir, name + ".png"),
    fullPage: true,
  });
}
const unique = (name: string) =>
  name + " " + Date.now() + Math.random().toString(36).slice(2, 6);
test.beforeEach(async ({ page }) => {
  page.on("dialog", (d) => void d.accept());
});

test("genuine investigation, selected polymorph and shortlist reopen without scientific POSTs", async ({
  page,
}) => {
  const title = unique("Investigation");
  const actual = await predict(page, "TiO2");
  await page.getByRole("button", { name: "Anatase COD 5000223" }).click();
  await page
    .getByRole("button", { name: "Save investigation", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Add to shortlist", exact: true })
    .click();
  await create(page, title);
  await page
    .getByLabel("Research notes")
    .fill("Composition model is phase agnostic.");
  await page.getByRole("button", { name: "Save project", exact: true }).click();
  const backup = JSON.parse(await file(page, "Export saved project JSON"));
  expect(backup.contract).toBe("anisometric-project-v1");
  await page.reload();
  let scientific = 0;
  page.on("request", (r) => {
    if (
      r.method() === "POST" &&
      /\/v1\/(predictions|projections|periodic-summary|analogue-networks|comparisons)/.test(
        r.url(),
      )
    )
      scientific++;
  });
  await page
    .getByRole("button", { name: "Open " + title, exact: true })
    .click();
  await expect(page.getByLabel("Research notes")).toHaveValue(
    "Composition model is phase agnostic.",
  );
  await page.getByRole("button", { name: /Experimental shortlist/ }).click();
  await page.getByRole("button", { name: "Reopen TiO2", exact: true }).click();
  await expect(page.locator(".hero-number")).toHaveText(
    actual.results[0].point.base.toFixed(2) + "eV",
  );
  await expect(page.locator(".viewer-source-tag")).toContainText("5000223");
  expect(scientific).toBe(0);
  await capture(page, "saved-investigation");
});

test("generated screening configuration, ranking and exploration snapshot survive reopening", async ({
  page,
}) => {
  const title = unique("Screening");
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
    .selectOption("generate");
  await page.locator("details.source-finder").waitFor({ state: "attached" });
  await page.evaluate(() =>
    document
      .querySelectorAll("details.source-finder")
      .forEach((d) => ((d as HTMLDetailsElement).open = true)),
  );
  await page
    .getByRole("button", { name: "Prepare candidate population", exact: true })
    .click();
  await expect(page.locator(".prepared-population")).toBeVisible();
  await page
    .getByRole("button", { name: "Predict candidate pool", exact: true })
    .click();
  await expect(page.locator(".candidate-detail")).toBeVisible();
  await page.getByLabel("Ranking population mode").selectOption("research");
  await expect(
    page.getByRole("button", { name: "Compare supported strategies" }),
  ).toBeEnabled();
  await page
    .getByRole("button", { name: "Compare supported strategies" })
    .click();
  await expect(page.locator(".strategy-comparison")).toBeVisible();
  const ranking = await file(page, "Export ranking CSV");
  expect(ranking).toContain("historical_snapshot_not_reverified");
  await page
    .getByRole("button", { name: "Explore candidate pool", exact: true })
    .click();
  await expect(page.locator(".live-projection")).toBeVisible();
  await page
    .getByRole("button", { name: "Periodic table", exact: true })
    .click();
  await create(page, title);
  const backup = JSON.parse(await file(page, "Export saved project JSON"));
  expect(backup.document.state.recipe.source).toBe("generate");
  await page.reload();
  await page
    .getByRole("button", { name: "Open " + title, exact: true })
    .click();
  let requests = 0;
  page.on("request", (r) => {
    if (
      r.method() === "POST" &&
      r.url().includes(`:${process.env.VITE_SCIENTIFIC_API_PORT ?? "8771"}/v1/`)
    )
      requests++;
  });
  await page.getByRole("button", { name: "Discover", exact: true }).click();
  await page.locator("details.source-finder").waitFor({ state: "attached" });
  await page.evaluate(() =>
    document
      .querySelectorAll("details.source-finder")
      .forEach((d) => ((d as HTMLDetailsElement).open = true)),
  );
  await expect(
    page.getByLabel("Candidate source", { exact: true }),
  ).toHaveValue("generate");
  expect(await file(page, "Export ranking CSV")).toBe(ranking);
  await page
    .getByRole("button", { name: "Explore candidate pool", exact: true })
    .click();
  await expect(page.locator(".live-periodic")).toBeVisible();
  expect(requests).toBe(0);
  await capture(page, "saved-periodic");
});

test("compatible comparison leads to shortlist and mixed-property comparison is blocked", async ({
  page,
}) => {
  await predict(page, "ZnO");
  await page.getByRole("button", { name: "Add to comparison" }).click();
  await predict(page, "GaAs");
  await page.getByRole("button", { name: "Add to comparison" }).click();
  await page.getByRole("button", { name: "Compare", exact: true }).click();
  await expect(page.getByLabel("Material comparison table")).toBeVisible();
  await expect(page.locator(".material-comparison")).toContainText(
    "Prediction interval",
  );
  await page
    .getByRole("button", { name: "Add to shortlist", exact: true })
    .first()
    .click();
  await expect(
    page.getByRole("button", { name: /Experimental shortlist, 1/ }),
  ).toBeVisible();
  await capture(page, "comparison-desktop");
  await predict(page, "MgB2", "critical_temperature_K");
  await page.getByRole("button", { name: "Add to comparison" }).click();
  await page.getByRole("button", { name: "Compare", exact: true }).click();
  await expect(page.locator(".material-comparison [role=alert]")).toContainText(
    "cannot be compared",
  );
  await expect(page.getByLabel("Material comparison table")).toHaveCount(0);
});

test("unavailable project service retains draft and recovery import cannot become verified evidence", async ({
  page,
}) => {
  await predict(page, "ZnO");
  await page
    .getByRole("button", { name: "Save investigation", exact: true })
    .click();
  await projects(page);
  await page.getByLabel("Research notes").fill("Keep this draft.");
  await page.route("**/projects/v1/create", (r) => r.abort());
  await page
    .getByRole("button", { name: "Create project from session" })
    .click();
  await expect(page.locator(".research-projects [role=alert]")).toContainText(
    "project_storage",
  );
  const recovery = await file(page, "Export current recovery draft");
  await page.unroute("**/projects/v1/create");
  await page.getByLabel("Import research project").setInputFiles({
    name: "draft.json",
    mimeType: "application/json",
    buffer: Buffer.from(recovery),
  });
  await expect(page.locator(".project-status")).toContainText(
    "not re-verified",
  );
  await expect(page.getByLabel("Research notes")).toHaveValue(
    "Keep this draft.",
  );
  const backup = JSON.parse(await file(page, "Export saved project JSON"));
  backup.document.state.notes = "tampered";
  await page.getByLabel("Import research project").setInputFiles({
    name: "bad.json",
    mimeType: "application/json",
    buffer: Buffer.from(JSON.stringify(backup)),
  });
  await expect(page.locator(".research-projects [role=alert]")).toContainText(
    "checksum",
  );
  await expect(page.getByLabel("Research notes")).toHaveValue(
    "Keep this draft.",
  );
});

test("project rename and recoverable deletion preserve records", async ({
  page,
}) => {
  await page.goto("/");
  const title = unique("Lifecycle");
  await create(page, title);
  const renamed = title + " renamed";
  await page.getByLabel("Project name", { exact: true }).fill(renamed);
  await page
    .getByRole("button", { name: "Rename project", exact: true })
    .click();
  await expect(page.locator(".project-status")).toContainText(renamed);
  const card = page
    .locator(".project-list article")
    .filter({ has: page.getByRole("heading", { name: renamed, exact: true }) });
  await card
    .getByRole("button", { name: "Delete project (recoverable)", exact: true })
    .click();
  await expect(card).toContainText("in local trash");
  await card
    .getByRole("button", { name: "Restore project", exact: true })
    .click();
  await expect(
    card.getByRole("button", { name: "Open " + renamed, exact: true }),
  ).toBeEnabled();
});

test("narrow mobile synthetic project/comparison preview has no scientific or project API requests", async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 850 });
  await page.goto("/research-preview.html");
  const api: string[] = [];
  page.on("request", (r) => {
    if (/\/v1\//.test(r.url())) api.push(r.url());
  });
  await expect(page.locator(".fixture-banner")).toContainText(
    "SYNTHETIC DESIGN PREVIEW",
  );
  await page
    .getByRole("button", { name: "Create project from session" })
    .click();
  await expect(page.locator(".research-projects")).toContainText(
    "Project created",
  );
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  ).toBe(true);
  await capture(page, "projects-preview-320");
  await page.getByRole("button", { name: "Comparison", exact: true }).click();
  await expect(page.getByLabel("Material comparison table")).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  ).toBe(true);
  await capture(page, "comparison-preview-320");
  expect(api).toEqual([]);
});

test("local CIF attachment reopens and exports exact bytes with structural service unavailable", async ({
  page,
}) => {
  const title = unique("CIF attachment");
  await predict(page, "ZnO");
  const original = await fs.readFile(
    path.resolve("public/structures/cod/2300450.cif"),
  );
  await page.getByRole("button", { name: "Change structure" }).click();
  await page.getByLabel("Import local CIF").setInputFiles({
    name: "reference.cif",
    mimeType: "chemical/x-cif",
    buffer: original,
  });
  await expect(page.locator(".saved-cif-status")).toBeVisible();
  await page
    .getByRole("button", { name: "Save investigation", exact: true })
    .click();
  await create(page, title);
  const backup = JSON.parse(await file(page, "Export saved project JSON"));
  const attached = Object.values(backup.document.state.structures) as {
    cifBase64: string;
  }[];
  expect(Buffer.from(attached[0].cifBase64, "base64")).toEqual(original);
  await page.reload();
  await page
    .getByRole("button", { name: "Open " + title, exact: true })
    .click();
  await page.route("**/structures/v1/**", (r) => r.abort());
  await page.getByRole("button", { name: /Experimental shortlist/ }).click();
  await page.getByRole("button", { name: "Reopen ZnO", exact: true }).click();
  await expect(
    page.locator("[data-testid=dynamic-structure-provenance]"),
  ).toContainText("User-supplied local CIF");
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export CIF" }).click();
  const bytes = await fs.readFile((await (await download).path())!);
  expect(bytes).toEqual(original);
});

test("two tabs reject stale project saves without discarding the losing draft", async ({
  page,
  context,
}) => {
  await page.goto("/");
  const title = unique("Two tabs");
  await create(page, title);
  const other = await context.newPage();
  other.on("dialog", (d) => void d.accept());
  await other.goto("/#projects");
  await other
    .getByRole("button", { name: "Open " + title, exact: true })
    .click();
  await page.getByLabel("Research notes").fill("First tab committed.");
  await page.getByRole("button", { name: "Save project", exact: true }).click();
  await expect(page.locator(".research-projects")).toContainText(
    "Research snapshot saved",
  );
  await other
    .getByLabel("Research notes")
    .fill("Second tab draft must survive.");
  await other
    .getByRole("button", { name: "Save project", exact: true })
    .click();
  await expect(other.locator(".research-projects [role=alert]")).toContainText(
    "project_conflict",
  );
  await expect(other.getByLabel("Research notes")).toHaveValue(
    "Second tab draft must survive.",
  );
  await other.close();
});

test("canonical shortlist retains source sightings across prepared populations", async ({
  page,
}) => {
  await page.goto("/#discover");
  await expect(
    page.getByRole("button", { name: "Predict candidate pool", exact: true }),
  ).toBeEnabled();
  await page.getByLabel("Candidate formulas or CSV").fill("ZnO");
  await page.locator("details.source-finder").waitFor({ state: "attached" });
  await page.evaluate(() =>
    document
      .querySelectorAll("details.source-finder")
      .forEach((d) => ((d as HTMLDetailsElement).open = true)),
  );
  await page
    .getByRole("button", { name: "Prepare candidate population", exact: true })
    .click();
  await expect(page.locator(".prepared-population")).toBeVisible();
  await page
    .getByRole("button", { name: "Predict candidate pool", exact: true })
    .click();
  await expect(page.locator(".candidate-detail")).toBeVisible();
  await page
    .locator(".candidate-list")
    .getByRole("button", { name: "Add to shortlist", exact: true })
    .click();
  await page.getByLabel("Candidate formulas or CSV").fill("Zn2O2");
  await page.locator("details.source-finder").waitFor({ state: "attached" });
  await page.evaluate(() =>
    document
      .querySelectorAll("details.source-finder")
      .forEach((d) => ((d as HTMLDetailsElement).open = true)),
  );
  await page
    .getByRole("button", { name: "Prepare candidate population", exact: true })
    .click();
  await expect(page.locator(".prepared-population")).toBeVisible();
  await page
    .getByRole("button", { name: "Predict candidate pool", exact: true })
    .click();
  await expect(page.locator(".candidate-detail")).toBeVisible();
  await page
    .getByRole("button", { name: "Inspect material", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Attach this source sighting", exact: true })
    .click();
  await page.getByRole("button", { name: /Experimental shortlist, 1/ }).click();
  await expect(page.locator(".planner .candidate-provenance")).toHaveCount(2);
  const manifest = JSON.parse(
    await file(page, "Export shortlist provenance JSON"),
  );
  expect(manifest.sightings).toHaveLength(2);
  expect(
    new Set(
      manifest.sightings.map((s: { population_id: string }) => s.population_id),
    ).size,
  ).toBe(2);
});

test("saved phase references remain attached to distinct investigations of one composition", async ({
  page,
}) => {
  await predict(page, "TiO2");
  await page.getByRole("button", { name: "Anatase COD 5000223" }).click();
  await page.getByRole("button", { name: "Add to comparison" }).click();
  await page.getByRole("button", { name: "Rutile COD 9009083" }).click();
  await page.getByRole("button", { name: "Add to comparison" }).click();
  await page.getByRole("button", { name: "Compare", exact: true }).click();
  await expect(page.getByLabel("Material comparison table")).toBeVisible();
  const table = page.getByLabel("Material comparison table");
  await expect(table).toContainText("5000223");
  await expect(table).toContainText("9009083");
  await page.getByText("Technical comparison", { exact: true }).click();
  await expect(page.getByLabel("Technical comparison table")).toContainText(
    "Conditions apply to the reference only",
  );
  await table
    .getByRole("button", { name: "Inspect TiO2", exact: true })
    .first()
    .click();
  await expect(page.locator(".viewer-source-tag")).toContainText("5000223");
});

test("named shortlists preserve their own candidates and selection notes", async ({
  page,
}) => {
  await predict(page, "ZnO");
  await page
    .getByRole("button", { name: "Add to shortlist", exact: true })
    .click();
  await page.getByRole("button", { name: /Experimental shortlist/ }).click();
  await page
    .getByLabel("Selection note ZnO")
    .fill("Retain source qualification.");
  page.removeAllListeners("dialog");
  page.on(
    "dialog",
    (d) =>
      void d.accept(d.type() === "prompt" ? "Secondary candidates" : undefined),
  );
  await page.getByRole("button", { name: "New named shortlist" }).click();
  await expect(page.getByLabel("Active shortlist")).toHaveValue(
    "Secondary candidates",
  );
  await expect(
    page.getByRole("heading", { name: "No shortlisted compositions" }),
  ).toBeVisible();
  await page.getByLabel("Active shortlist").selectOption("Main shortlist");
  await expect(page.getByLabel("Selection note ZnO")).toHaveValue(
    "Retain source qualification.",
  );
  const title = unique("Lists");
  await create(page, title);
  await page.reload();
  await page
    .getByRole("button", { name: "Open " + title, exact: true })
    .click();
  await page.getByRole("button", { name: /Experimental shortlist/ }).click();
  await expect(page.getByLabel("Selection note ZnO")).toHaveValue(
    "Retain source qualification.",
  );
  await page
    .getByLabel("Active shortlist")
    .selectOption("Secondary candidates");
  await expect(
    page.getByRole("heading", { name: "No shortlisted compositions" }),
  ).toBeVisible();
});
