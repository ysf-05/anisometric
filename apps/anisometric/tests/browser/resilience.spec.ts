import { test, expect, type Page } from "@playwright/test";
import bandgapSuccess from "../../../../inference/fixtures/v1/bandgap_success.json" with { type: "json" };

// Self-contained: every scientific request is answered by this file, so the
// suite needs no model bundle.
const property = "experimental_bandgap_eV";
const modelVersion = "test";
const registry = {
  schema_version: "2.0.0",
  properties: [property, "critical_temperature_K"].map((property_id) => ({
    property_id,
    model_version: modelVersion,
    capabilities: ["base"],
  })),
};
const canonical: Record<string, string> = {
  ZnO: "O:1/2|Zn:1/2",
  OZn: "O:1/2|Zn:1/2",
  GaN: "Ga:1/2|N:1/2",
};
type Row = (typeof bandgapSuccess.payload.results)[number];
const rows = (formulas: string[]): Row[] =>
  formulas.map((formula, index) => ({
    ...bandgapSuccess.payload.results[0],
    row_index: index,
    original_formula: formula,
    canonical_id: canonical[formula] ?? `${formula}:1`,
  }));

async function serve(page: Page, change: (rows: Row[]) => unknown = (r) => r) {
  await page.route("**/structures/v1/**", (route) => route.abort());
  await page.route("**/v1/properties", (route) =>
    route.fulfill({ json: registry }),
  );
  await page.route("**/v1/predictions", (route) => {
    const request = route.request().postDataJSON();
    const results = rows(
      request.candidates.map((c: { formula: string }) => c.formula),
    );
    return route.fulfill({
      json: {
        ...bandgapSuccess.payload,
        mode: "live",
        property_id: request.property_id,
        model_version: request.model_version,
        summary: {
          ...bandgapSuccess.payload.summary,
          input_rows: results.length,
          valid_rows: results.length,
        },
        results: change(results),
      },
    });
  });
}
async function investigate(page: Page, formula: string) {
  const input = page.getByRole("combobox", { name: "Chemical formula" });
  await input.fill(formula);
  await input.press("Enter");
}

for (const [name, change] of [
  ["a non-finite value", (r: Row[]) => [{ ...r[0], point: { base: 1e308 } }]],
  ["a missing point", (r: Row[]) => [{ ...r[0], point: null }]],
  ["a null row", () => [null]],
  ["no rows", () => []],
  [
    "a non-text formula",
    (r: Row[]) => [{ ...r[0], original_formula: { nested: true } }],
  ],
  ["results that are not a list", () => "results"],
] as [string, (rows: Row[]) => unknown][])
  test(`a 200 response with ${name} is refused without blanking the page`, async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await serve(page, change);
    await page.goto("/#analysis");
    await investigate(page, "ZnO");
    await expect(page.getByRole("alert")).toContainText(
      /could not read|Nothing was shown/,
    );
    await expect(page.locator(".hero-number")).toHaveCount(0);
    await expect(page.locator("body")).not.toContainText(
      /\[object Object\]|NaN|Infinity|1e\+308/,
    );
    await expect(
      page.getByRole("navigation", { name: "Main navigation" }),
    ).toBeVisible();
    expect(errors).toEqual([]);
  });

test("a render failure shows a recoverable page instead of a blank one", async ({
  page,
}) => {
  await serve(page);
  // A stored draft passes the shape check but breaks while rendering.
  await page.addInitScript(() => {
    if (sessionStorage.getItem("seeded")) return;
    sessionStorage.setItem("seeded", "1");
    localStorage.setItem(
      "anisometric.sessionDraft",
      JSON.stringify({
        state: {
          version: 1,
          formula: "ZnO",
          notes: "kept",
          comparisons: [],
          lists: {},
          structures: {},
          investigations: [],
          screenings: [],
          shortlist: {},
          response: null,
          discoverySession: 7,
        },
        packets: {},
      }),
    );
  });
  await page.goto("/#discover");
  const failure = page.getByRole("alert").filter({
    hasText: "Something went wrong displaying this page.",
  });
  // Either the draft is rejected outright or the boundary catches the render.
  if (await failure.isVisible().catch(() => false)) {
    await failure
      .getByRole("button", { name: "Reset and return home" })
      .click();
    await expect(failure).toHaveCount(0);
  }
  await expect(
    page.getByRole("navigation", { name: "Main navigation" }),
  ).toBeVisible();
});

test("unsaved work survives a reload and can be discarded", async ({
  page,
}) => {
  await serve(page);
  await page.goto("/#analysis");
  await investigate(page, "ZnO");
  await expect(page.locator(".hero-number")).toBeVisible();
  await page.getByRole("button", { name: "Add to shortlist" }).first().click();
  await expect
    .poll(() =>
      page.evaluate(() => !!localStorage.getItem("anisometric.sessionDraft")),
    )
    .toBe(true);
  await page.reload();
  const restored = page.locator(".draft-restored");
  await expect(restored).toBeVisible();
  await expect(page.locator(".hero-number")).toBeVisible();
  await page.getByRole("button", { name: /Experimental shortlist, 1/ }).click();
  await expect(page.locator(".planner")).toContainText("ZnO");
  await page.reload();
  await page.getByRole("button", { name: "Start a new session" }).click();
  await expect(page.locator(".hero-number")).toHaveCount(0);
  await page.reload();
  await expect(page.locator(".draft-restored")).toHaveCount(0);
  await expect(page.locator(".hero-number")).toHaveCount(0);
});

