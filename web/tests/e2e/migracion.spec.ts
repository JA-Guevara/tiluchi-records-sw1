import { expect, test } from "@playwright/test";
function wav() {
  const rate = 16000,
    n = rate * 3,
    b = Buffer.alloc(44 + n * 2);
  b.write("RIFF", 0);
  b.writeUInt32LE(b.length - 8, 4);
  b.write("WAVEfmt ", 8);
  b.writeUInt32LE(16, 16);
  b.writeUInt16LE(1, 20);
  b.writeUInt16LE(1, 22);
  b.writeUInt32LE(rate, 24);
  b.writeUInt32LE(rate * 2, 28);
  b.writeUInt16LE(2, 32);
  b.writeUInt16LE(16, 34);
  b.write("data", 36);
  b.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++)
    b.writeInt16LE(Math.round(Math.sin((2 * Math.PI * 440 * i) / rate) * 3000), 44 + 2 * i);
  return b;
}
test("flujo real de registro, proyecto, archivo firmado y navegación", async ({ page }) => {
  test.skip(
    process.env.TILUCHI_WEB_E2E !== "1",
    "Activar TILUCHI_WEB_E2E=1 con backend de pruebas.",
  );
  test.setTimeout(120000);
  const correo = "web-e2e-" + Date.now() + "@example.com";
  const password = "TiluchiPrueba2026!";
  await page.goto("/registro");
  await page.getByLabel("Nombre", { exact: true }).fill("Prueba Web");
  await page.getByLabel("Correo", { exact: true }).fill(correo);
  await page.getByLabel("Contraseña", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Registrarme" }).click();
  await expect(page).toHaveURL(/panel/);
  await page.getByRole("link", { name: "Proyectos", exact: true }).click();
  await page.getByRole("button", { name: "Nuevo proyecto" }).click();
  await page.getByLabel("Título", { exact: true }).fill("Producción E2E");
  await page.getByRole("button", { name: "Crear proyecto" }).click();
  await expect(page).toHaveURL(/proyectos\/.+\/archivos/);
  await expect(page.getByRole("heading", { name: "Biblioteca del proyecto" })).toBeVisible();
  await page
    .getByLabel("Archivo", { exact: true })
    .setInputFiles({ name: "prueba-e2e.wav", mimeType: "audio/wav", buffer: wav() });
  await page.getByRole("button", { name: "Subir archivo", exact: true }).click();
  await expect(page.getByRole("heading", { name: "prueba-e2e.wav", exact: true })).toBeVisible({
    timeout: 30000,
  });
  await page.getByRole("button", { name: "Vista previa", exact: true }).click();
  await expect(page.locator("audio")).toBeVisible();
  const modulos = [
    ["Karaoke", "karaoke"],
    ["Reemplazo facial", "reemplazo-facial"],
    ["Videoclip", "videoclip"],
    ["Procesos", "procesos"],
  ] as const;
  for (const [nombre, ruta] of modulos) {
    await page.getByRole("link", { name: nombre, exact: true }).click();
    // Esperar la dirección: un título genérico también existe en la pantalla anterior.
    await expect(page).toHaveURL(new RegExp(`/${ruta}$`));
  }
  await page.reload();
  await expect(page.getByRole("heading", { name: "Procesos", exact: true })).toBeVisible();
  await expect(page).not.toHaveURL(/iniciar-sesion/);
  await page.getByRole("link", { name: "Perfil", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Mi perfil" })).toBeVisible();
  await page.getByRole("button", { name: "Cerrar sesión", exact: true }).click();
  await expect(page).toHaveURL(/iniciar-sesion/);
  await page.getByLabel("Correo", { exact: true }).fill(correo);
  await page.getByLabel("Contraseña", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Entrar", exact: true }).click();
  await page.getByRole("link", { name: "Perfil", exact: true }).click();
  await page.getByRole("tab", { name: /Seguridad/ }).click();
  await page.getByLabel("Contraseña actual", { exact: true }).last().fill(password);
  await page.getByRole("button", { name: "Eliminar definitivamente" }).click();
  await page.getByPlaceholder("ELIMINAR").fill("ELIMINAR");
  await page.getByRole("button", { name: "Sí, eliminar mi cuenta" }).click();
  await expect(page).toHaveURL(/iniciar-sesion/);
});
