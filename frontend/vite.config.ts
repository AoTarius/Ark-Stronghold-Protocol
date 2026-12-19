import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { playerReleases } from './src/playerReleases.ts'

export default defineConfig({
  base: '/',
  plugins: [vue(), {
    name: 'player-release-notes',
    enforce: 'pre',
    transform(source, id) {
      if (!id.endsWith('/CHANGELOG.md')) return
      return 'export default ' + JSON.stringify(playerReleases(source))
    },
  }],
  build: { assetsDir: 'static' },
  server: { proxy: { '/api': 'http://127.0.0.1:8000', '/assets': 'http://127.0.0.1:8000' }, port: 5173, strictPort: true },
})
