import { test, expect } from "@playwright/test";
import bandgapSuccess from "../../../../inference/fixtures/v1/bandgap_success.json" with { type: "json" };
import invalidFormula from "../../../../inference/fixtures/v1/invalid_formula.json" with { type: "json" };
import curatedStructures from "../../src/integration/curatedStructures.json" with { type: "json" };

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

test("hosted projects reopen saved Investigate and Compare results without a registry", async ({
  page,
}) => {
  test.skip(!process.env.ANISOMETRIC_TEST_HOSTED, "Requires a hosted preview");
  page.on("dialog", (dialog) => void dialog.accept());
  await page.route("**/structures/v1/**", (route) => route.abort());
  await page.route("**/v1/predictions", (route) => {
    const request = route.request().postDataJSON();
    const formula = request.candidates[0].formula;
    return route.fulfill({
      json: {
        ...bandgapSuccess.payload,
        mode: "live",
        model_version: request.model_version,
        results: bandgapSuccess.payload.results.map((row) => ({
          ...row,
          original_formula: formula,
          canonical_id: formula === "ZnO" ? row.canonical_id : "Mg:1/2|O:1/2",
        })),
      },
    });
  });
  await page.goto("/#analysis");
  await expect(
    page.getByRole("button", { name: "Investigate formula" }),
  ).toBeEnabled();
  const input = page.getByRole("combobox", { name: "Chemical formula" });
  for (const formula of ["MgO", "ZnO"]) {
    await input.fill(formula);
    await input.press("Enter");
    await expect(page.locator(".hero-number")).toBeVisible();
    await page.getByRole("button", { name: "Compare materials" }).click();
    await page
      .getByRole("button", { name: "Investigate", exact: true })
      .click();
  }
  await page.getByRole("button", { name: "Projects", exact: true }).click();
  await page.getByLabel("Project name").fill("Offline evidence");
  await page
    .getByRole("button", { name: "Create project from session" })
    .click();
  await expect(
    page.getByRole("heading", { name: "Offline evidence" }),
  ).toBeVisible();
  await page.route(
    /\/(?:registry\.json|assets\/registry-[\w-]+\.js)(?:\?.*)?$/,
    (route) => route.abort(),
  );
  await page.route("**/v1/predictions", (route) => route.abort());
  await page.reload();
  await expect(page.locator(".mode-indicator")).toHaveText("Unavailable");
  await page.getByRole("button", { name: "Open Offline evidence" }).click();
  await expect(
    page.getByText(/Opened\. Results are shown exactly as saved/),
  ).toBeVisible();
  await page.getByRole("button", { name: "Investigate", exact: true }).click();
  await expect(page.locator(".hero-number")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Investigate formula" }),
  ).toHaveCount(0);
  await page.getByRole("button", { name: "Compare", exact: true }).click();
  await expect(
    page.getByRole("region", { name: "Material comparison table" }),
  ).toBeVisible();
  await expect(page.getByLabel("Add a material")).toHaveCount(0);
  await page.getByRole("button", { name: "Inspect MgO" }).click();
  await expect(page.locator(".hero-number")).toBeVisible();
});

test("Projects distinguishes loading, unavailability and an empty library", async ({
  page,
}) => {
  await page.route("**/v1/properties", (route) =>
    route.fulfill({ json: registry }),
  );
  let release!: () => void;
  const waiting = new Promise<void>((resolve) => {
    release = resolve;
  });
  let available = false;
  let successfulCalls = 0;
  await page.route("**/projects/v1/list", async (route) => {
    if (!available) {
      await waiting;
      await route.abort();
    } else {
      successfulCalls++;
      await route.fulfill({ json: { projects: [] } });
    }
  });
  await page.goto("/#projects");
  const panel = page.locator(".research-projects");
  const empty = panel.getByText("No saved projects yet.");
  await expect(panel.getByRole("status")).toHaveText("Loading saved projects…");
  await expect(empty).toHaveCount(0);
  release();
  await expect(panel.getByRole("alert")).toContainText(
    "Could not load saved projects.",
  );
  await expect(empty).toHaveCount(0);
  available = true;
  await panel.getByRole("button", { name: "Refresh project list" }).click();
  await expect(empty).toBeVisible();
  await expect(panel.getByRole("alert")).toHaveCount(0);
  expect(successfulCalls).toBe(1);
});

