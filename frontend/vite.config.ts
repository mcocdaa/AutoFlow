import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const apiProxyTarget = process.env.VITE_API_PROXY_URL || 'http://localhost:3001'
const apiProxyConfig = {
  '/api': {
    target: apiProxyTarget,
    changeOrigin: true,
  },
  '/mcp': {
    target: apiProxyTarget,
    changeOrigin: true,
  },
}

export default defineConfig({
  server: {
    port: 5180,
    fs: {
      allow: ['..'],
    },
    proxy: apiProxyConfig,
  },
  preview: {
    proxy: apiProxyConfig,
  },
  plugins: [vue()],
})
