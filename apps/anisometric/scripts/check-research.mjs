import { checkCopy } from "./check-copy.mjs";
import { chromium, expect } from "@playwright/test";
import { createServer } from "node:http";
import { readFileSync, readdirSync } from "node:fs";
import assert from "node:assert/strict";
const dir = "dist-research",
  base = "/nested/anisometric/";
const mime = {
  webp: "image/webp",
  woff2: "font/woff2",
  js: "text/javascript",
  css: "text/css",
  html: "text/html",
  txt: "text/plain",
};
const assets = new Map();
for (const name of readdirSync(dir, { recursive: true, withFileTypes: true })) {
  if (!name.isFile()) continue;
  const filename = name.parentPath + "/" + name.name;
  const bytes = readFileSync(filename);
  const relative = filename.slice(dir.length + 1);
  assert.match(
    relative,
    /^(index\.html|SOFTWARE_NOTICES\.txt|FONT_LICENSES\.txt|fonts\/NEWSREADER-LICENSE\.txt|assets\/((?:opal|crystal)-[\w-]+\.webp|index-[\w-]+\.(js|css)|(newsreader|geist|geist-mono)-latin-wght-normal-[\w-]+\.woff2))$/,
  );
  if (!filename.endsWith("woff2"))
    assert.doesNotMatch(
      bytes.toString(),
      /localhost|127\.0\.0\.1|\/Users\/|canonical_id|original_formula|synthetic_fixture|serving_manifest_sha256|\/v1\/|\.cif\b|\.pdf\b/,
    );
  assets.set(base + relative, bytes);
}
assert.equal(assets.size, 11);
for (const name of ["opal", "crystal"]) {
  const image = [...assets].find(([file]) =>
    file.includes("/assets/" + name + "-"),
  );
  assert.deepEqual(image?.[1], readFileSync("src/studio/" + name + ".webp"));
}
const server = createServer((req, res) => {
  const file = req.url === base ? base + "index.html" : req.url;
  if (!assets.has(file)) {
    res.writeHead(404).end();
    return;
  }
  res.setHeader("Content-Type", mime[file.split(".").at(-1)]);
  res.end(assets.get(file));
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const origin = "http://127.0.0.1:" + server.address().port;
const browser = await chromium.launch(
  process.env.CI ? {} : { channel: "chrome" },
);
try {
  for (const width of [1440, 390, 320]) {
    const page = await browser.newPage({
      viewport: { width, height: 850 },
      colorScheme: width === 390 ? "dark" : "light",
      reducedMotion: "reduce",
      serviceWorkers: "block",
    });
    const errors = [],
      seen = new Set();
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("console", (m) => {
      if (m.type() === "error") errors.push(m.text());
    });
    page.on("response", (r) => {
      if (!r.ok()) errors.push(r.status());
    });
    page.on("requestfailed", (r) => errors.push(r.url()));
    await page.route("**/*", (route) => {
      const u = new URL(route.request().url());
      if (
        u.origin !== origin ||
        !(u.pathname === base || assets.has(u.pathname)) ||
        ["xhr", "fetch", "websocket"].includes(route.request().resourceType())
      ) {
        errors.push(u.href);
        return route.abort();
      }
      seen.add(u.pathname);
      return route.continue();
    });
    await page.addInitScript(() => {
      const get = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function (type, ...args) {
        return type.includes("webgl") ? null : get.call(this, type, ...args);
      };
    });
    const at = (s) => page.locator(s);
    await page.goto(origin + base);
    await expect(at("h1")).toBeVisible();
    const icon = at('link[rel="icon"]');
    await expect(at("html")).toHaveAttribute("data-theme", "light");
    await expect(icon).toHaveAttribute("href", /^data:image\/svg\+xml,/);
    const light = await icon.getAttribute("href");
    if (width === 390) {
      await page.getByRole("button", { name: "Dark mode" }).click();
      await expect(at("html")).toHaveAttribute("data-theme", "dark");
      await expect(icon).toHaveAttribute("href", /^data:image\/svg\+xml,/);
      await expect(icon).not.toHaveAttribute("href", light);
    }
    await page.evaluate(() => document.fonts.ready);
    const studyGap = await at(".study-toggle").evaluate(
      (el) =>
        el.getBoundingClientRect().top -
        el.previousElementSibling.getBoundingClientRect().bottom,
    );
    assert(studyGap >= 18 && studyGap <= 28, "Unexpected case study spacing");

    if (process.env.CAPTURES)
      await page.screenshot({
        path: process.env.CAPTURES + "/preview-" + width + ".png",
      });
    const fits = async () =>
      assert(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
        "overflow at " + width,
      );
    await fits();
    await page.getByText("Inspect the evidence").click();
    await expect(at("#rx-generalisation h2")).toBeFocused();
    await at("#rx-generalisation .evidence>summary").first().click();
    await expect(
      at("#rx-generalisation .evidence table").first(),
    ).toContainText("0.460");
    await fits();
    const study = at(".window-study");
    await expect(study).toContainText("0.708 eV");
    await expect(study).toContainText("0.561 eV");
    await study.getByText("Reported in range", { exact: true }).first().click();
    await expect(study).toContainText("0.414 eV");
    await expect(study).toContainText("0.393 eV");
    await expect(study).toContainText("includes zero");
    await fits();
    if (process.env.CAPTURES)
      await study.screenshot({
        path: process.env.CAPTURES + "/window-" + width + ".png",
      });
    await page.goBack();
    await page.getByText("Take a tour").click();
    await expect(at("#rx-problem h2")).toBeFocused();
    await expect(at(".mini-table button")).toHaveCount(118);
    await expect(at(".mini-table button.withheld").first()).toHaveAttribute(
      "aria-label",
      /fewer than five/,
    );
    await expect(at(".mini-table button.absent").first()).toHaveAttribute(
      "aria-label",
      /absent/,
    );
    await at(".mini-table button").first().focus();
    await page.keyboard.press("ArrowRight");
    await expect(at(".mini-table button").nth(1)).toBeFocused();
    await at(".rx-nav").getByText("Next").click();
    await page.reload();
    await expect(at("#rx-generalisation h2")).toBeFocused();
    await at(".rx-nav select").selectOption("rx-reliability");
    await expect(at("#rx-reliability h2")).toBeFocused();
    await at(".uncertainty-lab")
      .getByText("95%", { exact: true })
      .first()
      .click();
    await expect(at("#rx-reliability")).toContainText("75.5%");
    await expect(at("#rx-properties")).toContainText("10.72 K");
    await expect(at("form")).toHaveCount(0);
    await checkCopy(page);
    for (const selector of ["#rx-reliability", "#rx-properties"]) {
      await at(selector + " .evidence>summary").click();
      await at(selector + " .evidence details summary").click();
      await expect(at(selector + " .evidence-files dl")).toHaveText(
        /\.[a-z]+\s*[0-9a-f]{64}/i,
      );
      const receipt = await at(
        selector + " .evidence a[download]",
      ).getAttribute("href");
      assert(
        JSON.parse(decodeURIComponent(receipt.split(",")[1])).every(
          (s) => s.path.startsWith("results/study/") && s.sha256.length === 64,
        ),
      );
      await fits();
    }
    if (width === 1440) {
      await page.evaluate(() => (document.body.style.zoom = "200%"));
      await fits();
    }
    assert.deepEqual(errors, []);
    console.log(width, [...seen]);
    await page.close();
  }
} finally {
  await browser.close();
  server.close();
}