test("Discover opens one CSV picker from the keyboard and skips the hidden file input", async ({
  page,
}) => {
  await page.route("**/v1/properties", (route) =>
    route.fulfill({ json: registry }),
  );
  await page.goto("/#discover");
  const upload = page.getByRole("button", { name: "Import CSV" });
  await upload.focus();
  await page.keyboard.press("Tab");
  const input = page.locator("#live-candidate-pool");
  await expect(input).toBeFocused();
  await upload.focus();
  const picking = page.waitForEvent("filechooser");
  await page.keyboard.press("Enter");
  const picker = await picking;
  await picker.setFiles({
    name: "pool.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("formula,user_id\nZnO,one"),
  });
  await expect(input).toHaveValue("formula,user_id\nZnO,one");
});

test("Research tour restores focus and Explore reads cells from the keyboard", async ({
  page,
}) => {
  await page.route("**/v1/**", (route) => route.abort());
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#research");
  const start = page.getByRole("button", { name: "Take a tour" });
  const nav = page.getByRole("navigation", { name: "Research contents" });
  const contents = nav.getByRole("combobox");
  await start.click();
  const map = page.locator("#rx-problem .landscape");
  const readout = map.locator("[aria-live=polite]");
  await expect(readout).toContainText("median");
  const original = await readout.textContent();
  await map.getByRole("button", { name: "Next training cell" }).focus();
  await page.keyboard.press("Enter");
  await expect(readout).not.toHaveText(original!);
  await map.getByRole("button", { name: "Previous training cell" }).focus();
  await page.keyboard.press("Space");
  await expect(readout).toHaveText(original!);
  await page.keyboard.press("Escape");
  await expect(contents).toBeFocused();

  await start.click();
  await nav.getByRole("button", { name: "Exit tour" }).click();
  await expect(contents).toBeFocused();

  await start.click();
  for (const heading of [
    "representation",
    "generalisation",
    "transfer",
    "stability",
    "properties",
    "reliability",
    "conclusions",
  ]) {
    await nav.getByRole("button", { name: "Next", exact: true }).click();
    await expect(page.locator(`#rx-${heading}-title`)).toBeFocused();
  }
  await nav.getByRole("button", { name: "Finish" }).click();
  await expect(contents).toBeFocused();
});

