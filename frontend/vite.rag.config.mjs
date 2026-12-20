import { defineConfig } from 'vite';
import { readFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';

const token = readFileSync(
  join(homedir(), '.config/unicron/rag.key'),
  'utf8'
).trim();

if (!token) {
  throw new Error('RAG API key missing');
}

export default defineConfig({
  server: {
    host: '127.0.0.1',
    port: 5176,
    strictPort: true,
    cors: false,
    proxy: {
      '/api/rag': {
        target: 'http://127.0.0.1:42517',
        changeOrigin: true,
        configure(proxy) {
          proxy.on('proxyReq', (request) => {
            request.setHeader(
              'Authorization',
              `Bearer ${token}`
            );
          });
        }
      }
    }
  }
});
