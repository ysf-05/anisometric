/** Deterministic local provider regression; scientific API remains genuine. */
import { test, expect, type Page } from "@playwright/test";
import { spawn, type ChildProcess } from "node:child_process";
import fs from "node:fs/promises";
import path from "node:path";
const root = path.resolve("../..");
let fixture: ChildProcess, port: number;
const cif = (id: string) =>
  path.join(root, "apps/anisometric/public/structures/cod", id + ".cif");
const tools = (page: Page) => page.locator(".structural-tools");
async function forward(route: any) {
  return route.fetch({
    url: route
      .request()
      .url()
      .replace(
        `:${process.env.VITE_STRUCTURE_API_PORT ?? "8770"}/`,
        `:${port}/`,
      ),
  });
}
test.beforeAll(async () => {
  fixture = spawn(
    path.join(root, ".venv/bin/python"),
    ["tests/structural_provider_fixture.py"],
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
// Online structure lookup, served only by the deterministic fixture provider.
test.use({ storageState: { cookies: [], origins: [] } });
test.beforeEach(async ({ page }) => {
  await page.route("**/structures/v1/**", async (route) => {
    const response = await forward(route);
    await route.fulfill({ response });
  });
});
async function predict(page: Page, formula: string) {
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Investigate formula" }),
  ).toBeEnabled();
  const input = page.getByRole("combobox", { name: "Chemical formula" });
  await input.fill(formula);
  const pending = page.waitForResponse(
    (r) => r.url().endsWith("/v1/predictions") && r.status() === 200,
  );
  await input.press("Enter");
  const result = await (await pending).json();
  expect(result.mode).toBe("live");
  await expect(page.locator(".hero-number")).toHaveText(
    `${result.results[0].point.base.toFixed(2)}${result.units}`,
  );
  // guidance: manual search/import tools sit behind "Change structure".
  await page.getByRole("button", { name: "Change structure" }).click();
  await expect(tools(page)).toBeVisible();
  return result;
}
async function importCif(page: Page, id = "2300450") {
  await page
    .getByLabel("Import local CIF", { exact: true })
    .setInputFiles(cif(id));
}
async function selected(page: Page) {
  await expect(page.locator(".structural-selected")).toBeVisible();
}

test("multiple independently converted records preserve genuine values and scientific request ownership", async ({
  page,
}) => {
  await predict(page, "Ti2O4");
  const evidence = page.getByRole("complementary", {
    name: "Live composition prediction",
  });
  const before = await evidence.innerText(),
    requests: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/v1/") && !r.url().includes("/structures/"))
      requests.push(r.url());
  });
  await tools(page)
    .getByRole("button", { name: "Search COD", exact: true })
    .click();
  await expect(page.locator(".structural-matches").first()).toContainText(
    "2 shown of 2",
  );
  await expect(tools(page)).toContainText(
    "provisional until a CIF is verified",
  );
  await page
    .getByRole("button", { name: "Verify and view COD 5000223" })
    .click();
  await selected(page);
  await expect(page.locator(".viewer-record-condition")).toContainText(
    "573.15 K",
  );
  await expect(page.locator(".viewer-source-tag")).toContainText("5000223");
  await page
    .getByRole("button", { name: "Verify and view COD 9009083" })
    .click();
  await expect(page.locator(".viewer-source-tag")).toContainText("9009083");
  expect(await evidence.innerText()).toBe(before);
  expect(requests).toEqual([]);
});

test("equivalent formula imports remain user-supplied, export original bytes and reuse verified offline cache", async ({
  page,
}) => {
  await predict(page, "Zn2O2");
  const point = await page.locator(".hero-number").innerText();
  await importCif(page);
  await selected(page);
  await expect(page.locator(".viewer-source-tag")).toHaveText(
    "User-supplied CIF",
  );
  await page
    .getByTestId("dynamic-structure-provenance")
    .locator("summary")
    .click();
  await expect(page.getByTestId("dynamic-structure-provenance")).toContainText(
    "Source rights and publication permission have not been independently verified",
  );
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export CIF" }).click();
  const file = await download;
  expect(await fs.readFile((await file.path())!)).toEqual(
    await fs.readFile(cif("2300450")),
  );
  await page
    .getByRole("button", { name: "Return to verified offline catalogue" })
    .click();
  await page.getByLabel("Offline only").check();
  await page.getByRole("button", { name: "Show verified local cache" }).click();
  await tools(page)
    .getByRole("button", { name: /View cached/ })
    .first()
    .click();
  await selected(page);
  await expect(page.locator(".structural-selected")).toContainText(
    "verified_cache",
  );
  await expect(page.locator(".hero-number")).toHaveText(point);
});

