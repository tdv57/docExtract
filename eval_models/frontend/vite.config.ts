import path from 'node:path';
import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';
import { reportsPlugin } from './server/reportsPlugin.ts';

export default defineConfig({
  plugins: [react(), tailwindcss(), reportsPlugin(path.resolve(import.meta.dirname, '../results'))],
  resolve: {
    alias: { '@': path.resolve(import.meta.dirname, './src') },
  },
  server: { port: 5174 },
});
