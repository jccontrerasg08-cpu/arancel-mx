import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests/e2e',
  // node:test file, not a Playwright spec: CI runs it with node --test (frontend contract step).
  testIgnore: /trade-tools[.]spec[.]mjs/,
  fullyParallel: !process.env.CI,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  workers: process.env.CI ? 1 : undefined,
  expect: { timeout: 15_000 },
  reporter: process.env.CI
    ? [['github'], ['html', { open: 'never' }]]
    : [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: 'http://127.0.0.1:8000',
    // Spring animations and view transitions are skipped in tests so clicks never wait on motion.
    reducedMotion: 'reduce',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    // Firefox and WebKit (Safari's engine) run only the cross-browser smoke tests; see the cross-browser job in .github/workflows/ci.yml.
    { name: 'firefox', testMatch: /cross-browser[.]spec[.]mjs/, use: { ...devices['Desktop Firefox'] } },
    { name: 'webkit', testMatch: /cross-browser[.]spec[.]mjs/, use: { ...devices['Desktop Safari'] } },
  ],
  webServer: {
    command: 'python -m uvicorn arancel_mx.api.app:app --host 127.0.0.1 --port 8000',
    url: 'http://127.0.0.1:8000/healthz',
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
    env: {
      ARANCEL_MX_API_DATASET: 'data-2026.08.15',
      ARANCEL_MX_API_CACHE_DIR: '/tmp/arancel-mx-playwright-cache',
      ARANCEL_MX_API_OFFLINE: 'true',
    },
  },
});
