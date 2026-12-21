import { ORIGEN_API, renovarSesion } from "./cliente";
import { ErrorApi, errorDesdeRespuesta } from "./errores";
import { sesion } from "./sesion";

/**
 * Avance en vivo (SSE) con fetch: el backend exige `Authorization: Bearer` y el EventSource
 * del navegador no puede enviar ese encabezado. Sirve también para el chat del asistente.
 */
export interface EventoSse {
  evento: string;
  datos: unknown;
}

/** Convierte un bloque "event: x\ndata: {...}" en un evento. */
export function analizarBloqueSse(bloque: string): EventoSse | null {
  let evento = "message";
  const lineas: string[] = [];
  for (const linea of bloque.split(/\r?\n/)) {
    if (!linea || linea.startsWith(":")) continue;
    const separador = linea.indexOf(":");
    const campo = separador === -1 ? linea : linea.slice(0, separador);
    let valor = separador === -1 ? "" : linea.slice(separador + 1);
    if (valor.startsWith(" ")) valor = valor.slice(1);
    if (campo === "event") evento = valor;
    else if (campo === "data") lineas.push(valor);
  }
  if (lineas.length === 0) return null;
  const texto = lineas.join("\n");
  try {
    return { evento, datos: JSON.parse(texto) as unknown };
  } catch {
    return { evento, datos: texto };
  }
}

export async function* leerEventos(cuerpo: ReadableStream<Uint8Array>): AsyncGenerator<EventoSse> {
  const lector = cuerpo.getReader();
  const decodificador = new TextDecoder();
  let pendiente = "";
  try {
    while (true) {
      const { value, done } = await lector.read();
      if (done) break;
      pendiente += decodificador.decode(value, { stream: true });
      const bloques = pendiente.split(/\r?\n\r?\n/);
      pendiente = bloques.pop() ?? "";
      for (const bloque of bloques) {
        const evento = analizarBloqueSse(bloque);
        if (evento) yield evento;
      }
    }
    const ultimo = analizarBloqueSse(pendiente + decodificador.decode());
    if (ultimo) yield ultimo;
  } finally {
    lector.releaseLock();
  }
}

export interface OpcionesEventos {
  senal?: AbortSignal;
  metodo?: "GET" | "POST";
  cuerpo?: unknown;
}

export async function abrirEventos(
  ruta: string,
  opciones: OpcionesEventos = {},
): Promise<AsyncGenerator<EventoSse>> {
  const pedir = () => {
    const token = sesion.obtenerToken();
    return globalThis.fetch(`${ORIGEN_API}${ruta}`, {
      method: opciones.metodo ?? "GET",
      credentials: "include",
      signal: opciones.senal,
      headers: {
        Accept: "text/event-stream",
        ...(opciones.cuerpo !== undefined ? { "Content-Type": "application/json" } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: opciones.cuerpo !== undefined ? JSON.stringify(opciones.cuerpo) : undefined,
    });
  };
  let respuesta = await pedir();
  if (respuesta.status === 401 && (await renovarSesion())) respuesta = await pedir();
  if (!respuesta.ok) throw await errorDesdeRespuesta(respuesta);
  if (!respuesta.body)
    throw new ErrorApi(respuesta.status, "SSE_SIN_CUERPO", "El servidor no envió eventos.");
  return leerEventos(respuesta.body);
}
