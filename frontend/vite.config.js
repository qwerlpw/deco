import { defineConfig } from 'vite';
import tailwindcss from '@tailwindcss/vite';
export default defineConfig({
  plugins: [tailwindcss()],
  build: {
    outDir: 'static/catalog', emptyOutDir: false,
    rollupOptions: {
      input: 'frontend/islands.js',
      output: { entryFileNames: 'islands.js', chunkFileNames: 'chunks/[name]-[hash].js', assetFileNames: (asset) => asset.names?.some((name) => name.endsWith('.css')) ? 'styles.css' : 'chunks/[name]-[hash][extname]' }
    }
  },
  define: { __VUE_OPTIONS_API__: false, __VUE_PROD_DEVTOOLS__: false, __VUE_PROD_HYDRATION_MISMATCH_DETAILS__: false }
});
