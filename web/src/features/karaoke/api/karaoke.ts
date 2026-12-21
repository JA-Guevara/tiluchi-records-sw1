import { cliente, exigir } from "@/shared/api/cliente";
import { useMutacion } from "@/shared/api/mutacion";
import type { Dto } from "@/shared/api/tipos";
const inv = [["procesos"], ["archivos"], ["panel"]];
export const useSeparar = (proyecto_id: string) =>
  useMutacion(
    (body: Dto<"PlanificarSeparacionEntrada">) =>
      exigir(
        cliente.POST("/api/v1/proyectos/{proyecto_id}/karaoke/separar", {
          params: { path: { proyecto_id } },
          body,
        }),
      ),
    inv,
  );
export const useKaraoke = (proyecto_id: string) =>
  useMutacion(
    (body: Dto<"PlanificarKaraokeEntrada">) =>
      exigir(
        cliente.POST("/api/v1/proyectos/{proyecto_id}/karaoke", {
          params: { path: { proyecto_id } },
          body,
        }),
      ),
    inv,
  );
export const useMezcla = (proyecto_id: string) =>
  useMutacion(
    (body: Dto<"GenerarMezclaEntrada">) =>
      exigir(
        cliente.POST("/api/v1/proyectos/{proyecto_id}/karaoke/mezcla", {
          params: { path: { proyecto_id } },
          body,
        }),
      ),
    inv,
  );
export const useRevisarLetra = (proyecto_id: string, proceso_id: string) =>
  useMutacion(
    (body: Dto<"RevisarLetraEntrada">) =>
      exigir(
        cliente.PATCH("/api/v1/proyectos/{proyecto_id}/karaoke/{proceso_id}/letra", {
          params: { path: { proyecto_id, proceso_id } },
          body,
        }),
      ),
    inv,
  );
export async function exportarSubtitulos(
  proyecto_id: string,
  proceso_id: string,
  formato: "lrc" | "srt" | "ass",
) {
  const d = await exigir(
    cliente.GET("/api/v1/proyectos/{proyecto_id}/karaoke/{proceso_id}/subtitulos", {
      params: { path: { proyecto_id, proceso_id }, query: { formato } },
    }),
  );
  const url = URL.createObjectURL(new Blob([d.contenido], { type: "text/plain" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = d.nombre_archivo;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
