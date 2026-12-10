import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const backend = process.env.UIM_BACKEND || 'http://127.0.0.1:8888'

export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/api': backend,
      '/ws': { target: backend, ws: true }
    }
  },
  test: {
    environment: 'node',
    include: ['tests/**/*.test.js']
  }
})
