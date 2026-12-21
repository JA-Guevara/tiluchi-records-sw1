/**
 * Catálogo visual puro para el asistente por pasos de Videoclip (VID-02, VID-05).
 * TypeScript puro: sin React ni API.
 */

export interface EstiloVisualOpcion {
  id: string;
  nombre: string;
  descripcion: string;
  gradiente: string;
}

export const ESTILOS_VIDEOCLIP: readonly EstiloVisualOpcion[] = [
  {
    id: "cinematografico",
    nombre: "Cinematográfico",
    descripcion: "Iluminación dramática y encuadres de película.",
    gradiente: "linear-gradient(135deg, #0f172a, #065f46 55%, #f59e0b)",
  },
  {
    id: "neon",
    nombre: "Neón",
    descripcion: "Colores nocturnos brillantes y energía urbana.",
    gradiente: "linear-gradient(135deg, #09090b, #10b981 55%, #ec4899)",
  },
  {
    id: "animado",
    nombre: "Animado",
    descripcion: "Ilustración vibrante con trazo expresivo.",
    gradiente: "linear-gradient(135deg, #1d4ed8, #38bdf8 55%, #fde047)",
  },
  {
    id: "acuarela",
    nombre: "Acuarela",
    descripcion: "Pinceladas suaves y atmósfera artística.",
    gradiente: "linear-gradient(135deg, #a7f3d0, #93c5fd 55%, #fbcfe8)",
  },
  {
    id: "cyberpunk",
    nombre: "Futurista",
    descripcion: "Ciudad nocturna, lluvia y reflejos eléctricos.",
    gradiente: "linear-gradient(135deg, #1e1b4b, #7c3aed 55%, #06b6d4)",
  },
  {
    id: "vintage",
    nombre: "Vintage",
    descripcion: "Grano cálido estilo película analógica.",
    gradiente: "linear-gradient(135deg, #451a03, #b45309 55%, #fde68a)",
  },
  {
    id: "minimalista",
    nombre: "Minimalista",
    descripcion: "Composición limpia con foco en la forma.",
    gradiente: "linear-gradient(135deg, #18181b, #52525b 55%, #e4e4e7)",
  },
] as const;

export const FORMATOS_VIDEOCLIP = [
  { id: "16:9" as const, nombre: "Horizontal 16:9", uso: "YouTube y pantallas", w: 40, h: 24 },
  { id: "9:16" as const, nombre: "Vertical 9:16", uso: "TikTok, Reels y Shorts", w: 22, h: 38 },
  { id: "1:1" as const, nombre: "Cuadrado 1:1", uso: "Feed e Instagram", w: 30, h: 30 },
] as const;

export const MOVIMIENTOS_VIDEOCLIP = [
  {
    id: "zoom" as const,
    titulo: "Cámara dinámica (Zoom)",
    descripcion: "Acercamiento y pulso rítmico al compás del BPM con transiciones suaves.",
  },
  {
    id: "paneo" as const,
    titulo: "Paneo cinematográfico",
    descripcion: "Recorridos alternados y pulso rítmico con cortes encadenados.",
  },
  {
    id: "svd" as const,
    titulo: "Animación con IA (dinámica)",
    descripcion: "Evolución real de fotogramas por GPU + pulso rítmico (respaldo automático).",
  },
] as const;
