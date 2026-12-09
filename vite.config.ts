import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { fileURLToPath, URL } from 'node:url';

// The hosted File build resolves `@instinct/files` from the hosting runtime.
// A local build has no such package, so it is aliased to a tiny pass-through
// shim in `dev/`. `src/` is byte-for-byte the hosted source and is never edited
// for local use.
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@instinct/files': fileURLToPath(new URL('./dev/instinct-files-shim.tsx', import.meta.url)),
    },
  },
  server: { host: '127.0.0.1', port: 5173, strictPort: true },
  preview: { host: '127.0.0.1', port: 4173, strictPort: true },
  build: { outDir: 'dist', sourcemap: false },
});
