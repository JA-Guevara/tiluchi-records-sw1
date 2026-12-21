/**
 * Lógica pura del asistente flotante Tiluchi (IA-03, IA-04, IA-06, IA-07, IA-09).
 * TypeScript puro: sin React ni llamadas de red.
 */

export interface ContextoPantallaWeb {
  pantalla: string;
  etiqueta: string;
  proyecto_id: string | null;
  proceso_id: string | null;
}

export interface AccionAsistente {
  tipo: string;
  titulo: string;
  descripcion: string;
  parametros: Record<string, unknown>;
}

export interface SugerenciaProactiva {
  id: string;
  texto: string;
  pregunta: string;
  enlace?: string | null;
}

const ETIQUETAS_PANTALLA: Record<string, string> = {
  panel: "Panel principal",
  proyectos: "Proyectos",
  archivos: "Biblioteca de archivos",
  karaoke: "Estudio de karaoke",
  videoclip: "Producción de videoclip",
  reemplazo_facial: "Reemplazo facial",
  procesos: "Procesos y cola",
  asistente: "Asistente creativo",
  perfil: "Mi perfil",
  ayuda: "Ayuda",
  administracion: "Administración",
};

const CHIPS: Record<string, readonly string[]> = {
  panel: ["¿Qué puedo hacer con TiluchiRecords?", "Resume el estado de mis procesos"],
  proyectos: ["Quiero crear un nuevo proyecto", "¿Cómo organizo mi producción?"],
  archivos: ["¿Qué archivo uso para el karaoke?", "¿Cómo recorto una canción?"],
  karaoke: ["¿Qué calidad me conviene?", "Sugiere un estilo para mi karaoke"],
  videoclip: ["Dame 4 ideas de escenas", "¿Qué formato uso para TikTok o Reels?"],
  reemplazo_facial: ["¿Qué foto da mejor resultado?", "¿Para qué sirve el consentimiento?"],
  procesos: ["¿Por qué falló mi proceso?", "¿Cómo reviso lo pendiente?"],
  perfil: ["¿Cómo activo las notificaciones push?", "¿Cómo cierro sesión en todos lados?"],
  ayuda: ["Guíame para crear mi primer karaoke", "Explicame el flujo de videoclip"],
};

export function resolverContextoDesdeRuta(pathname: string, search: string): ContextoPantallaWeb {
  const params = new URLSearchParams(search);
  const procesoQuery = params.get("proceso");
  const matchProy = pathname.match(/^\/proyectos\/([^/]+)(?:\/([^/]+))?/);
  if (matchProy) {
    const proyecto_id = matchProy[1] ?? null;
    const sub = (matchProy[2] ?? "archivos").replaceAll("-", "_");
    const pantalla = ETIQUETAS_PANTALLA[sub] ? sub : "archivos";
    return {
      pantalla,
      etiqueta: ETIQUETAS_PANTALLA[pantalla] ?? "Proyecto",
      proyecto_id,
      proceso_id: procesoQuery,
    };
  }
  const raiz = pathname.replace(/^\//, "").split("/")[0]?.replaceAll("-", "_") || "panel";
  const pantalla = ETIQUETAS_PANTALLA[raiz] ? raiz : "panel";
  return {
    pantalla,
    etiqueta: ETIQUETAS_PANTALLA[pantalla] ?? "Estudio",
    proyecto_id: null,
    proceso_id: procesoQuery,
  };
}

export function chipsPorPantalla(pantalla: string): readonly string[] {
  return CHIPS[pantalla] ?? CHIPS.panel;
}

export function etiquetaProveedor(proveedor: string | null): {
  texto: string;
  esRespaldo: boolean;
} {
  if (!proveedor) return { texto: "", esRespaldo: false };
  const bajo = proveedor.toLowerCase();
  if (bajo.includes("respaldo") || bajo.includes("reglas")) {
    return { texto: "Guía local (sin IA generativa)", esRespaldo: true };
  }
  if (bajo.includes("ollama")) return { texto: "IA local (Ollama)", esRespaldo: false };
  if (bajo.includes("gemini")) return { texto: "Gemini", esRespaldo: false };
  return { texto: proveedor, esRespaldo: false };
}

export function sugerenciaProactivaDesdeAviso(aviso: {
  id: string;
  tipo: string;
  titulo: string;
  enlace?: string | null;
}): SugerenciaProactiva | null {
  if (aviso.tipo === "PROCESO_FALLIDO") {
    return {
      id: aviso.id,
      texto: `${aviso.titulo}. ¿Quieres que analicemos el error?`,
      pregunta: "¿Por qué falló mi proceso reciente y cómo lo soluciono?",
      enlace: aviso.enlace,
    };
  }
  if (aviso.tipo === "REVISION_PENDIENTE") {
    return {
      id: aviso.id,
      texto: `${aviso.titulo}. ¿Lo abrimos para revisar?`,
      pregunta: "Tengo una revisión pendiente, ¿qué debo revisar para aprobar?",
      enlace: aviso.enlace,
    };
  }
  return null;
}