test("mismatched, malformed, partial-occupancy and oversized imports fail without replacing valid evidence", async ({
  page,
}) => {
  await predict(page, "ZnO");
  const point = await page.locator(".hero-number").innerText();
  await importCif(page, "9008845");
  await expect(tools(page).getByRole("alert")).toContainText(
    "composition_mismatch",
  );
  for (const [name, buffer, error] of [
    ["invalid.cif", Buffer.from("not a CIF"), "invalid_cif"],
    ["large.cif", Buffer.alloc(1_000_001, 65), "cif_size_or_format"],
    [
      "partial.cif",
      Buffer.from(
        (await fs.readFile(cif("2300450"), "utf8")).replace(
          /Zn Zn 1 /,
          "Zn Zn 0.5 ",
        ),
      ),
      "unsupported_occupancy",
    ],
  ] as [string, Buffer, string][]) {
    // Use a controlled partial-occupancy edit only in this invalid-input test.
    const content =
      name === "partial.cif"
        ? Buffer.from(
            "data_partial\n_cell_length_a 3\n_cell_length_b 4\n_cell_length_c 5\n_cell_angle_alpha 90\n_cell_angle_beta 90\n_cell_angle_gamma 90\n_space_group_name_H-M_alt 'P 1'\nloop_\n_atom_site_label\n_atom_site_type_symbol\n_atom_site_fract_x\n_atom_site_fract_y\n_atom_site_fract_z\n_atom_site_occupancy\nZn1 Zn 0 0 0 .5\nO1 O .5 .5 .5 1\n",
          )
        : buffer;
    await page
      .getByLabel("Import local CIF", { exact: true })
      .setInputFiles({ name, mimeType: "chemical/x-cif", buffer: content });
    await expect(tools(page).getByRole("alert")).toContainText(error);
  }
  await expect(page.locator(".hero-number")).toHaveText(point);
  await expect(page.locator(".viewer-source-tag")).toContainText("2300450");
  await expect(page.locator(".structural-selected")).toHaveCount(0);
});

for (const [code, status] of [
  ["provider_timeout", 503],
  ["structural_busy", 429],
  ["cache_unavailable", 503],
] as const) {
  test(`independent ${code} leaves a genuine successful prediction usable`, async ({
    page,
  }) => {
    await predict(page, "ZnO");
    const point = await page.locator(".hero-number").innerText();
    await page.route("**/structures/v1/search", (route) =>
      route.fulfill({
        status,
        contentType: "application/json",
        body: JSON.stringify({
          contract: "anisometric-structures-v1",
          error: {
            code,
            message: "Controlled structural failure for regression.",
          },
        }),
      }),
    );
    await page.getByRole("button", { name: "Search COD", exact: true }).click();
    await expect(tools(page).getByRole("alert")).toContainText(code);
    await expect(page.locator(".hero-number")).toHaveText(point);
    await expect(page.locator(".mode-indicator")).toHaveAttribute(
      "data-ready",
      "true",
    );
  });
}

