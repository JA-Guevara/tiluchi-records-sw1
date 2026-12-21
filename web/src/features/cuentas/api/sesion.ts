import { cliente, exigir, renovarSesion } from "@/shared/api/cliente";
import { sesion } from "@/shared/api/sesion";
import type { UsuarioSesion } from "./tipos";

export async function obtenerUsuarioActual(): Promise<UsuarioSesion> {
  const usuario = await exigir(cliente.GET("/api/v1/usuarios/me"));
  return {
    id: usuario.id,
    correo: usuario.correo,
    nombre: usuario.nombre ?? null,
    rol: usuario.rol,
  };
}

/** Al abrir o recargar la web: recupera la sesión con la cookie de renovación, si existe. */
export async function restaurarSesion(): Promise<UsuarioSesion | null> {
  if (!(await renovarSesion())) return null;
  try {
    return await obtenerUsuarioActual();
  } catch {
    sesion.establecerToken(null);
    return null;
  }
}

export async function iniciarSesion(correo: string, contrasena: string): Promise<UsuarioSesion> {
  const datos = await exigir(cliente.POST("/api/v1/auth/sesion", { body: { correo, contrasena } }));
  sesion.establecerToken(datos.access_token);
  const { id, correo: correoUsuario, nombre, rol } = datos.usuario;
  return { id, correo: correoUsuario, nombre: nombre ?? null, rol };
}

/** Cierra la sesión de este dispositivo o de todos (RF-08). */
export async function cerrarSesion(todos = false): Promise<void> {
  try {
    await (todos ? cliente.DELETE("/api/v1/auth/sesiones") : cliente.DELETE("/api/v1/auth/sesion"));
  } finally {
    sesion.establecerToken(null);
  }
}

export const alCambiarToken = sesion.suscribir;
