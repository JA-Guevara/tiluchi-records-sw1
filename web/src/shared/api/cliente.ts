import createClient, { type Middleware } from "openapi-fetch";
import type { paths } from "./esquema";
import { ErrorApi, errorDesdeCuerpo } from "./errores";
import { sesion } from "./sesion";

/**
 * Cliente tipado del backend. Los tipos (`esquema.d.ts`) se GENERAN con `npm run api`
 * desde el /openapi.json de FastAPI: si el backend cambia un campo, la web deja de compilar.
 */
export const ORIGEN_API: string =
  import.meta.env.VITE_API_ORIGEN || globalThis.location?.origin || "";

const RUTA_RENOVAR = "/api/v1/auth/renovar";
let renovacionEnCurso: Promise<boolean> | null = null;

/**
 * Pide un token nuevo con la cookie httpOnly. Las llamadas simultáneas comparten la misma
 * renovación: el backend rota la cookie y trata dos usos del mismo valor como un robo.
 */
export function renovarSesion(): Promise<boolean> {
  renovacionEnCurso ??= (async () => {
    try {
      const respuesta = await globalThis.fetch(`${ORIGEN_API}${RUTA_RENOVAR}`, {
        method: "POST",
        credentials: "include",
      });
      if (!respuesta.ok) {
        sesion.establecerToken(null);
        return false;
      }
      const datos = (await respuesta.json()) as { access_token?: string };
      sesion.establecerToken(datos.access_token ?? null);
      return Boolean(datos.access_token);
    } catch {
      sesion.establecerToken(null);
      return false;
    }
  })().finally(() => {
    renovacionEnCurso = null;
  });
  return renovacionEnCurso;
}

const copias = new WeakMap<Request, Request>();

/** Agrega el token y, ante un 401, renueva una sola vez y repite la petición. */
const autenticacion: Middleware = {
  onRequest({ request }) {
    const token = sesion.obtenerToken();
    if (token) request.headers.set("Authorization", `Bearer ${token}`);
    copias.set(request, request.clone());
    return request;
  },
  async onResponse({ request, response }) {
    if (response.status !== 401 || new URL(request.url).pathname.startsWith("/api/v1/auth/")) {
      return response;
    }
    const copia = copias.get(request);
    if (!copia || !(await renovarSesion())) return response;
    copia.headers.set("Authorization", `Bearer ${sesion.obtenerToken() ?? ""}`);
    return globalThis.fetch(copia);
  },
};

export const cliente = createClient<paths>({
  baseUrl: ORIGEN_API,
  credentials: "include",
  // Se resuelve en cada llamada (no al importar): permite simular la API en las pruebas con MSW.
  fetch: (peticion) => globalThis.fetch(peticion),
});
cliente.use(autenticacion);

type Resultado<D> = { data?: D; error?: unknown; response: Response };

/** Devuelve los datos o lanza ErrorApi: así TanStack Query maneja error y reintentos. */
export async function exigir<D>(peticion: Promise<Resultado<D>>): Promise<D> {
  let resultado: Resultado<D>;
  try {
    resultado = await peticion;
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ErrorApi(0, "RED", "No se pudo conectar con el servidor.");
  }
  const { data, error, response } = resultado;
  if (!response.ok || error !== undefined) throw errorDesdeCuerpo(response.status, error);
  return data as D;
}