test("late CIF selection cannot overwrite deliberate bundled source selection", async ({
  page,
}) => {
  await predict(page, "TiO2");
  await page.getByRole("button", { name: "Search COD", exact: true }).click();
  await expect(
    page.getByRole("button", { name: "Verify and view COD 5000223" }),
  ).toBeVisible();
  let release!: () => void, arrived!: () => void;
  const wait = new Promise<void>((r) => (release = r)),
    ready = new Promise<void>((r) => (arrived = r));
  await page.route(
    "**/structures/v1/records",
    async (route) => {
      const response = await forward(route);
      arrived();
      await wait;
      try {
        await route.fulfill({ response });
      } catch {
        /* cancelled by explicit source change */
      }
    },
    { times: 1 },
  );
  await page
    .getByRole("button", { name: "Verify and view COD 5000223" })
    .click();
  await ready;
  await page.getByRole("button", { name: "Rutile COD 9009083" }).click();
  release();
  await expect(page.locator(".viewer-source-tag")).toContainText("9009083");
  await expect(page.locator(".structural-selected")).toHaveCount(0);
  await expect(
    tools(page).getByRole("button", { name: "Search COD", exact: true }),
  ).toBeEnabled();
});

test("late metadata is discarded after a rapid formula and property change", async ({
  page,
}) => {
  await predict(page, "ZnO");
  let release!: () => void, arrived!: () => void;
  const wait = new Promise<void>((r) => (release = r)),
    ready = new Promise<void>((r) => (arrived = r));
  await page.route(
    "**/structures/v1/search",
    async (route) => {
      const response = await forward(route);
      arrived();
      await wait;
      try {
        await route.fulfill({ response });
      } catch {
        /* old composition */
      }
    },
    { times: 1 },
  );
  await page.getByRole("button", { name: "Search COD", exact: true }).click();
  await ready;
  await page
    .locator("#workspace-property")
    .selectOption("critical_temperature_K");
  const input = page.getByRole("combobox", { name: "Chemical formula" });
  await input.fill("MgB2");
  release();
  await input.press("Enter");
  await expect(page.locator(".hero-number")).toContainText("K");
  await expect(page.locator(".viewer-source-tag")).toContainText("1526507");
  await expect(page.locator(".structural-matches")).toHaveCount(0);
});

test("structural connection failure and scientific failure stay independent with no synthetic substitute", async ({
  page,
}) => {
  await predict(page, "ZnO");
  const point = await page.locator(".hero-number").innerText();
  await page.route("**/structures/v1/search", (route) => route.abort());
  await page.getByRole("button", { name: "Search COD", exact: true }).click();
  await expect(tools(page).getByRole("alert")).toContainText(
    "structural_transport_unavailable",
  );
  await expect(page.locator(".hero-number")).toHaveText(point);
  await page.route("**/v1/predictions", (route) =>
    route.fulfill({
      status: 503,
      contentType: "application/json",
      body: JSON.stringify({
        schema_version: "1.0.0",
        error: {
          code: "service_failure",
          message: "Controlled scientific failure.",
        },
      }),
    }),
  );
  await page.getByRole("combobox", { name: "Chemical formula" }).fill("GaAs");
  await page.getByRole("combobox", { name: "Chemical formula" }).press("Enter");
  await expect(page.getByRole("alert")).toContainText("service_failure");
  await expect(page.locator(".hero-number")).toHaveCount(0);
  await expect(page.locator(".mode-indicator")).toHaveAttribute(
    "data-ready",
    "true",
  );
  const status = await page.request.get(
    `http://127.0.0.1:${port}/structures/v1/status`,
  );
  expect(status.ok()).toBe(true);
});

test("dynamic provenance and imported geometry remain usable at 390 and 320 pixels", async ({
  page,
}) => {
  await predict(page, "ZnO");
  await importCif(page);
  await selected(page);
  await page
    .getByTestId("dynamic-structure-provenance")
    .locator("summary")
    .click();
  for (const width of [390, 320]) {
    await page.setViewportSize({ width, height: 844 });
    await expect(page.locator(".crystal-canvas canvas")).toHaveAttribute(
      "data-renderer",
      "ready",
    );
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth + 1,
      ),
    ).toBe(true);
    const dir = path.resolve(
      process.env.ANISOMETRIC_RESULTS_DIR!,
      "dynamic-structures",
    );
    await fs.mkdir(dir, { recursive: true });
    await page.screenshot({
      path: path.join(dir, `import-${width}.png`),
      fullPage: true,
      animations: "disabled",
    });
  }
});

