import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  base: '/admin/',
  plugins: [vue()],
  build: { assetsDir: 'static' },
  server: { proxy: { '/api': 'http://127.0.0.1:8000', '/assets': 'http://127.0.0.1:8000' }, port: 5174, strictPort: true },
})
