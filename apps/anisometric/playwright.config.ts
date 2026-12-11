import { defineConfig } from "@playwright/test";
import path from "node:path";
const results = path.resolve(
  process.env.ANISOMETRIC_RESULTS_DIR ?? "../../results/milestone8b/local",
);
const baseURL = process.env.ANISOMETRIC_BASE_URL ?? "http://127.0.0.1:5173";
if (!["http://127.0.0.1:5173", "http://127.0.0.1:4173"].includes(baseURL))
  throw new Error("Use an existing allowlisted loopback origin.");
export default defineConfig({
  testDir: "./tests/browser",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 30000,
  outputDir: path.join(results, "playwright-artifacts"),
  reporter: [
    ["list"],
    ["json", { outputFile: path.join(results, "playwright.json") }],
  ],
  use: {
    baseURL,
    channel: process.env.ANISOMETRIC_BROWSER_EXECUTABLE ? undefined : "chrome",
    launchOptions: process.env.ANISOMETRIC_BROWSER_EXECUTABLE
      ? { executablePath: process.env.ANISOMETRIC_BROWSER_EXECUTABLE }
      : {},
    headless: true,
    // M9C: automatic structure lookup must not contact the real COD from the
    // general regression suite. Specs that exercise online lookup opt out and
    // use the deterministic local fixture provider instead.
    storageState: {
      cookies: [],
      origins: [
        {
          origin: baseURL,
          localStorage: [{ name: "anisometric.structuresOffline", value: "1" }],
        },
      ],
    },
    viewport: { width: 1440, height: 1000 },
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  webServer:
    process.env.ANISOMETRIC_REQUIRE_RUNNING === "1"
      ? undefined
      : {
          command: baseURL.endsWith(":4173")
            ? "npm exec vite -- --host 127.0.0.1 --port 4173 --strictPort"
            : "npm run dev",
          url: baseURL,
          reuseExistingServer: true,
          timeout: 20000,
        },
});
