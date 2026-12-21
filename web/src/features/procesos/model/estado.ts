export const TERMINALES = ["COMPLETED", "FAILED", "CANCELLED"];
export const activo = (estado: string) => !TERMINALES.includes(estado);

const estados: Record<string, string> = {
  PENDING: "En cola",
  PROCESSING: "En proceso",
  WAITING_USER: "Requiere revisión",
  COMPLETED: "Completado",
  FAILED: "Falló",
  CANCELLED: "Cancelado",
};

const tipos: Record<string, string> = {
  AUDIO_SEPARATION: "Separación de audio",
  GENERATE_FINAL_MIX: "Mezcla final",
  GENERATE_KARAOKE: "Karaoke",
  ANALYZE_VIDEO_FACES: "Análisis de rostros",
  FACE_SWAP_PREVIEW: "Vista previa facial",
  FACE_SWAP: "Reemplazo facial",
  ANALYZE_AUDIO: "Análisis musical",
  GENERATE_STORYBOARD: "Guion visual",
  GENERATE_VIDEO_CLIPS: "Clips de escenas",
  COMPOSE_VIDEOCLIP: "Composición de videoclip",
  PRODUCE_VIDEOCLIP: "Videoclip",
};

const etapas: Record<string, string> = {
  analizar_audio: "Análisis musical",
  generar_guion: "Guion de escenas",
  generar_imagenes: "Imágenes de escenas",
  animar_escenas: "Animación de escenas",
  componer_videoclip: "Montaje final",
  separar_audio: "Separación de pistas",
  separar_voz: "Separación de pistas",
  transcribir: "Transcripción de letra",
  transcribir_letra: "Transcripción de letra",
  generar_subtitulos: "Subtítulos sincronizados",
  renderizar_karaoke: "Renderizado del karaoke",
  renderizar_video: "Renderizado del vídeo",
  mezclar_audio: "Mezcla final",
  detectar_rostros: "Detección de rostros",
  analizar_rostros: "Detección de rostros",
  vista_previa_facial: "Vista previa facial",
  reemplazar_rostros: "Reemplazo facial",
  reemplazo_facial: "Reemplazo facial",
};

const TIPOS_HERO_POR_PROCESO: Record<string, readonly string[]> = {
  PRODUCE_VIDEOCLIP: ["FINAL_VIDEOCLIP"],
  COMPOSE_VIDEOCLIP: ["FINAL_VIDEOCLIP"],
  GENERATE_KARAOKE: ["KARAOKE_VIDEO", "KARAOKE_PERFORMANCE_VIDEO"],
  AUDIO_SEPARATION: ["INSTRUMENTAL_STEM", "VOCAL_STEM"],
  GENERATE_FINAL_MIX: ["FINAL_MIX"],
  FACE_SWAP: ["FACE_SWAP_RESULT_VIDEO"],
  FACE_SWAP_PREVIEW: ["FACE_SWAP_PREVIEW_IMAGE", "FACE_SWAP_PREVIEW"],
  GENERATE_VIDEO_CLIPS: ["VIDEO_CLIP", "GENERATED_SCENE_CLIP"],
};

const ETIQUETAS_RESULTADO: Record<string, string> = {
  FINAL_VIDEOCLIP: "Videoclip final",
  KARAOKE_VIDEO: "Vídeo karaoke listo",
  KARAOKE_PERFORMANCE_VIDEO: "Interpretación karaoke",
  INSTRUMENTAL_STEM: "Pista instrumental",
  VOCAL_STEM: "Pista de voz",
  FINAL_MIX: "Mezcla final",
  FACE_SWAP_RESULT_VIDEO: "Vídeo con reemplazo facial",
  FACE_SWAP_PREVIEW_IMAGE: "Vista previa facial",
  SUBTITLE_FILE: "Archivo de subtítulos",
  STORYBOARD_SCENE_IMAGE: "Imagen de escena",
  VIDEO_CLIP: "Clip animado de escena",
  GENERATED_SCENE_CLIP: "Clip animado de escena",
  FACE_THUMBNAIL: "Rostro detectado",
};

export const estadoTexto = (estado: string) => estados[estado] ?? estado;
export const tipoTexto = (tipo: string) => tipos[tipo] ?? tipo;

export function etapaTexto(nombre?: string | null): string {
  if (!nombre) return "";
  const clave = nombre.trim().toLowerCase();
  if (etapas[clave]) return etapas[clave];
  const legible = clave.replaceAll("_", " ");
  return legible.charAt(0).toUpperCase() + legible.slice(1);
}

export function etiquetaResultado(tipo: string): string {
  return ETIQUETAS_RESULTADO[tipo] ?? tipo;
}

export interface ArchivoBasico {
  id: string;
  tipo: string;
  nombre_archivo: string;
  tipo_mime: string;
  tamano_bytes?: number | null;
  duracion_segundos?: number | null;
}

/** Separa el resultado principal (protagonista) de los archivos intermedios según el módulo. */
export function clasificarResultadosProceso<T extends ArchivoBasico>(
  tipoProceso: string,
  archivos: T[],
): { principales: T[]; secundarios: T[] } {
  if (archivos.length === 0) return { principales: [], secundarios: [] };
  const tiposHero = TIPOS_HERO_POR_PROCESO[tipoProceso];
  if (!tiposHero) {
    return { principales: [archivos[0]], secundarios: archivos.slice(1) };
  }
  const principales = archivos.filter((a) => tiposHero.includes(a.tipo));
  if (principales.length === 0) {
    return { principales: [archivos[0]], secundarios: archivos.slice(1) };
  }
  const idsHero = new Set(principales.map((a) => a.id));
  const secundarios = archivos.filter((a) => !idsHero.has(a.id));
  return { principales, secundarios };
}
