/// <reference types="vitest/config" />
import { fileURLToPath, URL } from "node:url";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  const entorno = loadEnv(mode, process.cwd(), "");
  const backend = entorno.BACKEND_URL || "http://127.0.0.1:8000";

  return {
    plugins: [react(), tailwindcss()],
    resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
    // Mismo origen en desarrollo: la cookie de renovación de sesión viaja sin problemas de CORS.
    server: { port: 5173, proxy: { "/api": { target: backend, changeOrigin: true } } },
    test: {
      environment: "jsdom",
      setupFiles: ["./src/test/configuracion.ts"],
      include: ["src/**/*.test.{ts,tsx}"],
      css: false,
    },
  };
});
