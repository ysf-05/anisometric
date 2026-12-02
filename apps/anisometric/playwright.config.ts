import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests/browser",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 30000,
  outputDir: "../../results/milestone8b/local/playwright-artifacts",
  reporter: [
    ["list"],
    ["json", { outputFile: "../../results/milestone8b/local/playwright.json" }],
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
