/** interface regressions: element colours, comparison journey, analogue states, layouts. */
import { test, expect, type Page } from "@playwright/test";

const formula = (page: Page) =>
  page.getByRole("combobox", { name: "Chemical formula" }).first();
async function investigate(page: Page, value: string) {
  const pending = page.waitForResponse(
    (r) => r.url().endsWith("/v1/predictions") && r.status() === 200,
  );
  await formula(page).fill(value);
  await formula(page).press("Escape");
  await formula(page).press("Enter");
  const result = await (await pending).json();
  await expect(page.locator(".material-head h1")).toHaveText(value);
  // Let the independent structure panel settle before interacting below it.
  await expect(
    page.locator(".viewer-source-tag, .structure-unavailable").first(),
  ).toBeVisible();
  return result;
}
async function start(page: Page) {
  await page.goto("/#analysis");
  await expect(
    page.getByRole("button", { name: "Investigate formula" }),
  ).toBeEnabled();
}
/** TEST ONLY: controlled ordered P1 cells used to exercise display colours. */
function cif(name: string, sites: [string, number, number, number][]) {
  return Buffer.from(
    `data_${name}\n_cell_length_a 4\n_cell_length_b 4\n_cell_length_c 4\n_cell_angle_alpha 90\n_cell_angle_beta 90\n_cell_angle_gamma 90\n_space_group_name_H-M_alt 'P 1'\nloop_\n_atom_site_label\n_atom_site_type_symbol\n_atom_site_fract_x\n_atom_site_fract_y\n_atom_site_fract_z\n_atom_site_occupancy\n` +
      sites
        .map(([e, x, y, z], i) => `${e}${i + 1} ${e} ${x} ${y} ${z} 1`)
        .join("\n") +
      "\n",
  );
}
async function legend(page: Page) {
  return page.locator(".crystal-legend i[data-element]").evaluateAll((items) =>
    items.map((i) => ({
      element: (i as HTMLElement).dataset.element!,
      colour: (i as HTMLElement).dataset.colour!,
      rendered: getComputedStyle(i).backgroundColor,
    })),
  );
}
const rgb = (hex: string) =>
  `rgb(${parseInt(hex.slice(1, 3), 16)}, ${parseInt(hex.slice(3, 5), 16)}, ${parseInt(hex.slice(5, 7), 16)})`;

for (const [name, sites] of [
  [
    "CdSe",
    [
      ["Cd", 0, 0, 0],
      ["Se", 0.5, 0.5, 0.5],
    ],
  ],
  [
    "CuInSe2",
    [
      ["Cu", 0, 0, 0],
      ["In", 0.5, 0.5, 0],
      ["Se", 0.25, 0.25, 0.5],
      ["Se", 0.75, 0.75, 0.5],
    ],
  ],
  [
    "BaTiO3",
    [
      ["Ba", 0, 0, 0],
      ["Ti", 0.5, 0.5, 0.5],
      ["O", 0.5, 0.5, 0],
      ["O", 0.5, 0, 0.5],
      ["O", 0, 0.5, 0.5],
    ],
  ],
] as [string, [string, number, number, number][]][]) {
  test(`${name}: every element has its own colour and legend matches the inspector`, async ({
    page,
  }) => {
    await start(page);
    await investigate(page, name);
    await page.getByRole("button", { name: "Change structure" }).click();
    await page.getByLabel("Import local CIF", { exact: true }).setInputFiles({
      name: `${name}.cif`,
      mimeType: "chemical/x-cif",
      buffer: cif(name, sites),
    });
    await expect(page.locator(".viewer-source-tag")).toHaveText(
      "User-supplied CIF",
    );
    await expect(page.locator(".crystal-canvas canvas")).toHaveAttribute(
      "data-renderer",
      "ready",
    );
    const entries = await legend(page);
    const elements = [...new Set(sites.map((s) => s[0]))].sort();
    expect(entries.map((e) => e.element).sort()).toEqual(elements);
    expect(new Set(entries.map((e) => e.colour)).size).toBe(elements.length);
    for (const e of entries) {
      expect(e.colour).not.toBe("#aab7bd");
      expect(e.rendered).toBe(rgb(e.colour));
    }
    // Site inspector swatch uses the same colour as the legend.
    await page.getByText("Atomic site inspector").click();
    const select = page.getByLabel("Inspect atomic site");
    await select.selectOption({ index: 1 });
    const picked = await select.evaluate(
      (s: HTMLSelectElement) => s.options[s.selectedIndex].text.split(" ")[0],
    );
    const swatch = await page
      .locator(".crystal-inspector summary i[data-colour]")
      .getAttribute("data-colour");
    expect(swatch).toBe(entries.find((e) => e.element === picked)!.colour);
    // Visibility controls keep their element colour.
    await page
      .getByRole("button", { name: `Show ${elements[0]} sites` })
      .click();
    expect((await legend(page)).map((e) => e.colour)).toEqual(
      entries.map((e) => e.colour),
    );
  });
}

