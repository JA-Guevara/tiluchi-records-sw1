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
  GENERATE_VIDEO_CLIPS: "Clips",
  COMPOSE_VIDEOCLIP: "Composición",
  PRODUCE_VIDEOCLIP: "Videoclip",
};
export const estadoTexto = (estado: string) => estados[estado] ?? estado;
export const tipoTexto = (tipo: string) => tipos[tipo] ?? tipo;
