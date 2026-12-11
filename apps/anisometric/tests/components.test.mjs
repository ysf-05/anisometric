import { test } from "node:test";
import assert from "node:assert/strict";
import path from "node:path";
import { createServer } from "vite";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { fixtures } from "../src/data/adapter.ts";
import { createDiscoverySession } from "../src/session.ts";
const root = path.resolve(import.meta.dirname, "..");
test("scientific components render explicit compatibility, qualifications and accessible alternatives", async () => {
  const server = await createServer({
    root,
    cacheDir: "node_modules/.vite-tests",
    server: { middlewareMode: true },
    appType: "custom",
  });
  try {
    const { default: Analysis } = await server.ssrLoadModule(
      "/src/components/Analysis.tsx",
    );
    const bg = renderToStaticMarkup(
      React.createElement(Analysis, {
        response: fixtures.predictions.ZnO,
        shortlist: [],
        onShortlist: () => {},
        onDiscover: () => {},
      }),
    );
    assert.match(bg, /CONVENTIONAL POINT/);
    assert.match(bg, /ILLUSTRATIVE/);
    assert.match(bg, /Standard nominal 90% interval/);
    assert.ok(bg.includes("Neither is an individual success probability."));
    assert.match(bg, /aria-label="Oxygen/);
    const tc = renderToStaticMarkup(
      React.createElement(Analysis, {
        response: fixtures.predictions.MgB2,
        shortlist: [],
        onShortlist: () => {},
        onDiscover: () => {},
      }),
    );
    assert.match(
      tc,
      /cannot determine whether this composition is superconducting/,
    );
    assert.match(tc, /No calibrated Tc intervals exist/);
    assert.ok(!tc.includes("Standard nominal 90% interval"));
    assert.ok(
      tc.includes("Strict analogue residual correction is unavailable for Tc"),
    );
    assert.ok(!tc.includes("No eligible strict analogue"));
    const { default: Discovery } = await server.ssrLoadModule(
      "/src/components/Discovery.tsx",
    );
    const discover = renderToStaticMarkup(
      React.createElement(Discovery, {
        selected: "O:1/2|Zn:1/2",
        session: createDiscoverySession(),
        setSession: () => {},
        onSelect: () => {},
        shortlist: [],
        onShortlist: () => {},
        onAnalyse: () => {},
      }),
    );
    assert.match(discover, /Authored synthetic rankings/);
    assert.match(discover, /not live calculations/);
    assert.match(discover, /Select a projected candidate/);
    assert.match(discover, /No measured values/);
    const { default: Research } = await server.ssrLoadModule(
      "/src/components/Research.tsx",
    );
    const research = renderToStaticMarkup(React.createElement(Research));
    assert.match(
      research,
      /Verified aggregate results from the original study/,
    );
    assert.match(research, /no independent external predictive validation/);
    assert.match(research, /primary full-population endpoint/);
    assert.match(research, /not a new-pool precision guarantee/);
    const { default: App } = await server.ssrLoadModule(
      "/src/SyntheticApp.tsx",
    );
    const originals = {
      location: globalThis.location,
      localStorage: globalThis.localStorage,
      window: globalThis.window,
    };
    try {
      globalThis.localStorage = { getItem: () => null };
      globalThis.window = { matchMedia: () => ({ matches: false }) };
      for (const route of [
        "home",
        "analysis",
        "discover",
        "explore",
        "research",
        "planner",
      ]) {
        globalThis.location = { hash: "#" + route };
        const shell = renderToStaticMarkup(React.createElement(App));
        assert.ok(shell.includes("Anisometric"), route);
        if (route === "home") {
          assert.match(shell, /<h1>anisometric\.<\/h1>/);
          assert.match(
            shell,
            /Explore material properties and discover promising compositions/,
          );
          assert.ok(!shell.includes("Predictive Materials Informatics"));
          assert.ok(!shell.includes("Begin with a composition"));
          assert.ok(!shell.includes("Wordmark type"));
          assert.match(shell, /Material property/);
          assert.ok(shell.includes("Electronic band gap (eV)"));
          assert.ok(shell.includes("Critical temperature (K)"));
          assert.ok(shell.includes('aria-label="Personalise"'));
          assert.ok(!shell.includes("Provisional design controls"));
          assert.ok(!shell.includes('class="form-hint"'));
          assert.ok(!shell.includes('class="preview-label"'));
          assert.match(shell, /Rotate left abstract form/);
          assert.match(shell, /Rotate right abstract form/);
          assert.match(
            shell,
            /not material structure, scientific data or a prediction landscape/,
          );
          assert.ok(!shell.includes('class="backdrop-caption"'));
          assert.ok(!shell.includes('class="app-footer"'));
          assert.ok(
            shell.indexOf("SYNTHETIC DESIGN PREVIEW") <
              shell.indexOf("Start with a candidate list"),
          );
          assert.ok(!shell.includes("representation / 03"));
        }
        assert.ok(
          shell.includes(
            route === "research"
              ? "Verified aggregate evidence"
              : route === "home"
                ? "SYNTHETIC DESIGN PREVIEW"
                : "all displayed per-material values and rankings are invented fixtures",
          ),
          route,
        );
        assert.ok(
          !shell.includes("Built on the BandGapAtlas research framework"),
        );
        assert.ok(!shell.includes("Local development ·"));
        assert.ok(
          !shell.includes(
            "One candidate selection, three complementary views.",
          ),
        );
        assert.ok(!shell.includes("Click a composition or projected point"));
      }
    } finally {
      for (const [key, value] of Object.entries(originals)) {
        if (value === undefined) delete globalThis[key];
        else globalThis[key] = value;
      }
    }
  } finally {
    await server.close();
  }
});
