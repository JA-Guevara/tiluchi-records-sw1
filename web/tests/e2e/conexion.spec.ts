import { execFileSync } from "node:child_process";
import { expect, test, type Page } from "@playwright/test";

/**
 * Conexión web ↔ backend de punta a punta: recorre cada sección en un navegador real y falla
 * ante cualquier respuesta de error de la API o cualquier error de JavaScript en la consola.
 * Requiere el backend y el worker encendidos (TILUCHI_WEB_E2E=1). Para la parte de
 * administración, TILUCHI_E2E_DB con la ruta de la base SQLite de pruebas.
 */

function wav(): Buffer {
  const tasa = 16000;
  const muestras = tasa * 3;
  const b = Buffer.alloc(44 + muestras * 2);
  b.write("RIFF", 0);
  b.writeUInt32LE(b.length - 8, 4);
  b.write("WAVEfmt ", 8);
  b.writeUInt32LE(16, 16);
  b.writeUInt16LE(1, 20);
  b.writeUInt16LE(1, 22);
  b.writeUInt32LE(tasa, 24);
  b.writeUInt32LE(tasa * 2, 28);
  b.writeUInt16LE(2, 32);
  b.writeUInt16LE(16, 34);
  b.write("data", 36);
  b.writeUInt32LE(muestras * 2, 40);
  for (let i = 0; i < muestras; i++) {
    b.writeInt16LE(Math.round(Math.sin((2 * Math.PI * 440 * i) / tasa) * 3000), 44 + 2 * i);
  }
  return b;
}

interface Llamada {
  metodo: string;
  ruta: string;
  estado: number;
}

function vigilar(page: Page) {
  const llamadas: Llamada[] = [];
  const errores: string[] = [];
  page.on("response", (respuesta) => {
    const url = new URL(respuesta.url());
    if (!url.pathname.startsWith("/api/")) return;
    llamadas.push({
      metodo: respuesta.request().method(),
      ruta: url.pathname.replace(
        /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/g,
        "{id}",
      ),
      estado: respuesta.status(),
    });
  });
  page.on("pageerror", (error) => errores.push(`Error de JavaScript: ${error.message}`));
  page.on("console", (mensaje) => {
    if (mensaje.type() === "error" && !/Failed to load resource/.test(mensaje.text())) {
      errores.push(`Consola: ${mensaje.text()}`);
    }
  });
  return { llamadas, errores };
}

test.use({ actionTimeout: 15_000 });

/** Sin sesión, la primera renovación responde 401: es lo esperado. */
const esEsperado = (l: Llamada) => l.ruta === "/api/v1/auth/renovar" && l.estado === 401;

