import { defineConfig, devices } from "@playwright/test";

// Pruebas de punta a punta: reutilizan la web si ya corre `npm run dev`; si no, la levantan.
// Para los flujos completos, el backend debe estar corriendo (uvicorn) en BACKEND_URL.
// Se usa "localhost" (no 127.0.0.1): en Windows, Vite escucha en la dirección de localhost (::1).
export default defineConfig({
  testDir: "tests/e2e",
  // Margen para una base remota (PostgreSQL en AWS: 1-4 s por consulta).
  expect: { timeout: 20_000 },
  use: { baseURL: "http://localhost:5173", trace: "on-first-retry" },
  webServer: { command: "npm run dev", url: "http://localhost:5173", reuseExistingServer: true },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
