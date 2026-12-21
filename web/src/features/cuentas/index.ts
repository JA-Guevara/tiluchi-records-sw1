// Puerta pública de la feature cuentas (RF-01 a RF-10).
import type { RouteObject } from "react-router";

export { ProveedorSesion, useSesion, type EstadoSesion } from "./components/ProveedorSesion";
export type { UsuarioSesion } from "./api/tipos";

/** Rutas sin sesión (dentro de LayoutPublico). */
export const rutasPublicasCuentas: RouteObject[] = [
  {
    path: "iniciar-sesion",
    lazy: async () => ({
      Component: (await import("./pages/PaginaIniciarSesion")).PaginaIniciarSesion,
    }),
  },
  {
    path: "registro",
    lazy: async () => ({ Component: (await import("./pages/PaginaRegistro")).PaginaRegistro }),
  },
  {
    path: "recuperar",
    lazy: async () => ({ Component: (await import("./pages/PaginaRecuperar")).PaginaRecuperar }),
  },
  {
    path: "restablecer",
    lazy: async () => ({
      Component: (await import("./pages/PaginaRestablecer")).PaginaRestablecer,
    }),
  },
];

/** Rutas con sesión (dentro de LayoutApp). */
export const rutasCuentas: RouteObject[] = [
  {
    path: "perfil",
    lazy: async () => ({ Component: (await import("./pages/PaginaPerfil")).PaginaPerfil }),
  },
];
