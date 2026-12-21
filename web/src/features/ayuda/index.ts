// Puerta pública de la feature ayuda (RF-69, RF-70).
import type { RouteObject } from "react-router";

export { BotonGuia } from "./components/BotonGuia";

/** Rutas dentro de LayoutApp. */
export const rutasAyuda: RouteObject[] = [
  {
    path: "ayuda",
    lazy: async () => ({ Component: (await import("./pages/PaginaAyuda")).PaginaAyuda }),
  },
];
