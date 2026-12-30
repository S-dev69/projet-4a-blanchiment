import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// /api -> backend (API_URL pour changer)
const backend = process.env.API_URL ?? 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { '/api': { target: backend, rewrite: (path) => path.replace(/^\/api/, '') } },
  },
})
