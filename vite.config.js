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
    port: 3000,
    proxy: {
      '/cpu': 'http://localhost:8000',
      '/memory': 'http://localhost:8000',
      '/disk': 'http://localhost:8000',
      '/network': 'http://localhost:8000',
      '/process_count': 'http://localhost:8000'
    }
  }
});
