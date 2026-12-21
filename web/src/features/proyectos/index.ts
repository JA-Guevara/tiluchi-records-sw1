import type { RouteObject } from "react-router";
export { LayoutProyecto } from "./components/LayoutProyecto";
export { useProyectos, useProyecto } from "./api/proyectos";
export const rutasProyectos: RouteObject[] = [
  {
    path: "panel",
    lazy: async () => ({ Component: (await import("./pages/PaginaPanel")).PaginaPanel }),
  },
  {
    path: "proyectos",
    lazy: async () => ({ Component: (await import("./pages/PaginaProyectos")).PaginaProyectos }),
  },
];
