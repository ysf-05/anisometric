// Review only. Serve the allowlisted build at a project subpath with no operator state.
import { chromium, firefox, webkit, expect } from "@playwright/test";
import { createServer } from "node:http";
import { readFileSync, readdirSync } from "node:fs";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
const base = "/nested/anisometric/";
const files = new Map();
const receipt = JSON.parse(
  readFileSync("../../results/publication/documents_receipt.json"),
);
for (const path of readdirSync("dist-review", {
  recursive: true,
  withFileTypes: true,
})) {
  if (!path.isFile()) continue;
  const key = path.parentPath.slice("dist-review".length) + "/" + path.name;
  const bytes = readFileSync(path.parentPath + "/" + path.name);
  if (key.endsWith(".pdf")) {
    assert.equal(
      createHash("sha256").update(bytes).digest("hex"),
      receipt.documents[path.name].sha256,
    );
  } else if (!key.endsWith("woff2"))
    assert.doesNotMatch(
      bytes.toString(),
      /localhost|127\.0\.0\.1|\/Users\/|canonical_id|original_formula|synthetic_fixture|serving_manifest_sha256|\/v1\/|\.cif\b/,
    );
  files.set(base + key.slice(1), bytes);
}
assert.equal(files.size, 14);
const server = createServer((req, res) => {
  const key = req.url === base ? base + "index.html" : req.url;
  if (!files.has(key)) {
    res.writeHead(404).end();
    return;
  }
  res.setHeader(
    "Content-Type",
    {
      js: "text/javascript",
      css: "text/css",
      html: "text/html",
      woff2: "font/woff2",
      webp: "image/webp",
      txt: "text/plain",
      pdf: "application/pdf",
    }[key.split(".").at(-1)],
  );
  res.end(files.get(key));
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const url = "http://127.0.0.1:" + server.address().port + base;
try {
  for (const engine of [chromium, webkit, firefox]) {
    const browser = await engine.launch();
    try {
      for (const width of [1440, 820, 390]) {
        const p = await browser.newPage({
          viewport: { width, height: width === 820 ? 1080 : 900 },
          colorScheme: width === 820 ? "light" : "dark",
          reducedMotion: "reduce",
          serviceWorkers: "block",
        });
        const errors = [];
        p.on("pageerror", (e) => errors.push(e.message));
        await p.route("**/*", (route) => {
          const r = route.request();
          if (
            !r.url().startsWith(url) ||
            ["xhr", "fetch", "websocket"].includes(r.resourceType())
          ) {
            errors.push(r.url());
            return route.abort();
          }
          return route.continue();
        });
        await p.goto(url);
        await expect(p.locator("h1")).toBeVisible();
        await p.evaluate(() => document.fonts.ready);
        const timing = await p.evaluate(() => Math.round(performance.now()));
        assert(
          await p.evaluate(
            () => document.documentElement.scrollWidth <= innerWidth,
          ),
        );
        const capture = async (name) => {
          if (process.env.CAPTURES && engine === chromium)
            await p.screenshot({
              path: process.env.CAPTURES + "/" + name + width + ".png",
              animations: "disabled",
            });
        };
        await capture("home");
        const links = await p.locator(".review-files a").all();
        assert.equal(links.length, 3);
        for (const link of links) {
          const response = await p.request.get(
            new URL(await link.getAttribute("href"), url).href,
          );
          assert.equal(
            (await response.body()).subarray(0, 5).toString(),
            "%PDF-",
          );
        }
        await p
          .getByRole("button", { name: "Critical temperature", exact: true })
          .click();
        await expect(p.locator(".opening-chart")).toContainText("10.76 K");
        await p.getByText("Inspect the evidence").click();
        await expect(p.locator("#rx-properties h2")).toBeFocused();
        await p.reload();
        await expect(p.locator("#rx-properties h2")).toBeFocused();
        await p.locator(".rx-nav select").selectOption("rx-problem");
        await expect(p.locator("#rx-problem h2")).toBeFocused();
        await p.waitForTimeout(350);
        await capture("atlas");
        await p.locator(".mini-table button").first().focus();
        await p.keyboard.press("Enter");
        await expect(p.locator(".element-studies")).toContainText(
          "Critical temperature",
        );
        await p.locator(".review-notes summary").click();
        await p.locator("textarea").fill("Test observation");
        await p.getByText("Save locally").click();
        await p.reload();
        await expect(p.locator("textarea")).toHaveValue("Test observation");
        const clean = await browser.newPage();
        await clean.goto(url + "#rx-limitations");
        await expect(clean.locator("textarea")).toHaveValue("");
        await clean.close();
        assert.deepEqual(errors, []);
        console.log(engine.name(), width, timing, "ms through fonts");
        await p.close();
      }
    } finally {
      await browser.close();
    }
  }
} finally {
  server.close();
}
