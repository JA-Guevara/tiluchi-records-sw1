import { cliente, exigir } from "@/shared/api/cliente";
import { useMutacion } from "@/shared/api/mutacion";
import type { Dto } from "@/shared/api/tipos";
const inv = [["procesos"], ["archivos"], ["panel"]];
export const useAnalizarAudio = (proyecto_id: string) =>
  useMutacion(
    (body: Dto<"AnalizarAudioEntrada">) =>
      exigir(
        cliente.POST("/api/v1/proyectos/{proyecto_id}/videoclip/analizar-audio", {
          params: { path: { proyecto_id } },
          body,
        }),
      ),
    inv,
  );
export const useVideoclip = (proyecto_id: string) =>
  useMutacion(
    (body: Dto<"PlanificarVideoclipEntrada">) =>
      exigir(
        cliente.POST("/api/v1/proyectos/{proyecto_id}/videoclip", {
          params: { path: { proyecto_id } },
          body,
        }),
      ),
    inv,
  );
export const useGuion = (proyecto_id: string, proceso_id: string) =>
  useMutacion(
    (body: Dto<"RevisarGuionEntrada">) =>
      exigir(
        cliente.PATCH("/api/v1/proyectos/{proyecto_id}/videoclip/{proceso_id}/guion", {
          params: { path: { proyecto_id, proceso_id } },
          body,
        }),
      ),
    inv,
  );
export const useRegenerar = (proyecto_id: string, proceso_id: string) =>
  useMutacion(
    ({ indice, body }: { indice: number; body: Dto<"RegenerarEscenaEntrada"> }) =>
      exigir(
        cliente.POST(
          "/api/v1/proyectos/{proyecto_id}/videoclip/{proceso_id}/escenas/{indice}/regenerar",
          { params: { path: { proyecto_id, proceso_id, indice } }, body },
        ),
      ),
    inv,
  );
