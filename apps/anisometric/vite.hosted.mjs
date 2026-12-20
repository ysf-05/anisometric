import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { resolve, relative } from "node:path";
const here = import.meta.dirname;
const src = resolve(here, "src");
const allow = new Set([
  "Hosted.tsx",
  "hosted.css",
  "brand.ts",
  "theme.ts",
  "styles.css",
  "components/Backdrop.tsx",
  "studio/morning.webp",
  "studio/night.webp",
]);
export default defineConfig({
  root: resolve(here, "hosted"),
  publicDir: false,
  build: {
    outDir: resolve(here, "dist-hosted"),
    emptyOutDir: true,
    sourcemap: false,
  },
  plugins: [
    react(),
    {
      name: "hosted-boundary",
      enforce: "pre",
      transform(code, id) {
        if (id === resolve(src, "styles.css"))
          return code.replace(
            "/fonts/newsreader-latin-wght-normal.woff2",
            "../public/fonts/newsreader-latin-wght-normal.woff2",
          );
      },
      generateBundle() {
        for (const id of this.getModuleIds())
          if (id.startsWith(src + "/") && !allow.has(relative(src, id)))
            this.error("Unexpected client module " + relative(src, id));
      },
    },
  ],
});
