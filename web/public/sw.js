/* Service worker de TiluchiRecords: solo muestra notificaciones push y abre su enlace.
   No guarda caché ni intercepta peticiones. */

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (evento) => evento.waitUntil(self.clients.claim()));

self.addEventListener("push", (evento) => {
  let datos = {};
  try {
    datos = evento.data ? evento.data.json() : {};
  } catch {
    datos = { cuerpo: evento.data ? evento.data.text() : "" };
  }
  evento.waitUntil(
    (async () => {
      await self.registration.showNotification(datos.titulo || "TiluchiRecords", {
        body: datos.cuerpo || "",
        icon: "/Logo_TiluchiRecords.png",
        badge: "/favicon.png",
        tag: datos.aviso_id,
        lang: "es",
        data: { enlace: datos.enlace || "/" },
      });
      // Con una pestaña abierta, la campana se actualiza al instante y muestra el aviso en vivo.
      const ventanas = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
      const aviso = {
        id: datos.aviso_id || null,
        tipo: datos.tipo || "AVISO",
        titulo: datos.titulo || "TiluchiRecords",
        cuerpo: datos.cuerpo || "",
        enlace: datos.enlace || "/",
      };
      for (const ventana of ventanas) ventana.postMessage({ tipo: "tiluchi-aviso", aviso });
    })(),
  );
});

self.addEventListener("notificationclick", (evento) => {
  evento.notification.close();
  const destino = new URL(evento.notification.data?.enlace || "/", self.location.origin);
  if (destino.origin !== self.location.origin) return; // solo enlaces del propio sitio
  evento.waitUntil(
    (async () => {
      const ventanas = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
      for (const ventana of ventanas) {
        if (new URL(ventana.url).origin === destino.origin) {
          await ventana.focus();
          if ("navigate" in ventana) await ventana.navigate(destino.href);
          return;
        }
      }
      await self.clients.openWindow(destino.href);
    })(),
  );
});