test("Compare materials opens a populated comparison and adds a second material", async ({
  page,
}) => {
  await start(page);
  const zno = await investigate(page, "ZnO");
  const point = await page.locator(".hero-number").innerText();
  const predictions: string[] = [];
  page.on("request", (r) => {
    if (r.url().endsWith("/v1/predictions"))
      predictions.push(JSON.parse(r.postData()!).candidates[0].formula);
  });
  await page.getByRole("button", { name: "Compare materials" }).click();
  await expect(page).toHaveURL(/#compare$/);
  await expect(page.getByRole("checkbox", { name: /ZnO/ })).toBeChecked();
  const add = page.getByRole("combobox", { name: "Add a material" });
  const status = page.locator("#comparison-add-status");
  // Invalid input, same formula and an equivalent composition are refused.
  await add.fill("Xq2");
  await add.press("Enter");
  await expect(status).toContainText("could not be predicted");
  await add.fill("ZnO");
  await add.press("Enter");
  await expect(status).toContainText("already in this comparison");
  await add.fill("Zn2O2");
  await add.press("Enter");
  await expect(status).toContainText("same composition as ZnO");
  // Autocomplete selects and adds a second material.
  await add.fill("GaA");
  await add.press("ArrowDown");
  await add.press("Enter");
  await expect(status).toContainText("GaAs added to the comparison");
  const table = page.getByLabel("Material comparison table");
  await expect(table.locator("thead th")).toHaveCount(3);
  await expect(table).toContainText("GaAs");
  // The saved ZnO prediction was not recalculated.
  expect(predictions).toEqual(["Xq2", "Zn2O2", "GaAs"]);
  await expect(table).toContainText(zno.results[0].point.base.toPrecision(6));
  await page.getByRole("button", { name: "Investigate", exact: true }).click();
  expect(await page.locator(".hero-number").innerText()).toBe(point);
  await expect(
    page.getByRole("button", { name: "Open comparison" }),
  ).toBeVisible();
});

test("analogue states: eligible list, genuine ineligibility and missing output", async ({
  page,
}) => {
  await start(page);
  await investigate(page, "GaN");
  const card = page.locator(".analogue-card");
  await expect(card).toHaveAttribute("data-analogue-state", "eligible");
  await expect(card.locator(".analogue-list li")).toHaveCount(3);
  // Version 2 relationships are descriptive: the closest is marked, nothing adjusts.
  await expect(card.locator(".analogue-list li.selected")).toContainText(
    "closest",
  );
  await expect(card).toContainText("never change the prediction");
  await investigate(page, "YBa2Cu3O7");
  await expect(card).toHaveAttribute("data-analogue-state", "ineligible");
  await expect(card).toContainText("None in the training data");
  await investigate(page, "ZnO");
  await expect(
    card.getByRole("button", { name: "Investigate ZnS", exact: true }),
  ).toBeVisible();
  await card
    .getByRole("button", { name: "Investigate ZnS", exact: true })
    .click();
  await expect(page.locator(".material-head h1")).toHaveText("ZnS");
  // A response without analogue output is shown as missing, not as ineligible.
  await page.route("**/v1/predictions", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    body.results[0].analogue = null;
    body.results[0].unavailable = {
      analogue: "Controlled regression: analogue output withheld.",
    };
    await route.fulfill({ response, json: body });
  });
  await investigate(page, "MgO");
  await expect(card).toHaveAttribute("data-analogue-state", "missing");
  await expect(card).toContainText("analogue output withheld");
  await expect(page.locator(".hero-number")).toBeVisible();
});

for (const width of [390, 320]) {
  test(`Discover and Explore fit and keep actions reachable at ${width}px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/#discover");
    await page
      .getByRole("button", { name: "Predict candidate pool", exact: true })
      .click();
    await expect(page.locator(".discovery-overview")).toBeVisible();
    const fits = () =>
      page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
    expect(await fits()).toBe(true);
    const button = page
      .getByLabel("Candidate batch results")
      .getByRole("button", { name: "Add to shortlist" })
      .first();
    const box = (await button.boundingBox())!;
    expect(box.x + box.width).toBeLessThanOrEqual(width);
    await page.getByRole("button", { name: "Explore candidate pool" }).click();
    await expect(page.locator(".live-projection")).toBeVisible();
    expect(await fits()).toBe(true);
    for (const name of ["Zoom projection in", "Pan projection down"]) {
      const b = (await page.getByRole("button", { name }).boundingBox())!;
      expect(b.x + b.width).toBeLessThanOrEqual(width);
    }
  });
}
