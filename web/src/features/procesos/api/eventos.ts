import { fusionarDelta } from "../model/delta";
import { useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";
import { abrirEventos } from "@/shared/api/sse";
import type { Dto } from "@/shared/api/tipos";
export const clavesProcesos = {
  todo: ["procesos"] as const,
  detalle: (procesoId: string) => ["procesos", "detalle", procesoId] as const,
  deProyecto: (proyectoId: string) => ["procesos", "proyecto", proyectoId] as const,
};
/** El servidor envía un delta, no el DTO completo. Conservamos entrada y estado_intermedio. */
export function useEventosProceso(procesoId: string | undefined) {
  const consultas = useQueryClient();
  useEffect(() => {
    if (!procesoId) return;
    const control = new AbortController();
    void (async () => {
      try {
        const eventos = await abrirEventos("/api/v1/procesos/" + procesoId + "/eventos", {
          senal: control.signal,
        });
        for await (const evento of eventos) {
          if (evento.datos && typeof evento.datos === "object") {
            const cambios = evento.datos as Partial<Dto<"ProcesoDetalleSalida">>;
            consultas.setQueryData<Dto<"ProcesoDetalleSalida">>(
              clavesProcesos.detalle(procesoId),
              (actual) => fusionarDelta(actual, cambios),
            );
          }
          if (
            evento.evento === "fin" ||
            (evento.datos &&
              typeof evento.datos === "object" &&
              ["WAITING_USER", "COMPLETED", "FAILED", "CANCELLED"].includes(
                String((evento.datos as { estado?: unknown }).estado),
              ))
          ) {
            await Promise.all(
              [["procesos"], ["archivos"], ["notificaciones"], ["panel"]].map((queryKey) =>
                consultas.invalidateQueries({ queryKey }),
              ),
            );
            break;
          }
        }
      } catch (error) {
        if (!control.signal.aborted)
          console.warn("Avance en vivo interrumpido; se mantiene la consulta periódica.", error);
      }
    })();
    return () => control.abort();
  }, [procesoId, consultas]);
}
