import { useQuery } from "@tanstack/react-query";
import { cliente, exigir } from "@/shared/api/cliente";
import { sesion } from "@/shared/api/sesion";
import type { Dto } from "@/shared/api/tipos";
import { useMutacion } from "@/shared/api/mutacion";
export async function registrar(body: Dto<"RegistroEntrada">) {
  const d = await exigir(cliente.POST("/api/v1/auth/registro", { body }));
  sesion.establecerToken(d.access_token);
  return {
    id: d.usuario.id,
    correo: d.usuario.correo,
    nombre: d.usuario.nombre ?? null,
    rol: d.usuario.rol,
  };
}
export const recuperar = (correo: string) =>
  exigir(cliente.POST("/api/v1/auth/recuperar", { body: { correo } }));
export const restablecer = (token: string, nueva_contrasena: string) =>
  exigir(cliente.POST("/api/v1/auth/restablecer", { body: { token, nueva_contrasena } }));
export const usePerfil = () =>
  useQuery({ queryKey: ["perfil"], queryFn: () => exigir(cliente.GET("/api/v1/usuarios/me")) });
export const useActualizarPerfil = () =>
  useMutacion(
    (body: Dto<"ActualizarPerfilEntrada">) =>
      exigir(cliente.PATCH("/api/v1/usuarios/me", { body })),
    [["perfil"]],
  );
export const usePassword = () =>
  useMutacion((body: Dto<"CambiarPasswordEntrada">) =>
    exigir(cliente.PATCH("/api/v1/usuarios/me/password", { body })),
  );
export const useEliminarCuenta = () =>
  useMutacion(async (contrasena_actual: string) => {
    const d = await exigir(
      cliente.DELETE("/api/v1/usuarios/me", { body: { contrasena_actual, confirmar: true } }),
    );
    sesion.establecerToken(null);
    return d;
  });
