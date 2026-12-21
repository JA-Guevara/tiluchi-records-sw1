import { useEffect, useRef } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { cliente, exigir } from "@/shared/api/cliente";
import { useMutacion } from "@/shared/api/mutacion";
import type { Dto } from "@/shared/api/tipos";
import { useToast } from "@/shared/ui";
import { tonoDeAviso } from "../model/push";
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
 * Mientras hay sesión: asocia este navegador al usuario (si ya dio permiso), refresca la
 * bandeja ante avisos push del service worker y muestra toasts globales al llegar avisos nuevos.
 */
export function useAvisosEnVivo(avisos?: Dto<"AvisoSalida">[]): void {
  const cache = useQueryClient();
  const toast = useToast();
  const vistosRef = useRef<Set<string> | null>(null);

  useEffect(() => {
    void sincronizarPush().catch(() => undefined);
    if (typeof navigator === "undefined" || !("serviceWorker" in navigator)) return;
    const alRecibir = (evento: MessageEvent) => {
      const datos = evento.data as {
        tipo?: string;
        aviso?: { id?: string | null; tipo?: string; titulo?: string; cuerpo?: string } | null;
      } | null;
      if (datos?.tipo !== "tiluchi-aviso") return;
      if (datos.aviso?.id && vistosRef.current) {
        vistosRef.current.add(datos.aviso.id);
      }
      if (datos.aviso?.titulo) {
        toast.mostrar(
          tonoDeAviso(datos.aviso.tipo ?? ""),
          datos.aviso.titulo,
          datos.aviso.cuerpo || undefined,
        );
      }
      void cache.invalidateQueries({ queryKey: clavesNotificaciones.todo });
      void cache.invalidateQueries({ queryKey: ["procesos"] });
      void cache.invalidateQueries({ queryKey: ["archivos"] });
    };
    navigator.serviceWorker.addEventListener("message", alRecibir);
    return () => navigator.serviceWorker.removeEventListener("message", alRecibir);
  }, [cache, toast]);

  useEffect(() => {
    if (!avisos) return;
    if (vistosRef.current === null) {
      vistosRef.current = new Set(avisos.map((a) => a.id));
      return;
    }
    const nuevos = avisos.filter((a) => !vistosRef.current!.has(a.id));
    for (const a of avisos) vistosRef.current.add(a.id);
    if (nuevos.length === 0) return;
    for (const aviso of nuevos.slice(0, 2)) {
      toast.mostrar(tonoDeAviso(aviso.tipo), aviso.titulo, aviso.cuerpo || undefined);
    }
    void cache.invalidateQueries({ queryKey: ["procesos"] });
    void cache.invalidateQueries({ queryKey: ["archivos"] });
  }, [avisos, cache, toast]);
}
