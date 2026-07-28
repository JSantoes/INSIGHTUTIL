import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';
import path from 'path';

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './resources/js'),
      '@css': path.resolve(__dirname, './resources/css')
    }
  },
  server: {
    host: true,
    port: 3000,
    proxy: {
      // Arquitetura baseada em agentes (v0.2+):
      // todos os endpoints do backend estão sob /api/v1
      '/api': {
        target: 'http://10.61.1.61:8000',
        changeOrigin: true
      }
    }
  }
});
