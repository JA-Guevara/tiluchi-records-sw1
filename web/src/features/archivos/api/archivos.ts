import { useQuery } from "@tanstack/react-query";
import { cliente, exigir } from "@/shared/api/cliente";
import { useMutacion } from "@/shared/api/mutacion";
import { descargarBytesFirmados, subirFirmado, urlFirmada } from "@/shared/api/transferencia";
import type { Dto } from "@/shared/api/tipos";
export type TipoActivo = Dto<"ActivoItemSalida">["tipo"];

export async function subirActivoDirecto(
  proyecto_id: string,
  {
    archivo,
    tipo,
    progreso,
    senal,
  }: {
    archivo: File;
    tipo: TipoActivo;
    progreso?: (
      porcentaje: number,
      cargados?: number,
      total?: number,
      velocidadBps?: number,
    ) => void;
    senal?: AbortSignal;
  },
) {
  const d = await exigir(
    cliente.POST("/api/v1/proyectos/{proyecto_id}/activos/subidas", {
      params: { path: { proyecto_id } },
      body: {
        tipo,
        nombre_archivo: archivo.name,
        tipo_mime: archivo.type || "application/octet-stream",
        tamano_estimado_bytes: archivo.size,
      },
    }),
  );
  await subirFirmado(d.url_subida, archivo, progreso, senal);
  return exigir(
    cliente.POST("/api/v1/activos/{activo_id}/confirmar", {
      params: { path: { activo_id: d.activo_id } },
      body: {},
    }),
  );
}

export const useArchivos = (proyecto_id: string) =>
  useQuery({
    queryKey: ["archivos", proyecto_id],
    queryFn: () =>
      exigir(
        cliente.GET("/api/v1/proyectos/{proyecto_id}/activos", {
          params: { path: { proyecto_id } },
        }),
      ),
    enabled: !!proyecto_id,
  });

export const useSubirActivo = (proyecto_id: string) =>
  useMutacion(
    (datos: {
      archivo: File;
      tipo: TipoActivo;
      progreso?: (n: number, cargados?: number, total?: number, velocidadBps?: number) => void;
      senal?: AbortSignal;
    }) => subirActivoDirecto(proyecto_id, datos),
    [["archivos", proyecto_id], ["proyectos"]],
  );

export const useEliminarActivo = (proyecto_id: string) =>
  useMutacion(
    (activo_id: string) =>
      exigir(cliente.DELETE("/api/v1/activos/{activo_id}", { params: { path: { activo_id } } })),
    [["archivos", proyecto_id]],
  );

export const useRecortar = (proyecto_id: string) =>
  useMutacion(
    ({ activo_id, body }: { activo_id: string; body: Dto<"RecortarActivoEntrada"> }) =>
      exigir(
        cliente.POST("/api/v1/activos/{activo_id}/recortar", {
          params: { path: { activo_id } },
          body,
        }),
      ),
    [["archivos", proyecto_id]],
  );

export const useImportarEnlace = (proyecto_id: string) =>
  useMutacion(
    (body: Dto<"ImportarEnlaceEntrada">) =>
      exigir(
        cliente.POST("/api/v1/proyectos/{proyecto_id}/activos/importar-enlace", {
          params: { path: { proyecto_id } },
          body,
        }),
      ),
    [["archivos", proyecto_id], ["proyectos"]],
  );

export const useCargarMuestra = (proyecto_id: string) =>
  useMutacion(
    () =>
      exigir(
        cliente.POST("/api/v1/proyectos/{proyecto_id}/activos/muestra", {
          params: { path: { proyecto_id } },
        }),
      ),
    [["archivos", proyecto_id], ["proyectos"]],
  );

export async function obtenerVista(activo_id: string) {
  const d = await exigir(
    cliente.GET("/api/v1/activos/{activo_id}/vista", { params: { path: { activo_id } } }),
  );
  return urlFirmada(d.url);
}

export function obtenerBytesVista(url: string): Promise<ArrayBuffer> {
  return descargarBytesFirmados(url);
}

export async function descargarActivo(activo_id: string) {
  const d = await exigir(
    cliente.GET("/api/v1/activos/{activo_id}/descarga", { params: { path: { activo_id } } }),
  );
  const a = document.createElement("a");
  a.href = urlFirmada(d.url);
  a.download = d.nombre_archivo;
  a.click();
}
