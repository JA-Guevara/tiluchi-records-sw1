// Verificación local sin dependencias: el contrato debe venir de FastAPI.
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative, sep, posix } from "node:path";
const raiz = process.cwd(),
  src = join(raiz, "src");
const contrato = JSON.parse(readFileSync(join(raiz, "openapi/openapi.json"), "utf8"));
const listar = (dir) =>
  readdirSync(dir).flatMap((n) => {
    const p = join(dir, n);
    return statSync(p).isDirectory()
      ? listar(p)
      : /\.tsx?$/.test(p) && !p.endsWith(".d.ts") && !/\.test\.tsx?$/.test(p)
        ? [p]
        : [];
  });
const fuentes = listar(src).map((p) => ({
  ruta: relative(src, p).split(sep).join("/"),
  codigo: readFileSync(p, "utf8"),
}));
const usadas = new Set(),
  errores = [];
for (const { ruta, codigo } of fuentes) {
  for (const m of codigo.matchAll(/cliente\.(GET|POST|PATCH|DELETE|PUT)\(\s*["']([^"']+)["']/g)) {
    const metodo = m[1].toLowerCase(),
      path = m[2];
    if (!contrato.paths[path]?.[metodo])
      errores.push(ruta + ": " + metodo + " " + path + " no está en OpenAPI");
    else usadas.add(metodo + " " + path);
  }
  const imports = [
    ...codigo.matchAll(
      /(?:import|export)\s[^'"]*?from\s+["']([^"']+)["']|import\(\s*["']([^"']+)["']\s*\)/g,
    ),
  ].map((m) => m[1] ?? m[2]);
  for (const imp of imports) {
    const destino = imp.startsWith("@/")
      ? imp.slice(2)
      : imp.startsWith(".")
        ? posix.normalize(posix.join(posix.dirname(ruta), imp))
        : "";
    const f = ruta.split("/"),
      d = destino.split("/");
    if (f[0] === "shared" && ["features", "app"].includes(d[0]))
      errores.push(ruta + ": shared depende de negocio");
    if (f[0] === "features" && d[0] === "features" && f[1] !== d[1] && d.length > 2)
      errores.push(ruta + ": importación privada " + imp);
    if (
      f[0] === "features" &&
      f[2] === "model" &&
      (/^(react|react-dom|react-router|openapi-fetch|@tanstack\/)/.test(imp) ||
        /^shared\/api\b|^features\/[^/]+\/api\b/.test(destino))
    )
      errores.push(ruta + ": modelo impuro " + imp);
    if (
      f[0] === "features" &&
      ["pages", "components"].includes(f[2]) &&
      (/shared\/api\/(cliente|sse)$/.test(destino) || imp === "openapi-fetch")
    )
      errores.push(ruta + ": acceso directo a cliente");
  }
  if (!ruta.startsWith("shared/api/") && /\bfetch\(/.test(codigo))
    errores.push(ruta + ": fetch fuera de shared/api");
  if (ruta.startsWith("features/") && /PaginaEnMigracion/.test(codigo))
    errores.push(ruta + ": pantalla pendiente");
}
// Las rutas de streaming y almacenamiento firmado se consumen por el transporte técnico.
for (const [m, p] of [
  ["get", "/api/v1/procesos/{proceso_id}/eventos"],
  ["post", "/api/v1/asistente/mensajes"],
  ["put", "/api/v1/almacenamiento/subir"],
  ["get", "/api/v1/almacenamiento/descargar"],
  ["post", "/api/v1/auth/renovar"],
]) {
  if (contrato.paths[p]?.[m]) usadas.add(m + " " + p);
  else errores.push("Falta ruta de transporte " + p);
}
const total = Object.values(contrato.paths).reduce(
  (n, p) =>
    n + Object.keys(p).filter((m) => ["get", "post", "put", "patch", "delete"].includes(m)).length,
  0,
);
console.log("Archivos TS/TSX analizados:", fuentes.length);
console.log("Contrato:", Object.keys(contrato.paths).length, "rutas,", total, "operaciones");
console.log("Operaciones utilizadas por la web:", usadas.size);
for (const [p, ops] of Object.entries(contrato.paths))
  for (const m of Object.keys(ops))
    if (["get", "post", "put", "patch", "delete"].includes(m) && !usadas.has(m + " " + p))
      console.log("Sin llamada directa:", m.toUpperCase(), p);
if (errores.length) {
  console.error(errores.join("\n"));
  process.exitCode = 1;
} else
  console.log(
    "Reglas y rutas verificadas. Esta prueba no sustituye tsc, ESLint, Vitest ni Playwright.",
  );
