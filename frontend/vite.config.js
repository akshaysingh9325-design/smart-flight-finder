import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/airports': 'http://127.0.0.1:8000',
      '/flights': 'http://127.0.0.1:8000',
      '/users': 'http://127.0.0.1:8000',
      '/bookings': 'http://127.0.0.1:8000',
      '/search-history': 'http://127.0.0.1:8000',
      '/saved-flights': 'http://127.0.0.1:8000',
      '/dashboard-stats': 'http://127.0.0.1:8000',
      '/health': 'http://127.0.0.1:8000',
    }
  }
})
