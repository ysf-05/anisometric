/** Final presentation checks use genuine services and isolated operator QA storage. */
import { test, expect, type Page } from "@playwright/test";
import fs from "node:fs/promises";
import path from "node:path";

async function navigate(page: Page, name: string) {
  await page.getByRole("button", { name, exact: true }).click();
}
async function fits(page: Page, label: string) {
  await page.evaluate(() => document.fonts.ready);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
    label,
  ).toBe(true);
}
async function capture(page: Page, name: string) {
  const directory = path.resolve(
    process.env.ANISOMETRIC_RESULTS_DIR!,
    "final-live",
  );
  await fs.mkdir(directory, { recursive: true });
  await fits(page, name);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({
    path: path.join(directory, name + ".png"),
    fullPage: true,
    animations: "disabled",
  });
}
for (const theme of ["light", "dark"]) {
  test(`genuine ${theme} workspaces, four-material evidence and long identities fit desktop and mobile`, async ({
    page,
  }) => {
    test.setTimeout(90000);
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/");
    await navigate(page, "Personalise");
    await navigate(
      page,
      theme === "light" ? "Light appearance" : "Dark appearance",
    );
    await navigate(page, "Close personalisation");
    await capture(page, `${theme}-desktop-home`);
    const intervalBounds: string[] = [];
    for (const formula of ["ZnO", "GaAs", "TiO2", "Si"]) {
      await navigate(page, "Investigate");
      await expect(
        page.getByRole("button", { name: "Investigate formula" }),
      ).toBeEnabled();
      const input = page.getByRole("combobox", { name: "Chemical formula" });
      await input.fill(formula);
      const pending = page.waitForResponse(
        (r) => r.url().endsWith("/v1/predictions") && r.status() === 200,
      );
      await input.press("Enter");
      const actual = await (await pending).json();
      expect(actual.mode).toBe("live");
      // Version 2: the U4 interval belongs to the E1a point.
      const interval = actual.results[0].uncertainty.intervals.find(
        (i: { method: string; compatible_point: string }) =>
          i.method === "u4_mondrian_split_conformal" &&
          i.compatible_point === "e1a",
      );
      intervalBounds.push(
        `${interval.lower.toPrecision(6)}–${interval.upper.toPrecision(6)} eV`,
      );
      await expect(page.locator(".hero-number")).toHaveText(
        actual.results[0].point.base.toFixed(2) + actual.units,
      );
      await navigate(page, "Add to comparison");
    }
    await navigate(page, "Compare");
    const table = page.getByLabel("Material comparison table");
    await expect(table.locator("thead th")).toHaveCount(5);
    const intervalRow = table.getByRole("row").filter({
      has: page.getByRole("rowheader", {
        name: "Prediction interval",
        exact: true,
      }),
    });
    for (const bounds of intervalBounds)
      await expect(intervalRow).toContainText(bounds);
    for (const width of [1440, 390, 320]) {
      await page.setViewportSize({ width, height: 1000 });
      await capture(page, `${theme}-${width}-four-material-comparison`);
      await table.focus();
      await page.keyboard.press("ArrowRight");
      expect(
        await table.evaluate(
          (el) => el.scrollWidth > el.clientWidth || innerWidth >= 1440,
        ),
      ).toBe(true);
    }
    await page.setViewportSize({ width: 1440, height: 1000 });
    await navigate(page, "Discover");
    await page.locator("details.source-finder").waitFor({ state: "attached" });
    await page.evaluate(() =>
      document
        .querySelectorAll("details.source-finder")
        .forEach((d) => ((d as HTMLDetailsElement).open = true)),
    );
    await page
      .getByLabel("Candidate source", { exact: true })
      .selectOption("cod");
    const offline = page.getByRole("checkbox", {
      name: "Offline candidate sourcing",
    });
    const sourceLabel = offline.locator("..");
    for (const width of [1440, 320]) {
      await page.setViewportSize({ width, height: 1000 });
      const control = (await offline.boundingBox())!;
      const label = (await sourceLabel.boundingBox())!;
      expect(control.x - label.x).toBeLessThan(8);
      expect(control.y - label.y).toBeLessThan(8);
      await offline.focus();
      await page.keyboard.press("Space");
      await expect(offline).toBeChecked();
      await page.keyboard.press("Space");
      await expect(offline).not.toBeChecked();
      await fits(page, `${theme}-${width}-offline-source-control`);
    }
    await page.locator("details.source-finder").waitFor({ state: "attached" });
    await page.evaluate(() =>
      document
        .querySelectorAll("details.source-finder")
        .forEach((d) => ((d as HTMLDetailsElement).open = true)),
    );
    await page
      .getByLabel("Candidate source", { exact: true })
      .selectOption("manual");
    await page.setViewportSize({ width: 1440, height: 1000 });
    await page.getByLabel("Candidate input format").selectOption("csv");
    const longId =
      "researcher-original-identifier-" + "abcdef0123456789".repeat(6);
    await page
      .getByLabel("Candidate formulas or CSV")
      .fill(`formula,user_id\nZnO,${longId}`);
    await navigate(page, "Predict candidate pool");
    await expect(page.locator(".candidate-detail")).toBeVisible();
    await navigate(page, "Inspect material");
    await expect(page.locator(".analysis")).toContainText(longId);
    await navigate(page, "Add to shortlist");
    await navigate(page, "Projects");
    const title = `Final integration ${theme} ${Date.now()}`;
    await page.getByLabel("Project name", { exact: true }).fill(title);
    await page
      .getByLabel("Research notes")
      .fill(
        "Composition-only historical outputs. Explicit manual save; no external predictive validation.",
      );
    await navigate(page, "Create project from session");
    await expect(page.locator(".research-projects")).toContainText(
      "Project created",
    );
    for (const width of [1440, 320]) {
      await page.setViewportSize({ width, height: 1000 });
      for (const name of [
        "Investigate",
        "Discover",
        "Explore",
        "Projects",
        "Research",
      ]) {
        await navigate(page, name);
        if (name === "Explore") {
          await navigate(page, "Chemical space");
          await expect(page.locator(".live-projection")).toBeVisible();
          await capture(page, `${theme}-${width}-chemical-space`);
          await navigate(page, "Periodic table");
          await expect(page.locator(".live-periodic")).toBeVisible();
        }
        if (name === "Research") {
          // Version 1 evidence is preserved in the labelled archive.
          await page
            .getByText("Earlier study: band-gap screening results")
            .click();
          await expect(
            page.getByRole("region", {
              name: "Historical operational band-gap performance",
            }),
          ).toContainText("83.96%");
          for (const label of [/Read the paper/, /Supplementary information/]) {
            const href = await page
              .getByRole("link", { name: label })
              .first()
              .getAttribute("href");
            const response = await page.request.get(href!);
            expect(response.status()).toBe(200);
            expect((await response.body()).subarray(0, 5).toString()).toBe(
              "%PDF-",
            );
          }
        }
        await capture(page, `${theme}-${width}-${name.toLowerCase()}`);
      }
      await page
        .getByRole("button", { name: /Experimental shortlist, 1/ })
        .click();
      await capture(page, `${theme}-${width}-shortlist`);
    }
    expect(errors).toEqual([]);
  });
}
