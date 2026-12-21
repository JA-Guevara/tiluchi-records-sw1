// Puerta pública de la feature karaoke (RF-24 a RF-35).
import type { RouteObject } from "react-router";

export { clavesKaraoke } from "./api/claves";

/** Rutas hijas de /proyectos/:proyectoId. */
export const rutasKaraoke: RouteObject[] = [
  {
    path: "karaoke",
    lazy: async () => ({ Component: (await import("./pages/PaginaKaraoke")).PaginaKaraoke }),
  },
];