test("Compare lists a material once and refuses to compare it with itself", async ({
  page,
}) => {
  await serve(page);
  await page.goto("/#analysis");
  await investigate(page, "ZnO");
  await expect(page.locator(".hero-number")).toBeVisible();
  await page.getByRole("button", { name: "Add to shortlist" }).first().click();
  await page.getByRole("button", { name: "Compare materials" }).click();
  const comparison = page.locator(".material-comparison");
  await expect(comparison.getByRole("checkbox")).toHaveCount(1);
  const add = comparison.getByLabel("Add a material");
  // The same composition written differently is still the same material.
  await add.fill("OZn");
  await add.press("Enter");
  await expect(comparison).toContainText(/same composition|already in/);
  await expect(comparison.getByRole("checkbox")).toHaveCount(1);
  await add.fill("GaN");
  await add.press("Enter");
  await expect(comparison.getByRole("checkbox")).toHaveCount(2);
  await expect(comparison.getByRole("checkbox", { checked: true })).toHaveCount(
    2,
  );
  // Values are rounded for reading, not printed at full float precision.
  await expect(comparison.locator("table").first()).not.toContainText(
    /\d\.\d{5,}/,
  );
});

test("shortlist changes are announced, reversible and expose their state", async ({
  page,
}) => {
  await serve(page);
  await page.goto("/#analysis");
  await investigate(page, "ZnO");
  await expect(page.locator(".hero-number")).toBeVisible();
  const toggle = page
    .locator(".analysis")
    .getByRole("button", { name: /Add to shortlist|In shortlist/ })
    .first();
  await expect(toggle).toHaveAttribute("aria-pressed", "false");
  await toggle.click();
  await expect(toggle).toHaveAttribute("aria-pressed", "true");
  await expect(toggle).toHaveAccessibleDescription("Remove ZnO from shortlist");
  await expect(page.locator('[aria-live="polite"]').first()).toContainText(
    /ZnO added to/,
  );
  await toggle.click();
  const toast = page.locator(".undo-toast");
  await expect(toast).toContainText("removed from");
  await toast.getByRole("button", { name: "Undo" }).click();
  await expect(toggle).toHaveAttribute("aria-pressed", "true");
  await expect(toast).toHaveCount(0);
});

test("a prediction in flight shows progress and can be cancelled", async ({
  page,
}) => {
  await serve(page);
  await page.route("**/v1/predictions", () => new Promise(() => {}));
  await page.goto("/#analysis");
  await investigate(page, "ZnO");
  const pending = page.locator(".prediction-pending");
  await expect(pending.getByRole("status")).toContainText(
    "Calculating prediction",
  );
  await expect(pending.locator(".prediction-skeleton")).toBeVisible();
  await pending.getByRole("button", { name: "Cancel" }).click();
  await expect(pending).toHaveCount(0);
  await expect(page.locator(".hero-number")).toHaveCount(0);
  await expect(
    page.getByRole("combobox", { name: "Chemical formula" }),
  ).toHaveValue("ZnO");
});

test("keyboard users can return to navigation from any workspace", async ({
  page,
}) => {
  await serve(page);
  await page.goto("/#analysis");
  for (const view of ["Discover", "Explore"]) {
    await page
      .getByRole("navigation", { name: "Main navigation" })
      .getByRole("button", { name: view, exact: true })
      .click();
    await expect(page.locator("#main")).toBeFocused();
    await page.keyboard.press("Tab");
    await expect(
      page.getByRole("link", { name: "Skip to navigation" }),
    ).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(
      page
        .getByRole("navigation", { name: "Main navigation" })
        .getByRole("button")
        .first(),
    ).toBeFocused();
  }
});

test("mobile Discover keeps its steps on one row and its plot readable", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await serve(page);
  for (const theme of ["light", "dark"]) {
    await page.addInitScript(
      (value) => localStorage.setItem("anisometric.theme", value),
      theme,
    );
    await page.goto("/#discover");
    const steps = page.locator(".stage-nav a");
    await expect(steps).toHaveCount(4);
    const boxes = await steps.evaluateAll((items) =>
      items.map((item) => item.getBoundingClientRect().toJSON()),
    );
    expect(new Set(boxes.map((box) => Math.round(box.top))).size).toBe(1);
    for (const box of boxes) expect(box.height).toBeGreaterThanOrEqual(44);
    const chrome = await page.evaluate(() => {
      const height = (selector: string) =>
        document.querySelector(selector)!.getBoundingClientRect().height;
      const header = document.querySelector(".app-header")!;
      return {
        used: height(".app-header") + height(".stage-nav"),
        background: getComputedStyle(header).backgroundColor,
        overflow:
          document.documentElement.scrollWidth -
          document.documentElement.clientWidth,
      };
    });
    // Header and stepper together stay under a quarter of the viewport.
    expect(chrome.used).toBeLessThan(844 * 0.25);
    expect(chrome.background).not.toMatch(/rgba\(.*, 0(\.\d+)?\)$/);
    expect(chrome.overflow).toBeLessThanOrEqual(0);
    await page.locator("#live-candidate-pool").fill("ZnO\nGaN\nSi\nGaAs");
    await page.getByRole("button", { name: "Predict candidate pool" }).click();
    const track = page.locator(".pool-scroll .pool-track").first();
    await expect(track).toBeVisible();
    expect((await track.boundingBox())!.width).toBeGreaterThan(220);
  }
});
