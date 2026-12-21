import { useQuery } from "@tanstack/react-query";
import { cliente, exigir } from "@/shared/api/cliente";
import { useMutacion } from "@/shared/api/mutacion";
import type { Dto } from "@/shared/api/tipos";
const inv = [["procesos"], ["archivos"], ["consentimientos"]];
export const useTextoConsentimiento = () =>
  useQuery({
    queryKey: ["texto-consentimiento"],
    queryFn: () => exigir(cliente.GET("/api/v1/consentimientos/texto-oficial")),
  });
export const useConsentimientos = (proyecto_id: string) =>
  useQuery({
    queryKey: ["consentimientos", proyecto_id],
    queryFn: () =>
      exigir(
        cliente.GET("/api/v1/proyectos/{proyecto_id}/consentimientos", {
          params: { path: { proyecto_id } },
        }),
      ),
  });
export const useRegistrarConsentimiento = (proyecto_id: string) =>
  useMutacion(
    (texto_consentimiento: string) =>
      exigir(
        cliente.POST("/api/v1/proyectos/{proyecto_id}/consentimientos", {
          params: { path: { proyecto_id } },
          body: { aceptado: true, texto_consentimiento },
        }),
      ),
    inv,
  );
export const useRevocar = (proyecto_id: string) =>
  useMutacion(
    (consentimiento_id: string) =>
      exigir(
        cliente.DELETE("/api/v1/proyectos/{proyecto_id}/consentimientos/{consentimiento_id}", {
          params: { path: { proyecto_id, consentimiento_id } },
        }),
      ),
    inv,
  );
export const useAnalizar = (proyecto_id: string) =>
  useMutacion(
    (body: Dto<"AnalizarRostrosEntrada">) =>
      exigir(
        cliente.POST("/api/v1/proyectos/{proyecto_id}/rostros/analisis", {
          params: { path: { proyecto_id } },
          body,
        }),
      ),
    inv,
  );
export const useVistaPrevia = (proyecto_id: string) =>
  useMutacion(
    (body: Dto<"VistaPreviaFacialEntrada">) =>
      exigir(
        cliente.POST("/api/v1/proyectos/{proyecto_id}/reemplazo-facial/vista-previa", {
          params: { path: { proyecto_id } },
          body,
        }),
      ),
    inv,
  );
export const useReemplazo = (proyecto_id: string) =>
  useMutacion(
    (body: Dto<"PlanificarReemplazoEntrada">) =>
      exigir(
        cliente.POST("/api/v1/proyectos/{proyecto_id}/reemplazo-facial", {
          params: { path: { proyecto_id } },
          body,
        }),
      ),
    inv,
  );
