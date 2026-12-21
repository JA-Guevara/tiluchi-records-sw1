import { ORIGEN_API } from "./cliente";

export function urlFirmada(url: string): string {
  const destino = new URL(url, ORIGEN_API || location.origin);
  if (
    (destino.hostname === "localhost" || destino.hostname === "127.0.0.1") &&
    destino.pathname.startsWith("/api/v1/")
  )
    return ORIGEN_API + destino.pathname + destino.search;
  return destino.href;
}

export function subirFirmado(
  url: string,
  archivo: File,
  progreso?: (porcentaje: number, cargados?: number, total?: number) => void,
  senal?: AbortSignal,
): Promise<void> {
  return new Promise((resolve, reject) => {
    if (senal?.aborted) {
      reject(new DOMException("Subida cancelada", "AbortError"));
      return;
    }
    const xhr = new XMLHttpRequest();
    let ultimoPct = -1;
    let ultimoTick = 0;

    const alAbortar = () => xhr.abort();
    senal?.addEventListener("abort", alAbortar, { once: true });
    const limpiar = () => senal?.removeEventListener("abort", alAbortar);

    xhr.open("PUT", urlFirmada(url));
    xhr.setRequestHeader("Content-Type", archivo.type || "application/octet-stream");
    xhr.upload.onprogress = (e) => {
      if (!e.lengthComputable || !progreso) return;
      const pct = Math.round((e.loaded / e.total) * 100);
      const ahora = performance.now();
      if (pct === 100 || (pct !== ultimoPct && ahora - ultimoTick >= 120)) {
        ultimoPct = pct;
        ultimoTick = ahora;
        progreso(pct, e.loaded, e.total);
      }
    };
    xhr.onload = () => {
      limpiar();
      if (xhr.status >= 200 && xhr.status < 300) {
        progreso?.(100, archivo.size, archivo.size);
        resolve();
      } else {
        reject(new Error("El servidor rechazó la subida (" + xhr.status + ")"));
      }
    };
    xhr.onabort = () => {
      limpiar();
      reject(new DOMException("Subida cancelada", "AbortError"));
    };
    xhr.onerror = () => {
      limpiar();
      reject(new Error("No se pudo subir el archivo"));
    };
    xhr.ontimeout = () => {
      limpiar();
      reject(new Error("Tiempo de subida agotado"));
    };
    xhr.timeout = 600000;
    xhr.send(archivo);
  });
}

export async function descargarBytesFirmados(url: string): Promise<ArrayBuffer> {
  const resp = await globalThis.fetch(urlFirmada(url));
  if (!resp.ok) throw new Error("No se pudo descargar la vista previa (" + resp.status + ")");
  return resp.arrayBuffer();
}
