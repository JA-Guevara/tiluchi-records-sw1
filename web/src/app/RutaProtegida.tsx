import { Navigate, Outlet, useLocation } from "react-router";
import { useSesion } from "@/features/cuentas";
import { Cargando } from "@/shared/ui";

/** Deja pasar solo con sesión iniciada; al recargar espera a que se renueve con la cookie. */
export function RutaProtegida() {
  const { estado } = useSesion();
  const ubicacion = useLocation();

  if (estado.fase === "cargando") return <Cargando texto="Recuperando tu sesión…" />;
  if (estado.fase === "anonimo") {
    return <Navigate to="/iniciar-sesion" replace state={{ desde: ubicacion.pathname }} />;
  }
  return <Outlet />;
}
