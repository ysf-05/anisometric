/** interface: element colours, related compounds and analogue presentation states. */
import { test } from "node:test";
import assert from "node:assert/strict";
import path from "node:path";
import { createServer } from "vite";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";

async function load(modules) {
  const server = await createServer({
    root: path.resolve(import.meta.dirname, ".."),
    cacheDir: "node_modules/.vite-tests",
    server: { middlewareMode: true, hmr: false },
    appType: "custom",
  });
  try {
    return await Promise.all(modules.map((m) => server.ssrLoadModule(m)));
  } finally {
    await server.close();
  }
}

test("every Jmol element has a colour and elements shown together are distinct", async () => {
  const [{ elementPalette, elementTone, deltaE }, { jmolColours }] = await load(
    ["/src/viewer/model.ts", "/src/viewer/elementColours.ts"],
  );
  const elements = Object.keys(jmolColours);
  assert.equal(elements.length, 109);
  const fallback = "#aab7bd";
  for (const e of elements) {
    assert.match(elementTone(e), /^#[0-9a-f]{6}$/);
    assert.notEqual(elementTone(e), fallback, `${e} uses the fallback`);
  }
  // The reported defect: Cd and Se previously shared the fallback colour.
  const cdse = elementPalette(["Cd", "Se", "Cd"]);
  assert.deepEqual(Object.keys(cdse).sort(), ["Cd", "Se"]);
  assert.notEqual(cdse.Cd, cdse.Se);
  assert.ok(deltaE(cdse.Cd, cdse.Se) >= 28);
  // Approved tones are preserved for the bundled references.
  assert.deepEqual(elementPalette(["Zn", "O"]), {
    O: "#d3a48f",
    Zn: "#87aecd",
  });
  // Every pair of elements is distinct when shown together, deterministically.
  for (let i = 0; i < elements.length; i++)
    for (let j = i + 1; j < elements.length; j++) {
      const p = elementPalette([elements[i], elements[j]]);
      assert.ok(
        deltaE(p[elements[i]], p[elements[j]]) >= 28,
        `${elements[i]}/${elements[j]}`,
      );
    }
  for (const set of [
    ["Cu", "In", "Se"],
    ["Cu", "Zn", "Sn", "S"],
    ["Y", "Ba", "Cu", "O"],
    ["Ga", "Zn", "O"],
  ]) {
    const p = elementPalette(set);
    assert.deepEqual(
      p,
      elementPalette([...set].reverse()),
      "order-independent",
    );
    const colours = Object.values(p);
    for (let i = 0; i < colours.length; i++)
      for (let j = i + 1; j < colours.length; j++)
        assert.ok(deltaE(colours[i], colours[j]) >= 28, set.join("-"));
  }
});

test("related familiar compounds favour same-group swaps and never invent relations", async () => {
  const [{ relatedCompounds }] = await load(["/src/data/formulaCatalogue.ts"]);
  const zno = relatedCompounds("ZnO", "experimental_bandgap_eV");
  assert.equal(zno.related[0].formula, "ZnS");
  assert.equal(zno.related[0].relation, "same_group_swap");
  assert.ok(zno.related.every((c) => c.formula !== "ZnO"));
  const si = relatedCompounds("Si", "experimental_bandgap_eV");
  assert.deepEqual(
    si.related.map((c) => c.relation),
    si.related.map(() => "same_group_swap"),
  );
  assert.deepEqual(relatedCompounds("Xq", "experimental_bandgap_eV"), {
    sameSystem: [],
    related: [],
  });
  assert.ok(
    relatedCompounds("MgB2", "critical_temperature_K").related.every(
      (c) => c.superconductor,
    ),
  );
});

test("analogue card distinguishes eligible, ineligible, in-training and missing output", async () => {
  const [{ default: AnalogueCard }] = await load([
    "/src/components/AnalogueCard.tsx",
  ]);
  const response = {
    property_id: "experimental_bandgap_eV",
    units: "eV",
    model_version: "invented-presentation-test",
  };
  const base = {
    original_formula: "GaN",
    canonical_id: "Ga:1/2|N:1/2",
    chemical_system: "Ga-N",
    unavailable: {},
    chemical_support: { familiar_system: false },
  };
  const analogue = {
    eligible_count: 2,
    fallback: false,
    disabled_for_known_training: false,
    applied_point_change: -0.09,
    relationship: "invented",
    selected_anchor: {
      canonical_id: "N:1/2|Tl:1/2",
      replaced_element: "Tl",
      replacement_element: "Ga",
      preserved_shared_fractions: { N: "1/2" },
    },
  };
  const render = (row) =>
    renderToStaticMarkup(
      React.createElement(AnalogueCard, {
        response,
        row: { ...base, ...row },
        canonicalFormula: (c) => c,
      }),
    );
  const eligible = render({
    analogue,
    network: {
      nodes: [
        { id: "Ga:1/2|N:1/2", role: "query", formula: "GaN" },
        { id: "N:1/2|Tl:1/2", role: "training_analogue", formula: "TlN" },
        { id: "Ga:1/2|P:1/2", role: "training_analogue", formula: "GaP" },
      ],
      edges: [
        {
          target: "N:1/2|Tl:1/2",
          replaced_element: "Tl",
          replacement_element: "Ga",
          selected: true,
        },
        {
          target: "Ga:1/2|P:1/2",
          replaced_element: "P",
          replacement_element: "N",
          selected: false,
        },
      ],
    },
  });
  assert.match(eligible, /data-analogue-state="eligible"/);
  assert.match(eligible, /used for adjustment/);
  assert.match(eligible, /−0\.09 eV/);
  // A strict analogue is not repeated among the related familiar compounds.
  assert.equal(eligible.split('aria-label="Investigate GaP"').length, 1);
  const ineligible = render({
    analogue: {
      ...analogue,
      eligible_count: 0,
      fallback: true,
      selected_anchor: null,
      applied_point_change: 0,
    },
    network: { nodes: [], edges: [] },
  });
  assert.match(ineligible, /data-analogue-state="ineligible"/);
  assert.match(ineligible, /None in the training data.*one same-group swap/);
  const training = render({
    analogue: { ...analogue, disabled_for_known_training: true },
  });
  assert.match(training, /data-analogue-state="training"/);
  const missing = render({
    analogue: null,
    unavailable: { analogue: "Analogue index not loaded." },
  });
  assert.match(missing, /data-analogue-state="missing"/);
  assert.match(missing, /Analogue index not loaded\./);
  assert.match(missing, /prediction itself is unaffected/);
});
