import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { cliente, exigir } from "@/shared/api/cliente";
import { useMutacion } from "@/shared/api/mutacion";
import type { Dto } from "@/shared/api/tipos";
export type OrdenProyectos =
  | "actualizado_desc"
  | "actualizado_asc"
  | "creado_desc"
  | "creado_asc"
  | "nombre_asc"
  | "nombre_desc";
export interface FiltrosProyectos {
  busqueda?: string;
  pagina?: number;
  ordenar_por?: OrdenProyectos | "";
  tipo_resultado?: string;
}
export const clavesProyectos = {
  todo: ["proyectos"] as const,
  lista: (f: FiltrosProyectos) => ["proyectos", "lista", f] as const,
  detalle: (id: string) => ["proyectos", id] as const,
};
export function useProyectos(filtros: FiltrosProyectos) {
  return useQuery({
    queryKey: clavesProyectos.lista(filtros),
    queryFn: () =>
      exigir(
        cliente.GET("/api/v1/proyectos", {
          params: {
            query: {
              q: filtros.busqueda || undefined,
              pagina: filtros.pagina ?? 1,
              ordenar_por: filtros.ordenar_por || undefined,
              tipo_resultado: filtros.tipo_resultado || undefined,
            },
          },
        }),
      ),
    placeholderData: keepPreviousData,
  });
}
export const useProyecto = (id: string) =>
  useQuery({
    queryKey: clavesProyectos.detalle(id),
    queryFn: () =>
      exigir(
        cliente.GET("/api/v1/proyectos/{proyecto_id}", { params: { path: { proyecto_id: id } } }),
      ),
    enabled: !!id,
  });
export const usePanel = () =>
  useQuery({ queryKey: ["panel"], queryFn: () => exigir(cliente.GET("/api/v1/panel/resumen")) });
const claves = [clavesProyectos.todo, ["panel"]];
export const useCrearProyecto = () =>
  useMutacion(
    (body: Dto<"CrearProyectoEntrada">) => exigir(cliente.POST("/api/v1/proyectos", { body })),
    [clavesProyectos.lista({}).slice(0, 2), ["panel"]],
    // El backend devuelve el proyecto completo: se guarda para abrirlo sin otra consulta.
    (proyecto, cache) => cache.setQueryData(clavesProyectos.detalle(proyecto.id), proyecto),
  );
export const useEditarProyecto = (id: string) =>
  useMutacion(
    (body: Dto<"ActualizarProyectoEntrada">) =>
      exigir(
        cliente.PATCH("/api/v1/proyectos/{proyecto_id}", {
          params: { path: { proyecto_id: id } },
          body,
        }),
      ),
    claves,
  );
export const useEliminarProyecto = () =>
  useMutacion(
    (id: string) =>
      exigir(
        cliente.DELETE("/api/v1/proyectos/{proyecto_id}", {
          params: { path: { proyecto_id: id } },
        }),
      ),
    claves,
  );
export const useDuplicarProyecto = () =>
  useMutacion(
    ({ id, titulo }: { id: string; titulo?: string }) =>
      exigir(
        cliente.POST("/api/v1/proyectos/{proyecto_id}/duplicar", {
          params: { path: { proyecto_id: id } },
          body: { nuevo_titulo: titulo ?? null },
        }),
      ),
    claves,
  );
