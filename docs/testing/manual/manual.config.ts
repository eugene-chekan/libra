import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: '.',
  workers: 1,
  retries: 0,
  timeout: 900_000,
  reporter: [
    ['list'],
    ['json', { outputFile: process.env.LIBRA_MT_JSON ?? 'manual-results.json' }],
  ],
  use: {
    actionTimeout: 15_000,
    ...devices['Desktop Chrome'],
    launchOptions: { executablePath: process.env.LIBRA_MT_CHROME },
    baseURL: process.env.LIBRA_MT_URL ?? 'http://localhost:8800',
  },
})
