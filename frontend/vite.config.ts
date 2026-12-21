import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // A API só autoriza a porta 5173: se estiver ocupada, avisa em vez de mudar.
  server: { port: 5173, strictPort: true },
})