test("automatic lookup runs beside the prediction, prefers bundled references and never substitutes a structure", async ({
  page,
}) => {
  const calls: { path: string; body: Record<string, unknown> }[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/structures/v1/"))
      calls.push({
        path: r.url().split("/structures/v1/")[1],
        body: JSON.parse(r.postData() ?? "{}"),
      });
  });
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Investigate formula" }),
  ).toBeEnabled();
  const input = page.getByRole("combobox", { name: "Chemical formula" });
  // Bundled composition: one local, offline lookup only; no provider search.
  await input.fill("ZnO");
  await input.press("Enter");
  await expect(page.locator(".viewer-source-tag")).toContainText("2300450");
  await expect(page.locator(".structure-meta")).toContainText(
    "Bundled reference",
  );
  expect(calls.map((c) => [c.path, c.body.offline])).toEqual([
    ["search", true],
  ]);
  // Unbundled composition with no fixture record: one bounded search, then a
  // compact explicit state. The prediction is shown regardless.
  calls.length = 0;
  const box = page.getByRole("combobox", { name: "Chemical formula" });
  await box.fill("Mg7Te3");
  await box.press("Enter");
  await expect(page.locator(".hero-number")).toBeVisible();
  await expect(page.locator(".structure-unavailable")).toContainText(
    "had no record with exactly this composition",
  );
  await expect(page.locator(".crystal-canvas canvas")).toHaveCount(0);
  expect(calls.map((c) => [c.path, c.body.offline])).toEqual([
    ["search", true],
    ["search", false],
  ]);
  // Offline only: a new uncached composition is never searched online.
  await page.getByLabel("Offline only").check();
  calls.length = 0;
  await box.fill("Mg5Te2");
  await box.press("Enter");
  await expect(page.locator(".structure-unavailable")).toContainText(
    "Offline only is on",
  );
  expect(calls.every((c) => c.body.offline === true)).toBe(true);
  // A saved investigation reopens exactly, without any structural request.
  await page.getByRole("button", { name: "Save investigation" }).click();
  await page.getByLabel("Offline only").uncheck();
  await page.getByRole("button", { name: /Experimental shortlist/ }).click();
  calls.length = 0;
  await page.getByRole("button", { name: "Reopen Mg5Te2" }).click();
  await expect(page.locator(".hero-number")).toBeVisible();
  await expect(page.locator(".structure-unavailable")).toContainText(
    "No crystal structure was saved with this investigation",
  );
  expect(calls).toEqual([]);
});

test("formula suggestions are keyboard operable and send nothing while typing", async ({
  page,
}) => {
  const requests: string[] = [];
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Investigate formula" }),
  ).toBeEnabled();
  page.on("request", (r) => requests.push(r.url()));
  const input = page.getByRole("combobox", { name: "Chemical formula" });
  await input.pressSequentially("Mg");
  const list = page.getByRole("listbox", { name: "Formula suggestions" });
  await expect(list).toBeVisible();
  await expect(input).toHaveAttribute("aria-expanded", "true");
  await expect(list.getByRole("option").first()).toContainText("MgO");
  await expect(list).toContainText("Magnesium oxide");
  expect(requests).toEqual([]);
  await input.press("ArrowDown");
  await input.press("ArrowDown");
  await expect(input).toHaveAttribute("aria-activedescendant", /.+/);
  await input.press("Escape");
  await expect(list).toBeHidden();
  await input.press("ArrowDown");
  await expect(list).toBeVisible();
  const pending = page.waitForResponse(
    (r) => r.url().endsWith("/v1/predictions") && r.status() === 200,
  );
  await input.press("Enter");
  const result = await (await pending).json();
  expect(result.results[0].original_formula).toBe("MgO");
  await expect(page.locator(".material-head h1")).toHaveText("MgO");
  await expect(list).toBeHidden();
  // Arbitrary formulas outside the catalogue still work.
  const box = page.getByRole("combobox", { name: "Chemical formula" });
  await box.fill("Mg7Te3");
  await box.press("Enter");
  await expect(page.locator(".material-head h1")).toHaveText("Mg7Te3");
});
