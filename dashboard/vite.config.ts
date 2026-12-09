import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // maplibre-gl 6 starts its worker from a file next to its own module; pre-bundling moves the module and breaks that path
  optimizeDeps: { exclude: ["maplibre-gl"] },
  server: { host: "127.0.0.1", port: 5173, strictPort: true },
});
