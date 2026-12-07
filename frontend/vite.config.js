import { defineConfig, loadEnv } from 'vite'
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig(({ mode }) => {
  const { API_URL } = loadEnv(mode, '..', 'API_URL')
  return {
    esbuild: { jsx: 'automatic' },
    server: { proxy: { '/api': {
      target: API_URL || 'http://localhost:8000',
      rewrite: path => path.replace(/^\/api/, ''),
    } } },
    plugins: [VitePWA({
      registerType: 'autoUpdate',
      manifest: {
        name: 'GymDeal', short_name: 'GymDeal', lang: 'es', start_url: '/',
        display: 'standalone', theme_color: '#143a32', background_color: '#fcfcf8',
        icons: [192, 512].map(size => ({
          src: `/icon-${size}.png`, sizes: `${size}x${size}`, type: 'image/png',
        })),
      },
      workbox: { navigateFallbackDenylist: [/^\/api(?:\/|$)/] },
    })],
  }
})
