// Puerta pública de la feature videoclip (RF-46 a RF-56).
import type { RouteObject } from "react-router";

export { clavesVideoclip } from "./api/claves";

/** Rutas hijas de /proyectos/:proyectoId. */
export const rutasVideoclip: RouteObject[] = [
  {
    path: "videoclip",
    lazy: async () => ({ Component: (await import("./pages/PaginaVideoclip")).PaginaVideoclip }),
  },
];
