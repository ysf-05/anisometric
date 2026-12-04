import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    fs: { strict: true },
  },
  build: {
    sourcemap: false,
    rollupOptions: {
      input: {
        app: "index.html",
        researchPreview: "research-preview.html",
        crystalPreview: "crystal-preview.html",
      },
    },
  },
});
