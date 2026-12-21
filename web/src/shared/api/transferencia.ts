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
  progreso?: (n: number) => void,
): Promise<void> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("PUT", urlFirmada(url));
    xhr.setRequestHeader("Content-Type", archivo.type || "application/octet-stream");
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) progreso?.(Math.round((e.loaded / e.total) * 100));
    };
    xhr.onload = () =>
      xhr.status >= 200 && xhr.status < 300
        ? resolve()
        : reject(new Error("El servidor rechazó la subida (" + xhr.status + ")"));
    xhr.onerror = () => reject(new Error("No se pudo subir el archivo"));
    xhr.ontimeout = () => reject(new Error("Tiempo de subida agotado"));
    xhr.timeout = 300000;
    xhr.send(archivo);
  });
}

export async function descargarBytesFirmados(url: string): Promise<ArrayBuffer> {
  const resp = await globalThis.fetch(urlFirmada(url));
  if (!resp.ok) throw new Error("No se pudo descargar la vista previa (" + resp.status + ")");
  return resp.arrayBuffer();
}
