import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// O site pede tudo a /api, no seu próprio endereço, e o Vite passa o pedido à API.
// Assim funciona em qualquer aparelho, e não só no computador onde corre.
const proxy = {
  '/api': {
    target: 'http://localhost:8000',
    rewrite: (caminho: string) => caminho.replace(/^\/api/, ''),
  },
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true, proxy },
  // Para mostrar o sistema noutro aparelho (npm run demo), por um túnel da Cloudflare.
  preview: {
    port: 4173,
    strictPort: true,
    proxy,
    allowedHosts: ['.trycloudflare.com'],
  },
})
