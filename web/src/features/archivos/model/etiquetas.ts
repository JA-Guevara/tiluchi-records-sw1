/**
 * Utilidades puras de presentación y agrupación en álbumes para la biblioteca multimedia.
 * TypeScript puro: sin React ni llamadas de red.
 */

export type TipoSubida =
  | "ORIGINAL_AUDIO"
  | "ORIGINAL_VIDEO"
  | "FACE_SWAP_SOURCE_IMAGE"
  | "FACE_SWAP_SOURCE_VIDEO"
  | "PROJECT_COVER_IMAGE"
  | "STORYBOARD_SCENE_IMAGE"
  | "RECORDED_TAKE";

export type CategoriaBiblioteca = "audio" | "video" | "imagen" | "otro";

const ETIQUETAS_TIPO: Record<string, string> = {
  ORIGINAL_AUDIO: "Canción / Audio",
  ORIGINAL_VIDEO: "Vídeo",
  VOCAL_STEM: "Voz separada",
  INSTRUMENTAL_STEM: "Instrumental",
  RECORDED_TAKE: "Toma de voz",
  KARAOKE_VIDEO: "Vídeo karaoke",
  KARAOKE_PERFORMANCE_VIDEO: "Interpretación karaoke",
  FINAL_MIX: "Mezcla final",
  SUBTITLE_FILE: "Subtítulos",
  FACE_SWAP_SOURCE_IMAGE: "Foto para rostro",
  FACE_SWAP_SOURCE_VIDEO: "Vídeo para rostro",
  FACE_SWAP_PREVIEW: "Vista previa facial",
  FACE_SWAP_PREVIEW_IMAGE: "Vista previa facial",
  FACE_SWAP_RESULT_VIDEO: "Vídeo facial",
  FACE_THUMBNAIL: "Miniatura de rostro",
  STORYBOARD_SCENE_IMAGE: "Imagen de escena",
  VIDEO_CLIP: "Clip de escena",
  GENERATED_SCENE_CLIP: "Clip de escena",
  FINAL_VIDEOCLIP: "Videoclip final",
  PROJECT_COVER_IMAGE: "Portada",
};

const TIPOS_INTERMEDIOS_IA = new Set([
  "VIDEO_CLIP",
  "GENERATED_SCENE_CLIP",
  "STORYBOARD_SCENE_IMAGE",
  "FACE_THUMBNAIL",
  "FACE_SWAP_PREVIEW_IMAGE",
  "FACE_SWAP_PREVIEW",
]);

const PRIORIDAD_PROTAGONISTA: Record<string, number> = {
  FINAL_VIDEOCLIP: 6,
  KARAOKE_PERFORMANCE_VIDEO: 5,
  FINAL_MIX: 5,
  KARAOKE_VIDEO: 4,
  FACE_SWAP_RESULT_VIDEO: 4,
  ORIGINAL_VIDEO: 3,
  ORIGINAL_AUDIO: 3,
  INSTRUMENTAL_STEM: 2,
  VOCAL_STEM: 2,
};

export function etiquetaTipoActivo(tipo: string): string {
  return ETIQUETAS_TIPO[tipo] ?? tipo;
}

export function esIntermedioIA(tipo: string, origen: string): boolean {
  return origen === "GENERATED" && TIPOS_INTERMEDIOS_IA.has(tipo);
}

export function categoriaActivo(mime: string): CategoriaBiblioteca {
  if (mime.startsWith("audio/")) return "audio";
  if (mime.startsWith("video/")) return "video";
  if (mime.startsWith("image/")) return "imagen";
  return "otro";
}

export function etiquetaEstadoActivo(estado: string): {
  texto: string;
  tono: "exito" | "aviso" | "error" | "neutro";
} {
  if (estado === "READY") return { texto: "Listo", tono: "exito" };
  if (estado === "PENDING" || estado === "UPLOADING") return { texto: "Subiendo", tono: "aviso" };
  if (estado === "FAILED") return { texto: "Con error", tono: "error" };
  return { texto: estado, tono: "neutro" };
}

