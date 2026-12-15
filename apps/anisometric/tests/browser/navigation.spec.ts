import { test, expect } from "@playwright/test";

test("formula keyboard navigation and workspace history preserve focus", async ({
  page,
}) => {
  await page.goto("/");
  const input = page.getByRole("combobox", { name: "Chemical formula" });
  await input.fill("Ga");
  const choices = page.getByRole("option").and(page.locator("li"));
  await expect(choices.last()).toBeVisible();
  await input.press("ArrowUp");
  await expect(choices.last()).toHaveAttribute("aria-selected", "true");
  await input.press("ArrowDown");
  await expect(choices.first()).toHaveAttribute("aria-selected", "true");
  await input.press("Escape");
  await expect(input).toHaveAttribute("aria-expanded", "false");
  await page.getByRole("button", { name: "ZnO", exact: true }).click();
  const current = page.locator('header button[aria-current="page"]');
  await expect(current).toHaveAccessibleName("Investigate");
  await expect(page.locator("main")).toBeFocused();
  await page.getByRole("button", { name: "Discover", exact: true }).click();
  await expect(current).toHaveAccessibleName("Discover");
  await page.goBack();
  await expect(current).toHaveAccessibleName("Investigate");
  await expect(page.locator("main")).toBeFocused();
  await page.goForward();
  await expect(current).toHaveAccessibleName("Discover");
  await expect(page.locator("main")).toBeFocused();
});

test("phone navigation fits without clipping or overlapping the wordmark", async ({
  page,
}) => {
  await page.goto("/");
  await page.evaluate(() => document.fonts.ready);
  for (const width of [320, 360, 390, 768, 920, 1024]) {
    await page.setViewportSize({ width, height: 844 });
    const logo = (await page.locator(".wordmark").boundingBox())!;
    const actions = (await page.locator(".header-actions").boundingBox())!;
    expect(actions.x).toBeGreaterThanOrEqual(logo.x + logo.width - 1);
    expect(actions.x + actions.width).toBeLessThanOrEqual(width);
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(width);
  }
});

test("Discover keeps the objective controls aligned and uses the full disclosure", async ({
  page,
}) => {
  await page.goto("/#discover");
  const fields = page.locator(".objective-field :is(select,input)");
  await expect(fields).toHaveCount(4);
  await page.evaluate(() => document.fonts.ready);
  const boxes = await fields.evaluateAll((items) =>
    items.map((e) => {
      const { y, height } = e.getBoundingClientRect();
      return [y, height];
    }),
  );
  expect(new Set(boxes.map((b) => b.join(","))).size).toBe(1);
  const finder = page.locator("details.source-finder");
  await finder.locator("summary").click();
  await page.getByText("Processing details", { exact: true }).click();
  for (const width of [1440, 390, 320]) {
    await page.setViewportSize({ width, height: 900 });
    const outer = (await finder.boundingBox())!;
    const title = (await finder.locator("summary").boundingBox())!;
    expect(outer.width - title.width).toBeLessThanOrEqual(3);
    const sections = page.locator(
      "#discover-materials .stage-technical:last-child .d-cols > div",
    );
    const a = (await sections.first().boundingBox())!,
      b = (await sections.last().boundingBox())!;
    if (width === 1440) expect(b.x).toBeGreaterThan(a.x + a.width);
    else expect(b.y).toBeGreaterThanOrEqual(a.y + a.height);
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(width);
  }
});

test("Research keeps the interval and axes in view at phone width", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/#rx-reliability");
  const slider = page.locator(".uslider input");
  await slider.press("End");
  await expect(slider).toHaveValue("8");
  await page.evaluate(() => document.fonts.ready);
  await expect
    .poll(() =>
      page.locator(".ugeometry,.coverage-map svg,.unit-strip svg").evaluateAll(
        (charts) =>
          charts.length >= 4 &&
          charts.every((el) => {
            const svg = el as SVGSVGElement;
            const width = svg.viewBox.baseVal.width;
            return (
              width <= svg.clientWidth + 1 &&
              [
                ...svg.querySelectorAll<SVGGraphicsElement>("text,.ubound"),
              ].every((node) => {
                const b = node.getBBox();
                return b.x >= -1 && b.x + b.width <= width + 1;
              })
            );
          }),
      ),
    )
    .toBe(true);
  await page.locator("#rx-reliability .evidence > summary").click();
  const files = page.locator("#rx-reliability .evidence-files");
  await files.locator("summary").click();
  await expect(files.locator("dl")).toHaveCSS(
    "grid-template-columns",
    /^\d+(\.\d+)?px$/,
  );
});

test("Research aligns comparison controls and displays all the split and table values", async ({
  page,
}) => {
  await page.goto("/#rx-properties");
  await page.locator("#rx-properties .evidence > summary").click();
  await page.evaluate(() => document.fonts.ready);
  for (const width of [1440, 390, 320]) {
    await page.setViewportSize({ width, height: 900 });
    for (const id of ["rx-generalisation", "rx-properties"]) {
      const area = page.locator("#" + id + " .results-explorer");
      await expect(area.locator(".unit-strip circle")).toHaveCount(15);
      await expect(area.locator(".results-label")).toHaveText([
        "Original model",
        "Updated model",
      ]);
      const controls = await area
        .locator("select,.rseg")
        .evaluateAll((nodes) =>
          nodes.map((node) => node.getBoundingClientRect().bottom),
        );
      if (width === 1440)
        expect(Math.abs(controls[0] - controls[1])).toBeLessThan(1);
      const midpoints = await area
        .locator(".results-from,.results-arrow,.results-to")
        .evaluateAll((nodes) =>
          nodes.map((node) => {
            const b = node.getBoundingClientRect();
            return b.y + b.height / 2;
          }),
        );
      expect(Math.max(...midpoints) - Math.min(...midpoints)).toBeLessThan(1);
      const chart = area.locator(".unit-strip svg");
      await expect
        .poll(() =>
          chart.evaluate((el) =>
            Math.abs(
              (el as SVGSVGElement).viewBox.baseVal.width - el.clientWidth,
            ),
          ),
        )
        .toBeLessThan(2);
    }
    const table = page.locator("#rx-properties .source-scroll").first();
    expect(
      await table.evaluate((el) => el.scrollWidth - el.clientWidth),
    ).toBeLessThan(2);
    expect(
      await table
        .locator("tbody tr:first-child td:last-child")
        .evaluate((el) => parseFloat(getComputedStyle(el).paddingRight)),
    ).toBeGreaterThan(8);
  }
});
