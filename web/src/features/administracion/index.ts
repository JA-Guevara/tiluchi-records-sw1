// Puerta pública de la feature administracion (RF-71 a RF-74).
import type { RouteObject } from "react-router";

export { clavesAdministracion } from "./api/claves";

/** Rutas dentro de LayoutApp. */
export const rutasAdministracion: RouteObject[] = [
  {
    path: "administracion",
    lazy: async () => ({
      Component: (await import("./pages/PaginaAdministracion")).PaginaAdministracion,
    }),
  },
];
