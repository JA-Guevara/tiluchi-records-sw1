/**
 * Web Push del navegador: service worker, permiso y suscripción. Habla con el backend
 * solo por el cliente tipado. Las claves VAPID privadas nunca llegan a la web.
 */
import { cliente, exigir } from "@/shared/api/cliente";
import {
  calcularEstadoPush,
  claveAplicacion,
  entradaDesdeSuscripcion,
  mismaClave,
  type EstadoPush,
} from "../model/push";

const RUTA_SERVICE_WORKER = "/sw.js";

export function navegadorSoportaPush(): boolean {
  return (
    typeof window !== "undefined" &&
    "serviceWorker" in navigator &&
    "PushManager" in window &&
    "Notification" in window
  );
}

async function registro(): Promise<ServiceWorkerRegistration> {
  await navigator.serviceWorker.register(RUTA_SERVICE_WORKER, { scope: "/" });
  return navigator.serviceWorker.ready;
}

async function suscripcionActual(): Promise<PushSubscription | null> {
  if (!navegadorSoportaPush()) return null;
  const reg = await navigator.serviceWorker.getRegistration("/");
  return (await reg?.pushManager.getSubscription()) ?? null;
}

export const obtenerConfiguracionPush = () =>
  exigir(cliente.GET("/api/v1/notificaciones/push/configuracion"));

async function registrarEnServidor(suscripcion: PushSubscription): Promise<void> {
  await exigir(
    cliente.POST("/api/v1/notificaciones/dispositivos", {
      body: entradaDesdeSuscripcion(suscripcion.toJSON(), navigator.userAgent),
    }),
  );
}

export async function estadoPushNavegador(): Promise<EstadoPush> {
  if (!navegadorSoportaPush()) return "no-soportado";
  const cfg = await obtenerConfiguracionPush();
  return calcularEstadoPush({
    soportado: true,
    servidorActivo: Boolean(cfg.clave_publica_web_push),
    permiso: Notification.permission,
    suscrito: Boolean(await suscripcionActual()),
  });
}

/** Pide permiso (solo tras un clic del usuario), suscribe el navegador y lo registra. */
export async function activarPush(): Promise<void> {
  if (!navegadorSoportaPush()) throw new Error("Este navegador no admite notificaciones push.");
  const cfg = await obtenerConfiguracionPush();
  if (!cfg.clave_publica_web_push) {
    throw new Error("El servidor no tiene configuradas las notificaciones para la web.");
  }
  const permiso = await Notification.requestPermission();
  if (permiso !== "granted") throw new Error("No se dio permiso para mostrar notificaciones.");
  const clave = claveAplicacion(cfg.clave_publica_web_push);
  const reg = await registro();
  let suscripcion = await reg.pushManager.getSubscription();
  if (suscripcion && !mismaClave(suscripcion.options.applicationServerKey, clave)) {
    await suscripcion.unsubscribe(); // el servidor cambió sus claves: hay que suscribirse de nuevo
    suscripcion = null;
  }
  suscripcion ??= await reg.pushManager.subscribe({
    userVisibleOnly: true,
    applicationServerKey: clave,
  });
  await registrarEnServidor(suscripcion);
}

/** Da de baja este navegador en el servidor y en el propio navegador. Nunca lanza. */
export async function desactivarPush(): Promise<void> {
  try {
    const suscripcion = await suscripcionActual();
    if (!suscripcion) return;
    try {
      await exigir(
        cliente.POST("/api/v1/notificaciones/dispositivos/baja", {
          body: { destino: suscripcion.endpoint },
        }),
      );
    } finally {
      await suscripcion.unsubscribe();
    }
  } catch (error) {
    console.warn("No se pudo dar de baja la suscripción push.", error);
  }
}

/** Si el navegador ya tiene permiso y suscripción, la vuelve a asociar y renueva la clave si cambió. */
export async function sincronizarPush(): Promise<void> {
  if (!navegadorSoportaPush() || Notification.permission !== "granted") return;
  const reg = await navigator.serviceWorker.getRegistration("/");
  let suscripcion = (await reg?.pushManager.getSubscription()) ?? null;
  if (!suscripcion) return;
  const cfg = await obtenerConfiguracionPush();
  if (!cfg.clave_publica_web_push) return;
  const clave = claveAplicacion(cfg.clave_publica_web_push);
  if (!mismaClave(suscripcion.options.applicationServerKey, clave) && reg) {
    await suscripcion.unsubscribe();
    suscripcion = await reg.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: clave,
    });
  }
  await registrarEnServidor(suscripcion);
}
