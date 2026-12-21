import type { components } from "@/shared/api/esquema";

type UsuarioApi = components["schemas"]["UsuarioSesionSalida"];

/** Datos del usuario que la interfaz necesita tener a mano. */
export type UsuarioSesion = Pick<UsuarioApi, "id" | "correo" | "nombre" | "rol">;
