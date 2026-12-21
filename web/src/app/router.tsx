import { createBrowserRouter, Navigate, type RouteObject } from "react-router";
import { LayoutApp } from "@/app/layouts/LayoutApp";
import { LayoutPublico } from "@/app/layouts/LayoutPublico";
import { PaginaBienvenida } from "@/app/PaginaBienvenida";
import { PaginaNoEncontrada } from "@/app/PaginaNoEncontrada";
import { RutaProtegida } from "@/app/RutaProtegida";
import { rutasAdministracion } from "@/features/administracion";
import { rutasArchivos } from "@/features/archivos";
import { rutasAsistente } from "@/features/asistente";
import { rutasAyuda } from "@/features/ayuda";
import { rutasCuentas, rutasPublicasCuentas } from "@/features/cuentas";
import { rutasKaraoke } from "@/features/karaoke";
import { rutasProcesos } from "@/features/procesos";
import { LayoutProyecto, rutasProyectos } from "@/features/proyectos";
import { rutasReemplazoFacial } from "@/features/reemplazo-facial";
import { rutasVideoclip } from "@/features/videoclip";

/** Cada feature aporta sus rutas por su index.ts; aquí solo se componen (como config/rutas.py del backend). */
export const rutas: RouteObject[] = [
  { path: "bienvenida", element: <PaginaBienvenida /> },
  { element: <LayoutPublico />, children: rutasPublicasCuentas },
  {
    element: <RutaProtegida />,
    children: [
      {
        element: <LayoutApp />,
        children: [
          { index: true, element: <Navigate to="/panel" replace /> },
          ...rutasProyectos,
          ...rutasCuentas,
          ...rutasAsistente,
          ...rutasAdministracion,
          ...rutasAyuda,
          {
            path: "proyectos/:proyectoId",
            element: <LayoutProyecto />,
            children: [
              { index: true, element: <Navigate to="archivos" replace /> },
              ...rutasArchivos,
              ...rutasProcesos,
              ...rutasKaraoke,
              ...rutasReemplazoFacial,
              ...rutasVideoclip,
            ],
          },
        ],
      },
    ],
  },
  { path: "*", element: <PaginaNoEncontrada /> },
];

export function crearRouter() {
  return createBrowserRouter(rutas);
}
