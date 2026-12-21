/** Lógica pura de las notificaciones push del navegador (sin React ni API). */

export type EstadoPush = "no-soportado" | "sin-servidor" | "bloqueado" | "inactivo" | "activo";

export interface SuscripcionNavegador {
  endpoint?: string;
  keys?: Record<string, string | undefined>;
}

export interface EntradaDispositivoWeb {
  canal: "WEB_PUSH";
  destino: string;
  p256dh: string;
  auth: string;
  plataforma: "web";
  nombre: string;
}

/** Convierte la clave pública VAPID (base64url) al formato que pide pushManager.subscribe. */
export function claveAplicacion(base64url: string): Uint8Array<ArrayBuffer> {
  const relleno = "=".repeat((4 - (base64url.length % 4)) % 4);
  const binario = atob((base64url + relleno).replace(/-/g, "+").replace(/_/g, "/"));
  const bytes = new Uint8Array(new ArrayBuffer(binario.length));
  for (let i = 0; i < binario.length; i++) bytes[i] = binario.charCodeAt(i);
  return bytes;
}

/** true si la suscripción existente se hizo con la misma clave del servidor. */
export function mismaClave(actual: ArrayBuffer | null | undefined, esperada: Uint8Array): boolean {
  if (!actual) return false;
  const a = new Uint8Array(actual);
  return a.length === esperada.length && a.every((b, i) => b === esperada[i]);
}

export function nombreNavegador(agente: string): string {
  const navegador = /Edg\//.test(agente)
    ? "Edge"
    : /OPR\//.test(agente)
      ? "Opera"
      : /Firefox\//.test(agente)
        ? "Firefox"
        : /Chrome\//.test(agente)
          ? "Chrome"
          : /Safari\//.test(agente)
            ? "Safari"
            : "Navegador";
  const sistema = /Windows/.test(agente)
    ? "Windows"
    : /Android/.test(agente)
      ? "Android"
      : /iPhone|iPad/.test(agente)
        ? "iOS"
        : /Mac OS X/.test(agente)
          ? "macOS"
          : /Linux/.test(agente)
            ? "Linux"
            : "";
  return sistema ? `${navegador} en ${sistema}` : navegador;
}

export function entradaDesdeSuscripcion(
  suscripcion: SuscripcionNavegador,
  agente: string,
): EntradaDispositivoWeb {
  const p256dh = suscripcion.keys?.p256dh;
  const auth = suscripcion.keys?.auth;
  if (!suscripcion.endpoint || !p256dh || !auth) {
    throw new Error("El navegador devolvió una suscripción incompleta.");
  }
  return {
    canal: "WEB_PUSH",
    destino: suscripcion.endpoint,
    p256dh,
    auth,
    plataforma: "web",
    nombre: nombreNavegador(agente),
  };
}

export function textoEstadoPush(estado: EstadoPush): string {
  switch (estado) {
    case "no-soportado":
      return "Este navegador no admite notificaciones push. Prueba con Chrome, Edge o Firefox.";
    case "sin-servidor":
      return "El servidor todavía no tiene configuradas las notificaciones para la web.";
    case "bloqueado":
      return "Bloqueaste las notificaciones para este sitio. Habilítalas desde el candado de la barra de direcciones.";
    case "inactivo":
      return "Activa los avisos para enterarte cuando termine un proceso, aunque cierres la pestaña.";
    case "activo":
      return "Este navegador recibirá un aviso cuando un proceso termine, falle o espere tu revisión.";
  }
}

/** Decide el estado a mostrar con lo que se sabe del navegador y del servidor. */
export function calcularEstadoPush(datos: {
  soportado: boolean;
  servidorActivo: boolean;
  permiso: "default" | "denied" | "granted";
  suscrito: boolean;
}): EstadoPush {
  if (!datos.soportado) return "no-soportado";
  if (!datos.servidorActivo) return "sin-servidor";
  if (datos.permiso === "denied") return "bloqueado";
  return datos.permiso === "granted" && datos.suscrito ? "activo" : "inactivo";
}

/** Tono visual del toast según el tipo de aviso del backend (NOT-05). */
export function tonoDeAviso(tipo: string): "exito" | "error" | "info" {
  if (tipo === "PROCESO_COMPLETADO") return "exito";
  if (
    tipo === "PROCESO_FALLIDO" ||
    tipo === "CUENTA_BLOQUEADA" ||
    tipo === "CONSENTIMIENTO_REVOCADO"
  ) {
    return "error";
  }
  return "info";
}
