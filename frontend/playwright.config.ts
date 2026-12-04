import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './tests',
  use: {
    baseURL: 'http://127.0.0.1:15173',
    channel: process.env.PLAYWRIGHT_CHANNEL || undefined,
  },
  webServer: [
    {
      command: 'python -B -m uvicorn main:app --host 127.0.0.1 --port 18080 --no-access-log',
      cwd: '../backend',
      url: 'http://127.0.0.1:18080/health',
      env: { DATABASE_URL: process.env.TEST_DATABASE_URL ?? '', PATHFORWARD_APPROVED_POLICY_DIGESTS: '',
        PATHFORWARD_ENABLE_PROVIDER_CALLS: '0', PATHFORWARD_PUBLIC_DEMO: '0' },
    },
    {
      command: 'npm run dev -- --host 127.0.0.1 --port 15173 --strictPort',
      url: 'http://127.0.0.1:15173/',
      env: { PATHFORWARD_DEV_API: 'http://127.0.0.1:18080', VITE_API_BASE: '' },
    },
  ],
})
