import { defineConfig, devices } from "@playwright/test";

// Tests the built site in ./public. Set BASE_URL to test a deployed preview instead.
export default defineConfig({
  testDir: "tests",
  reporter: "list",
  use: { baseURL: process.env.BASE_URL ?? "http://localhost:1313" },
  webServer: process.env.BASE_URL
    ? undefined
    : { command: "python3 -m http.server 1313 -d public", url: "http://localhost:1313", reuseExistingServer: true },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
