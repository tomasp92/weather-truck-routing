import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  // The API is served from the same origin, in development and in production.
  server: { proxy: { '/api': 'http://127.0.0.1:8000' } },
})
