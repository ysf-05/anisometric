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
test.beforeEach(async ({ page }) => {
  await page.route("**/structures/v1/**", async (route) => {
    const response = await forward(route);
    await route.fulfill({ response });
  });
});
async function predict(page: Page, formula: string) {
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Request local material prediction" }),
  ).toBeEnabled();
  const input = page.getByRole("textbox", { name: "Chemical formula" });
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
    "2 shown / 2 matches",
  );
  await expect(tools(page)).toContainText("Provisional metadata");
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
  await page
    .getByRole("button", { name: "Export selected original CIF" })
    .click();
  const file = await download;
  expect(await fs.readFile((await file.path())!)).toEqual(
    await fs.readFile(cif("2300450")),
  );
  await page
    .getByRole("button", { name: "Return to verified offline catalogue" })
    .click();
  await tools(page).getByLabel("Offline only").check();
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
    await expect(page.locator(".fixture-banner").first()).toContainText(
      "Live local scientific mode",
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
  const input = page.getByRole("textbox", { name: "Chemical formula" });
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
  await page.getByRole("textbox", { name: "Chemical formula" }).fill("GaAs");
  await page.getByRole("textbox", { name: "Chemical formula" }).press("Enter");
  await expect(page.getByRole("alert")).toContainText("service_failure");
  await expect(page.locator(".hero-number")).toHaveCount(0);
  await expect(page.locator(".fixture-banner").first()).toContainText(
    "Live local scientific mode",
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
