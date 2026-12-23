import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // Arayüz /api adresini kullanır; geliştirmede backend'e yönlendirilir.
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
});