/** Detecta el uso más probable del archivo a partir de su tipo MIME o extensión. */
export function sugerirTipoArchivo(archivo: { name: string; type?: string }): TipoSubida {
  const mime = (archivo.type ?? "").toLowerCase();
  const nombre = archivo.name.toLowerCase();
  if (mime.startsWith("audio/") || /\.(mp3|wav|flac|ogg|m4a|aac)$/.test(nombre)) {
    return "ORIGINAL_AUDIO";
  }
  if (mime.startsWith("video/") || /\.(mp4|mov|webm|mkv|avi)$/.test(nombre)) {
    return "ORIGINAL_VIDEO";
  }
  if (mime.startsWith("image/") || /\.(jpg|jpeg|png|webp|gif)$/.test(nombre)) {
    return "FACE_SWAP_SOURCE_IMAGE";
  }
  return "ORIGINAL_AUDIO";
}

export function formatearTamano(bytes?: number | null): string {
  if (!bytes || bytes <= 0) return "—";
  if (bytes >= 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

export function formatearDuracion(segundos?: number | null): string | null {
  if (!segundos || segundos <= 0) return null;
  if (segundos < 60) return `${Math.round(segundos)} s`;
  const min = Math.floor(segundos / 60);
  const seg = Math.round(segundos % 60);
  return `${min}:${String(seg).padStart(2, "0")}`;
}

/** Extrae la clave común de una canción quitando extensión y sufijos técnicos (_karaoke, _instrumental, _voz, etc.). */
export function claveBaseCancion(nombre: string): string {
  const sinExt = nombre.replace(/\.[^.]+$/, "");
  const sinSufijos = sinExt.replace(
    /(_+(?:karaoke|con_letra|videoclip|final|instrumental|voz|ia|swap_sin_marca))$/i,
    "",
  );
  return sinSufijos
    .replace(/[_\s]+/g, "_")
    .replace(/^_+|_+$/g, "")
    .toLowerCase();
}

export function tituloLegibleCancion(nombre: string): string {
  const sinExt = nombre.replace(/\.[^.]+$/, "");
  const sinSufijos = sinExt.replace(
    /(_+(?:karaoke|con_letra|videoclip|final|instrumental|voz|ia|swap_sin_marca))$/i,
    "",
  );
  return sinSufijos.replace(/_+/g, " ").replace(/\s+/g, " ").trim() || nombre;
}

export interface ActivoAgrupable {
  id: string;
  tipo: string;
  origen: string;
  nombre_archivo: string;
  creado_en: string;
  metadatos?: Record<string, unknown> | null;
}

export interface AlbumProduccion<T extends ActivoAgrupable> {
  clave: string;
  titulo: string;
  principal: T;
  seguimiento: T[];
}

/**
 * Agrupa los archivos derivados de una misma canción/vídeo en una sola tarjeta tipo álbum:
 * arriba la entrega final protagonista y dentro las pistas/seguimiento (original, instrumental, voz, etc.).
 */
export function agruparEnAlbumes<T extends ActivoAgrupable>(activos: T[]): AlbumProduccion<T>[] {
  const porId = new Map(activos.map((a) => [a.id, a]));
  const grupos = new Map<string, T[]>();

  for (const a of activos) {
    const origenId =
      typeof a.metadatos?.origen_activo_id === "string" ? a.metadatos.origen_activo_id : null;
    const padre = origenId ? porId.get(origenId) : null;
    const clave = padre
      ? claveBaseCancion(padre.nombre_archivo) || padre.id
      : claveBaseCancion(a.nombre_archivo) || a.id;
    const lista = grupos.get(clave);
    if (lista) lista.push(a);
    else grupos.set(clave, [a]);
  }

  const albumes: AlbumProduccion<T>[] = [];
  for (const [clave, items] of grupos.entries()) {
    const ordenados = [...items].sort((a, b) => {
      const pa = PRIORIDAD_PROTAGONISTA[a.tipo] ?? 1;
      const pb = PRIORIDAD_PROTAGONISTA[b.tipo] ?? 1;
      if (pb !== pa) return pb - pa;
      return Date.parse(b.creado_en) - Date.parse(a.creado_en);
    });
    const [principal, ...seguimiento] = ordenados;
    albumes.push({
      clave,
      titulo: tituloLegibleCancion(principal.nombre_archivo),
      principal,
      seguimiento,
    });
  }

  return albumes.sort(
    (a, b) => Date.parse(b.principal.creado_en) - Date.parse(a.principal.creado_en),
  );
}
