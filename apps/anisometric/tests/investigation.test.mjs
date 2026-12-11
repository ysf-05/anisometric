import { test } from "node:test";
import assert from "node:assert/strict";
import path from "node:path";
import { createServer } from "vite";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";

test("interval presentation preserves supplied bounds and separates correction without scientific requests", async () => {
  const server = await createServer({
    root: path.resolve(import.meta.dirname, ".."),
    cacheDir: "node_modules/.vite-tests",
    server: { middlewareMode: true, hmr: false },
    appType: "custom",
  });
  try {
    const { default: Interval } = await server.ssrLoadModule(
      "/src/components/PredictionInterval.tsx",
    );
    for (const values of [
      {
        point: 0,
        corrected: null,
        interval: { lower: -1, upper: 2, level: 0.9 },
      },
      {
        point: -2,
        corrected: -3,
        interval: { lower: -5, upper: -1, level: 0.8 },
      },
      {
        point: 120,
        corrected: 160,
        interval: { lower: 100, upper: 140, level: 0.9 },
      },
      { point: 0, corrected: null },
    ]) {
      const original = JSON.stringify(values);
      const html = renderToStaticMarkup(
        React.createElement(Interval, {
          ...values,
          units: "eV",
          description: "Invented presentation test, not scientific evidence.",
        }),
      );
      assert.equal(JSON.stringify(values), original);
      assert.ok(!/NaN|Infinity/.test(html));
      assert.match(html, /Invented presentation test/);
      assert.match(html, /investigation-interval-ticks/);
      assert.ok(
        [...html.matchAll(/<text\b[^>]*>/g)].every(([tag]) =>
          tag.includes('class="interval-context-label"'),
        ),
        "only aria-hidden context labels may appear inside the SVG",
      );
      if (values.interval) {
        assert.match(html, /visible light/);
        assert.match(
          html,
          /Rainbow strip: photon energies of visible light \(1\.65–3\.26 eV\), for orientation\./,
        );
        const spectrumStops = [
          ...html.matchAll(/<stop offset="([^"]+)" stop-color="([^"]+)"/g),
        ];
        const spectrumEnergies = [1.65, 2, 2.1, 2.3, 2.6, 3.1, 3.26];
        assert.equal(spectrumStops.length, spectrumEnergies.length);
        for (const [index, energy] of spectrumEnergies.entries()) {
          const expected = ((energy - 1.65) / (3.26 - 1.65)) * 100;
          assert.ok(
            Math.abs(parseFloat(spectrumStops[index][1]) - expected) < 1e-10,
          );
        }
      } else {
        assert.ok(!html.includes("visible light"));
      }
      if (values.interval) {
        assert.ok(
          html.includes(`${values.interval.lower} to ${values.interval.upper}`),
        );
      } else {
        assert.match(html, /No compatible prediction interval supplied/);
      }
      if (values.corrected !== null) {
        assert.match(html, /does not inherit the interval/);
      } else {
        assert.ok(!html.includes('class="corrected-point"'));
      }
    }
    const tc = renderToStaticMarkup(
      React.createElement(Interval, {
        point: 42,
        corrected: null,
        interval: { lower: 35, upper: 49, level: 0.9 },
        units: "K",
        description: "Temperature context test.",
      }),
    );
    assert.match(tc, /liquid helium/);
    assert.match(tc, /liquid nitrogen/);
    assert.match(
      tc,
      /Dashed lines: liquid-helium \(4\.2 K\) and liquid-nitrogen \(77 K\) temperatures, for orientation\./,
    );
  } finally {
    await server.close();
  }
});
