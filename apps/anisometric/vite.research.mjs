import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { resolve, relative } from "node:path";
const here = import.meta.dirname;
const src = resolve(here, "src");
const allowed = new Set([
  "StandaloneResearch.tsx",
  "theme.ts",
  "components/Backdrop.tsx",
  "ReviewNotebook.tsx",
  "styles.css",
  "preview.css",
  "data/aggregates.ts",
  "data/reviewed.json",
  "data/researchV2.json",
  // Averages over whole test sets. tests/atlas-study.test.mjs keeps single compounds out.
  "data/atlasStudy.ts",
  "data/atlasStudy.json",
  ...[
    "Explorer.tsx",
    "ResearchOpening.tsx",
    "routes.ts",
    "research.css",
    "periodic.ts",
    "Landscape.tsx",
    "ResultsExplorer.tsx",
    "charts.tsx",
    "UncertaintyLab.tsx",
    "Evidence.tsx",
    "WindowComparison.tsx",
  ].map((name) => "components/research/" + name),
]);
const read = (path) => readFileSync(resolve(here, path));
// Only these illustrations may accompany the public aggregate edition.
const art = new Map([
  [
    "crystal",
    "8db5f7b74212a094a7681ce29ae0ff92978e62a2921a5036a5478b656c2edda4",
  ],
  ["opal", "c73464502eb2e79ac91636abbd45b9e2e7b35c66c6e4c79c64869d615c29dd45"],
]);
const documents =
  process.env.ANISOMETRIC_PAPER_REVIEW === "1"
    ? {
        "Research brief": "Anisometric_Research_Brief.pdf",
        Manuscript: "Anisometric_V2_Research_Paper.pdf",
        Supplement: "Anisometric_V2_Supplementary_Information.pdf",
      }
    : {};
export default defineConfig({
  define: { __REVIEW_DOCUMENTS__: JSON.stringify(documents) },
  root: resolve(here, "research"),
  base: "./",
  publicDir: false,
  build: {
    outDir: resolve(
      here,
      Object.keys(documents).length ? "dist-review" : "dist-research",
    ),
    emptyOutDir: true,
    sourcemap: false,
  },
  plugins: [
    react(),
    {
      name: "reviewed-aggregates",
      enforce: "pre",
      buildStart() {
        for (const fileName of Object.values(documents)) {
          const bytes = read("../../output/pdf/" + fileName);
          const receipt = JSON.parse(
            read("../../results/publication/documents_receipt.json"),
          );
          if (
            createHash("sha256").update(bytes).digest("hex") !==
            receipt.documents[fileName].sha256
          )
            this.error("Document hash mismatch");
          this.emitFile({ type: "asset", fileName, source: bytes });
        }
        const notices = [
          "../../LICENSE",
          "node_modules/react/LICENSE",
          "node_modules/react-dom/LICENSE",
          "node_modules/scheduler/LICENSE",
        ];
        this.emitFile({
          type: "asset",
          fileName: "SOFTWARE_NOTICES.txt",
          source: notices
            .map((name) =>
              name.split("/").at(-2) === ".."
                ? "Anisometric\n" + read(name)
                : name.split("/").at(-2) + "\n" + read(name),
            )
            .join("\n\n"),
        });

        if (
          createHash("sha256")
            .update(read("src/data/reviewed.json"))
            .digest("hex") !==
          "5706abcbabb992a8f18de7234a9ccdd6e01e712673e881792bb1c57fcb27bf70"
        )
          this.error("Review the new source excerpts before distributing");
        for (const fileName of [
          "FONT_LICENSES.txt",
          "fonts/NEWSREADER-LICENSE.txt",
        ])
          this.emitFile({
            type: "asset",
            fileName,
            source: read("public/" + fileName),
          });
      },
      transform(code, id) {
        if (id === resolve(src, "styles.css"))
          return code.replace(
            "/fonts/newsreader-latin-wght-normal.woff2",
            "../public/fonts/newsreader-latin-wght-normal.woff2",
          );
      },
      load(id) {
        if (id !== resolve(src, "data/researchV2.json")) return;
        const raw = read(id);
        if (
          createHash("sha256").update(raw).digest("hex") !==
          "07c21413c31e7515a89c9c3200ea79a9e25387355d09165c09b820c728324005"
        )
          this.error("Review new aggregate content before shipping");
        const {
          k_min,
          aggregates,
          band_gap_stage_b: bg,
          tc,
          u4,
        } = JSON.parse(raw);
        for (const a of Object.values(aggregates)) {
          delete a.descriptors;
          delete a.families;
          for (const c of a.landscape.cells) delete c.zero_fraction;
        }
        const { groups, levels, threshold_eV } = u4;
        return JSON.stringify({
          k_min,
          aggregates,
          band_gap_stage_b: {
            points: bg.points,
            intervals: bg.intervals,
            units: bg.units,
          },
          tc: { points: tc.points, units: tc.units },
          u4: { groups, levels, threshold_eV },
        });
      },
      generateBundle(_, bundle) {
        for (const id of this.getModuleIds()) {
          if (id.startsWith(src + "/") && !allowed.has(relative(src, id)))
            this.error("Unreviewed preview import " + relative(src, id));
        }
        for (const name of Object.keys(bundle)) {
          if (Object.values(documents).includes(name)) continue;
          const image = /^assets\/(crystal|opal)-[\w-]+\.webp$/.exec(name);
          if (
            image &&
            bundle[name].type === "asset" &&
            createHash("sha256").update(bundle[name].source).digest("hex") ===
              art.get(image[1])
          )
            continue;
          if (
            !/^(?:index\.html|SOFTWARE_NOTICES\.txt|FONT_LICENSES\.txt|fonts\/(?:NEWSREADER-LICENSE\.txt|newsreader-latin-wght-normal\.woff2)|assets\/(?:index-[\w-]+\.(?:css|js)|(?:geist-(?:mono-)?|newsreader-)latin-wght-normal-[\w-]+\.woff2))$/.test(
              name,
            )
          )
            this.error("Unexpected preview asset " + name);
        }
      },
    },
  ],
});
