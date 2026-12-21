// Puerta pública de la feature reemplazo-facial (RF-36 a RF-45).
import type { RouteObject } from "react-router";

export { clavesReemplazoFacial } from "./api/claves";

/** Rutas hijas de /proyectos/:proyectoId. */
export const rutasReemplazoFacial: RouteObject[] = [
  {
    path: "reemplazo-facial",
    lazy: async () => ({
      Component: (await import("./pages/PaginaReemplazoFacial")).PaginaReemplazoFacial,
    }),
  },
];
