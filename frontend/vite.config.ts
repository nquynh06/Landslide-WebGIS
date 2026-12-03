import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import cesium from "vite-plugin-cesium";

export default defineConfig({
  // Build from the patched source; the vendor's prebuilt Cesium.js still has #13967.
  plugins: [react(), cesium({ rebuildCesium: true })],
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
  },
});
