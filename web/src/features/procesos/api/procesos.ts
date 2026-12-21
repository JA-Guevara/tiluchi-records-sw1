import { useEffect } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { cliente, exigir } from "@/shared/api/cliente";
import { useMutacion } from "@/shared/api/mutacion";
import { clavesProcesos, useEventosProceso } from "./eventos";
import { activo } from "../model/estado";
export const useProcesos = (proyecto_id: string) =>
  useQuery({
    queryKey: clavesProcesos.deProyecto(proyecto_id),
    queryFn: () =>
      exigir(
        cliente.GET("/api/v1/proyectos/{proyecto_id}/procesos", {
          params: { path: { proyecto_id } },
        }),
      ),
    enabled: !!proyecto_id,
    refetchInterval: 4000,
  });
export const obtenerProceso = (proceso_id: string) =>
  exigir(cliente.GET("/api/v1/procesos/{proceso_id}", { params: { path: { proceso_id } } }));
export function useProceso(id?: string) {
  const cache = useQueryClient();
  const q = useQuery({
    queryKey: clavesProcesos.detalle(id ?? ""),
    queryFn: () =>
      exigir(
        cliente.GET("/api/v1/procesos/{proceso_id}", { params: { path: { proceso_id: id! } } }),
      ),
    enabled: !!id,
    refetchInterval: (q) => (q.state.data && !activo(q.state.data.estado) ? false : 4500),
  });
  useEventosProceso(q.data && ["PENDING", "PROCESSING"].includes(q.data.estado) ? id : undefined);
  const estado = q.data?.estado;
  useEffect(() => {
    if (estado && (!activo(estado) || estado === "WAITING_USER")) {
      void cache.invalidateQueries({ queryKey: ["archivos"] });
      void cache.invalidateQueries({ queryKey: ["notificaciones"] });
      void cache.invalidateQueries({ queryKey: ["panel"] });
    }
  }, [estado, cache]);
  return q;
}
const inv = [["procesos"], ["archivos"], ["notificaciones"], ["panel"]];
export const useCancelar = () =>
  useMutacion(
    (proceso_id: string) =>
      exigir(
        cliente.POST("/api/v1/procesos/{proceso_id}/cancelar", {
          params: { path: { proceso_id } },
        }),
      ),
    inv,
  );
export const useReintentar = () =>
  useMutacion(
    (proceso_id: string) =>
      exigir(
        cliente.POST("/api/v1/procesos/{proceso_id}/reintentar", {
          params: { path: { proceso_id } },
        }),
      ),
    inv,
  );
export const useAprobar = () =>
  useMutacion(
    (proceso_id: string) =>
      exigir(
        cliente.POST("/api/v1/procesos/{proceso_id}/aprobar", {
          params: { path: { proceso_id } },
          body: {},
        }),
      ),
    inv,
  );
export const useCola = () =>
  useQuery({
    queryKey: ["cola"],
    queryFn: () => exigir(cliente.GET("/api/v1/cola/estado")),
    refetchInterval: 8000,
  });
