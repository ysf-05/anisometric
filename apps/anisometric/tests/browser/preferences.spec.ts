import { expect, test } from "@playwright/test";

test("first visit is light and explicit display choices survive reopening", async ({
  page,
}) => {
  await page.emulateMedia({ colorScheme: "dark" });
  await page.goto("/");
  const icon = page.locator('link[rel="icon"]');
  const html = page.locator("html"),
    app = page.locator(".app.mode-live");
  await expect(html).toHaveAttribute("data-theme", "light");
  await expect(icon).toHaveAttribute("href", /^data:image\/svg\+xml,/);
  const light = (await icon.getAttribute("href"))!;
  await expect(page.locator(".app-signature .mode-indicator")).toHaveText(
    "Live",
  );
  await expect(
    page.locator('.theme-toggle + button[aria-label="Projects"]'),
  ).toBeVisible();
  await page.locator(".theme-toggle").click();
  await expect(icon).toHaveAttribute("href", /^data:image\/svg\+xml,/);
  const dark = (await icon.getAttribute("href"))!;
  expect(dark).not.toBe(light);
  const toggle = page.getByRole("button", { name: "Personalise", exact: true });
  await toggle.click();
  const panel = page.locator(".display-panel");
  await expect(panel.getByRole("button", { name: /Light|Dark/ })).toHaveCount(
    0,
  );
  for (const name of ["Soft", "Wide"])
    await panel.getByRole("button", { name, exact: true }).click();
  for (const name of ["Crystal axes", "Wireframe motion"])
    await panel.getByRole("switch", { name }).click();
  await page.keyboard.press("Escape");
  await expect(toggle).toBeFocused();
  await page.reload();
  await expect(html).toHaveAttribute("data-theme", "dark");
  await expect(icon).toHaveAttribute("href", dark);
  await expect(app).toHaveAttribute("data-art", "Soft");
  await expect(app).toHaveAttribute("data-frame", "Wide");
  await expect(app).toHaveAttribute("data-axes", "false");
  await expect(page.locator("main")).toHaveAttribute("data-motion", "off");
  await toggle.click();
  await panel.getByRole("button", { name: "Reset display settings" }).click();
  await expect(app).toHaveAttribute("data-art", "Full");
  await expect(app).toHaveAttribute("data-frame", "Lens");
  await expect(app).toHaveAttribute("data-axes", "true");
  await expect(html).toHaveAttribute("data-theme", "dark");
  await expect(icon).toHaveAttribute("href", dark);
  await page.keyboard.press("Escape");
  await page.locator(".theme-toggle").click();
  await page.reload();
  await expect(html).toHaveAttribute("data-theme", "light");
  await expect(icon).toHaveAttribute("href", light);
});

test("the favicon follows every theme click synchronously even offline", async ({
  page,
  context,
}) => {
  await page.goto("/");
  const toggle = page.locator(".theme-toggle");
  await expect(toggle).toBeVisible();
  await context.setOffline(true);
  try {
    const icons = await toggle.evaluate(async (button: HTMLButtonElement) => {
      const link = document.querySelector<HTMLLinkElement>('link[rel="icon"]')!;
      const values = [link.href];
      for (let n = 0; n < 6; n++) {
        button.click();
        values.push(link.href);
        // Give React a turn before the next click, after reading the link.
        await Promise.resolve();
      }
      for (const src of new Set(values)) {
        const image = new Image();
        image.src = src;
        await image.decode();
      }
      return values;
    });
    const [light, dark] = icons;
    expect(dark).not.toBe(light);
    expect(icons).toEqual([light, dark, light, dark, light, dark, light]);
  } finally {
    await context.setOffline(false);
  }
});

test("the target ruler and numeric inputs edit the same eV range", async ({
  page,
}) => {
  await page.goto("/#discover");
  const lower = page.getByRole("slider", { name: "Lower target energy" });
  const upper = page.getByRole("slider", { name: "Upper target energy" });
  const min = page.getByLabel("Target lower bound in eV"),
    max = page.getByLabel("Target upper bound in eV");
  await lower.press("ArrowRight");
  await expect(min).toHaveValue("0.9");
  await upper.press("Shift+ArrowLeft");
  await expect(max).toHaveValue("2.49");
  await max.fill("8");
  await expect(upper).toHaveAttribute("aria-valuenow", "8");
  await upper.scrollIntoViewIfNeeded();
  const box = (await page.locator(".energy-scale").boundingBox())!;
  await upper.hover();
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * 0.75, box.y + box.height / 2, {
    steps: 10,
  });
  await expect(max).toHaveValue("6");
  await expect(upper).toHaveAttribute("aria-valuemax", "8");
  await page.mouse.up();
  await expect(upper).toHaveAttribute("aria-valuemax", "6");
  await lower.press("End");
  await expect(min).toHaveValue("6");
  await expect(page.locator(".energy-scale")).toHaveAttribute(
    "data-tight",
    "true",
  );
  await upper.press("ArrowLeft");
  await expect(max).toHaveValue("6");
});

test("the lens clips the zoomed model and the support disclosure is centred", async ({
  page,
}) => {
  await page.addInitScript(() =>
    localStorage.setItem("anisometric.structuresOffline", "1"),
  );
  await page.goto("/");
  await page.getByRole("button", { name: "ZnO", exact: true }).click();
  const canvas = page.locator(".crystal-canvas canvas");
  await expect(canvas).toHaveAttribute("data-sites", "32");
  await page.getByRole("button", { name: "Zoom in", exact: true }).click();
  await expect(canvas).toHaveCSS("clip-path", /^circle/);
  await expect(page.locator(".lens-scale")).not.toHaveText("1.00×");
  await page.getByRole("button", { name: "Personalise", exact: true }).click();
  await page.getByRole("button", { name: "Wide", exact: true }).click();
  await expect(canvas).toHaveCSS("clip-path", /^inset/);
  await page.keyboard.press("Escape");
  const summary = page.locator(".descriptor-readout > summary").first();
  await summary.hover();
  const padding = await summary.evaluate((el) => {
    const box = el.getBoundingClientRect();
    const labels = Array.from(el.children, (child) =>
      child.getBoundingClientRect(),
    );
    return [
      labels[0].left - box.left,
      box.right - labels[1].right,
      ...labels.map((r) =>
        Math.abs(r.top + r.height / 2 - box.top - box.height / 2),
      ),
    ];
  });
  expect(Math.min(...padding.slice(0, 2))).toBeGreaterThanOrEqual(12);
  expect(Math.max(...padding.slice(2))).toBeLessThan(1);
});

test("the header and the research art fit through the layout breakpoints", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.locator(".mode-indicator")).toHaveText("Live");
  await page.getByRole("button", { name: "Research", exact: true }).click();
  await expect(page.locator("#rx-reliability")).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  for (const width of [
    320, 375, 390, 430, 450, 768, 920, 1024, 1040, 1100, 1280, 1440,
  ]) {
    await page.setViewportSize({ width, height: 850 });
    const issues = await page.evaluate(() => {
      const rect = (selector: string) =>
        document.querySelector(selector)!.getBoundingClientRect();
      const brand = rect(".app-signature"),
        tools = rect(".header-actions"),
        nav = rect(".app-header nav");
      return [
        document.documentElement.scrollWidth - innerWidth,
        tools.right - innerWidth,
        brand.right - tools.left,
        nav.top < brand.bottom && nav.bottom > brand.top
          ? Math.max(brand.right - nav.left, nav.right - tools.left)
          : 0,
      ];
    });
    expect(Math.max(...issues), String(width)).toBeLessThanOrEqual(1);
  }
});
