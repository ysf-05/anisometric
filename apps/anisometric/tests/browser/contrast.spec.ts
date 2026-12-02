import { test, expect } from "@playwright/test";
import fs from "node:fs/promises";
import crypto from "node:crypto";
import path from "node:path";

test("rendered text contrast for both accents, themes and surfaces", async ({
  page,
}) => {
  const checks: object[] = [];
  for (const theme of ["light", "dark"])
    for (const accent of ["blue", "violet"]) {
      await page.goto("/");
      await page
        .getByRole("button", { name: "Personalise", exact: true })
        .click();
      await page
        .getByRole("button", {
          name: `${theme === "light" ? "Light" : "Dark"} appearance`,
        })
        .click();
      await page
        .getByRole("button", {
          name: `${accent === "blue" ? "blue" : "purple"} accent palette`,
        })
        .click();
      await page.getByRole("button", { name: "Close personalisation" }).click();
      for (const surface of ["landing", "workspace"]) {
        if (surface === "workspace")
          await page
            .getByRole("button", { name: "Discover", exact: true })
            .click();
        const pairs = await page.evaluate((surface) => {
          const computed = getComputedStyle(document.querySelector(".app")!);
          const rgb = (value: string): number[] => {
            const canvas = document.createElement("canvas");
            canvas.width = canvas.height = 1;
            const ctx = canvas.getContext("2d")!;
            ctx.fillStyle = value;
            ctx.fillRect(0, 0, 1, 1);
            return Array.from(ctx.getImageData(0, 0, 1, 1).data).slice(0, 3);
          };
          const token = (name: string) =>
            rgb(computed.getPropertyValue(`--${name}`).trim());
          const ratio = (a: number[], b: number[]) => {
            const lum = (c: number[]) =>
              c
                .map((v) => v / 255)
                .map((v) =>
                  v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4,
                )
                .reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
            return (
              (Math.max(lum(a), lum(b)) + 0.05) /
              (Math.min(lum(a), lum(b)) + 0.05)
            );
          };
          const checks = [];
          const bg = token("bg"),
            accent = token("accent");
          const opacity =
            document.documentElement.dataset.theme === "dark" ? 0.04 : 0.1;
          const backgrounds =
            surface === "landing"
              ? [
                  bg,
                  bg.map((v, i) => v * (1 - opacity) + accent[i] * opacity),
                  token("surface"),
                ]
              : [bg, token("surface"), token("surface-2")];
          for (const fg of ["fg", "muted", "accent-text"])
            for (const background of backgrounds)
              checks.push({
                pair: fg,
                foreground: token(fg),
                background,
                ratio: ratio(token(fg), background),
              });
          for (const [fg, bg] of [
            ["warning", "warning-bg"],
            ["on-accent", "accent"],
          ])
            checks.push({
              pair: `${fg}/${bg}`,
              foreground: token(fg),
              background: token(bg),
              ratio: ratio(token(fg), token(bg)),
            });
          const selectors =
            surface === "landing"
              ? [
                  ".landing-description",
                  ".property-field label",
                  ".search-submit",
                  ".landing-disclosure span",
                ]
              : [".fixture-banner", ".workspace-intro h1"];
          for (const selector of selectors) {
            const el = document.querySelector(selector)!;
            const style = getComputedStyle(el);
            let parent: Element | null = el,
              background = "rgba(0, 0, 0, 0)";
            while (parent && background === "rgba(0, 0, 0, 0)") {
              background = getComputedStyle(parent).backgroundColor;
              parent = parent.parentElement;
            }
            checks.push({
              pair: selector,
              foreground: rgb(style.color),
              background: rgb(background),
              ratio: ratio(rgb(style.color), rgb(background)),
            });
          }
          return checks;
        }, surface);
        for (const pair of pairs) {
          checks.push({ theme, accent, surface, ...pair });
          expect(
            pair.ratio,
            `${theme}/${accent}/${surface}/${pair.pair}`,
          ).toBeGreaterThanOrEqual(4.5);
        }
      }
    }
  const css = await fs.readFile("src/styles.css");
  const directory = path.resolve(
    process.env.ANISOMETRIC_RESULTS_DIR ?? "../../results/milestone8b/local",
  );
  await fs.mkdir(directory, { recursive: true });
  await fs.writeFile(
    path.join(directory, "contrast.json"),
    JSON.stringify(
      {
        method:
          "Browser-computed semantic and representative text colours; landing gradient endpoints; WCAG relative luminance, normal text AA; not full accessibility certification",
        css_sha256: crypto.createHash("sha256").update(css).digest("hex"),
        checks,
      },
      null,
      2,
    ) + "\n",
  );
});
