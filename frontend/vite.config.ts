import react from '@vitejs/plugin-react';
import { loadEnv } from 'vite';
import { defineConfig } from 'vitest/config';
import { VitePWA } from 'vite-plugin-pwa';

export default defineConfig(({ mode }) => ({
  plugins: [
    react(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['icon.svg'],
      manifest: {
        name: 'GymDeal',
        short_name: 'GymDeal',
        description: 'Socios, cobros y accesos para gimnasios',
        lang: 'es',
        start_url: '/',
        display: 'standalone',
        background_color: '#101B2D',
        theme_color: '#101B2D',
        icons: [
          { src: 'icons/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: 'icons/icon-512.png', sizes: '512x512', type: 'image/png' },
          { src: 'icons/maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
      workbox: { navigateFallbackDenylist: [/^\/api/] }, // la API nunca se sirve desde la caché de la PWA
    }),
  ],
  server: { port: 5173, proxy: { '/api': loadEnv(mode, '..', 'API_URL').API_URL || 'http://127.0.0.1:8000' } },
  test: { environment: 'jsdom', setupFiles: ['./src/test-setup.ts'], globals: true, css: false },
}));
