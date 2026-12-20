import { defineConfig } from 'vite';
import { fileURLToPath } from 'node:url';

export default defineConfig({
  base: './',

  build: {
    outDir: 'dist-commercial',
    emptyOutDir: true,
    sourcemap: false,

    rollupOptions: {
      input: fileURLToPath(
        new URL('./commercial.html', import.meta.url)
      ),
    },
  },
});