test("la web y el backend están conectados en todas las secciones", async ({ page }) => {
  test.skip(process.env.TILUCHI_WEB_E2E !== "1", "Activar TILUCHI_WEB_E2E=1 con backend y worker.");
  test.setTimeout(180_000);
  const { llamadas, errores } = vigilar(page);
  const correo = `conexion-${Date.now()}@example.com`;
  const contrasena = "TiluchiConexion2026!";

  // Cuentas: registro
  await page.goto("/registro");
  await page.getByLabel("Nombre", { exact: true }).fill("Prueba Conexión");
  await page.getByLabel("Correo", { exact: true }).fill(correo);
  await page.getByLabel("Contraseña", { exact: true }).fill(contrasena);
  await page.getByRole("button", { name: "Registrarme" }).click();
  await expect(page).toHaveURL(/panel/);

  // Proyectos y archivos: crear, subir con URL firmada
  await page.getByRole("link", { name: "Proyectos", exact: true }).click();
  await page.getByRole("button", { name: "Nuevo proyecto" }).click();
  await page.getByLabel("Título", { exact: true }).fill("Prueba de conexión");
  await page.getByRole("button", { name: "Crear proyecto" }).click();
  await expect(page).toHaveURL(/proyectos\/.+\/archivos/);
  await page
    .getByLabel("Archivo", { exact: true })
    .setInputFiles({ name: "conexion.wav", mimeType: "audio/wav", buffer: wav() });
  await page.getByRole("button", { name: "Subir archivo", exact: true }).click();
  await expect(page.getByRole("heading", { name: "conexion.wav", exact: true })).toBeVisible({
    timeout: 30_000,
  });

  // Karaoke: crear un proceso de GPU (queda en cola porque la IA local está apagada)
  await page.getByRole("link", { name: "Karaoke", exact: true }).click();
  await expect(page).toHaveURL(/\/karaoke$/);
  await page.getByRole("tab", { name: /Separar pistas/ }).click();
  await page
    .getByRole("combobox", { name: "Audio original", exact: true })
    .first()
    .selectOption({ label: "conexion.wav" });
  const separacion = page.waitForResponse((r) => r.url().includes("/karaoke/separar"));
  await page.getByRole("button", { name: "Separar audio" }).click();
  expect((await separacion).status()).toBe(201);

  // Procesos: estado de la cola, cancelar y reintentar
  await page.getByRole("link", { name: "Procesos", exact: true }).click();
  await expect(page).toHaveURL(/\/procesos$/);
  await expect(page.getByText(/IA sin conexión/)).toBeVisible();
  await expect(page.getByText(/La IA local está apagada/)).toBeVisible();
  const selector = page.getByRole("combobox", { name: "Proceso", exact: true });
  const valor = await selector
    .locator("option", { hasText: "Separación de audio" })
    .first()
    .getAttribute("value");
  await selector.selectOption(valor ?? "");
  await expect(page.getByText("En cola", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Cancelar", exact: true }).click();
  await page.getByRole("button", { name: "Sí, cancelar" }).click();
  await expect(page.getByText("Cancelado", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Reintentar", exact: true }).click();
  await expect(page.getByText("En cola", { exact: true })).toBeVisible();

  // Videoclip: proceso sin GPU que el worker completa; el avance llega por SSE
  await page.getByRole("link", { name: "Videoclip", exact: true }).click();
  await expect(page).toHaveURL(/\/videoclip$/);
  await page.getByRole("tab", { name: /Analizar canción/ }).click();
  await page
    .getByRole("combobox", { name: "Audio original", exact: true })
    .selectOption({ label: "conexion.wav" });
  await page.getByRole("button", { name: "Analizar audio" }).click();
  await expect(
    page.getByText("Completado", { exact: true }),
    "El análisis sigue en cola: ¿está encendido el worker? (backend: .\\.venv\\Scripts\\python.exe -m tiluchi.worker)",
  ).toBeVisible({ timeout: 60_000 });

  // Reemplazo facial: texto oficial del consentimiento
  await page.getByRole("link", { name: "Reemplazo facial", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Consentimiento obligatorio" })).toBeVisible();

  // Asistente: respuesta en vivo por SSE (Ollama, Gemini o la guía de respaldo, según el .env)
  await page.getByRole("link", { name: "Asistente", exact: true }).click();
  await page
    .getByLabel("Tu mensaje", { exact: true })
    .fill("Dame una idea para un videoclip de cumbia.");
  const respuestaAsistente = page.waitForResponse(
    (r) => r.url().includes("/asistente/mensajes") && r.request().method() === "POST",
    { timeout: 60_000 },
  );
  await page.getByRole("button", { name: "Enviar", exact: true }).click();
  expect((await respuestaAsistente).status()).toBe(200);
  // Esperar a que termine de escribir: el texto del usuario no cuenta como respuesta
  await expect(page.getByText("Preparando respuesta...")).toBeHidden({ timeout: 90_000 });
  await expect(
    page.getByText(/(gemini|ollama|respaldo|reglas|Guía local de respaldo)/i).first(),
  ).toBeVisible();

  // Avisos: la campana muestra los avisos de los procesos de esta prueba
  await page.getByRole("button", { name: /Avisos/ }).click();
  await expect(page.getByText(/^(Terminó|Falló|Para revisar|Cancelado): /).first()).toBeVisible();
  await page.getByRole("button", { name: "Marcar todo como leído" }).click();
  await expect(page.getByText("No hay avisos pendientes.")).toBeVisible();
  await page.getByRole("button", { name: /Avisos/ }).click();

  for (const seccion of ["Ayuda", "Panel", "Perfil"]) {
    await page.getByRole("link", { name: seccion, exact: true }).click();
    await page.waitForLoadState("networkidle");
  }

  // Perfil: preferencias de notificaciones y verificación del service worker Web Push
  await page.getByRole("tab", { name: /Notificaciones/ }).click();
  await expect(page.getByRole("heading", { name: "Notificaciones" })).toBeVisible();
  const swResp = await page.request.get("/sw.js");
  expect(swResp.status()).toBe(200);
  const swTexto = await swResp.text();
  expect(swTexto).toContain("showNotification");
  expect(swTexto).toContain("notificationclick");
  const terminados = page.getByLabel("Cuando un proceso termina");
  await terminados.click();
  await expect(page.getByText("Preferencias guardadas.")).toBeVisible();
  await expect(terminados).not.toBeChecked();
  await terminados.click();
  await expect(terminados).toBeChecked();

  // Sesión: recargar conserva la sesión con la cookie de renovación
  await page.reload();
  await expect(page).not.toHaveURL(/iniciar-sesion/);

  // Administración: con rol ADMIN
  const base = process.env.TILUCHI_E2E_DB;
  if (base) {
    execFileSync(process.platform === "win32" ? "python" : "python3", [
      "-c",
      "import sqlite3,sys;c=sqlite3.connect(sys.argv[1]);c.execute(\"update users set role='ADMIN' where email=?\",(sys.argv[2],));c.commit()",
      base,
      correo,
    ]);
    await page.reload();
    await page.getByRole("link", { name: "Administración", exact: true }).click();
    await expect(page.getByRole("heading", { name: "Administración" })).toBeVisible();
    await page.waitForLoadState("networkidle");
  }

  // Limpieza: la prueba elimina su propia cuenta para no dejar datos en la base
  await page.getByRole("link", { name: "Perfil", exact: true }).click();
  await page.getByRole("tab", { name: /Seguridad/ }).click();
  await page.getByLabel("Contraseña actual", { exact: true }).last().fill(contrasena);
  await page.getByRole("button", { name: "Eliminar definitivamente" }).click();
  await page.getByPlaceholder("ELIMINAR").fill("ELIMINAR");
  await page.getByRole("button", { name: "Sí, eliminar mi cuenta" }).click();
  await expect(page).toHaveURL(/iniciar-sesion/);

  const inesperadas = llamadas.filter((l) => l.estado >= 400 && !esEsperado(l));
  const distintas = [...new Set(llamadas.map((l) => `${l.metodo} ${l.ruta}`))].sort();
  await test
    .info()
    .attach("llamadas-api.txt", { body: distintas.join("\n"), contentType: "text/plain" });
  console.log(`Operaciones distintas usadas: ${distintas.length}\n${distintas.join("\n")}`);
  expect(inesperadas, "respuestas de error de la API").toEqual([]);
  expect(errores, "errores en el navegador").toEqual([]);
});
