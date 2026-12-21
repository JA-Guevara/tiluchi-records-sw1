// Puerta pública de la feature asistente (RF-65 a RF-68).
import type { RouteObject } from "react-router";

export { clavesAsistente } from "./api/claves";
export { BurbujaAsistente } from "./components/BurbujaAsistente";

/** Rutas dentro de LayoutApp. */
export const rutasAsistente: RouteObject[] = [
  {
    path: "asistente",
    lazy: async () => ({ Component: (await import("./pages/PaginaAsistente")).PaginaAsistente }),
  },
];
