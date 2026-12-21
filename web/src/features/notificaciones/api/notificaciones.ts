import { useEffect } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { cliente, exigir } from "@/shared/api/cliente";
import { useMutacion } from "@/shared/api/mutacion";
import { clavesNotificaciones } from "./claves";
import { activarPush, desactivarPush, estadoPushNavegador, sincronizarPush } from "./push";

export const useAvisos = () =>
  useQuery({
    queryKey: clavesNotificaciones.lista(),
    queryFn: () =>
      exigir(
        cliente.GET("/api/v1/notificaciones", { params: { query: { solo_no_leidas: true } } }),
      ),
    refetchInterval: 30_000,
  });

export const useCantidadNoLeidos = () =>
  useQuery({
    queryKey: clavesNotificaciones.cantidad(),
    queryFn: () => exigir(cliente.GET("/api/v1/notificaciones/no-leidas/cantidad")),
    refetchInterval: 30_000,
  });

export const useLeerAviso = () =>
  useMutacion(
    (id: string) =>
      exigir(cliente.PATCH("/api/v1/notificaciones/{id}/leer", { params: { path: { id } } })),
    [clavesNotificaciones.todo],
  );

export const useLeerTodos = () =>
  useMutacion(
    () => exigir(cliente.POST("/api/v1/notificaciones/leer-todas")),
    [clavesNotificaciones.todo],
  );

export const useEstadoPush = () =>
  useQuery({ queryKey: clavesNotificaciones.push(), queryFn: estadoPushNavegador });

export const useActivarPush = () => useMutacion(activarPush, [clavesNotificaciones.todo]);
export const useDesactivarPush = () => useMutacion(desactivarPush, [clavesNotificaciones.todo]);

export const useEnviarPrueba = () =>
  useMutacion(
    () => exigir(cliente.POST("/api/v1/notificaciones/prueba")),
    [clavesNotificaciones.todo],
  );

const obtenerPreferencias = () => exigir(cliente.GET("/api/v1/notificaciones/preferencias"));

export const usePreferencias = () =>
  useQuery({ queryKey: clavesNotificaciones.preferencias(), queryFn: obtenerPreferencias });

type Preferencias = Awaited<ReturnType<typeof obtenerPreferencias>>;
type CambioPreferencias = { push_habilitado: boolean; tipos_silenciados: string[] };

/** Guarda las preferencias mostrando el cambio al instante; si el servidor falla, lo revierte. */
export function useGuardarPreferencias() {
  const cache = useQueryClient();
  const clave = clavesNotificaciones.preferencias();
  return useMutation({
    mutationFn: (body: CambioPreferencias) =>
      exigir(cliente.PUT("/api/v1/notificaciones/preferencias", { body })),
    onMutate: (cambio) => {
      const anterior = cache.getQueryData<Preferencias>(clave);
      if (anterior) cache.setQueryData<Preferencias>(clave, { ...anterior, ...cambio });
      return { anterior };
    },
    onError: (_error, _cambio, contexto) => {
      if (contexto?.anterior) cache.setQueryData(clave, contexto.anterior);
    },
    onSuccess: (guardadas) => cache.setQueryData(clave, guardadas),
  });
}

export const useDispositivos = () =>
  useQuery({
    queryKey: clavesNotificaciones.dispositivos(),
    queryFn: () => exigir(cliente.GET("/api/v1/notificaciones/dispositivos")),
  });

export const useQuitarDispositivo = () =>
  useMutacion(
    (id: string) =>
      exigir(
        cliente.DELETE("/api/v1/notificaciones/dispositivos/{id}", { params: { path: { id } } }),
      ),
    [clavesNotificaciones.dispositivos()],
  );

/**
 * Mientras hay sesión: asocia este navegador al usuario (si ya dio permiso) y refresca la
 * bandeja cuando el service worker recibe un aviso con la pestaña abierta.
 */
export function useAvisosEnVivo(): void {
  const cache = useQueryClient();
  useEffect(() => {
    void sincronizarPush().catch(() => undefined);
    if (typeof navigator === "undefined" || !("serviceWorker" in navigator)) return;
    const alRecibir = (evento: MessageEvent) => {
      if ((evento.data as { tipo?: string } | null)?.tipo === "tiluchi-aviso") {
        void cache.invalidateQueries({ queryKey: clavesNotificaciones.todo });
      }
    };
    navigator.serviceWorker.addEventListener("message", alRecibir);
    return () => navigator.serviceWorker.removeEventListener("message", alRecibir);
  }, [cache]);
}
