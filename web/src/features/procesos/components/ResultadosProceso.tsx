import { Film, FolderArchive, Layers, Music, Sparkles } from "lucide-react";
import { useArchivos, VistaActivo } from "@/features/archivos";
import { Insignia } from "@/shared/ui";
import type { Dto } from "@/shared/api/tipos";
import { clasificarResultadosProceso, etiquetaResultado } from "../model/estado";

function recolectar(v: unknown, ids: Set<string>) {
  if (typeof v === "string") ids.add(v);
  else if (Array.isArray(v)) v.forEach((x) => recolectar(x, ids));
  else if (v && typeof v === "object") Object.values(v).forEach((x) => recolectar(x, ids));
}

function formatoMeta(bytes?: number | null, seg?: number | null): string {
  const partes: string[] = [];
  if (seg && seg > 0) {
    if (seg < 60) partes.push(`${Math.round(seg)} s`);
    else partes.push(`${Math.floor(seg / 60)}:${String(Math.round(seg % 60)).padStart(2, "0")}`);
  }
  if (bytes && bytes > 0) {
    partes.push(
      bytes >= 1024 * 1024
        ? `${(bytes / (1024 * 1024)).toFixed(1)} MB`
        : `${Math.max(1, Math.round(bytes / 1024))} KB`,
    );
  }
  return partes.join(" · ");
}

