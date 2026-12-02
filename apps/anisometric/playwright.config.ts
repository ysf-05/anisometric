import { defineConfig } from "@playwright/test";
import path from "node:path";
const results = path.resolve(
  process.env.ANISOMETRIC_RESULTS_DIR ?? "../../results/milestone8b/local",
);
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
    baseURL: "http://127.0.0.1:5173",
    channel: process.env.ANISOMETRIC_BROWSER_EXECUTABLE ? undefined : "chrome",
    launchOptions: process.env.ANISOMETRIC_BROWSER_EXECUTABLE
      ? { executablePath: process.env.ANISOMETRIC_BROWSER_EXECUTABLE }
      : {},
    headless: true,
    viewport: { width: 1440, height: 1000 },
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  webServer: {
    command: "npm run dev",
    url: "http://127.0.0.1:5173",
    reuseExistingServer: true,
    timeout: 20000,
  },
});
