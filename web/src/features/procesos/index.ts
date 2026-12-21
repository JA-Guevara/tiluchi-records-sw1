import type { RouteObject } from "react-router";
export { clavesProcesos, useEventosProceso } from "./api/eventos";
export { useProcesos, useProceso, useAprobar, useCola } from "./api/procesos";
export { ProcesoPanel } from "./components/ProcesoPanel";
export const rutasProcesos: RouteObject[] = [
  {
    path: "procesos",
    lazy: async () => ({ Component: (await import("./pages/PaginaProcesos")).PaginaProcesos }),
  },
];
