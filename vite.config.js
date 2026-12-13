import { defineConfig, loadEnv } from 'vite';
import vue from '@vitejs/plugin-vue';
import path from 'path';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const isProd = env.ENV === 'production';
  const rawHost = isProd ? env.PROD_HOST_IP : env.DEV_HOST_IP;
  const backendHost = (!rawHost || rawHost === '0.0.0.0') ? '127.0.0.1' : rawHost;
  const apiPort = env.API_PORT || '8000';

  return {
    plugins: [vue()],
    resolve: {
      alias: {
        '@': path.resolve(__dirname, './resources/js'),
        '@css': path.resolve(__dirname, './resources/css')
      }
    },
    server: {
      host: true,
      port: Number(env.FRONTEND_PORT) || 3000,
      proxy: {
        '/api': {
          target: `http://${backendHost}:${apiPort}`,
          changeOrigin: true
        },
        '/auth': {
          target: `http://${backendHost}:${apiPort}`,
          changeOrigin: true
        }
      }
    }
  };
});