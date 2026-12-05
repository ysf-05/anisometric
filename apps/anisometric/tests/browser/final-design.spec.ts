import { test, expect } from "@playwright/test";

test("unavailable live shell keeps its retry action inside a 320px viewport", async ({
  page,
}) => {
  await page.route("**/v1/properties", (route) => route.abort());
  await page.setViewportSize({ width: 320, height: 850 });
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Retry local connection", exact: true }),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});

test("project desk preserves natural mobile order, save actions and unavailable feedback", async ({
  page,
}) => {
  await page.goto("/research-preview.html");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  const name = page.getByLabel("Project name", { exact: true });
  const notes = page.getByLabel("Research notes", { exact: true });
  const left = (await name.boundingBox())!;
  const right = (await notes.boundingBox())!;
  expect(right.x).toBeGreaterThan(left.x + left.width);
  await page
    .getByRole("button", { name: "Create project from session", exact: true })
    .click();
  await expect(
    page.getByRole("button", { name: "Save project", exact: true }),
  ).toBeEnabled();
  await notes.fill("Synthetic visual review note");
  await page
    .getByRole("button", { name: "Toggle unavailable state", exact: true })
    .click();
  await page.getByRole("button", { name: "Save project", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText("draft retained");
  await expect(notes).toHaveValue("Synthetic visual review note");
  await expect(
    page.getByRole("button", { name: "Export current recovery draft" }),
  ).toBeEnabled();
  await page.setViewportSize({ width: 320, height: 850 });
  const mobileName = (await name.boundingBox())!;
  const mobileNotes = (await notes.boundingBox())!;
  expect(mobileNotes.y).toBeGreaterThan(mobileName.y + mobileName.height);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});

test("all existing synthetic workspaces fit 320px in both appearances without service requests", async ({
  page,
}) => {
  const requests: string[] = [];
  page.on("request", (r) => {
    if (/\/(?:v1|structures\/v1|discovery\/v1|projects\/v1)\//.test(r.url()))
      requests.push(r.url());
  });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 320, height: 850 });
  for (const theme of ["light", "dark"]) {
    for (const route of [
      "/?mode=synthetic#home",
      "/?mode=synthetic#analysis",
      "/?mode=synthetic#discover",
      "/?mode=synthetic#explore",
      "/?mode=synthetic#research",
      "/?mode=synthetic#planner",
      "/crystal-preview.html",
      "/research-preview.html",
    ]) {
      await page.goto(route);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      await page.evaluate((value) => {
        document.documentElement.dataset.theme = value;
      }, theme);
      await page.evaluate(() => document.fonts.ready);
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
        `${theme}: ${route}`,
      ).toBe(true);
    }
  }
  expect(requests).toEqual([]);
});
