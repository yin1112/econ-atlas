import { defineConfig } from '@playwright/test'

const baseURL = 'http://127.0.0.1:5174'
export default defineConfig({
  use: { baseURL },
  webServer: { command: 'npm run dev -- --port 5174', url: baseURL },
})
