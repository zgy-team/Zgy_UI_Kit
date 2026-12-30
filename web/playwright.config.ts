import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  workers: process.env.CI ? 2 : undefined,
  retries: 0,
  reporter: "list",
  use: {
    baseURL: "http://127.0.0.1:4174",
    viewport: { width: 1200, height: 860 },
  },
  projects: [
    {
      name: "chromium",
      testMatch: /zgy-ui\.spec\.ts/,
      use: { browserName: "chromium" },
    },
    {
      name: "firefox",
      testMatch: /cross-engine\.spec\.ts/,
      use: { browserName: "firefox" },
    },
    {
      name: "webkit",
      testMatch: /cross-engine\.spec\.ts/,
      use: { browserName: "webkit" },
    },
  ],
  webServer: {
    command: "pnpm --filter @zgy-ui/demo preview --host 127.0.0.1 --port 4174 --strictPort",
    url: "http://127.0.0.1:4174",
    reuseExistingServer: !process.env.CI,
    timeout: 30_000,
  },
});
