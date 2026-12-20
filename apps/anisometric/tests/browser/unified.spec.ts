import { test, expect } from "@playwright/test";
import type { Page } from "@playwright/test";
import fs from "node:fs/promises";
import path from "node:path";
const BG = "experimental_bandgap_eV",
  TC = "critical_temperature_K";
const canvas = (page: Page) => page.locator(".analysis .crystal-canvas canvas");
const errors = new WeakMap<Page, string[]>();
test.beforeEach(async ({ page }) => {
  const list: string[] = [];
  errors.set(page, list);
  page.on("pageerror", (e) => list.push(e.message));
});
test.afterEach(async ({ page }) => {
  expect(errors.get(page)).toEqual([]);
});
async function predict(page: Page, formula: string, property = BG) {
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Investigate formula" }),
  ).toBeEnabled();
  await page.locator("#landing-property").selectOption(property);
  const input = page.getByRole("combobox", { name: "Chemical formula" });
  await input.fill(formula);
  const pending = page.waitForResponse(
    (r) => r.url().endsWith("/v1/predictions") && r.status() === 200,
  );
  await input.press("Enter");
  const response = await (await pending).json();
  expect(response.mode).toBe("live");
  await expect(page.locator(".hero-number")).toHaveText(
    `${response.results[0].point.base.toFixed(2)}${response.units}`,
  );
  return response;
}
async function rendered(page: Page) {
  await expect(canvas(page)).toHaveAttribute("data-renderer", "ready");
}
async function capture(page: Page, name: string) {
  const directory = path.resolve(
    process.env.ANISOMETRIC_RESULTS_DIR ?? "../../results/catalogue/local",
    "unified",
  );
  await fs.mkdir(directory, { recursive: true });
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({
    path: path.join(directory, name + ".png"),
    fullPage: true,
    animations: "disabled",
  });
}
for (const [formula, property, cod, sites] of [
  ["Zn2O2", BG, "2300450", "32"],
  ["As2Ga2", BG, "9008845", "64"],
  ["Mg2B4", TC, "1526507", "24"],
]) {
  test(`genuine ${formula} prediction links the Python canonical identity to verified COD ${cod}`, async ({
    page,
  }) => {
    const response = await predict(page, formula, property);
    await rendered(page);
    await expect(page.locator(".viewer-source-tag")).toContainText(cod);
    await expect(canvas(page)).toHaveAttribute("data-sites", sites);
    await expect(page.locator(".analysis h1")).toHaveText(formula);
    await expect(page.locator(".analysis")).toContainText(
      response.results[0].canonical_id,
    );
    const conditions = page.locator(".viewer-record-condition");
    await expect(conditions).toBeHidden();
    await page
      .locator(".viewer-source-details > summary")
      .filter({ hasText: "Structural source" })
      .click();
    await expect(conditions).toBeVisible();
    await expect(page.locator(".viewer-structure")).toContainText(
      "not used by the model",
    );
    if (property === TC) {
      await expect(page.locator(".analysis")).toContainText(
        "It cannot tell whether this composition superconducts",
      );
      await expect(page.locator(".analysis")).toContainText(
        "no calibrated interval exists",
      );
    }
    await capture(page, `live-${cod}-desktop`);
  });
}
test("TiO2 polymorph/source switching never mutates numerical evidence, selection, shortlist or requests", async ({
  page,
}) => {
  await predict(page, "TiO2");
  await rendered(page);
  await page
    .getByRole("button", { name: "Add to shortlist", exact: true })
    .click();
  const before = await page
    .getByRole("complementary", { name: "Live composition prediction" })
    .innerText();
  const requests: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/v1/")) requests.push(r.url());
  });
  await page.getByRole("button", { name: "Anatase COD 5000223" }).click();
  await expect(page.locator(".viewer-source-tag")).toContainText("5000223");
  await expect(canvas(page)).toHaveAttribute("data-sites", "96");
  await expect(page.locator(".viewer-record-condition")).toContainText(
    "573.15 K (300 °C)",
  );
  expect(
    await page
      .getByRole("complementary", { name: "Live composition prediction" })
      .innerText(),
  ).toBe(before);
  await expect(
    page.getByRole("button", { name: "In shortlist", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Rutile COD 9009083" }).click();
  await expect(canvas(page)).toHaveAttribute("data-sites", "48");
  expect(
    await page
      .getByRole("complementary", { name: "Live composition prediction" })
      .innerText(),
  ).toBe(before);
  expect(requests).toEqual([]);
});
test("renderer is lazy and unmatched/invalid compositions never manufacture a structure or retain stale sites", async ({
  page,
}) => {
  const requested: string[] = [];
  page.on("request", (r) => requested.push(r.url()));
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Investigate formula" }),
  ).toBeEnabled();
  expect(requested.some((url) => url.includes("CrystalCanvas"))).toBe(false);
  await predict(page, "Mg7Te3");
  // No bundled reference and offline-only (suite default) gives a
  // compact explicit unavailable state — never a substituted structure.
  await expect(page.locator(".structure-unavailable")).toContainText(
    "No verified structure to display.",
  );
  await expect(page.locator(".structure-unavailable")).toContainText(
    "Offline only is on",
  );
  await expect(canvas(page)).toHaveCount(0);
  expect(requested.some((url) => url.includes("CrystalCanvas"))).toBe(false);
  await predict(page, "ZnO");
  await rendered(page);
  await page.getByRole("combobox", { name: "Chemical formula" }).fill("ZnO0");
  await expect(canvas(page)).toHaveCount(0);
  await expect(page.locator(".hero-number")).toHaveCount(0);
  await page.getByRole("combobox", { name: "Chemical formula" }).press("Enter");
  await expect(page.locator(".notice")).toContainText(/formula|stoichiometr/i);
  await expect(page.locator(".viewer-source-tag")).toHaveCount(0);
});
test("edits and rapid property changes remove old crystallography before any late prediction can commit", async ({
  page,
}) => {
  await predict(page, "TiO2");
  await rendered(page);
  await page.getByRole("button", { name: "Anatase COD 5000223" }).click();
  let release!: () => void, arrived!: () => void;
  const wait = new Promise<void>((r) => (release = r)),
    ready = new Promise<void>((r) => (arrived = r));
  await page.route(
    "**/v1/predictions",
    async (route) => {
      const response = await route.fetch();
      arrived();
      await wait;
      try {
        await route.fulfill({ response });
      } catch {
        /* Cancelled input request is intentionally stale. */
      }
    },
    { times: 1 },
  );
  const input = page.getByRole("combobox", { name: "Chemical formula" });
  await input.fill("GaAs");
  await input.press("Enter");
  await ready;
  await page.locator("#workspace-property").selectOption(TC);
  await input.fill("MgB2");
  await expect(canvas(page)).toHaveCount(0);
  await expect(page.locator(".hero-number")).toHaveCount(0);
  release();
  await input.press("Enter");
  await rendered(page);
  await expect(page.locator(".viewer-source-tag")).toContainText("1526507");
  await expect(page.locator(".analysis h1")).toHaveText("MgB2");
  await expect(page.locator(".viewer-polymorph")).toHaveCount(0);
});
test("Discover and Explore investigation links retain original row/user identity, structures and shared shortlist", async ({
  page,
}) => {
  await page.goto("/#discover");
  await expect(
    page.getByRole("button", { name: "Predict candidate pool" }),
  ).toBeEnabled();
  await page.getByLabel("Candidate input format").selectOption("csv");
  await page
    .getByLabel("Candidate formulas or CSV")
    .fill("formula,user_id\nZnO,zinc\nAs2Ga2,original-alias\nFe2O3,unmatched");
  await page.getByRole("button", { name: "Predict candidate pool" }).click();
  await expect(page.getByRole("table")).toBeVisible();
  await page.getByRole("button", { name: "Inspect candidate row 1" }).click();
  await page
    .getByRole("button", { name: "Inspect material", exact: true })
    .click();
  await rendered(page);
  await expect(page.locator(".viewer-source-tag")).toContainText("9008845");
  await page.getByText("Data sources and limitations", { exact: true }).click();
  await expect(page.locator(".technical-grid")).toContainText(
    "Input row 1 / user ID: original-alias",
  );
  await page
    .getByRole("button", {
      name: "Explore related materials",
      exact: true,
    })
    .click();
  await expect(page.locator(".live-projection")).toBeVisible();
  await page.getByLabel("Explore selected input row").selectOption("0");
  await page
    .getByRole("button", { name: "Add selected to shortlist", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Inspect selected material", exact: true })
    .click();
  await rendered(page);
  await expect(page.locator(".viewer-source-tag")).toContainText("2300450");
  await expect(
    page.getByRole("button", { name: "In shortlist", exact: true }),
  ).toBeVisible();
  await page.getByText("Data sources and limitations", { exact: true }).click();
  await expect(page.locator(".technical-grid")).toContainText(
    "Input row 0 / user ID: zinc",
  );
});
test("WebGL failure and context loss preserve genuine prediction/evidence and provide an honest retry", async ({
  page,
}) => {
  await predict(page, "ZnO");
  await rendered(page);
  const before = await page.locator(".hero-number").innerText();
  await canvas(page).evaluate((c) =>
    c.dispatchEvent(new Event("webglcontextlost", { cancelable: true })),
  );
  await expect(page.getByRole("alert")).toContainText("renderer stopped");
  await expect(page.locator(".hero-number")).toHaveText(before);
  await page
    .getByRole("button", { name: "Retry 3D view", exact: true })
    .click();
  await rendered(page);
  await page.addInitScript(() => {
    const original = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (
      this: HTMLCanvasElement,
      ...args: Parameters<typeof original>
    ) {
      if (String(args[0]).startsWith("webgl")) return null;
      return original.apply(this, args);
    } as typeof original;
  });
  await predict(page, "GaAs");
  await expect(page.getByRole("alert")).toContainText("WebGL is unavailable");
  await expect(page.locator(".hero-number")).toBeVisible();
  await expect(
    page.getByText("Data sources and limitations", { exact: true }),
  ).toBeVisible();
  await expect(page.locator(".viewer-source-tag")).toContainText("9008845");
});
test("a failed display module or failed API never removes valid scientific evidence or activates synthetic mode", async ({
  page,
}) => {
  await page.route(
    /\/(?:src\/components\/CuratedCrystal\.tsx|assets\/CuratedCrystal-[^/]+\.js)(?:\?.*)?$/,
    (route) => route.abort(),
  );
  await predict(page, "ZnO");
  await expect(page.getByRole("alert")).toContainText(
    "structure viewer could not load",
  );
  await expect(page.locator(".hero-number")).toBeVisible();
  await expect(page.locator(".analysis")).not.toContainText(
    /synthetic|invented/,
  );
  await page.route("**/v1/predictions", (route) =>
    route.fulfill({
      status: 503,
      contentType: "application/json",
      body: JSON.stringify({
        schema_version: "1.0.0",
        error: {
          code: "service_failure",
          message: "Controlled API failure for browser verification.",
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
});
test("navigation disposes owned WebGL contexts instead of accumulating renderers", async ({
  page,
}) => {
  await page.addInitScript(() => {
    const stats = { created: 0, disposed: 0 };
    (window as unknown as { rendererAudit: typeof stats }).rendererAudit =
      stats;
    const original = HTMLCanvasElement.prototype.getContext;
    const seen = new WeakSet();
    HTMLCanvasElement.prototype.getContext = function (
      this: HTMLCanvasElement,
      ...args: Parameters<typeof original>
    ) {
      const context = original.apply(this, args);
      if (
        String(args[0]).startsWith("webgl") &&
        context &&
        !seen.has(context)
      ) {
        seen.add(context);
        stats.created++;
        const gl = context as WebGL2RenderingContext,
          get = gl.getExtension.bind(gl);
        gl.getExtension = ((name: string) => {
          const ext = get(name);
          if (
            name === "WEBGL_lose_context" &&
            ext &&
            !(ext as unknown as { audited: boolean }).audited
          ) {
            const target = ext as WEBGL_lose_context & { audited: boolean };
            const lose = target.loseContext.bind(target);
            target.audited = true;
            target.loseContext = () => {
              stats.disposed++;
              lose();
            };
          }
          return ext;
        }) as typeof gl.getExtension;
      }
      return context;
    } as typeof original;
  });
  for (let i = 0; i < 3; i++) {
    // Preserve the audit realm across navigation between app views.
    if (i === 0) {
      await predict(page, "ZnO");
    } else {
      await page
        .getByRole("button", { name: "Investigate", exact: true })
        .click();
    }
    await rendered(page);
    expect(
      await page.evaluate(() => {
        const s = (
          window as unknown as {
            rendererAudit: { created: number; disposed: number };
          }
        ).rendererAudit;
        return s.created - s.disposed;
      }),
    ).toBe(1);
    await page.getByRole("button", { name: "Research", exact: true }).click();
    await expect(canvas(page)).toHaveCount(0);
    await expect
      .poll(() =>
        page.evaluate(() => {
          const s = (
            window as unknown as {
              rendererAudit: { created: number; disposed: number };
            }
          ).rendererAudit;
          return s.created - s.disposed;
        }),
      )
      .toBe(0);
  }
});
test("unified investigation retains themes, manual camera under reduced motion, readable desktop/mobile and actual captures", async ({
  page,
}) => {
  await predict(page, "ZnO");
  await rendered(page);
  await page.locator(".theme-toggle").click();
  await page.getByRole("button", { name: "Personalise", exact: true }).click();
  await expect(page.getByRole("button", { name: /appearance/ })).toHaveCount(0);
  await expect(page.locator(".accent-options")).toHaveCount(0);
  await page.getByRole("button", { name: "Close personalisation" }).click();
  await expect(canvas(page)).toHaveAttribute("data-renderer", "ready");
  await capture(page, "unified-dark-desktop");
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect(
    page.getByRole("button", { name: "Auto-rotation", exact: true }),
  ).toBeDisabled();
  const camera = await canvas(page).getAttribute("data-camera");
  await canvas(page).focus();
  await page.keyboard.press("ArrowLeft");
  await expect(canvas(page)).not.toHaveAttribute("data-camera", camera!);
  for (const width of [390, 320]) {
    await page.setViewportSize({ width, height: 844 });
    await expect
      .poll(() =>
        page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth + 1,
        ),
      )
      .toBe(true);
    await expect(canvas(page)).toHaveAttribute("data-renderer", "ready");
    await capture(page, `unified-mobile-${width}`);
  }
});
