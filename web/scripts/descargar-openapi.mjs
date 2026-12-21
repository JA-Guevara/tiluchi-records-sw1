// Descarga el contrato del backend (FastAPI) para generar los tipos de la web.
// Uso: npm run api   (backend encendido en BACKEND_URL, por defecto http://127.0.0.1:8000)
import { mkdir, writeFile } from "node:fs/promises";

const backend = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";
let respuesta;
try {
  respuesta = await fetch(`${backend}/openapi.json`);
} catch {
  console.error(`No se pudo conectar con el backend en ${backend}. ¿Está corriendo uvicorn?`);
  process.exit(1);
}
if (!respuesta.ok) {
  console.error(`El backend respondió ${respuesta.status} al pedir /openapi.json`);
  process.exit(1);
}
const contrato = await respuesta.json();
await mkdir("openapi", { recursive: true });
await writeFile("openapi/openapi.json", JSON.stringify(contrato, null, 2) + "\n");
const operaciones = Object.values(contrato.paths).reduce(
  (n, ruta) => n + Object.keys(ruta).length,
  0,
);
console.log(`openapi/openapi.json actualizado: ${operaciones} operaciones.`);
