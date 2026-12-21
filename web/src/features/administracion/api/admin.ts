import { useQuery } from "@tanstack/react-query";
import { cliente, exigir } from "@/shared/api/cliente";
import { useMutacion } from "@/shared/api/mutacion";
import type { Dto } from "@/shared/api/tipos";
export const useUsuarios = (q: string, pagina: number) =>
  useQuery({
    queryKey: ["admin", "usuarios", q, pagina],
    queryFn: () =>
      exigir(
        cliente.GET("/api/v1/admin/usuarios", { params: { query: { q, pagina, tamano: 20 } } }),
      ),
  });
export const useEstadoUsuario = () =>
  useMutacion(
    ({ usuario_id, activo }: { usuario_id: string; activo: boolean }) =>
      exigir(
        cliente.PATCH("/api/v1/admin/usuarios/{usuario_id}/estado", {
          params: { path: { usuario_id } },
          body: { activo },
        }),
      ),
    [["admin", "usuarios"]],
  );
export const useLimites = (usuario_id: string) =>
  useQuery({
    queryKey: ["admin", "limites", usuario_id],
    queryFn: () =>
      exigir(
        cliente.GET("/api/v1/admin/limites/{usuario_id}", { params: { path: { usuario_id } } }),
      ),
    enabled: !!usuario_id,
  });
export const useActualizarLimites = (usuario_id: string) =>
  useMutacion(
    (body: Dto<"ActualizarLimitesEntrada">) =>
      exigir(
        cliente.PATCH("/api/v1/admin/limites/{usuario_id}", {
          params: { path: { usuario_id } },
          body,
        }),
      ),
    [["admin", "limites", usuario_id]],
  );
export const useSistema = () =>
  useQuery({
    queryKey: ["admin", "sistema"],
    queryFn: () => exigir(cliente.GET("/api/v1/admin/sistema/estado")),
    refetchInterval: 15000,
  });
export const useProcesosAdmin = (estado: string, pagina: number) =>
  useQuery({
    queryKey: ["admin", "procesos", estado, pagina],
    queryFn: () =>
      exigir(
        cliente.GET("/api/v1/admin/procesos", {
          params: { query: { estado: estado || undefined, pagina, tamano: 20 } },
        }),
      ),
    refetchInterval: 8000,
  });
export const useAuditoria = (pagina: number) =>
  useQuery({
    queryKey: ["admin", "auditoria", pagina],
    queryFn: () =>
      exigir(cliente.GET("/api/v1/admin/auditoria", { params: { query: { pagina, tamano: 20 } } })),
  });
export const useLimpiar = () =>
  useMutacion(
    (antiguedad_minutos: number) =>
      exigir(cliente.POST("/api/v1/activos/limpiar-huerfanos", { body: { antiguedad_minutos } })),
    [["archivos"]],
  );