/** Vista de resultados adaptada a cada módulo (Videoclip, Karaoke, Separación, Rostros, Análisis). */
export function ResultadosProceso({ proceso }: { proceso: Dto<"ProcesoDetalleSalida"> }) {
  const q = useArchivos(proceso.proyecto_id);
  const ids = new Set<string>();
  recolectar(proceso.resultado, ids);
  const archivos = q.data?.filter((a) => ids.has(a.id) && a.estado === "READY") ?? [];

  // Tarjeta de métricas limpia para Análisis Musical (ANALYZE_AUDIO)
  const res = proceso.resultado as Record<string, unknown> | null | undefined;
  const esAnalisis = proceso.tipo === "ANALYZE_AUDIO" && res && typeof res === "object";

  if (esAnalisis) {
    const bpm = typeof res.bpm === "number" ? Math.round(res.bpm) : null;
    const dur = typeof res.duracion_segundos === "number" ? res.duracion_segundos : null;
    const secciones = Array.isArray(res.secciones) ? res.secciones : [];
    if (bpm !== null || dur !== null || secciones.length > 0) {
      return (
        <div className="rounded-2xl border border-brand-500/35 bg-brand-50/40 dark:bg-brand-950/30 p-4 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold">
            <Music size={16} className="text-brand-600 dark:text-brand-400" aria-hidden="true" />
            <span>Resultado del análisis musical</span>
          </div>
          <div className="grid grid-cols-3 gap-2.5">
            <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-3">
              <p className="text-xs text-zinc-500">Ritmo</p>
              <p className="text-xl font-bold mt-0.5">{bpm ?? "—"} BPM</p>
            </div>
            <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-3">
              <p className="text-xs text-zinc-500">Duración</p>
              <p className="text-xl font-bold mt-0.5">{dur ? `${dur.toFixed(1)} s` : "—"}</p>
            </div>
            <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-3">
              <p className="text-xs text-zinc-500">Secciones</p>
              <p className="text-xl font-bold mt-0.5">{secciones.length}</p>
            </div>
          </div>
        </div>
      );
    }
  }

  if (archivos.length === 0) return null;

  const { principales, secundarios } = clasificarResultadosProceso(proceso.tipo, archivos);
  const imagenesSec = secundarios.filter((a) => a.tipo_mime.startsWith("image/"));
  const otrosSec = secundarios.filter((a) => !a.tipo_mime.startsWith("image/"));
  const tituloSecundarios =
    proceso.tipo === "PRODUCE_VIDEOCLIP" ||
    proceso.tipo === "COMPOSE_VIDEOCLIP" ||
    proceso.tipo === "GENERATE_VIDEO_CLIPS"
      ? "Escenas y clips intermedios"
      : proceso.tipo === "GENERATE_KARAOKE" || proceso.tipo === "AUDIO_SEPARATION"
        ? "Subtítulos y pistas auxiliares"
        : "Archivos complementarios";
  const esGeneradoIA =
    proceso.tipo === "FACE_SWAP" ||
    proceso.tipo === "FACE_SWAP_PREVIEW" ||
    proceso.tipo === "PRODUCE_VIDEOCLIP";

  return (
    <div className="space-y-4">
      {/* Resultado(s) protagonista(s): listo(s) para reproducir al instante */}
      <div className={principales.length > 1 ? "grid gap-4 md:grid-cols-2" : "space-y-3"}>
        {principales.map((a) => {
          const meta = formatoMeta(a.tamano_bytes, a.duracion_segundos);
          return (
            <div
              key={a.id}
              className="rounded-2xl border border-brand-500/45 bg-gradient-to-b from-brand-50/50 to-white dark:from-brand-950/35 dark:to-zinc-900 p-4 space-y-3 shadow-sm"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2 min-w-0">
                  <Sparkles size={16} className="text-brand-500 shrink-0" aria-hidden="true" />
                  <h3 className="font-semibold text-base truncate">{etiquetaResultado(a.tipo)}</h3>
                  <Insignia tono="exito">Listo</Insignia>
                  {esGeneradoIA && <Insignia tono="neutro">Generado con IA</Insignia>}
                </div>
                <span className="text-xs text-zinc-500 truncate">
                  {a.nombre_archivo}
                  {meta ? ` · ${meta}` : ""}
                </span>
              </div>
              <VistaActivo
                id={a.id}
                mime={a.tipo_mime}
                nombre={a.nombre_archivo}
                abiertoPorDefecto
                ocultarToggle
              />
            </div>
          );
        })}
      </div>

      {/* Archivos intermedios y escenas: ordenados en un bloque plegable sin ensuciar la vista */}
      {secundarios.length > 0 && (
        <details className="rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/70 dark:bg-zinc-950/40 p-3.5 space-y-3">
          <summary className="cursor-pointer text-sm font-medium text-zinc-700 dark:text-zinc-300 flex items-center gap-2 select-none">
            <Layers size={15} className="text-brand-600 dark:text-brand-400" aria-hidden="true" />
            <span>
              {tituloSecundarios} ({secundarios.length})
            </span>
          </summary>

          <div className="space-y-4 pt-2">
            {imagenesSec.length > 0 && (
              <div className="space-y-2">
                <p className="text-xs font-medium text-zinc-500 uppercase tracking-wide flex items-center gap-1.5">
                  <Film size={13} aria-hidden="true" /> Imágenes generadas ({imagenesSec.length})
                </p>
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {imagenesSec.map((img) => (
                    <div
                      key={img.id}
                      className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-2.5 space-y-2"
                    >
                      <p className="text-xs font-medium truncate">{img.nombre_archivo}</p>
                      <VistaActivo
                        id={img.id}
                        mime={img.tipo_mime}
                        nombre={img.nombre_archivo}
                        abiertoPorDefecto
                        ocultarToggle
                      />
                    </div>
                  ))}
                </div>
              </div>
            )}

            {otrosSec.length > 0 && (
              <div className="space-y-2">
                <p className="text-xs font-medium text-zinc-500 uppercase tracking-wide flex items-center gap-1.5">
                  <FolderArchive size={13} aria-hidden="true" /> Clips, pistas y complementos (
                  {otrosSec.length})
                </p>
                <div className="grid gap-3 md:grid-cols-2">
                  {otrosSec.map((a) => {
                    const meta = formatoMeta(a.tamano_bytes, a.duracion_segundos);
                    return (
                      <div
                        key={a.id}
                        className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-3 space-y-2"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-semibold truncate">
                            {etiquetaResultado(a.tipo)}
                          </span>
                          <span className="text-[11px] text-zinc-500 shrink-0">{meta}</span>
                        </div>
                        <p className="text-xs text-zinc-500 break-all">{a.nombre_archivo}</p>
                        <VistaActivo id={a.id} mime={a.tipo_mime} nombre={a.nombre_archivo} />
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        </details>
      )}
    </div>
  );
}