test("Escape collapses the Research crystal before exiting the tour", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.route("**/v1/**", (route) => route.abort());
  await page.route("**/v1/properties", (route) =>
    route.fulfill({ json: registry }),
  );
  const prediction = {
    ...bandgapSuccess.payload,
    mode: "live",
    model_version: modelVersion,
    provenance: {
      ...bandgapSuccess.payload.provenance,
      serving_manifest_sha256: curatedStructures.serving_manifest_sha256,
    },
  };
  await page.route("**/v1/analogue-networks", (route) =>
    route.fulfill({
      json: {
        ...prediction,
        results: prediction.results.map((row) => ({
          ...row,
          point: null,
          canonical_id:
            route.request().postDataJSON().candidates[0].formula === "ZnO"
              ? row.canonical_id
              : "Ga:1/2|N:1/2",
        })),
      },
    }),
  );
  await page.route("**/v1/predictions", (route) => {
    if (route.request().postDataJSON().candidates[0].formula !== "ZnO")
      return route.abort();
    return route.fulfill({ json: prediction });
  });
  await page.goto("/#research");
  await expect(page.locator(".mode-indicator")).toHaveText("Live");
  await page.getByRole("button", { name: "Take a tour" }).click();
  const nav = page.getByRole("navigation", { name: "Research contents" });
  for (let i = 0; i < 6; i++)
    await nav.getByRole("button", { name: "Next", exact: true }).click();
  await expect(page.locator("#rx-reliability-title")).toBeFocused();
  const lab = page.locator(".analogue-lab");
  const formula = lab.getByRole("textbox", { name: "Composition" });
  await formula.fill("ZnO");
  await formula.press("Enter");
  const expand = lab.getByRole("button", { name: "Expand crystal view" });
  await expand.click();
  await expect(
    page.getByRole("button", { name: "Collapse crystal view" }),
  ).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(expand).toBeVisible();
  await expect(nav.getByRole("button", { name: "Exit tour" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(nav.getByRole("combobox")).toBeFocused();
});

test("Landscape probes the visible cell after rotating and clears the pointer readout", async ({
  page,
}) => {
  await page.route("**/v1/**", (route) => route.abort());
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#rx-problem");
  const map = page.locator("#rx-problem .landscape");
  const surface = map.getByRole("img");
  const pin = map.locator(".terrain-pin circle").last();
  await surface.press("ArrowRight");
  await expect(pin).toBeVisible();
  const point = (await pin.boundingBox())!;
  await page.mouse.move(point.x + point.width / 2, point.y + point.height / 2);
  const probe = map.locator(".landscape-probe circle");
  await expect(probe).toBeVisible();
  const hovered = (await probe.boundingBox())!;
  expect(
    Math.abs(hovered.x + hovered.width / 2 - point.x - point.width / 2),
  ).toBeLessThan(2);
  await page.mouse.move(0, 0);
  await expect(probe).toHaveCount(0);
  await expect(pin).toBeVisible();
});

test("Research placement reports its limit, progress, unplotted rows and failures", async ({
  page,
}) => {
  await page.route("**/v1/**", (route) => route.abort());
  await page.route("**/v1/properties", (route) =>
    route.fulfill({ json: registry }),
  );
  let release!: () => void;
  const wait = new Promise<void>((resolve) => {
    release = resolve;
  });
  let count = 0;
  let fail = false;
  await page.route("**/v1/projections", async (route) => {
    count = route.request().postDataJSON().candidates.length;
    if (count === 12) await wait;
    if (fail) {
      await route.fulfill({
        status: 503,
        json: { error: { code: "service_failure" } },
      });
      return;
    }
    await route.fulfill({
      json: {
        schema_version: "2.0.0",
        points:
          count === 12
            ? [
                {
                  canonical_id: "ZnO",
                  user_id: "0",
                  coordinates: [0, 0],
                  base_prediction: 2,
                },
              ]
            : [],
      },
    });
  });
  await page.goto("/#rx-problem");
  const pane = page.locator("#rx-problem");
  const formulas = pane.getByRole("textbox", {
    name: "Compositions to place on the landscape",
  });
  const place = pane.getByRole("button", { name: "Place", exact: true });
  await expect(formulas).toHaveAccessibleDescription(/up to 12 formulas/);
  await expect(
    pane.getByText("Plotted 0 of 4 submitted.", { exact: false }),
  ).toBeVisible();
  await formulas.fill("");
  await expect(place).toBeDisabled();
  await formulas.fill(
    ["ZnO", "not a formula", ...Array(11).fill("GaN")].join(", "),
  );
  await expect(formulas).toHaveAccessibleDescription(/1 will be left out/);
  await place.click();
  await expect(pane.getByText("Projecting formulas…")).toBeVisible();
  await expect.poll(() => count).toBe(12);
  release();
  await expect(
    pane.getByText(/Plotted 1 of 12 submitted\. Not plotted: not a formula/),
  ).toBeVisible();
  await expect(pane.locator(".landscape-mark")).toHaveCount(1);
  await pane.getByRole("button", { name: "Band gaps", exact: true }).click();
  await expect(pane.locator(".landscape-mark")).toHaveCount(1);
  await expect(pane.getByText(/Plotted 1 of 12 submitted/)).toBeVisible();
  fail = true;
  await place.click();
  await expect(pane.getByRole("alert")).toContainText("service_failure");
  await expect(pane.locator(".landscape-mark")).toHaveCount(0);
});

test("Investigate does not look up a formula rejected by the prediction service", async ({
  page,
}) => {
  await page.route("**/v1/properties", (route) =>
    route.fulfill({ json: registry }),
  );
  await page.route("**/v1/predictions", (route) =>
    route.fulfill({
      json: {
        ...invalidFormula.payload,
        mode: "live",
        model_version: modelVersion,
      },
    }),
  );
  let lookups = 0;
  await page.route("**/structures/v1/**", (route) => {
    lookups++;
    return route.abort();
  });
  await page.goto("/");
  await expect(page.locator(".mode-indicator")).toHaveAttribute(
    "data-ready",
    "true",
  );
  const input = page.getByRole("combobox", { name: "Chemical formula" });
  await input.fill(invalidFormula.payload.results[0].original_formula);
  await input.press("Enter");
  await expect(
    page.locator("main").getByText(/\(unsupported_formula_syntax\)/),
  ).toBeVisible();
  expect(lookups).toBe(0);
});
