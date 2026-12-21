import type { RouteObject } from "react-router";
export { clavesArchivos } from "./api/claves";
export { useArchivos, useSubirActivo, obtenerVista, type TipoActivo } from "./api/archivos";
export { ActivoSelector } from "./components/ActivoSelector";
export { VistaActivo } from "./components/VistaActivo";
export const rutasArchivos: RouteObject[] = [
  {
    path: "archivos",
    lazy: async () => ({ Component: (await import("./pages/PaginaArchivos")).PaginaArchivos }),
  },
];
