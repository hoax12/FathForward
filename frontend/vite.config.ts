import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const backend = process.env.PATHFORWARD_DEV_API ?? 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': backend,
      '/health': backend,
    },
  },
})
