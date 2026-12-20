import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { resolve, relative } from "node:path";

const here = import.meta.dirname;
const src = resolve(here, "src");
export default defineConfig({
  root: resolve(here, "hosted"),
  publicDir: resolve(here, "public"),
  define: { __REVIEW_DOCUMENTS__: "{}", "import.meta.env.VITE_HOSTED": "true" },
  build: {
    outDir: resolve(here, "dist-hosted"),
    emptyOutDir: true,
    sourcemap: false,
  },
  plugins: [
    react(),
    {
      name: "hosted-boundary",
      generateBundle() {
        for (const id of this.getModuleIds()) {
          if (!id.startsWith(src + "/")) continue;
          const path = relative(src, id);
          if (
            /^(?:App|SyntheticApp|StandaloneResearch|.*preview)\.tsx$|fixtures?\//i.test(
              path,
            )
          )
            this.error("Unexpected development module " + path);
        }
      },
    },
  ],
});
