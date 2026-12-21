import { QueryClient } from "@tanstack/react-query";
import { ErrorApi } from "./errores";

/** Caché del estado del servidor (reemplaza los contextos con setInterval de la web anterior). */
export function crearClienteConsultas(opciones: { reintentos?: boolean } = {}): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        refetchOnWindowFocus: false,
        // No se reintenta un error del usuario (4xx); sí uno de red o del servidor.
        retry:
          opciones.reintentos === false
            ? false
            : (intentos, error) =>
                !(error instanceof ErrorApi && error.estado >= 400 && error.estado < 500) &&
                intentos < 2,
      },
      mutations: { retry: false },
    },
  });
}
