import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react()],
  // Reads the "@/" alias from tsconfig.app.json, so that it is written only once.
  resolve: { tsconfigPaths: true },
  // The API is served from the same origin, in development and in production.
  server: { proxy: { '/api': 'http://127.0.0.1:8000' } },
  test: { environment: 'jsdom', setupFiles: './src/test/setup.ts' },
})
