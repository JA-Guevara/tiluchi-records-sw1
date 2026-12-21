/**
 * Plantillas visuales puras para el estudio de karaoke (KAR-03).
 * TypeScript puro: sin React ni API.
 */

export interface EstiloKaraokeModelo {
  fuente: string;
  tamano_fuente: number;
  color_primario: string;
  color_secundario: string;
  color_contorno: string;
  posicion: "inferior" | "centro" | "superior";
  resaltado_por_palabra: boolean;
  cuenta_regresiva: boolean;
  tipo_fondo: "color" | "imagen" | "video";
  color_fondo: string;
  fondo_activo_id: string | null;
  mostrar_traduccion: boolean;
}

export interface PlantillaKaraoke {
  id: string;
  nombre: string;
  descripcion: string;
  estilo: EstiloKaraokeModelo;
}

export const PLANTILLAS_KARAOKE: readonly PlantillaKaraoke[] = [
  {
    id: "clasico",
    nombre: "Clásico",
    descripcion: "Dorado vibrante sobre azul noche, máxima legibilidad.",
    estilo: {
      fuente: "Arial",
      tamano_fuente: 44,
      color_primario: "#FFD700",
      color_secundario: "#FFFFFF",
      color_contorno: "#000000",
      posicion: "inferior",
      resaltado_por_palabra: true,
      cuenta_regresiva: true,
      tipo_fondo: "color",
      color_fondo: "#0F172A",
      fondo_activo_id: null,
      mostrar_traduccion: false,
    },
  },
  {
    id: "neon",
    nombre: "Neón",
    descripcion: "Verde estudio luminoso sobre fondo oscuro, ideal para redes.",
    estilo: {
      fuente: "Verdana",
      tamano_fuente: 48,
      color_primario: "#34D399",
      color_secundario: "#E2E8F0",
      color_contorno: "#022C22",
      posicion: "centro",
      resaltado_por_palabra: true,
      cuenta_regresiva: true,
      tipo_fondo: "color",
      color_fondo: "#06170F",
      fondo_activo_id: null,
      mostrar_traduccion: false,
    },
  },
  {
    id: "minimal",
    nombre: "Minimal",
    descripcion: "Blanco limpio y suave en la parte inferior, sin distracciones.",
    estilo: {
      fuente: "Helvetica",
      tamano_fuente: 40,
      color_primario: "#F8FAFC",
      color_secundario: "#94A3B8",
      color_contorno: "#09090B",
      posicion: "inferior",
      resaltado_por_palabra: true,
      cuenta_regresiva: false,
      tipo_fondo: "color",
      color_fondo: "#111614",
      fondo_activo_id: null,
      mostrar_traduccion: false,
    },
  },
] as const;

export function obtenerPlantilla(id: string): PlantillaKaraoke {
  return PLANTILLAS_KARAOKE.find((p) => p.id === id) ?? PLANTILLAS_KARAOKE[0];
}
